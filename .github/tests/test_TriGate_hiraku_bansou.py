# -*- coding: utf-8 -*-
"""トライゲイトを開いた時からの伴走と、声の伴走の共通部品 TriBanso.js の試験（2026-12-29-01）
① 会社が無い → 基本情報の登録を先に案内し「基本情報シート」の所が光る／会社がある → 会社の名前を言い「新着探索」が光る
② 新着探索の間は待つ案内 → 一覧が出たら「詳細」 → 詳細を開いたら「この補助金を取る」が光る。声は重ならず、同じ段は二度話さない
③ 帯の「声を切る」で声が止まり、画面のスイッチも切になる。「声を入れる」で今の案内を読む
④ 帯の「閉じる」の後は、段が進んでも出てこない。伴走（tgBanso）が始まったら、開いた時からの案内は退く
⑤ 前の一覧が出ている・夜の自動発掘・トライトークから開いたとき
⑦ ナビゲーターの画面（自己紹介）と、帯のあずさの絵（押すと質問）
⑥ 部品だけを、トライゲイトではない白い画面に載せても動く（声が止められている画面では、押してから話す）"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO

CO = {"会社": {"名称": "試験交通株式会社"}}
ROW = '<table class="digtbl"><tbody><tr data-id="t1"><td>試験の補助金</td><td><button class="dbtn" data-act="detail">詳細</button></td></tr></tbody></table>'
DET = "() => { const tr = document.querySelector('#digOut tr[data-id]'); const d = document.createElement('tr'); d.className = 'digdetail'; d.innerHTML = '<td colspan=\"5\"><button class=\"rbtn\" data-act=\"take\" data-id=\"t1\">この補助金を取る</button></td>'; tr.after(d); }"
MSG = "document.getElementById('tgBansoMsg').innerText"

async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=document-user-activation-required'])
    errs = []
    CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS', 'Access-Control-Expose-Headers': '*'}
    async def gate(route):
        await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    async def tts(route):
        q = json.loads(route.request.post_data or '{}') if route.request.method != 'OPTIONS' else {}
        await route.fulfill(status=200, content_type='audio/wav', headers=CORS, body=q.get('text', ''))
    async def page(path, init='', unlock=True):
        ctx = await b.new_context(viewport={'width': 1300, 'height': 900}, service_workers='block')
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('**/api/gate*', gate); await ctx.route('**/api/tts*', tts)
        await ctx.add_init_script(FAKE_AUDIO + init)
        await pg.goto(base() + path); await pg.wait_for_timeout(1000)
        if unlock and await pg.query_selector('#ogGo'):
            assert not await pg.evaluate("window.__koe.log.length"), '認証コードを確かめる前に声が出ています'
            await pg.click('#ogGo')
        return pg
    async def said(pg, w, n=1):
        await pg.wait_for_function("w => " + MSG + ".indexOf(w) >= 0", arg=w, timeout=30000)
        await pg.wait_for_function("w => window.__koe.log.some(t => t.indexOf(w) >= 0) && window.__koe.now === 0", arg=w, timeout=30000)
    async def glow(pg, sel):
        await pg.wait_for_function("s => { const g = document.querySelector('.tgGlow'); return !!g && g.matches(s) && !!document.querySelector('.tgArrow'); }", arg=sel, timeout=8000)
    async def shot(pg, f):
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(700); await pg.screenshot(path=os.path.join(SHOTS, f))
    try:
        # ① 会社が無い
        pg = await page('TriGate.html')
        await pg.wait_for_selector('#tgNavi', timeout=15000); await pg.wait_for_timeout(500)
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'bansou_0_aisatsu.png'))
        nv = await pg.inner_text('#tgNavi'); assert '曜日です。' in nv and not await pg.is_visible('#tgBanso'), '最初のナビゲーターの画面が違います：' + nv
        assert await pg.evaluate("fetch('nagisa.png').then(r => r.ok)"), 'なぎさの絵がありません'
        await said(pg, 'シートから読み込む'); assert '曜日です。' in await pg.evaluate("window.__koe.log.slice(0, 3).join('')"), '最初の声がご挨拶ではありません'; await glow(pg, '#digSheetWrap'); await shot(pg, 'bansou_1_touroku.png')
        await pg.context.close()
        # ① 会社がある
        init = "try{localStorage.setItem('trisight_dig_company'," + json.dumps(json.dumps(CO)) + ");localStorage.setItem('trisight_dig_company_lib'," + json.dumps(json.dumps({"試験交通株式会社": CO})) + ");}catch(_){}"
        pg = await page('TriGate.html', init)
        await said(pg, '調べる会社は、試験交通株式会社です'); assert not await pg.query_selector('#tgNavi'), '自己紹介が終わったのに画面が残っています'
        await glow(pg, '#digBtn'); await shot(pg, 'bansou_2_tansaku.png')
        # あずさの絵がいつも帯に出ていて、押すとすぐ質問の窓が開き、聞き取りが始まる。窓は帯に隠れない
        await pg.evaluate("() => { window.__mic = 0; window.TriVoice.listen = function(){ window.__mic++; }; }")
        assert await pg.is_visible('#tgBansoKao'), '伴走中にあずさの絵が出ていません'
        await pg.click('#tgBansoKao'); await pg.wait_for_function("() => window.__mic === 1", timeout=8000); await shot(pg, 'bansou_5_shitsumon.png')
        assert await pg.evaluate("() => { const a = document.getElementById('tgAzBox').getBoundingClientRect(), b = document.getElementById('tgBansoKao').getBoundingClientRect(); return a.height > 0 && a.top >= 0 && a.left >= b.right; }"), '質問の窓が帯か絵に重なっています'
        await pg.click('#tgAzBox .x')
        # ② 新着探索の間 → 一覧 → 詳細（発掘そのものは試験の側で置き換える）
        await pg.evaluate("() => { const b = document.getElementById('digBtn'); b.disabled = true; }")
        await said(pg, '合う制度を探しています')
        assert not await pg.query_selector('.tgGlow'), '探している間に、押せないボタンが光っています'
        await pg.evaluate("h => { document.getElementById('digOut').innerHTML = h; document.getElementById('digBtn').disabled = false; }", ROW)
        await said(pg, '一番上の「詳細」'); await glow(pg, '#digOut [data-act="detail"]'); await shot(pg, 'bansou_3_shousai.png')
        assert '前に調べた' not in await pg.evaluate(MSG), 'いま探した一覧を、前に調べた一覧と言っています'
        await pg.evaluate(DET)
        await said(pg, 'この補助金を取る'); await glow(pg, '#digOut [data-act="take"]'); await shot(pg, 'bansou_4_toru.png')
        # 詳細を閉じて戻ったとき：文字と光は戻るが、同じ段は話さない
        n = await pg.evaluate("window.__koe.log.length")
        await pg.evaluate("() => document.querySelector('#digOut tr.digdetail').remove()")
        await glow(pg, '#digOut [data-act="detail"]'); await pg.wait_for_timeout(1500)
        assert await pg.evaluate("window.__koe.log.length") == n, '同じ段を二度話しています'
        # 一覧が描き直されても光り直す
        await pg.evaluate("h => { document.getElementById('digOut').innerHTML = h; }", ROW)
        await glow(pg, '#digOut [data-act="detail"]')
        assert await pg.evaluate("document.querySelectorAll('.tgArrow').length") == 1, '赤い「→」が残っています'
        assert await pg.evaluate("window.__koe.max") == 1, '声が重なっています'
        # ③ 声の入・切
        await pg.click('#tgBansoSet'); await pg.click('#tgBansoVoice')
        assert not await pg.is_checked('#digSpeakOn') and await pg.text_content('#tgBansoVoice') == '声を入れる', '「声を切る」で、画面のスイッチが切になっていません'
        await pg.evaluate(DET); await glow(pg, '#digOut [data-act="take"]'); await pg.wait_for_timeout(1000)
        assert await pg.evaluate("window.__koe.log.length") == n, '声を切ったのに話しています'
        await pg.evaluate("window.__koe.log = []"); await pg.click('#tgBansoSet'); await pg.click('#tgBansoVoice')
        await said(pg, 'この補助金を取る')
        assert await pg.is_checked('#digSpeakOn'), '「声を入れる」で、画面のスイッチが入になっていません'
        # ④ 伴走が始まったら退く
        await pg.evaluate("() => window.tgBanso.start({ cardId:'c1', srcId:'t1', name:'試験の補助金', box:null })")
        await pg.evaluate("() => document.querySelector('#digOut tr.digdetail').remove()"); await pg.wait_for_timeout(1500)
        assert '公募要領' in await pg.evaluate(MSG), '伴走が始まった後に、開いた時からの案内が割り込んでいます'
        await pg.click('#tgBansoSet'); await pg.click('#tgBansoEnd'); await pg.wait_for_timeout(1500)
        assert not await pg.is_visible('#tgBanso') and not await pg.query_selector('.tgGlow'), '閉じたのに帯か光が残っています'
        await pg.context.close()
        # ④ 開いた時からの案内を閉じたら、段が進んでも出てこない
        pg = await page('TriGate.html', init); await said(pg, '調べる会社は')
        await pg.click('#tgBansoSet'); await pg.click('#tgBansoEnd'); await pg.evaluate("h => { document.getElementById('digOut').innerHTML = h; }", ROW); await pg.wait_for_timeout(1500)
        assert not await pg.is_visible('#tgBanso'), '閉じたのに、また出ています'
        await pg.context.close()
        # 「すぐに始める」で自己紹介を切り上げる／「案内なしで使う」で帯も出ない
        pg = await page('TriGate.html', init); await pg.click('#tgNaviGo', timeout=15000)
        await pg.wait_for_function("() => " + MSG + ".indexOf('調べる会社は') >= 0", timeout=12000); await pg.context.close()
        pg = await page('TriGate.html', init); await pg.click('#tgNaviNo', timeout=15000); await pg.wait_for_timeout(1500)
        assert not await pg.is_visible('#tgBanso') and not await pg.query_selector('#tgNavi'), '「案内なしで使う」を押したのに出ています'
        await pg.context.close()
        # 話の途中で次へ進んだら、済んだ段の声は止めて次を話す
        pg = await page('TriGate.html', init); await pg.click('#tgNaviGo', timeout=15000); await pg.wait_for_function("() => window.__koe.log.some(t => /調べる会社は/.test(t)) && window.__koe.now === 1", timeout=30000)
        await pg.evaluate("h => { window.__koe.log = []; document.getElementById('digOut').innerHTML = h; }", ROW); await said(pg, '前に調べた一覧が出ています')
        assert await pg.evaluate("window.__koe.max") == 1, '次の段へ進んだときに声が重なっています'
        await pg.context.close()
        # ⑤ 夜の自動発掘・トライトークから開いたとき
        pg = await page('TriGate.html?night=1', init); await pg.wait_for_timeout(3500)
        assert not await pg.is_visible('#tgBanso'), '夜の自動発掘で帯が出ています'
        await pg.context.close()
        # ⑥ ほかの画面
        # （試験の道具から命令を送ると「押した」扱いになるため、案内は画面そのものに書いておく）
        HTML = """<!doctype html><meta charset="utf-8"><button id="a">はじめる</button><button id="c">つぎ</button><script src="/TriBanso.js"></script><script>
          var s = 1; document.getElementById('a').onclick = function(){ s = 2; };
          TriBanso.setup({ voiceKey:'t_koe' });
          TriBanso.tour([ { key:'1', when:function(){ return s === 1; }, el:function(){ return document.getElementById('a'); }, text:'「はじめる」を押してください。' },
            { key:'2', when:function(){ return s === 2; }, el:function(){ return document.getElementById('c'); }, text:'〇〇さんの記録です。「つぎ」を押してください。', voice:'「つぎ」を押してください。' } ]);
          setTimeout(function(){ document.title = document.getElementById('tgNaviSub').innerText + '／声' + window.__koe.log.length; }, 900);</script>"""
        ctx = await b.new_context(service_workers='block'); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        async def html(route): await route.fulfill(status=200, content_type='text/html; charset=utf-8', body=HTML)
        await ctx.route('**/shiken.html', html); await ctx.route('**/api/tts*', tts); await ctx.add_init_script(FAKE_AUDIO)
        await pg.goto(base() + 'shiken.html'); await pg.wait_for_timeout(1500)
        ti = await pg.title()
        assert '押すと、あずさが声で' in ti and ti.endswith('／声0'), '声が止められている画面で、その断りが出ていません：' + ti
        assert await pg.evaluate("document.getElementById('tgBansoAsk').style.display") == 'none', '受け口の無い画面に「あずさに聞く」が出ています'
        assert await pg.is_disabled('#tgBansoKao'), '受け口の無い画面で、あずさの絵が押せてしまいます'
        await pg.click('#tgNaviGo'); await glow(pg, '#a'); await pg.wait_for_function("() => window.__koe.log.length === 4 && window.__koe.now === 0", timeout=10000)
        await pg.evaluate("window.__koe.log = []"); await pg.click('#a'); await glow(pg, '#c')
        await pg.wait_for_function("() => window.__koe.log.length && window.__koe.log[0] !== '?' && window.__koe.now === 0", timeout=10000)
        assert await pg.evaluate("window.__koe.log") == ['「つぎ」を押してください。'], '声と文字の言い分けができていません：' + str(await pg.evaluate("window.__koe.log"))
        assert not errs, '画面の中で誤りが出ました：' + errs[0]
    finally:
        await b.close()

if __name__ == '__main__':
    sys.exit(run(test, navi=True))
