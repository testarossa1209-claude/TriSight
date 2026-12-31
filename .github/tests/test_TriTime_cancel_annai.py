# -*- coding: utf-8 -*-
"""キャンセル料のご案内（2026-12-31 20:18・宏史さんの指示「前日の17時以降のキャンセルは必ず、利用者にキャンセル料のご案内をお願いしてください」）の試験
① 前日17時を過ぎた連絡では赤い枠が出て、つかさが声でお願いする。17時前・事業所の都合では出ない
② 「ご案内しました」「まだ」のどちらかを選ぶまで記録できない　③ 「まだ」は一覧に残り、事務局への知らせにも出る。「ご案内した」で消える
④ 利用者経過にも「ご案内がまだ」が出て、そこで「ご案内した」を押すと、両方の画面で「ご案内済み」になる"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, SHOTS
from test_TriTime_annai import hiraku, HITO
HITO['cx'] = HITO['shokuin'] + "localStorage.setItem('tritime_settings', JSON.stringify({cut:17, fee:'2000', upd:Date.now()}));"
SET = """o => { for(const k in o){ const e = document.getElementById(k); if(k === 'c_no' && !e.value) e.selectedIndex = 1; else if(k !== 'c_no') e.value = o[k]; e.dispatchEvent(new Event('change', {bubbles: true})); } }"""
async def test(p):
    b, pg = await hiraku(p, 'cx', 820, 1180); await pg.click('#tabs button[data-tab=intake]'); await pg.wait_for_timeout(1500)
    mieru = lambda: pg.is_visible('#c_feeBox')
    await pg.evaluate(SET, {'c_no': 1, 'c_date': '2027-01-05', 'c_words': '気分が乗らない', 'c_cat': 'それ以外', 'c_recv': '2027-01-04T16:30', 'c_by': 'k2'}); assert not await mieru(), '17時前に案内を求めています'
    await pg.evaluate("window.__koe.log = []"); await pg.evaluate(SET, {'c_recv': '2027-01-04T17:30'}); assert await mieru() and '2,000円' in await pg.inner_text('#c_feeSay'), await pg.inner_text('#c_judge')
    await pg.wait_for_function("() => /キャンセル料のご案内をお願いします/.test(window.__koe.log.join(''))", timeout=8000)
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.locator('#c_feeBox').scroll_into_view_if_needed(); await pg.wait_for_timeout(300); await pg.screenshot(path=os.path.join(SHOTS, 'cancel_annai.png'))
    await pg.evaluate(SET, {'c_cat': '事業所都合'}); assert not await mieru(); await pg.evaluate(SET, {'c_cat': 'それ以外'}); assert await mieru()
    KAZU = "JSON.parse(localStorage.getItem('tritime_events')).filter(e => e.type === 'cancel' && !e.del)"
    await pg.click('#c_save'); await pg.wait_for_timeout(300); assert await pg.evaluate(KAZU + ".length") == 0, '案内を選ばずに記録できています'
    await pg.click('input[name=c_feeSaid][value="0"]'); await pg.click('#c_save'); await pg.wait_for_timeout(600); r = await pg.evaluate(KAZU); assert len(r) == 1 and r[0]['fee'] and r[0]['feeSaid'] is False, r
    n = await pg.evaluate("JSON.parse(localStorage.getItem('tritime_events')).filter(e => e.type === 'note').map(e => e.body).join()"); assert 'ご案内がまだです' in n, n
    assert 'ご案内がまだ' in await pg.inner_text('#intakeList') and not await mieru()
    if SHOTS: await pg.locator('#intakeList').screenshot(path=os.path.join(SHOTS, 'cancel_mada.png'))
    await pg.click('#tabs button[data-tab=course]'); await pg.evaluate("n => { const e = document.getElementById('k_no'); e.value = n; if(!e.value) e.selectedIndex = 1; e.dispatchEvent(new Event('change', {bubbles: true})); }", r[0]['patientNo']); await pg.wait_for_timeout(500)
    c = await pg.inner_text('#courseLine'); assert '気分が乗らない' in c and 'キャンセル料：ご案内がまだ' in c, c
    assert 'ご案内がまだ（1月5日' in await pg.inner_text('#courseHead'), 'いちばん上に出ていません'
    if SHOTS:
        await pg.evaluate("TriTimeAnnai.stop(); TriBanso.end(); document.querySelector('#k_no').scrollIntoView({block: 'start'})"); await pg.set_viewport_size({'width': 820, 'height': 1000}); await pg.wait_for_timeout(500); await pg.screenshot(path=os.path.join(SHOTS, 'cancel_keika.png'))
    await pg.click('#courseLine [data-feesaid]'); await pg.wait_for_timeout(300); c = await pg.inner_text('#courseHead') + await pg.inner_text('#courseLine'); assert 'キャンセル料：ご案内済み' in c and 'ご案内がまだ' not in c, c
    await pg.wait_for_timeout(300); t = await pg.inner_text('#intakeList'); assert 'ご案内済み' in t and 'ご案内がまだ' not in t and (await pg.evaluate(KAZU))[0]['feeSaid'] is True
    assert not pg.errs, pg.errs[:3]; await b.close()
if __name__ == '__main__':
    sys.exit(run(test, navi=True))
