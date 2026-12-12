# -*- coding: utf-8 -*-
"""受給計画書（TriPlan 2026-11-30-01）の書き方の試験（宏史さんの指示「制度を『見送り』『使えない』『対象外』と書かない」）
① 載せる「条件が合わない制度」が無い計画：最後のページは「お約束ごと」だけ。「見送る制度」の表も言葉も出ない
② 載せる制度がある計画：「今は条件が合わない制度と、使えるようにする道筋」の表で、いまの条件・使える道筋・準備する時期が出る
③ 決める段階で目に入る欄（御社の当てはまり・AIアドバイス等）に「対象外」等の言葉が残っていると、作り手向けの小さな灰色の1行で知らせる（無ければ出ない）
④ 2026-12-12-01：「注意」「判断材料」「前提」にある制度の決まりの説明（例「交付決定前の発注は対象外」）は数えない（宏史さん「見ただけでやる気をそぐ表示」）
試験の計画データは架空の会社。"""
import sys, os, json, copy
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run
from test_TriPlan_kessai import load

BASE = {
  "様式": "受給計画データ", "計画番号": "TEST-W", "作成日": "2026-11-30",
  "宛先": {"会社名": "試験交通株式会社", "代表者": "代表取締役 試験 太郎 様"},
  "前提": ["試験用"], "当社の受け持ち": "試験", "当社が受け持たないこと": "試験",
  "制度": [{"id": "a", "名称": "試験の助成金A", "発出元": "厚生労働省", "使い道": "試験", "締切": "2026-12-25"}],
  "確認待ち": [{"項目": "試験の確認", "決まること": "試験", "確認先": "試験"}],
  "見送り": [], "約束ごと": ["試験のお約束"]
}

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriPlan.html')
    try:
        await pg.evaluate("localStorage.removeItem('triplan_last'); localStorage.removeItem('triplan_decisions');")
        # ①
        await load(pg, BASE)
        last = await pg.evaluate("(function(){ var a = document.querySelectorAll('#out section.page'); return a[a.length-1].innerText; })()")
        assert '試験のお約束' in last and '見送' not in last and '条件が合わない' not in last, '①載せる制度が無いのに表か「見送」の言葉が出ています：' + last[:200]
        assert not await pg.evaluate("(document.getElementById('wordWarn')||{}).style && document.getElementById('wordWarn').style.display === 'block'"), '①言葉が無いのに赤い帯が出ています'
        # ②
        P2 = copy.deepcopy(BASE); P2['計画番号'] = 'TEST-W2'
        P2['見送り'] = [{"名称": "試験の車両補助", "理由": "いまの車種が認定の車種ではない", "使える道筋": "来期の車両入れ替えの計画と組み合わせる", "準備の時期": "来期の受付の前"}]
        await load(pg, P2)
        last = await pg.evaluate("(function(){ var a = document.querySelectorAll('#out section.page'); return a[a.length-1].innerText; })()")
        assert '今は条件が合わない制度と、使えるようにする道筋' in last and '来期の車両入れ替えの計画と組み合わせる' in last and '来期の受付の前' in last, '②新しい表になっていません：' + last[:300]
        assert '見送る制度' not in last, '②「見送る制度」の見出しが残っています'
        # ③
        P3 = copy.deepcopy(BASE); P3['計画番号'] = 'TEST-W3'; P3['制度'][0]['御社の当てはまり'] = '試験の車両部分は対象外'
        await load(pg, P3)
        w = await pg.evaluate("(function(){ var b = document.getElementById('wordWarn'); return b && b.style.display === 'block' ? [b.tagName, b.innerText, getComputedStyle(b).color] : null; })()")
        assert w and '作り手向けの点検' in w[1] and '1 か所' in w[1], '③決める段階の欄に「対象外」が残っているのに知らせが出ません'
        assert w[0] == 'DETAILS' and 'rgb(134, 142, 150)' == w[2], '③知らせが赤い帯のままです（灰色の小さな1行にする）：' + str(w)
        # ④
        P4 = copy.deepcopy(BASE); P4['計画番号'] = 'TEST-W4'; P4['前提'] = ['試験の車両部分は対象外']
        P4['制度'][0]['注意'] = ['交付決定前の発注は補助対象外です']; P4['制度'][0]['判断材料'] = {'御社の負担': '補助対象外の部分は御社負担'}
        await load(pg, P4)
        shown = await pg.evaluate("(function(){ var b = document.getElementById('wordWarn'); return !!(b && b.style.display === 'block'); })()")
        assert not shown, '④注意・判断材料・前提にある制度の決まりの説明まで数えています'
        assert not s.errs, '画面の中で誤り：' + ' / '.join(s.errs[:3])
    finally:
        await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
