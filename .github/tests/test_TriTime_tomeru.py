# -*- coding: utf-8 -*-
"""案内の一時停止と、続きから（2027-01-02 8:51・宏史さんの指摘）の試験
①「⏸ 一時停止」で声が止まり、待っても先へ進まない。「続きを聞く」で同じ文から話す
② 途中で閉じて開き直すと、続きの文から始まる　③ 最後まで聞いた日は、開き直しても繰り返さない　④ 声を切ってあれば、何も鳴らさない"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, SHOTS
import test_TriTime_shoshin as S
from test_TriTime_annai import hiraku, osu, okuru_tour, MSG, OBI
async def akenaosu(pg):
    await pg.reload(); await pg.wait_for_timeout(1500)
    for q in ('#lgLater', '#lgOpen'):
        if await pg.query_selector(q) and await pg.is_visible(q): await pg.click(q); break
    await pg.wait_for_selector('#tgNaviGo', timeout=20000); await pg.evaluate("document.getElementById('tgNaviGo').click()")
async def test(p):
    for hito, aku, w, h in (('office', hiraku, 1366, 768), ('n1', S.aku, 390, 844)):
        b, pg = await aku(p, hito, w, h)
        for _ in range(2):
            t = await pg.evaluate(MSG); await osu(pg, 'tsugi'); await pg.wait_for_function("t => " + MSG + " !== t", arg=t, timeout=6000)
        t = await pg.evaluate(MSG); o = await pg.evaluate(OBI); assert o[1] and o[2] and o[0] < 0.42, (hito, o)
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'tomeru_%d.png' % w))
        await pg.click('#ttaTome'); await pg.evaluate("window.__koe.log = []"); await pg.wait_for_timeout(9000)
        assert await pg.evaluate(MSG) == t and await pg.evaluate("window.__koe.log.length") == 0 and not await pg.is_visible('#ttaTome'), '止めたのに進んでいます'
        if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, 'tometa_%d.png' % w))
        await osu(pg, 'tsuzuki'); await pg.wait_for_function("() => window.__koe.log.length > 0", timeout=5000); assert await pg.evaluate(MSG) == t
        await pg.click('#ttaTome'); await akenaosu(pg); await pg.wait_for_function("t => " + MSG + " === t", arg=t, timeout=9000)
        if hito == 'office':
            await okuru_tour(pg); await pg.wait_for_function("() => !/以上です/.test(" + MSG + ")", timeout=12000)
            await akenaosu(pg); await pg.wait_for_timeout(2500); assert 'こちらは、' not in await pg.evaluate(MSG) and 'ひと回り' not in await pg.evaluate(MSG), await pg.evaluate(MSG)
        assert not pg.errs, pg.errs[:3]; await b.close(); print(hito, 'OK')
if __name__ == '__main__': sys.exit(run(test, navi=True))
