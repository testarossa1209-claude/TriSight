# -*- coding: utf-8 -*-
"""受給計画書の予定表まわり（2026-12-14・宏史さんの指示「予定表が、どのシステムでもトライタイムを利用して開ける・利用できるようにする」）の試験
・カレンダーのページ（いつまでに何をするか）は、トライタイムの予定表の共通の部品（TriTimeCal.js）で描くようにしたが、今までどおり出る
  （中身は test_TriPlan_calendar.py の試験をそのまま流す：1か月1ページ・札の文字・ほか○件・印刷でA4横1ページに収まる・「進める」が無ければ出ない）
・上の帯の「予定表（トライタイム）」を押すと、計画データの宛先の会社がトライタイムの予定表に渡り、その会社の分だけが出る
  （当社の内部の予定・ほかの会社の分は出ない）
・画面の中で誤りが出ない
試験の会社・制度は架空。"""
import sys, os, json, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, SHOTS
import test_TriPlan_calendar as CAL
from test_TriTimeCal_kyotsu import serve, page, seed_js, check_only_a, CO_A, INBOX, KESSAI

async def test(p):
    # 1. カレンダーのページが今までどおり出る
    await CAL.test(p)
    # 2. 「予定表（トライタイム）」のボタン
    srv, base = serve()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    try:
        last = {"様式": "受給計画データ", "計画番号": "TEST-YT", "作成日": "2026-12-14", "宛先": {"会社名": CO_A, "代表者": "代表取締役 架空 太郎 様"},
                "前提": ["試験用"], "当社の受け持ち": "試験", "当社が受け持たないこと": "試験", "制度": [], "確認待ち": [], "見送り": [], "約束ごと": ["試験"]}
        pg, errs = await page(b, seed_js(extra="localStorage.setItem('triplan_last', %s);" % json.dumps(json.dumps(last, ensure_ascii=False), ensure_ascii=False)))
        await pg.goto(base + 'TriPlan.html'); await pg.wait_for_timeout(800)
        assert await pg.evaluate("document.getElementById('yoteihyo').textContent") == '予定表（トライタイム）', '上の帯に「予定表（トライタイム）」がありません'
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True); el = await pg.query_selector('.bar'); await el.screenshot(path=os.path.join(SHOTS, 'TriPlan_yoteihyo_btn.png'))
        assert not errs, '受給計画書の画面の中で誤り：%s' % errs
        await pg.click('#yoteihyo'); await pg.wait_for_url('**/TriTimeCal.html?co=*'); await pg.wait_for_timeout(600)
        assert urllib.parse.unquote(pg.url.split('co=')[1]) == CO_A, '計画データの宛先の会社が渡っていません：' + pg.url
        await check_only_a(pg, '受給計画書のボタンから開いたとき')
        assert await pg.evaluate("document.getElementById('tsBackBar').style.display") == '', '受給計画書から開いたのに「前のページに戻る」が出ません'
        assert not errs, '予定表の画面の中で誤り（受給計画書から開いたとき）：%s' % errs
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
