# -*- coding: utf-8 -*-
"""トライサイト本体の「予定表（トライタイム）」（2026-12-14・宏史さんの指示「予定表が、どのシステムでもトライタイムを利用して開ける・利用できるようにする」）の試験
・起案基礎情報の段（「起案を始める」の後に出る入力の画面）の「クライアント」の欄の並びに「📅 予定表（トライタイム）」があり、押すと選んでいるクライアントがトライタイムの予定表に渡り、
  その会社の分だけが出る（当社の内部の予定・ほかの会社の分は出ない）
・起案基礎情報に企業基礎情報を添えていれば、その会社の名称を渡す
・クライアントを選んでいないときは、予定表の画面で会社を選ぶ欄が出る
・画面の中で誤りが出ない
試験の会社・制度は架空。"""
import sys, os, json, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, SHOTS
from test_TriTimeCal_kyotsu import serve, page, seed_js, check_only_a, CO_A

UNLOCK = "(function(){var g=document.getElementById('openGate'); if(g) g.remove(); document.documentElement.className=document.documentElement.className.replace(/\\s*openLocked/g,'');})()"

def sheets(company=None):
    rec = {"answers": {"q3": CO_A + "（略称）" if company else CO_A, "q4": "顧問契約先"}, "saved": "2026-12-14 09:00", "history": []}
    if company: rec["company"] = company
    return json.dumps(json.dumps({rec["answers"]["q3"]: rec}, ensure_ascii=False), ensure_ascii=False), rec["answers"]["q3"]

async def test(p):
    srv, base = serve()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    try:
        for case in ('sel', 'company'):
            sh, key = sheets({"会社": {"名称": CO_A}} if case == 'company' else None)
            pg, errs = await page(b, seed_js(extra="localStorage.setItem('trisight_kian_sheets', %s); localStorage.setItem('trisight_kian_current', %s);" % (sh, json.dumps(key, ensure_ascii=False))))
            await pg.goto(base + 'TriSight_v5.html'); await pg.wait_for_timeout(1200)
            await pg.evaluate(UNLOCK); await pg.evaluate("startWorkflow()"); await pg.wait_for_timeout(500); await pg.evaluate("kbRefresh(); kbSelect();"); await pg.wait_for_timeout(200)
            assert '予定表（トライタイム）' in await pg.evaluate("document.getElementById('yoteihyoBtn').textContent"), 'クライアントの欄の並びに「予定表（トライタイム）」がありません'
            if SHOTS and case == 'sel':
                os.makedirs(SHOTS, exist_ok=True); el = await pg.query_selector('.kb-bar'); await el.screenshot(path=os.path.join(SHOTS, 'TriSight_v5_yoteihyo_btn.png'))
            assert not errs, 'トライサイト本体の画面の中で誤り：%s' % errs
            await pg.evaluate("document.getElementById('yoteihyoBtn').click()"); await pg.wait_for_url('**/TriTimeCal.html?co=*'); await pg.wait_for_timeout(600)
            assert urllib.parse.unquote(pg.url.split('co=')[1]) == CO_A, '会社が渡っていません（%s）：%s' % (case, pg.url)
            await check_only_a(pg, 'トライサイト本体のボタンから開いたとき（%s）' % case)
            assert not errs, '予定表の画面の中で誤り（トライサイト本体から開いたとき）：%s' % errs
            await pg.context.close()
        # クライアントを選んでいないとき：会社を選ぶ欄
        pg, errs = await page(b, seed_js(extra="localStorage.removeItem('trisight_kian_sheets'); localStorage.removeItem('trisight_kian_current');"))
        await pg.goto(base + 'TriSight_v5.html'); await pg.wait_for_timeout(1200)
        await pg.evaluate(UNLOCK)
        await pg.evaluate("document.getElementById('yoteihyoBtn').click()"); await pg.wait_for_url('**/TriTimeCal.html'); await pg.wait_for_timeout(600)
        assert await pg.query_selector('#coSel') and not await pg.is_visible('#calBox'), 'クライアントを選んでいないのに、会社を選ぶ欄が出ません'
        assert not errs, '画面の中で誤り（クライアントを選んでいないとき）：%s' % errs
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
