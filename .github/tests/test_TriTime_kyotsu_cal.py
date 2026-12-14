# -*- coding: utf-8 -*-
"""トライタイムの野木画面「野木の予定（1か月）」の工程の札を、予定表の共通の部品（TriTimeCal.js）で描くようにした（2026-12-14・宏史さんの指示
「予定表が、どのシステムでもトライタイムを利用して開ける・利用できるようにする」）ことの試験
・野木画面はコンサルタント仕様のまま：全部の会社の工程と締切の札が出て、済の印も出る
・札の色と文字は共通の部品のもの（【御社】橙・【当社】青・【締切】赤。受給計画書のカレンダー・予定表の画面と同じ色）
・札を押して済にする働きは残る
・画面の中で誤りが出ない
試験の会社・制度は架空。"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, SHOTS
from test_TriTimeCal_kyotsu import serve, page, seed_js, d, CO_A, CO_B

TT = ("localStorage.setItem('trisight_open_tritime','1'); localStorage.setItem('tritime_staff', '[]'); localStorage.setItem('tritime_patients', '[]'); localStorage.setItem('tritime_weekly', '[]');"
      "localStorage.setItem('tritime_events', '[]'); localStorage.setItem('tritime_settings', JSON.stringify({ work:{} }));"
      "localStorage.setItem('tritime_device', JSON.stringify({ share:false })); localStorage.setItem('tritime_dept', 'office');")

async def chips(pg):
    return await pg.evaluate("""[].map.call(document.querySelectorAll('#np_cal .npJs'), function(e){ return { t:e.innerText, c:e.className, bg:getComputedStyle(e).backgroundColor, tag:e.tagName,
      k:e.getAttribute('data-jscal') || '', d:(e.closest('[data-npday]') || { getAttribute:function(){ return ''; } }).getAttribute('data-npday') }; })""")

async def month_chips(pg, ymd):
    # 野木の予定（1か月）の枠を出し、その日の月までめくる（試験では野木画面の鍵を使わない。開き方は test_TriTime_josei_koutei.py と同じ）
    await pg.evaluate("document.getElementById('cardNgPlan').style.display=''; document.getElementById('np_this').click()"); await pg.wait_for_timeout(500)
    for _ in range(3):
        cs = await chips(pg)
        if any(x['d'] == ymd for x in cs): return cs
        await pg.click('#np_next'); await pg.wait_for_timeout(400)
    return await chips(pg)

async def test(p):
    srv, base = serve()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    try:
        pg, errs = await page(b, seed_js(extra=TT))
        await pg.goto(base + 'TriTime.html'); await pg.wait_for_timeout(2500)
        if await pg.query_selector('#ogGo') and await pg.is_visible('#ogGo'):
            await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
        cs = await month_chips(pg, d(20))
        txt = '\n'.join(x['t'] for x in cs)
        assert '架空の設備助成金（%s）' % CO_A in txt and '架空の物流補助金（%s）' % CO_B in txt, '野木画面に全部の会社の札が出ていません（コンサルタント仕様）：' + txt
        a1 = [x for x in cs if x['k'] == 'TP-KY-A1|s1']
        assert a1 and 'ttcC' in a1[0]['c'] and ' on' in a1[0]['c'] and ' done' in a1[0]['c'] and a1[0]['t'].startswith('済'), '御社の工程の札（済の印つき）が共通の部品の札になっていません：%s' % a1
        assert a1[0]['bg'] == 'rgb(255, 244, 224)', '【御社】の札の色が受給計画書のカレンダーと違います：' + a1[0]['bg']
        b2 = [x for x in cs if x['k'] == 'TP-KY-B1|s2']
        if b2:
            assert ' us' in b2[0]['c'] and b2[0]['bg'] == 'rgb(232, 240, 251)' and b2[0]['tag'] == 'BUTTON', '【当社】の札：%s' % b2[0]
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True); el = await pg.query_selector('#np_cal'); await el.screenshot(path=os.path.join(SHOTS, 'TriTime_nogi_calendar.png'))
        # 締切の札（月をめくって探す）
        cs = await month_chips(pg, d(40))
        dl = [x for x in cs if x['d'] == d(40) and 'dl' in x['c'].split()]
        assert dl and dl[0]['t'].startswith('【締切】申請締切（トライゲイト）') and dl[0]['bg'] == 'rgb(253, 238, 241)', '締切の札が共通の部品の札になっていません：%s' % [x for x in cs if x['d'] == d(40)]
        # 札を押して済にする働きは残る（未の当社の工程 B1|s2 を済にする）
        cs = await month_chips(pg, d(26))
        assert any(x['k'] == 'TP-KY-B1|s2' and ' done' not in x['c'] for x in cs), '済にする前の当社の工程の札がありません：%s' % [x['k'] for x in cs]
        await pg.evaluate("window.confirm = function(){ return true; }")   # 済にする基準の確かめ（confirm）に「はい」と答える
        await pg.evaluate("document.querySelector('#np_cal [data-jscal=\"TP-KY-B1|s2\"]').click()"); await pg.wait_for_timeout(500)
        st = json.loads(await pg.evaluate("localStorage.getItem('tritime_mgmt')") or '[]')
        jo = [x for x in st if x.get('id') == 'josei'][0]
        assert (jo.get('tgStep', {}).get('TP-KY-B1', {}).get('s2') or {}).get('st') == 'done', '札を押しても済になりません：%s' % jo.get('tgStep')
        assert not errs, 'トライタイムの画面の中で誤り：%s' % errs
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
