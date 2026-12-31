# -*- coding: utf-8 -*-
"""起案作成窓：4人の紹介と、なぎさの声（2026-12-31 9:57・宏史さんの指示）の試験
① 窓に来ると、4人が自分の声で得意なことを話し、最後に「誰かを選ぶこともできます」と言う。話している人の札が光る。声は重ならない
② 終わると、いつもの案内へ進む。同じ日に開き直したら、声の紹介はしない。「4人の紹介を聞く」でいつでも聞ける
③ 「紹介をとばす」・札を押す・書き始める、のどれでもすぐ終わる
④ なぎさは、この窓では明るく高めの声の指示で、少し速く鳴る。ほかの3人の声の設定は変わらない
⑤ 札に得意なことが文字でも出て、4人とも同じ大きさ"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO
MSG = "document.getElementById('tgBansoMsg').innerText"
JI = "(function(){ window.__r = []; var A = window.Audio; window.Audio = function(src){ A.call(this, src); var a = this, p = a.play; a.play = function(){ window.__r.push(a.playbackRate); return p.call(a); }; }; })();"
async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required']); errs = []; koe = []
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
    async def api(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    async def tts(r):
        d = json.loads(r.request.post_data or '{}') if r.request.method != 'OPTIONS' else {}
        if d.get('text'): koe.append(d)
        await r.fulfill(status=200, content_type='audio/wav', headers=H, body=d.get('text', '') + ' ' * 60)
    try:
        c = await b.new_context(service_workers='block', viewport={'width': 1300, 'height': 900}); await c.route('**/api/*', api); await c.route('**/api/tts*', tts)
        await c.add_init_script(FAKE_AUDIO + JI + "if(!localStorage.getItem('tribanso_yobina')) localStorage.setItem('tribanso_yobina', JSON.stringify({ _: { n: '花子', y: 'はなこ' } }));")
        async def open_():
            pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); await pg.goto(base() + 'TriSight_v5.html'); await pg.wait_for_timeout(500)
            if await pg.query_selector('#ogGo'): await pg.click('#ogGo')
            await pg.click('#tgNaviGo', timeout=15000); await pg.wait_for_selector('.launch-btn.tgGlow', timeout=15000); await pg.evaluate("window.__koe.log = []; window.__r = []"); await pg.click('.launch-btn'); return pg
        async def log(pg): return [x.strip() for x in await pg.evaluate("window.__koe.log")]
        # ①
        pg = await open_(); await pg.wait_for_function("() => window.__koe.log.some(x => /なぎさです。現実再現検証/.test(x))", timeout=15000)
        await pg.wait_for_function("() => { const h = document.querySelector('#kianMado .yonH'); return h && h.getAttribute('data-aite') === 'nagisa' && /なぎさです。現実再現検証/.test(" + MSG + "); }", timeout=5000)
        assert await pg.inner_text('#kianYonin') == '■ 紹介をとばす'
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(300); await pg.screenshot(path=os.path.join(SHOTS, 'yonin_1.png'))
        await pg.wait_for_selector('#kianHanashi.tgGlow', timeout=15000); await pg.wait_for_timeout(600); k = await log(pg); i = next(n for n, x in enumerate(k) if x.startswith('ここは、起案作成窓です'))
        assert k[i + 1] in ('トライサイトシステムメインナビゲーターのあずさです。', k[i + 1]) and k[i + 2:i + 4] == ['未来構想が得意です。', 'なぎさです。現実再現検証が得意です。'] and k[i + 4] == 'つかさです。評価が得意です。' and k[i + 5].startswith('えりさです。国際基準が得意です。') and k[i + 6] == '誰かを選ぶこともできます。選ぶときは、名前の札を押してください。' and k[i + 7].startswith('起案作成窓です。困っていることや事情を') and '人でお話を伺います' not in ''.join(k), k
        assert await pg.evaluate("window.__koe.max") == 1, '声が重なっています'; assert not await pg.query_selector('#kianMado .yonH'), '札が光ったままです：' + await pg.evaluate(MSG)
        # ④
        by = {d['text'][:5]: d for d in koe}; n = by['なぎさです']; r = await pg.evaluate("window.__r")
        assert n['voice'] == 'Achernar' and '明るく、少し高め' in n['instructions'] and n['model'] == 'gemini-3.8-flash-tts' and r[i + 3] == 1 and r[i + 4] == 0.92, (n, r)
        assert by['つかさです']['voice'] == 'Zephyr' and by['えりさです']['voice'] == 'Leda' and '落ち着いて' in await pg.evaluate("TriSecretaries.SEC.nagisa.voice.instructions"), 'ほかの声の設定が変わっています'
        # ② もう一度聞く → ③ とばす・札・書き始める
        for how in ('#kianYonin', '[data-aite=tsukasa]', 'kaku'):
            await pg.click('#kianYonin'); await pg.wait_for_selector('#kianMado .yonH', timeout=8000)
            if how == 'kaku': await pg.type('#kianHanashi', '人')
            else: await pg.click(how)
            await pg.wait_for_timeout(200); assert not await pg.query_selector('#kianMado .yonH') and '4人の紹介を聞く' in await pg.inner_text('#kianYonin'), how
            m = len(await log(pg)); await pg.wait_for_timeout(1800); assert not [x for x in (await log(pg))[m:] if 'が得意です' in x], how + '：とばしたのに紹介が続いています'
        assert await pg.get_attribute('[data-aite=tsukasa]', 'aria-checked') == 'true'; await pg.close()
        pg = await open_(); await pg.wait_for_selector('#kianHanashi.tgGlow', timeout=8000); await pg.wait_for_timeout(1500); assert not [x for x in await log(pg) if 'が得意です' in x], '同じ日に二度紹介しています'
        # ⑤
        await pg.evaluate("TriBanso.end()"); assert '現実再現検証' in await pg.inner_text('[data-aite=nagisa]')
        for w, h in ((1300, 900), (390, 844), (375, 667)):
            await pg.set_viewport_size({'width': w, 'height': h}); await pg.wait_for_timeout(300)
            r = await pg.evaluate("() => [].map.call(document.querySelectorAll('#kianMado .aite button'), b => { const x = b.getBoundingClientRect(); return [Math.round(x.width), Math.round(x.height), b.scrollWidth <= b.clientWidth + 1]; })")
            print(w, r); assert len(r) == 4 and len(set((x[0], x[1]) for x in r)) == 1 and all(x[2] for x in r), r
            if SHOTS: await pg.locator('#kianMado').screenshot(path=os.path.join(SHOTS, 'yonin_fuda_%d.png' % w))
        assert not errs, errs[:3]
    finally: await b.close()
if __name__ == '__main__':
    sys.exit(run(test, navi=True, tsuzuki=False, yobina=False))
