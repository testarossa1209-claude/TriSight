# -*- coding: utf-8 -*-
"""版の表示と「版の一覧」を全員に出す試験（2026-12-15・宏史さんの決定）
朝の申請#313の「印（localStorage trisight_dev_ver）のある端末でだけ出す」出し分けは、同じ日にやめた
（「いちいち版付・版無にする必要はない」「いま見ているものが何版かは知らないとならない」）。
架空の端末（試し用のブラウザ・印は付けない）で確かめる：
 1 トライサイト本体の入口の画面（「ワークフロー開始」のある画面）で、上の方（下へ送らずに見える所）に版の行と「版の一覧」ボタンが見える
 2 「ワークフロー開始」を押してワークフローの画面へ進んでも、上の方に版の行が見える
 3 トライタイムなど、ほかの画面でも版の行と「版の一覧」ボタンが見える。表札（index.html）の版の一覧の欄も隠れていない
 4 「版の一覧」を押すと、全システムの版の一覧が出る
 5 画面が古いときのお知らせは出て、版の番号が入っていない（#313で外したまま）
 6 画面の中で誤りが出ない
開き方は test_TriTimeCal_kyotsu.py と同じ（手元の http・中継への問い合わせは試験の側で答える）"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, ROOT, SHOTS

CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}

def serve():
    """手元の http（version.json を読めるよう http で開く）"""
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

async def s_shot(pg, sel, fname):
    el = await pg.query_selector(sel)
    if el:
        await el.scroll_into_view_if_needed(); await el.screenshot(path=os.path.join(SHOTS, fname))

async def test(p):
    srv, base = serve()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    try:
        pg, errs = await new_page(b)
        # 1 本体の入口の画面：上の方に版の行と「版の一覧」が見える
        await go(pg, base + 'TriSight_v5.html')
        assert await pg.is_visible('#launcher') and await pg.is_visible('text=ワークフロー開始'), '本体の入口の画面が出ていません'
        s = await seen(pg)
        assert s['label'] and s['btn'], '本体の入口の画面に、版の行か「版の一覧」ボタンが見えません：%s' % s
        assert s['text'] == VJ['trisight'], '本体の版の表示が version.json と違います：%s' % s['text']
        top = await pg.evaluate("[document.getElementById('verLabel').getBoundingClientRect().bottom, document.getElementById('tvBtn').getBoundingClientRect().bottom, window.scrollY]")
        assert top[2] == 0 and top[0] < 200 and top[1] < 200, '本体の入口の画面で、版の行が上の方（下へ送らずに見える所）にありません：%s' % top
        assert await pg.evaluate("localStorage.getItem('trisight_dev_ver')") is None, '端末に印が付いています（印は使わない）'
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True)
            await pg.screenshot(path=os.path.join(SHOTS, 'TriSight_v5_launcher_ver.png'), clip={'x': 0, 'y': 0, 'width': 1200, 'height': 320})
        # 2 ワークフローの画面へ進んでも見える
        await pg.click('text=ワークフロー開始'); await pg.wait_for_timeout(400)
        assert await pg.is_visible('#workflow') and not await pg.is_visible('#launcher'), 'ワークフローの画面へ進めません'
        s = await seen(pg)
        top = await pg.evaluate("[document.getElementById('verLabel').getBoundingClientRect().top, document.getElementById('verLabel').getBoundingClientRect().bottom, window.scrollY]")
        assert s['label'] and s['btn'] and top[0] >= 0 and top[1] < 200 and top[2] == 0, 'ワークフローの画面で、上の方に版の行か「版の一覧」ボタンが見えません：%s %s' % (s, top)
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, 'TriSight_v5_workflow_ver.png'), clip={'x': 0, 'y': 0, 'width': 1200, 'height': 320})
        # 4 「版の一覧」を押すと一覧が出る
        await pg.click('#tvBtn'); await pg.wait_for_timeout(800)
        assert await pg.is_visible('#tvPop'), '「版の一覧」を押しても一覧が出ません'
        t = await pg.inner_text('#tvPop')
        assert '版の一覧（全システム）' in t and VJ['trisight'] in t and 'トライタイム' in t, '版の一覧の中身が出ていません：%s' % t[:200]
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, 'TriSight_v5_ver_ichiran.png'))
        await pg.click('#tvClose'); await pg.wait_for_timeout(200)
        # 3 ほかの画面でも見える
        for f in SCREENS:
            if f == 'TriSight_v5.html': continue
            await go(pg, base + f)
            s = await seen(pg)
            assert s['label'] and s['btn'], '%s：版の行か「版の一覧」ボタンが見えません：%s' % (f, s)
            assert s['text'].startswith(tuple(VJ.values())), '%s：版の表示が version.json の版と合いません：%s' % (f, s['text'])
            if SHOTS and f == 'TriTime.html':
                await s_shot(pg, '.verline', 'TriTime_ver.png')
        await go(pg, base + 'index.html')  # 表札は入口の鍵（認証）の裏にあるので、見え方ではなく隠し方（display）で見る
        assert await pg.evaluate("getComputedStyle(document.getElementById('tvList').closest('section')).display") != 'none', '表札の版の一覧の欄が隠れています'
        assert not errs, '画面の中で誤りが出ました：%s' % errs[0]
        await pg.context.close()
        # 5 画面が古いときのお知らせ：版の番号を入れずに出す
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
            assert ('新しい版が公開されています' in txt) or ('古い版です' in txt), '%s：画面が古いときのお知らせが出ません' % f
            assert '2099-01-01-01' not in txt, '%s：お知らせに版の番号が入っています' % f
        assert not errs, '画面の中で誤りが出ました：%s' % errs[0]
        await pg.context.close()
    finally:
        await b.close(); srv.shutdown()

sys.exit(run(test))
