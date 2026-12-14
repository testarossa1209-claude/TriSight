# -*- coding: utf-8 -*-
"""版の表示を当社の端末（印のある端末）でだけ出す試験（2026-12-15・宏史さんの指示
「開発側の人間は常にバージョンが最新である事を確認したいですが、ユーザーには必要ない情報」）
架空の端末（試し用のブラウザ）で確かめる：
 1 印が無いと、版の行（verLabel）と「版の一覧」ボタンが見えない。表札（index.html）の版の一覧も見えない。
   トライタイムの「最新の版に更新」ボタンは、印が無くても見える。版の照合のための verLabel の中身は残っている
 2 ?ver=1 で1回開くと見え、別の画面へ移っても（アドレスに何も付けなくても）見える
 3 印があっても、印刷のときは版の行が出ない
 4 ?ver=0 で開くと印が消え、別の画面でも見えなくなる
 5 画面が古いときのお知らせは、印の無い端末にも出て、版の番号が入っていない
 6 画面の中で誤りが出ない
開き方は test_TriTimeCal_kyotsu.py と同じ（手元の http・中継への問い合わせは試験の側で答える）"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, ROOT, SHOTS

CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}

def serve():
    """手元の http（印は localStorage に付くので、画面どうしが同じ置き場になるよう http で開く）"""
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Q, directory=ROOT))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, 'http://127.0.0.1:%d/' % srv.server_address[1]

VJ = json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))
# 版の行を出している画面（TriGate.html は別の申請の作業中のため、ここでは開かない）
SCREENS = ['TriSight_v5.html', 'TriSight_v5_auto.html', 'TriForm.html', 'TriTime.html', 'TriSheet.html', 'TriCare_Assessment.html',
           'TriRobo.html', 'TriTalk.html', 'TriTimeCal.html', 'TriSight_NumericParser_v3.html', 'TriSight_Report_Business.html', 'HN_Patriot.html']

async def new_page(b):
    ctx = await b.new_context(viewport={'width': 1200, 'height': 900}, service_workers='block')
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('dialog', lambda dg: __import__('asyncio').ensure_future(dg.dismiss()))
    async def gate(route):
        if route.request.method == 'OPTIONS':
            await route.fulfill(status=204, headers=CORS); return
        await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    await pg.route('**/api/gate*', gate)
    # 外の部品（pdf.js）は試験の側で置き換える（test_TriSight_NumericParser_v3_numhub.py と同じ）
    await pg.route('**/pdf.min.js', lambda r: r.fulfill(status=200, content_type='application/javascript', body='window.pdfjsLib={GlobalWorkerOptions:{}};'))
    await pg.add_init_script("localStorage.setItem('trisight_access_code','TEST');window.prompt=()=>'TEST';")
    return pg, errs

async def go(pg, url):
    await pg.goto(url); await pg.wait_for_timeout(900)
    if await pg.query_selector('#ogGo'):
        await pg.click('#ogGo'); await pg.wait_for_timeout(1200)

async def seen(pg):
    """版の行・「版の一覧」ボタンが見えているか"""
    return await pg.evaluate("""(function(){
      function vis(e){ if(!e) return false; var r=e.getBoundingClientRect(); return r.width>0 && r.height>0 && getComputedStyle(e).visibility!=='hidden'; }
      var l=document.getElementById('verLabel');
      return { label: vis(l), btn: vis(document.getElementById('tvBtn')), text: l ? l.textContent.trim() : '' };
    })()""")

async def test(p):
    srv, base = serve()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    try:
        pg, errs = await new_page(b)
        # 1 印が無い端末
        for f in SCREENS:
            await go(pg, base + f)
            s = await seen(pg)
            assert not s['label'] and not s['btn'], '%s：印の無い端末に版の行か「版の一覧」ボタンが見えています：%s' % (f, s)
            assert s['text'].startswith(tuple(VJ.values())), '%s：版の照合に使う verLabel の中身が無くなっています：%s' % (f, s['text'])
            assert await pg.evaluate("document.querySelectorAll('[data-tv-row],.tv-row').length") >= 1, '%s：版の行に隠す印が付いていません' % f
        await go(pg, base + 'TriTime.html')
        assert await pg.is_visible('#verReload'), 'トライタイムの「最新の版に更新」ボタンが、印の無い端末で見えなくなっています'
        await go(pg, base + 'HN_Patriot.html')
        assert '合同会社トライサイト' in await pg.inner_text('footer'), 'H&Nパトリオットの画面の下の行（著作権の表示）まで消えています'
        await go(pg, base + 'index.html')  # 表札は入口の鍵（認証）の裏にあるので、見え方ではなく隠し方（display）で見る
        assert await pg.evaluate("getComputedStyle(document.getElementById('tvList').closest('section')).display") == 'none', '印の無い端末で、表札の版の一覧が出ています'
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True)
            await go(pg, base + 'TriSight_v5.html')
            await pg.evaluate("window.scrollTo(0, document.body.scrollHeight)"); await pg.wait_for_timeout(300)
            await pg.screenshot(path=os.path.join(SHOTS, 'TriSight_v5_shirushi_nashi.png'))
        # 2 ?ver=1 で1回開くと見え、別の画面へ移っても見える
        await go(pg, base + 'TriSight_v5.html?ver=1')
        assert await pg.evaluate("localStorage.getItem('trisight_dev_ver')") == '1', '?ver=1 で開いても印が付きません'
        s = await seen(pg)
        assert s['label'] and s['btn'], '?ver=1 で開いたのに、版の行か「版の一覧」ボタンが見えません：%s' % s
        if SHOTS:
            await pg.evaluate("window.scrollTo(0, document.body.scrollHeight)"); await pg.wait_for_timeout(300)
            await pg.screenshot(path=os.path.join(SHOTS, 'TriSight_v5_shirushi_ari.png'))
        for f in ['TriForm.html', 'TriTime.html', 'HN_Patriot.html', 'TriSheet.html']:
            await go(pg, base + f)
            s = await seen(pg)
            assert s['label'] and s['btn'], '%s：印のある端末で、別の画面へ移ると版の行か「版の一覧」ボタンが見えません：%s' % (f, s)
        await go(pg, base + 'index.html')
        assert await pg.evaluate("getComputedStyle(document.getElementById('tvList').closest('section')).display") != 'none', '印のある端末で、表札の版の一覧が出ません'
        # 3 印があっても印刷のときは出さない
        await go(pg, base + 'TriForm.html')
        await pg.emulate_media(media='print')
        s = await seen(pg)
        assert not s['label'] and not s['btn'], '印刷のときに版の行が出ます：%s' % s
        await pg.emulate_media(media='screen')
        # 4 ?ver=0 で消える
        await go(pg, base + 'TriForm.html?ver=0')
        assert await pg.evaluate("localStorage.getItem('trisight_dev_ver')") is None, '?ver=0 で開いても印が消えません'
        assert not (await seen(pg))['label'], '?ver=0 で開いたのに版の行が見えています'
        await go(pg, base + 'TriSight_v5.html')
        s = await seen(pg)
        assert not s['label'] and not s['btn'], '?ver=0 のあと、別の画面で版の行が見えています：%s' % s
        assert not errs, '画面の中で誤りが出ました：%s' % errs[0]
        await pg.context.close()
        # 5 画面が古いときのお知らせ（印の無い端末）：版の番号を入れずに出す
        pg, errs = await new_page(b)
        newer = dict(VJ, **{k: '2099-01-01-01' for k in VJ})
        async def vj(route):
            await route.fulfill(status=200, content_type='application/json', body=json.dumps(newer))
        await pg.route('**/version.json*', vj)
        for f, sel in [('TriSight_v5.html', 'body'), ('TriSight_v5_auto.html', 'body'), ('TriForm.html', 'body'), ('TriTime.html', '#verNotice'),
                       ('TriSheet.html', '#verMsg'), ('TriCare_Assessment.html', '#verMsg'), ('TriSight_Report_Business.html', 'body')]:
            await go(pg, base + f); await pg.wait_for_timeout(600)
            # お知らせの置き場が、画面の始めには閉じている欄の中のこともあるので、画面に入ったお知らせの要素の文字（textContent）で見る（プログラムの中の文字は数えない）
            txt = await pg.evaluate("""(function(root){ return [].filter.call(root.querySelectorAll('div,span,p,b'), function(e){
                return !e.closest('script') && /新しい版が公開されています|古い版です/.test(e.textContent) && ![].some.call(e.children, function(c){ return /新しい版が公開されています|古い版です/.test(c.textContent); }); })
              .map(function(e){ return e.textContent; }).join('\\n'); })(document.querySelector(%s))""" % json.dumps(sel))
            assert ('新しい版が公開されています' in txt) or ('古い版です' in txt), '%s：画面が古いときのお知らせが、印の無い端末に出ません' % f
            assert '2099-01-01-01' not in txt, '%s：お知らせに版の番号が入っています' % f
        assert not errs, '画面の中で誤りが出ました：%s' % errs[0]
        await pg.context.close()
    finally:
        await b.close(); srv.shutdown()

sys.exit(run(test))
