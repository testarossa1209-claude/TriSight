# -*- coding: utf-8 -*-
"""ご挨拶の声が出なかった時に、黙って先へ進まない（2026-12-31 21:10 の宏史さんの指摘「最初の挨拶が終わった次のアナウンスが飛ぶんですよ」）
① ご挨拶の次の一言の声が作れない：止まって知らせる。絵を押すと同じ一言を声で話し、次へ進む
② 「すぐに始める」でも先へ進める　③ 次の案内の声は、ご挨拶の間に作ってある（間が空かない）
④ 1段ずつ読む画面（トライリワード）で声が作れない：流れていかず、「もう一度聞く」「次へ進む」を待つ"""
import sys, os, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO
from test_TriTime_annai import STAFF, HITO
H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, GET, OPTIONS'}
NAVI = "(document.getElementById('tgNaviMsg') || {}).innerText || ''"; NSUB = "(document.getElementById('tgNaviSub') || {}).innerText || ''"
MSG = "document.getElementById('tgBansoMsg').innerText"; LOG = "window.__koe.log.map(x => x.trim())"
async def hiraku(b, f, dame, kita, moto=''):
    c = await b.new_context(service_workers='block', viewport={'width': 1180, 'height': 820})
    async def api(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    async def tts(r):
        t = json.loads(r.request.post_data or '{}').get('text', '') if r.request.method != 'OPTIONS' else ''; kita.append(t)
        if t and any(x in t for x in dame): await r.fulfill(status=500, content_type='application/json', headers=H, body='{"error":"x"}'); return
        await r.fulfill(status=200, content_type='audio/wav', headers=H, body=t + ' ' * 60)
    await c.route('**/api/**', api); await c.route('**/api/tts*', tts)
    await c.add_init_script(FAKE_AUDIO + "if(!localStorage.getItem('shikomi')){ localStorage.setItem('shikomi','1'); localStorage.setItem('trisight_open_tritime','1'); localStorage.setItem('tribanso_yobina', JSON.stringify({ _: {no:1}, 'id:k1': {no:1} }));" + moto + "}")
    pg = await c.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e))); await pg.goto(base() + f); await pg.wait_for_timeout(1500)
    if await pg.query_selector('#ogGo') and await pg.is_visible('#ogGo'): await pg.click('#ogGo')
    await pg.wait_for_selector('#tgNavi', timeout=20000); return pg
async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required'])
    try:
        TSUNAGI = 'ご案内したいと思います'; dame = [TSUNAGI]; kita = []
        pg = await hiraku(b, 'TriTime.html', dame, kita, STAFF + HITO['kanri'])
        # ①③
        await pg.wait_for_function("() => /声が出ませんでした/.test(" + NSUB + ")", timeout=25000); await pg.wait_for_timeout(5000)
        assert TSUNAGI in await pg.evaluate(NAVI) and not any(TSUNAGI in x for x in await pg.evaluate(LOG)), '声が出ないまま、先へ進んでいます'
        assert 'すぐに始める' in await pg.evaluate(NSUB) and any(x.startswith('こちらは、') for x in kita), '次の案内の声を、先に作っていません'
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'aisatsu_tomaru.png'))
        dame.clear(); await pg.click('#tgNavi .tgKao'); await pg.wait_for_function("t => " + LOG + ".some(x => x.indexOf(t) >= 0)", arg=TSUNAGI, timeout=9000)
        await pg.wait_for_function("() => /^こちらは、/.test(" + MSG + ") && " + LOG + ".some(x => /^こちらは、/.test(x))", timeout=9000); assert await pg.evaluate("window.__koe.max") == 1 and not pg.errs, pg.errs[:3]; await pg.context.close()
        # ②
        dame.append(TSUNAGI); pg = await hiraku(b, 'TriTime.html', dame, kita, STAFF + HITO['kanri']); await pg.wait_for_function("() => /声が出ませんでした/.test(" + NSUB + ")", timeout=25000)
        await pg.click('#tgNaviGo'); await pg.wait_for_function("() => /^こちらは、/.test(" + MSG + ")", timeout=5000); await pg.context.close()
        # ④
        dame[:] = ['初めての方は']; pg = await hiraku(b, 'TriReward.html', dame, kita); await pg.click('#tgNaviGo')
        await pg.wait_for_function("() => /声が出ませんでした/.test(document.getElementById('tgBansoSub').innerText)", timeout=20000); await pg.wait_for_timeout(3000); assert (await pg.evaluate(MSG)).startswith('初めての方は'), '読めないまま流れています'
        if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, 'aisatsu_reward.png'))
        await pg.click('[data-bs=ttsugi]'); await pg.wait_for_function("() => /確かめたら/.test(" + MSG + ")", timeout=5000); assert await pg.query_selector('[data-bs=wnext]') and not pg.errs, pg.errs[:3]
    finally: await b.close()
if __name__ == '__main__':
    sys.exit(run(test, navi=True))
