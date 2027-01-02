# -*- coding: utf-8 -*-
"""話し始めと、ボタンを押した後の反応を早くする（2026-12-31 8:10〜8:17・宏史さんの指示）の試験。声を作るのに3秒かかるものとして見る
① 2回目に開いたときは、端末に置いた声で、声を作るのを待たずに挨拶と名乗りを話す（1.2秒以内）
② 質問を送ると、答えを考えている間に「はい、わかりました。」とすぐ受け止める。長い答えは、初めの一文を先に話す。AIの答えは端末に置かない
③ 「あずさ」の名前を声で言うのは名乗りの一文だけ。名乗りの録音があれば、それを鳴らす
④ 名乗りを選ぶ画面の言葉が、実際の名乗りと同じ
⑤ 起案作成窓の4人の札は、パソコンの幅でもiPhoneの幅でも同じ大きさ"""
import sys, os, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO
JI = "(function(){ window.__p = []; var A = window.Audio; window.Audio = function(src){ A.call(this, src); var a = this, p = a.play; a.play = function(){ window.__p.push(performance.now()); return p.call(a); }; }; })();"
NANORI = 'トライサイトシステムメインナビゲーターのあずさです。'
async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required']); errs = []; koe = []; roku = [False]
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
    async def api(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    async def tts(r):
        t = json.loads(r.request.post_data or '{}').get('text', '') if r.request.method != 'OPTIONS' else ''
        if t: koe.append(t); await asyncio.sleep(3)
        await r.fulfill(status=200, content_type='audio/wav', headers=H, body=t + ' ' * 60)
    async def ai(r):
        if r.request.method == 'OPTIONS': await r.fulfill(status=200, headers=H); return
        await asyncio.sleep(1.5); await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'choices': [{'message': {'content': '目的の欄に書きます。続けて、いまの人数と、いつまでに何人にしたいかを、分かる範囲で書いてください。'}}]}))
    async def rec(r):
        if roku[0]: await r.fulfill(status=200, content_type='audio/wav', body='録音の名乗り' + ' ' * 60)
        else: await r.fulfill(status=404, body='')
    try:
        c = await b.new_context(service_workers='block', viewport={'width': 1300, 'height': 900})
        for u, f in (('**/api/*', api), ('**/api/tts*', tts), ('**/api/openai*', ai), ('**/azusa_nanori.wav', rec)): await c.route(u, f)
        await c.add_init_script(FAKE_AUDIO + JI + "if(!localStorage.getItem('tribanso_yobina')) localStorage.setItem('tribanso_yobina', JSON.stringify({ _: { n: '花子', y: 'はなこ' } }));")
        async def open_():
            pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); await pg.goto(base() + 'TriSight_v5.html'); await pg.wait_for_timeout(300)
            if await pg.query_selector('#ogGo'): await pg.click('#ogGo')
            await pg.wait_for_selector('#tgNavi', timeout=15000); await pg.evaluate("window.__t0 = performance.now()"); return pg
        async def koes(pg, n): await pg.wait_for_function("n => window.__koe.log.length >= n && window.__koe.log.slice(0, n).indexOf('?') < 0", arg=n, timeout=20000); return [x.strip() for x in await pg.evaluate("window.__koe.log")]
        # ① 1回目は作る。2回目は待たない
        pg = await open_(); k = await koes(pg, 3); assert k[0].endswith('、はなこさん。') and k[1] == NANORI and '曜日です' in k[2], k
        await pg.evaluate("() => { TriBanso.stop(); }"); await pg.wait_for_timeout(15500); await pg.close()
        koe.clear(); pg = await open_(); k = await koes(pg, 2); ms = await pg.evaluate("[window.__p[0] - window.__t0, window.__p[1] - window.__p[0]]")
        print('2回目に開いて話し始めるまで %d ミリ秒' % ms[0]); assert ms[0] < 1200 and ms[1] < 1500 and k[1] == NANORI, '話し始めが遅いです：%s %s' % (ms, k)
        # ②
        await pg.click('#tgNaviGo'); await pg.wait_for_selector('#tgBanso', state='visible', timeout=8000); await pg.wait_for_timeout(600)
        await pg.evaluate("() => { TriBanso.stop(); window.__koe.log = []; window.__p = []; }"); await pg.click('#tgBansoKao'); await pg.wait_for_selector('#tgKiku input'); await pg.fill('#tgKiku input', '何を書けばいいですか'); await pg.evaluate("window.__t0 = performance.now()"); await pg.click('#tgKiku [data-k=send]')
        k = await koes(pg, 3); ms = await pg.evaluate("window.__p.map(x => Math.round(x - window.__t0))"); print('質問を送ってから', ms, k)
        assert k[0] == 'はい、わかりました。' and ms[0] < 700 and k[1] == '目的の欄に書きます。' and k[2].startswith('続けて'), '受け止めか、答えの分け方が違います：%s %s' % (ms, k)
        aru = await pg.evaluate("async () => { const c = await caches.open('tribanso-koe'); return (await c.keys()).map(r => decodeURIComponent(r.url)); }"); assert not [x for x in aru if '目的の欄に書きます' in x] and len(aru) <= 120, 'AIの答えを端末に置いています'
        # ③
        assert [x for x in koe if 'あずさ' in x] in ([], [NANORI]) or set(x for x in koe if 'あずさ' in x) == {NANORI}, '名乗りのほかで名前を言っています：%s' % koe
        # ⑤
        await pg.keyboard.press('Escape'); await pg.click('#tgKiku [data-k=x]'); await pg.evaluate("() => { TriBanso.end(); startWorkflow(); }"); await pg.wait_for_timeout(700)
        for w, h in ((1300, 900), (390, 844), (375, 667)):
            await pg.set_viewport_size({'width': w, 'height': h}); await pg.wait_for_timeout(300)
            r = await pg.evaluate("() => [].map.call(document.querySelectorAll('#kianMado .aite button'), b => { const x = b.getBoundingClientRect(); return [Math.round(x.width), Math.round(x.height), b.scrollWidth <= b.clientWidth + 1]; })")
            print(w, r); assert len(r) == 4 and len(set((x[0], x[1]) for x in r)) == 1 and all(x[2] for x in r), '4人の札の大きさがそろっていません：%d %s' % (w, r)
            if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.locator('#kianMado').screenshot(path=os.path.join(SHOTS, 'hayai_fuda_%d.png' % w))
        await pg.close(); roku[0] = True
        pg = await open_(); k = await koes(pg, 2); assert k[1] == '録音の名乗り', '名乗りの録音を鳴らしていません：%s' % k; await pg.close()
        # ④
        pg = await c.new_page(); await pg.goto(base() + 'TriVoiceSample.html'); assert await pg.inner_text('#aisatsu .read') == NANORI, '④選ぶ画面の言葉が、名乗りと違います'
        assert not errs, errs[:3]
    finally: await b.close()
if __name__ == '__main__':
    sys.exit(run(test, navi=True, tsuzuki=False, yobina=False))
