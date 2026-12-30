# -*- coding: utf-8 -*-
"""続けて話すとき、なぎさの声をマイクが拾わない（2026-12-30・宏史さんの依頼）
マイクが開いている間に、なぎさの声が1つも鳴らないことを見る。
① 発掘の終わりの読み上げは、聞いている間は待ち、答えの後に話してから、また聞く ② 画面が変わったときのなぎさの答えも、聞いている間は声にしない
③ なぎさが別の答えを考えている間に話した質問が消えない ④ 物音で聞き取りが終わったら、黙って止まらずに聞き直す。続いたら止めて知らせる
⑤ 🎤を押してすぐ窓を閉じたら、後から開いたマイクも閉じる"""
import sys, os, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base
from test_TriGate_koe_junban import FAKE_AUDIO
LIS = """() => { window.__l = []; window.__kiku = false; window.__stop = 0; window.__kasanari = []; window.__kazu = 0;
  TriVoice.stopListen = () => { __kiku = false; __stop++; };
  TriVoice.listen = o => { const onT = o.onText, onE = o.onEnd; __l.push({ text: t => { __kiku = false; onT(t); }, end: w => { __kiku = false; onE(w); }, open: () => { __kiku = true; o.status(o.listeningMessage); } }); if(!window.__matsu) __l[__l.length - 1].open(); };
const A = window.Audio; window.Audio = function(src){ const a = new A(src), pl = a.play; a.play = function(){ __kazu++; if(__kiku) __kasanari.push(__kazu); return pl.apply(a, arguments); }; return a; }; }"""
async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required']); errs = []; ask = []; ng = []; omoi = {'s': 0}
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
    async def gate(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    async def tts(r): await r.fulfill(status=200, content_type='audio/wav', headers=H, body='x')
    async def ai(r):
        if r.request.method != 'OPTIONS': ask.append(r.request.post_data or ''); await asyncio.sleep(omoi['s'])
        await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'content': [{'type': 'text', 'text': '試験の答えです。'}], 'choices': [{'message': {'content': '試験の答えです。'}}]}))
    try:
        c = await b.new_context(viewport={'width': 1366, 'height': 720}, service_workers='block'); await c.route('**/api/*', gate); await c.route('**/api/tts*', tts); await c.route('**/api/anthropic*', ai); await c.route('**/api/openai*', ai); await c.add_init_script(FAKE_AUDIO)
        pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); await pg.goto(base() + 'TriGate.html'); await pg.wait_for_timeout(1500)
        if await pg.query_selector('#ogGo'): await pg.click('#ogGo'); await pg.wait_for_timeout(2000)
        ev = pg.evaluate
        await ev("TriBanso.guide('会社を選んでください。', null)"); await ev("TriBanso.parts()"); await ev(LIS)
        async def n(k): await pg.wait_for_function("k => __l.length >= k", arg=k, timeout=15000)
        def chk(ok, m):
            if not ok: ng.append(m)
        # ①
        await pg.click('#tgBansoKao'); await n(1); k0 = await ev("__kazu")
        await ev("tsDigSpeak([{title:'試験の制度'}])"); await pg.wait_for_timeout(1500)
        chk(not await ev("__kasanari.length") and await ev("__kazu") == k0, '①聞いている間に、発掘の終わりの読み上げが鳴ります')
        await ev("__kasanari.length = 0"); k0 = await ev("__kazu"); await ev("__l[0].text('質問です')"); await n(2)
        chk(await ev("__kazu") - k0 == 2, '①待たせた読み上げが、答えの後に鳴っていません：%s' % (await ev("__kazu") - k0))
        # ②
        k0 = await ev("__kazu"); a0 = len(ask)
        await ev("""() => { document.getElementById('digOut').innerHTML = '<table><tbody><tr data-id="s"><td>x</td></tr><tr class="digdetail"><td><div class="tsAppPlan"><button class="tsAppGo">作る</button></div></td></tr></tbody></table>'; }""")
        await pg.wait_for_timeout(4500); assert len(ask) > a0, '②画面が変わったときの声かけが動いていません（試験の作り）'
        chk(not await ev("__kasanari.length") and await ev("__kazu") == k0, '②聞いている間に、画面が変わったときの答えが声で鳴ります')
        await ev("__kasanari.length = 0")
        # ③
        omoi['s'] = 2.5; await ev("""() => { document.getElementById('digOut').innerHTML = '<table><tbody><tr data-id="t"><td>x</td></tr><tr class="digdetail"><td><div class="tsAppPlan"><button class="tsAppGo">作る</button></div></td></tr></tbody></table>'; }""")
        a0 = len(ask); 
        for _ in range(60):
            if len(ask) > a0: break
            await pg.wait_for_timeout(100)
        await ev("__l[__l.length - 1].text('消えてはいけない質問')"); await pg.wait_for_timeout(7000); omoi['s'] = 0
        chk('消えてはいけない質問' in ask[-1] and '消えてはいけない質問' in await pg.inner_text('#tgAzLog'), '③考えている間に話した質問が消えます')
        # ④
        await pg.wait_for_timeout(800); await pg.click('.tgazMic'); await pg.wait_for_timeout(400); m = await ev("__l.length")
        await ev("__l[__l.length - 1].end('noise')"); await pg.wait_for_timeout(500); chk(await ev("__l.length") == m + 1, '④物音のあと、黙って止まります')
        for _ in range(3):
            if await ev("__kiku"): await ev("__l[__l.length - 1].end('noise')"); await pg.wait_for_timeout(400)
        chk(await ev("__l.length") <= m + 2 and '聞き取りを止めました' in await pg.inner_text('#tgAzSt'), '④物音が続いても、止めて知らせません')
        # ⑤
        await ev("window.__matsu = true"); await pg.click('.tgazMic'); await pg.wait_for_timeout(300); await pg.click('#tgAzBox .x'); await ev("__l[__l.length - 1].open()"); await pg.wait_for_timeout(200)
        chk(not await ev("__kiku") and not await ev("!!window.tgAzKiki"), '⑤窓を閉じた後に、マイクが開いたままになります')
        chk(not await ev("__kasanari.length"), 'マイクが開いている間に声が鳴りました')
        assert not errs, str(errs[:3]); assert not ng, ' ／ '.join(ng)
    finally: await b.close()
if __name__ == '__main__':
    sys.exit(run(test))
