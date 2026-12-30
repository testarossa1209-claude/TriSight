# -*- coding: utf-8 -*-
"""あずさが使う人を呼び名で呼ぶ（2026-12-30・宏史さんの指示「親近感を持たせる声かけ」）の試験
① 初めて開くと、まず自己紹介だけの画面が出て、話し終わってから「何とお呼びすればよいですか」と聞き、決めるまで勝手に進まない。漢字の呼び名は読みを入れるまで決まらない
② 「聞いてみる」と声は読みで呼び、画面は呼び名で出る。「さん」は二重に付かない。決めると案内に入る
③ 2回目からは時刻の挨拶と呼び名で始まり、自己紹介はしない。案内の文には名前が付かず、ねぎらいには付く
④ 「〇〇さんではない」「呼び名を変える」で聞き直せる。聞き直している間は進まない。「名前は呼ばない」なら名前なしの挨拶
⑤ トライサイトの「必要」「不必要」は毎回出る。同じ端末の呼び名が引き継がれる
⑥ 使う人が分かる画面は、氏名で「お呼びしてよいですか」と聞き、人ごとに呼び名を分ける
⑦ 呼び名は、声の窓口（読みだけ）のほかへは送らない。iPhoneの幅でもはみ出さない"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO
MSG = "document.getElementById('tgBansoMsg').innerText"
CLOCK = "(function(){ const h = Date.prototype.getHours; Date.prototype.getHours = function(){ return window.__h === undefined ? h.call(this) : window.__h; }; window.__h = %d; })();"

async def shot(pg, f):
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(500); await pg.screenshot(path=os.path.join(SHOTS, f))

async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required']); errs = []; hoka = []; koe = []
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
    async def gate(r):
        hoka.append(r.request.post_data or ''); await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    async def tts(r):
        t = json.loads(r.request.post_data or '{}').get('text', '') if r.request.method != 'OPTIONS' else ''
        if t: koe.append(t)
        await r.fulfill(status=200, content_type='audio/wav', headers=H, body=t)
    async def ctx(h, w=1300):
        c = await b.new_context(viewport={'width': w, 'height': 850}, service_workers='block')
        await c.route('**/api/*', gate); await c.route('**/api/tts*', tts); await c.add_init_script(FAKE_AUDIO + CLOCK % h); return c
    async def open_(c, name):
        pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); await pg.goto(base() + name); await pg.wait_for_timeout(1000)
        if await pg.query_selector('#ogGo'): await pg.click('#ogGo')
        await pg.wait_for_selector('#tgNavi', timeout=20000); return pg
    async def said(pg, w): await pg.wait_for_function("w => window.__koe.log.some(t => t.indexOf(w) >= 0)", arg=w, timeout=10000)
    async def navi(pg, w): await pg.wait_for_function("w => { const n = document.getElementById('tgNavi'); return n && n.innerText.indexOf(w) >= 0; }", arg=w, timeout=8000)
    try:
        # ①
        c = await ctx(9); pg = await open_(c, 'TriGate.html')
        await navi(pg, 'ナビゲーターのなぎさです'); assert not await pg.query_selector('#tgYbN') and '何とお呼び' not in await pg.inner_text('#tgNavi'), '自己紹介と同時に呼び名を聞いています'; await shot(pg, 'yobina_0_aisatsu.png'); await navi(pg, '何とお呼びすればよいですか'); await said(pg, 'ナビゲーターのなぎさです'); await said(pg, '何とお呼びすればよいですか'); await shot(pg, 'yobina_1_hajimete.png')
        await pg.wait_for_timeout(5500); assert await pg.query_selector('#tgYbN'), '決める前に勝手に進みました'
        await pg.click('#tgYbOk'); assert '呼び名を入れて' in await pg.inner_text('#tgNaviSub')
        await pg.fill('#tgYbN', '花子'); await pg.click('#tgYbOk'); assert '読みを、ひらがなで' in await pg.inner_text('#tgNaviSub'), '読みが無いのに決まりました'
        # ②
        await pg.fill('#tgYbY', 'はなこ'); await pg.click('#tgYbTest'); await said(pg, 'はなこさん。'); await shot(pg, 'yobina_2_kiitemiru.png')
        await pg.click('#tgYbOk'); await navi(pg, '花子さん、よろしくお願いします'); await said(pg, 'はなこさん、よろしく')
        await pg.wait_for_function("() => " + MSG + ".indexOf('シートから読み込む') >= 0", timeout=9000)
        assert '花子' not in await pg.evaluate(MSG), '案内の文に毎回名前が付いています'
        await pg.close()
        # ③
        pg = await open_(c, 'TriGate.html'); await navi(pg, 'おはようございます、花子さん。'); t = await pg.inner_text('#tgNavi'); assert 'トライゲイトナビゲーターのなぎさです。' in t and 'アテンドして' not in t, '2回目も自己紹介をしています'
        await said(pg, 'おはようございます、はなこさん。'); assert await pg.inner_text('#tgYbChigau') == '花子さんではない'
        if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, 'yobina_3_nikaime.png'))
        # 聞き逃したとき：自己紹介をもう一度聞ける
        await pg.close(); pg = await open_(c, 'TriGate.html'); assert not await pg.query_selector('#tgYbMou'), '毎回のご挨拶に「自己紹介をもう一度聞く」が出ています'; await pg.click('#tgYbKae'); await pg.click('#tgYbMou'); await navi(pg, 'ナビゲーターのなぎさです'); await said(pg, 'ナビゲーターのなぎさです'); await navi(pg, 'おはようございます、花子さん。')
        # 音が止められている画面：自己紹介は、押していただいてから話す（黙って次へ進まない）
        c2 = await ctx(9); await c2.add_init_script("window.AudioContext = function(){ this.state = 'suspended'; this.close = function(){}; }; Object.defineProperty(navigator, 'userActivation', { get: () => ({ hasBeenActive: !!window.__oshita }) });")
        p2 = await open_(c2, 'TriGate.html'); await navi(p2, 'なぎさの案内をはじめる'); await p2.wait_for_timeout(6000); assert await p2.evaluate("window.__koe.log.length") == 0 and not await p2.query_selector('#tgYbN'), '声が出ないまま、呼び名の質問へ進みました'
        await p2.evaluate("window.__oshita = 1"); await p2.click('#tgNaviGo'); await said(p2, 'ナビゲーターのなぎさです'); await navi(p2, '何とお呼びすればよいですか'); await said(p2, '何とお呼び'); await c2.close()
        # ④
        await pg.close(); pg = await open_(c, 'TriGate.html')
        await pg.click('#tgYbKae'); await shot(pg, 'yobina_6_kaeru.png'); assert await pg.input_value('#tgYbN') == '花子' and await pg.input_value('#tgYbY') == 'はなこ'
        await pg.wait_for_timeout(6000); assert await pg.query_selector('#tgYbN'), '呼び名を直している間に進みました'
        await pg.fill('#tgYbN', 'たろう先生'); await pg.fill('#tgYbY', 'たろうせんせい'); await pg.click('#tgYbOk'); await navi(pg, 'たろう先生、よろしく'); assert '先生さん' not in await pg.inner_text('#tgNavi')
        await pg.click('#tgNaviGo'); await pg.wait_for_selector('#tgBanso', state='visible', timeout=5000)
        await pg.evaluate("() => TriBanso.show('お疲れさまでした{呼}。')"); assert await pg.evaluate(MSG) == 'お疲れさまでした、たろう先生。', 'ねぎらいに呼び名が付いていません'
        await pg.close(); pg = await open_(c, 'TriGate.html'); await pg.click('#tgYbChigau'); assert await pg.input_value('#tgYbN') == ''
        await pg.click('#tgYbNo'); await pg.wait_for_selector('#tgBanso', state='visible', timeout=8000); await pg.evaluate("() => TriBanso.show('お疲れさまでした{呼}。')"); assert await pg.evaluate(MSG) == 'お疲れさまでした。'
        await pg.evaluate("localStorage.setItem('tribanso_yobina', JSON.stringify({ _: { n: '花子', y: 'はなこ' } }))"); await pg.close()
        # ⑤
        pg = await open_(c, 'TriSight_v5.html'); await pg.click('#tgNaviGo'); await navi(pg, 'ご案内は、必要ですか'); assert await pg.inner_text('#tgNaviGo') == '必要' and await pg.inner_text('#tgNaviNo') == '不必要'; await shot(pg, 'yobina_4_trisight.png')
        await pg.wait_for_timeout(5500); assert await pg.query_selector('#tgNavi'), '選ぶ前に閉じました'
        await c.close()
        # ⑥
        c = await ctx(20, 390); pg = await open_(c, 'TriGate.html')
        await pg.evaluate("() => { window.__me = { id: 's1', name: '試験 一子' }; TriBanso.setup({ who: () => window.__me }); TriBanso.hello(function(){}); }")
        await navi(pg, '試験 一子さん、とお呼びしてよいですか'); await shot(pg, 'yobina_5_iphone.png')
        IN = "() => [...document.querySelectorAll('#tgNavi button, #tgNavi input, #tgNavi>div')].every(e => { const r = e.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth; })"
        assert await pg.evaluate(IN), 'iPhoneの幅ではみ出しています'
        await pg.click('#tgYbHai'); await navi(pg, '読みを、ひらがなで'); assert await pg.evaluate(IN), 'iPhoneの幅ではみ出しています'; await pg.fill('#tgYbY', 'いちこ'); await pg.click('#tgYbOk'); await navi(pg, '試験 一子さん、よろしく')
        await pg.evaluate("() => { window.__me = { id: 's2', name: 'にこ' }; TriBanso.hello(function(){}); }"); await navi(pg, 'にこさん、とお呼びしてよいですか'); await pg.click('#tgYbHai'); await navi(pg, 'にこさん、よろしく')
        await pg.evaluate("() => { window.__me = { id: 's1', name: '試験 一子' }; TriBanso.hello(function(){}); }"); await navi(pg, 'こんばんは、試験 一子さん。'); assert not await pg.query_selector('#tgYbChigau')
        await c.close()
        # ⑦
        x = ' '.join(hoka); assert '花子' not in x and 'はなこ' not in x and 'たろう' not in x and '一子' not in x, '呼び名が中継へ送られています'
        assert not any('花子' in t or '一子' in t for t in koe), '漢字の呼び名のまま、声にしています'
        assert not errs, errs[0]
    finally: await b.close()

if __name__ == '__main__':
    sys.exit(run(test, navi=True, tsuzuki=False, yobina=False))
