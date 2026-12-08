# -*- coding: utf-8 -*-
"""報告書画面 2026-12-08-01 の試験
① 起案内容に【年間数値表】があると「年次総括報告書」になり、表紙の題名・3章の見出しが替わり、表が起案内容の数字から出る。4章（費用構造）は出さない
② 発行元の初期値が「合同会社トライサイト 代表社員 野木君江」
③ 月次経営報告書の部門別売上の差額の注記：起案内容に「差額の内訳：」の行が無ければ「作成時点では確認していない」、あればその内容
   （「差額の内訳は本文の記載による」という決めつけの文は出さない）"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS
NAME = 'TriSight_Report_Business.html'

ANNUAL = """■TriSight® 出力レポート

【起案内容】
【年間数値表】
・売上高：103,520,796円／前期113,558,931円
・営業利益：▲12,002,938円／前期▲1,820,063円
・純資産：▲5,255,695円

【部門別年間表】
・看護部：38,164,949円／前期49,438,743円

【あずさ 出力】
試験"""

def monthly(extra):
    return ("■TriSight® 出力レポート\n\n【起案内容】\n・介護部：4,575,800円\n・看護部：2,141,203円\n" + extra +
            "\n\n【ベース資料】\n対象月: 2026-08 / 2026-09\n売上高計 7,532,400 8,026,845\n販売管理費計 8,836,706 13,287,403\n\n【あずさ 出力】\n試験")

async def load(s, p, text):
    pg = await s.open(p, NAME)
    # 本体から送られた出力を、画面の読み込みより先に置く（読み込みのたびに置き直す）
    await pg.add_init_script("localStorage.setItem('trisight_output', %s);" % json.dumps(text, ensure_ascii=False))
    await pg.reload(); await pg.wait_for_timeout(1200)
    if await pg.query_selector('#ogGo'):
        await pg.click('#ogGo'); await pg.wait_for_timeout(1500)
    # 読み込みが終わり、報告書の表が組み上がるまで待つ（同時に複数の試験を流すと遅れるため）
    await pg.wait_for_function("document.readyState==='complete' && document.getElementById('txtInput').value.length>0", timeout=20000)
    await pg.wait_for_timeout(500)
    return pg

async def test(p):
    # ①②
    s = Screen(); pg = await load(s, p, ANNUAL)
    try:
        assert await pg.evaluate("document.getElementById('reportType').value") == 'annual', '【年間数値表】があるのに年次総括報告書になりません'
        assert await pg.evaluate("document.getElementById('coverTitle').textContent") == '年次総括報告書', '表紙の題名が年次総括報告書になりません'
        assert await pg.evaluate("document.querySelector('#box_sec3 h2').textContent") == '3. 年間実績データ（前期比較）', '3章の見出しが替わりません'
        assert await pg.evaluate("document.getElementById('box_sec4').style.display") == 'none', '年次総括報告書で4章（費用構造）が出ています'
        assert await pg.evaluate("document.getElementById('h_sec5').textContent") == '4. 総括の内容', '章番号が詰まっていません'
        html = await pg.evaluate("document.getElementById('sec3figures').innerText")
        for w in ('103,520,796', '113,558,931', '▲10,038,135', '▲12,002,938', '▲10,182,875', '▲5,255,695', '看護部', '▲11,273,794'):
            assert w in html, '3章の表に「%s」が出ていません：%s' % (w, html[:200])
        iss = await pg.evaluate("Array.from(document.querySelectorAll('.info-table td')).map(function(t){return t.textContent;}).join('|')")
        assert '合同会社トライサイト 代表社員 野木君江' in iss and '代表 野木君江' not in iss, '発行元の初期値が代表社員になっていません'
        # 種類を月次へ戻すと見出しが戻り、4章が出る
        await pg.evaluate("(function(){var e=document.getElementById('reportType'); e.value='monthly'; e.dispatchEvent(new Event('change'));})()"); await pg.wait_for_timeout(300)
        assert await pg.evaluate("document.querySelector('#box_sec3 h2').textContent") == '3. 月次実績データ（部門別損益）', '月次へ戻したのに3章の見出しが戻りません'
        await pg.evaluate("(function(){var e=document.getElementById('reportType'); e.value='annual'; e.dispatchEvent(new Event('change'));})()"); await pg.wait_for_timeout(300)
        if SHOTS:
            # 写しを撮るときだけ、入口の鍵と注意書きの覆いを試験の側で外す（製品の画面は変えない）
            await pg.evaluate("(function(){var g=document.getElementById('openGate'); if(g) g.remove(); document.documentElement.className=document.documentElement.className.replace(/\\s*openLocked/g,''); var o=document.getElementById('securityOverlay'); if(o) o.style.display='none';})()")
            await pg.wait_for_timeout(400)
            await s.shot('.cover', 'TriSight_Report_Business_annual_cover.png')
            await s.shot('#box_sec3', 'TriSight_Report_Business_annual_sec3.png')
        assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
    finally:
        await s.close()
    # ③ 差額の注記
    for extra, want, ng in (('', '差額の内訳は本報告書の作成時点では確認していない', '本文の記載による'),
                            ('差額の内訳：他科受診の計上月の違い', '差額の内訳：他科受診の計上月の違い', '確認していない')):
        s = Screen(); pg = await load(s, p, monthly(extra))
        try:
            await pg.evaluate("(function(){var e=document.getElementById('clientPeriod'); e.value='令和8年9月度'; e.dispatchEvent(new Event('input'));})()"); await pg.wait_for_timeout(400)
            t = await pg.evaluate("document.getElementById('sec3figures').innerText")
            assert '差額▲1,309,842円' in t, '差額の行が出ていません：' + t[-200:]
            assert want in t and ng not in t, '差額の注記が正しくありません：' + t[-160:]
        finally:
            await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
