# -*- coding: utf-8 -*-
"""挨拶から案内までの間（2026-12-30-07・宏史さんの指摘「間が空きすぎ」「急いでいるように感じる」）の試験
声を作るのに3秒かかる場合でも、挨拶 → 返事を待つ → つなぎの一言 → 画面が変わって名乗り → 案内 の順に鳴り、待つのは5秒以内、つなぎから名乗り・名乗りから案内までは4.6秒以内（試験の声は短いので、読む時間のぶん長く出る）。声は先に作っておき、二重に作らない。声は重ならない"""
import sys, os, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base
from test_TriGate_koe_junban import FAKE_AUDIO
JI = """(function(){ var A = window.Audio; window.__t = []; window.Audio = function(src){ A.call(this, src); var a = this, p = a.play, e = null; a.play = function(){ window.__t.push(['s', performance.now()]); var f = a.onended; a.onended = function(){ window.__t.push(['e', performance.now()]); if(f) f(); }; return p.call(a); }; }; })();"""
async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required']); koe = []; errs = []
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
    async def api(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    async def tts(r):
        t = json.loads(r.request.post_data or '{}').get('text', '') if r.request.method != 'OPTIONS' else ''
        if t: koe.append(t); await asyncio.sleep(3)
        await r.fulfill(status=200, content_type='audio/wav', headers=H, body=t + ' ' * 60)
    try:
        c = await b.new_context(service_workers='block', viewport={'width': 1300, 'height': 850}); await c.route('**/api/*', api); await c.route('**/api/tts*', tts)
        await c.add_init_script(FAKE_AUDIO + JI + "localStorage.setItem('tribanso_yobina', JSON.stringify({ _: { n: '花子', y: 'はなこ' } }));")
        pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); await pg.goto(base() + 'TriGate.html'); await pg.wait_for_timeout(1000)
        if await pg.query_selector('#ogGo'): await pg.click('#ogGo')
        await pg.wait_for_function("window.__t.length >= 11", timeout=30000); t = await pg.evaluate("window.__t"); ma = (t[6][1] - t[5][1]) / 1000; ma2 = max(t[8][1] - t[7][1], t[10][1] - t[9][1]) / 1000   # 2026-12-31：挨拶は3つ（挨拶・名乗り・日付と時候）に分けて流す
        print('挨拶からつなぎまで %.1f 秒、その後の間は長くて %.1f 秒' % (ma, ma2))
        assert [x[0] for x in t[:11]] == ['s', 'e'] * 5 + ['s'] and t[4][1] - t[1][1] < 2500, '声が重なっています'
        assert 3 <= ma <= 5 and ma2 <= 4.6, '間が合っていません：%.1f 秒・%.1f 秒' % (ma, ma2)
        await pg.wait_for_timeout(2500); assert len(koe) == len(set(koe)) and len(koe) >= 6 and '始めたいと思います' in ' '.join(koe) and (await pg.evaluate("window.__koe.log[4]")).startswith('こちらは、助成金・補助金受給システム、トライゲイトです。'), '同じ声を二重に作っています：' + str(koe)
        assert not errs, errs[0]
    finally: await b.close()
if __name__ == '__main__':
    sys.exit(run(test, navi=True, tsuzuki=False, yobina=False))
