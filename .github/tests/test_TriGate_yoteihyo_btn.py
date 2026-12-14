# -*- coding: utf-8 -*-
"""トライゲイトの「予定表（トライタイム）」（2026-12-14・宏史さんの指示「予定表が、どのシステムでもトライタイムを利用して開ける・利用できるようにする」）の試験
・獲得スケジュールの引き出しのいちばん上に「カレンダーで見る（予定表）」があり、押すと診断する会社（trisight_dig_company）がトライタイムの予定表に渡り、その会社の分だけが出る
  （当社の内部の予定・ほかの会社の分は出ない）
・診断する会社が読み込まれていないときは、予定表の画面で会社を選ぶ欄が出る
・画面の中で誤りが出ない
トライゲイトは file:// で開くと本番へ飛ぶ作りのため、手元の http で開く（開き方は test_TriGate_sch_close.py と同じ）。試験の会社・制度は架空。
2026-12-15-01：ボタンを上の段から獲得スケジュールの引き出しへ移したため、押す場所をそちらに合わせた（開き方は変えていない）。"""
import sys, os, json, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, SHOTS
from test_TriTimeCal_kyotsu import serve, page, seed_js, check_only_a, CO_A

GATE_OPEN = "localStorage.setItem('trisight_open_trigate','1');localStorage.setItem('trisight_open_trigate_code','TEST');"

async def open_gate(pg, url):
    await pg.goto(url); await pg.wait_for_timeout(1500)
    if await pg.query_selector('#ogGo'):
        await pg.click('#ogGo'); await pg.wait_for_timeout(2500)

async def test(p):
    srv, base = serve()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    try:
        # 1. 診断する会社が読み込まれているとき
        comp = {"会社": {"名称": CO_A}}
        pg, errs = await page(b, GATE_OPEN + seed_js(extra="localStorage.setItem('trisight_dig_company', %s); localStorage.setItem('trisight_dig_company_name', %s);"
                                                    % (json.dumps(json.dumps(comp, ensure_ascii=False), ensure_ascii=False), json.dumps(CO_A, ensure_ascii=False))), w=1600, h=1000)
        await open_gate(pg, base + 'TriGate.html')
        await pg.click('#tgSchTab', force=True); await pg.wait_for_timeout(400)
        assert 'カレンダーで見る（予定表）' in await pg.evaluate("document.getElementById('tgSchCal').textContent"), '獲得スケジュールに「カレンダーで見る（予定表）」がありません'
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True); el = await pg.query_selector('#tgSch'); await el.screenshot(path=os.path.join(SHOTS, 'TriGate_yoteihyo_btn.png'))
        assert not errs, 'トライゲイトの画面の中で誤り：%s' % errs
        await pg.click('#tgSchCal'); await pg.wait_for_url('**/TriTimeCal.html?co=*'); await pg.wait_for_timeout(600)
        assert urllib.parse.unquote(pg.url.split('co=')[1]) == CO_A, '診断する会社が渡っていません：' + pg.url
        await check_only_a(pg, 'トライゲイトのボタンから開いたとき')
        assert not errs, '予定表の画面の中で誤り（トライゲイトから開いたとき）：%s' % errs
        await pg.context.close()
        # 2. 診断する会社が読み込まれていないとき：会社を選ぶ欄
        pg, errs = await page(b, GATE_OPEN + seed_js(extra="localStorage.removeItem('trisight_dig_company'); localStorage.removeItem('trisight_dig_company_name');"), w=1600, h=1000)
        await open_gate(pg, base + 'TriGate.html')
        await pg.click('#tgSchTab', force=True); await pg.wait_for_timeout(400)
        await pg.click('#tgSchCal'); await pg.wait_for_url('**/TriTimeCal.html'); await pg.wait_for_timeout(600)
        assert await pg.query_selector('#coSel') and not await pg.is_visible('#calBox'), '会社が分からないのに、会社を選ぶ欄が出ません'
        assert not errs, '画面の中で誤り（会社が分からないとき）：%s' % errs
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
