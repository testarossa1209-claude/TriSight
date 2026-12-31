# -*- coding: utf-8 -*-
"""トライタイムの初心者ナビ（2026-12-31 20:01〜20:04・宏史さんの決定）の試験
① 1回目の職員：帯に「今日の訪問」「記録を書く」「キャンセルになった」が出て、毎日使う所だけを案内する。管理者には出ない
② 同じ日に開き直したら、初めの案内を繰り返さない。同じ日に何度始めても1回と数える
③ 30回目に「まだ、不安なところはありますか？」と聞く。「大丈夫です」で普通の案内に替わり、次に開いても戻らない
④ 「あります」なら初心者ナビのままで、質問の窓が開く。次に聞くのは10回後
⑤ 手が止まると15秒で声をかける　⑥ iPad・iPhoneの幅で、帯からはみ出さない"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, SHOTS
import test_TriTime_annai as A
from test_TriTime_annai import hiraku, okuru, osu, MSG, OBI
MOTO = "localStorage.setItem('tritime_device', JSON.stringify({share:true, me:'k2'}));localStorage.setItem('tritime_dept','nurse');"
def ev(n, *mata): return MOTO + "localStorage.setItem('tritime_events', JSON.stringify(%s));" % json.dumps([{'id': 'a%d' % i, 'type': 'start', 'staffId': 'k2', 'date': '2026-%02d-%02d' % (1 + i // 28, 1 + i % 28), 'upd': 1} for i in range(n - 1)] + ([{'id': 'w', 'type': 'start', 'staffId': 'k2', 'date': '2026-01-01', 'upd': 1}] if n > 1 else []) + list(mata), ensure_ascii=False)
SHO = "[...document.querySelectorAll('#ttaSho button')].map(b => b.textContent).join()"
A.HITO.update({'n1': ev(1), 'n8': ev(8), 'n30': ev(30), 'n35': ev(35, {'id': 'm', 'type': 'shoshin', 'staffId': 'k2', 'v': 'mada', 'n': 30, 'date': '2026-02-02', 'upd': 1}), 'n40': ev(40, {'id': 'm', 'type': 'shoshin', 'staffId': 'k2', 'v': 'mada', 'n': 30, 'date': '2026-02-02', 'upd': 1})})
async def aku(p, h, w=820, t=1180):   # hiraku は「こちらは、」を待つので、ほかの初めの一言でも開けるようにする
    import re
    src = MSG; m = re.compile('x')
    A.MSG = "document.getElementById('tgBansoMsg').innerText.replace(/^(今日で|まだ、不安)/, 'こちらは、')"
    try: return await hiraku(p, h, w, t)
    finally: A.MSG = src
async def shot(pg, f):
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(300); await pg.screenshot(path=os.path.join(SHOTS, f))
async def test(p):
    # ①⑥
    b, pg = await aku(p, 'n1'); assert await pg.evaluate(SHO) == '今日の訪問,記録を書く,キャンセルになった', await pg.evaluate(SHO)
    await shot(pg, 'shoshin_1.png'); L = await okuru(pg); s = ''.join(L); print(len(L), '文', len(s), '字')
    assert len(L) <= 6 and '記録を書く' in s and 'キャンセルになった' in s and 'モデルコース' not in s and '目次' not in s, L
    await pg.wait_for_function("() => /お出かけください/.test(" + MSG + ")", timeout=15000)
    # ⑤
    await pg.evaluate("window.__koe.log = []"); await pg.wait_for_function("() => /分からないことはありますか.*記録を書く/.test(window.__koe.log.join(''))", timeout=22000)
    await pg.click('#ttaSho [data-tts=cancel]'); await pg.wait_for_function("() => TriTimeAnnai.ima() === 'intake' && /キャンセル/.test(" + MSG + ")", timeout=5000)
    await pg.click('#ttaSho [data-tts=kyou]'); await pg.wait_for_function("() => TriTimeAnnai.ima() === 'plan' && /お出かけください/.test(" + MSG + ")", timeout=5000)
    # ②
    assert await pg.evaluate("ttShoshin().n") == 1; await pg.evaluate("() => { const n = new Date(), y = n.getFullYear() + '-' + ('0' + (n.getMonth() + 1)).slice(-2) + '-' + ('0' + n.getDate()).slice(-2); localStorage.setItem('tritime_events', JSON.stringify(['p', 'q'].map(i => ({ id: i, type: 'start', staffId: 'k2', date: y, upd: 1 })))); }")
    await pg.reload(); await pg.wait_for_timeout(1500)
    for q in ('#lgLater', '#lgOpen'):
        if await pg.query_selector(q) and await pg.is_visible(q): await pg.click(q); break
    await pg.wait_for_selector('#tgNaviGo', timeout=20000); await pg.evaluate("document.getElementById('tgNaviGo').click()"); await pg.wait_for_function("() => /お出かけください/.test(" + MSG + ")", timeout=8000)
    assert await pg.evaluate("ttShoshin().n") == 1, '同じ日を2回と数えています'
    await pg.click('#ttaSho [data-tts=kiroku]'); await pg.wait_for_url('**/TriCare_NursingRecord.html*', timeout=8000); assert not pg.errs, pg.errs[:3]; await b.close()
    b, pg = await aku(p, 'n8', 390, 844); L = await okuru(pg); assert L[0].startswith('今日で、8回目です') and any('もう一つ覚えましょう' in x for x in L), L
    o = await pg.evaluate(OBI); print('iPhone', o); assert o[1] and o[2] and o[0] < 0.4, o; await shot(pg, 'shoshin_iphone.png'); await b.close()
    b, pg = await hiraku(p, 'kanri'); assert not await pg.query_selector('#ttaSho'), '管理者に初心者ナビが出ています'; await b.close()
    # ③
    b, pg = await aku(p, 'n30'); assert (await pg.evaluate(MSG)).startswith('まだ、不安なところはありますか？'); o = await pg.evaluate(OBI); assert o[1] and o[2] and not await pg.is_visible('#ttaSho'), o; await shot(pg, 'shoshin_30.png')
    await osu(pg, 'daijobu'); await pg.wait_for_function("() => /いつもの案内に替わります/.test(" + MSG + ")", timeout=5000); assert not await pg.query_selector('#ttaSho') and await pg.evaluate("ttShoshin()") is None; assert not pg.errs, pg.errs[:3]; await b.close()
    # ④
    b, pg = await aku(p, 'n30'); await osu(pg, 'fuan'); await pg.wait_for_selector('#tgKiku', timeout=5000); assert await pg.is_visible('#ttaSho') and await pg.evaluate("ttShoshin().kiku") is False; await b.close()
    b, pg = await aku(p, 'n35'); assert (await pg.evaluate(MSG)).startswith('今日で、35回目です'); await b.close()
    b, pg = await aku(p, 'n40'); assert (await pg.evaluate(MSG)).startswith('まだ、不安'); await b.close()
if __name__ == '__main__':
    sys.exit(run(test, navi=True))
