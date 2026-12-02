# -*- coding: utf-8 -*-
"""受給計画書（TriPlan）の補足資料の試験（2026-12-03・宏史さんの決定 12/2「受給計画書と補足資料の作成はトライゲイトが本来受け持つ機能」）
・計画データの制度に『採点』（5つの観点・1〜5点）があると、来期候補のページの後ろに「補足資料」のページが増え、制度ごとにレーダーチャートが出る
・採点の無い制度はチャートに出さない。採点のある制度が1件も無い計画データでは、補足資料のページは出ない（これまでの計画書は変わらない）
・7件以上あるときは、1ページ6件で次のページへ送る
・来期候補には【来期】の印が付く
・トライゲイトが保存した計画データ（triplan_last）は、画面を開くとそのまま読み込まれる
試験の計画データは架空の会社（実在の会社の情報は使わない）。"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run

def item(i, score=True):
    g = {"id": "s%d" % i, "名称": "試験の制度%d" % i, "発出元": "国土交通省", "使い道": "試験", "締切": "2026-12-25"}
    if score:
        g["採点"] = {"取りやすさ": 5, "締切の早さ": 3, "金額のうまみ": 4, "書類量": 2, "受給までの期間": 1, "一言": "試験の一言%d" % i}
    return g

PLAN = {
  "様式": "受給計画データ", "計画番号": "TEST-H", "作成日": "2026-12-03",
  "宛先": {"会社名": "試験運輸株式会社", "代表者": "代表取締役 試験 花子 様"},
  "前提": ["試験用"], "当社の受け持ち": "試験", "当社が受け持たないこと": "試験",
  "制度": [item(i) for i in range(1, 7)] + [item(99, score=False)],
  "来期候補": [dict(item(7), **{"事前準備": [{"時期": "2027年4月", "内容": "試験", "誰が": "御社"}]})],
  "確認待ち": [{"項目": "試験の確認", "決まること": "試験", "確認先": "試験"}],
  "約束ごと": ["試験"]
}

async def drawn(pg):
    for _ in range(50):
        if await pg.evaluate("document.querySelectorAll('#out section.page').length") > 0: return
        await pg.wait_for_timeout(300)

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriPlan.html')
    try:
        # トライゲイトが保存したのと同じ形で置き、開き直すとそのまま読み込まれる
        await pg.evaluate("(d) => { localStorage.removeItem('triplan_decisions'); localStorage.setItem('triplan_last', JSON.stringify(d)); }", PLAN)
        await pg.reload(); await pg.wait_for_timeout(800)
        if await pg.query_selector('#ogGo'):
            await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
        await drawn(pg)
        titles = await pg.eval_on_selector_all('#out section.page', 'els => els.map(e => e.dataset.title)')
        hs = [t for t in titles if '補足資料' in t]
        assert len(hs) == 2, '補足資料のページ数が合いません（採点のある7件を6件ずつで2ページのはず）：' + str(titles)
        assert titles.index(hs[0]) > max(i for i, t in enumerate(titles) if '来期' in t or t == '補助金・助成金 受給計画書'), '補足資料が一覧のページより前に出ています：' + str(titles)
        cards = await pg.eval_on_selector_all('#out .rdc', 'els => els.map(e => e.innerText)')
        assert len(cards) == 7, 'レーダーチャートの数が合いません（採点のある7件のはず）：%d' % len(cards)
        assert not any('試験の制度99' in c for c in cards), '採点の無い制度までチャートに出ています'
        assert any('【来期】' in c and '試験の制度7' in c for c in cards), '来期候補に【来期】の印が付いていません'
        assert '取りやすさ 5' in cards[0] and '受給までの期間 1' in cards[0] and '試験の一言1' in cards[0], 'チャートの点数か一言が出ていません：' + cards[0]
        pts = await pg.eval_on_selector_all('#out .rdc svg polygon[stroke="#1f7a4a"]', 'els => els.length')
        assert pts == 7, '採点の塗りが描かれていません：%d' % pts
        # 採点の無い計画データでは補足資料は出ない
        plain = dict(PLAN, 制度=[item(1, score=False)], 来期候補=[])
        await pg.evaluate("(d) => localStorage.setItem('triplan_last', JSON.stringify(d))", plain)
        await pg.reload(); await pg.wait_for_timeout(800); await drawn(pg)
        titles = await pg.eval_on_selector_all('#out section.page', 'els => els.map(e => e.dataset.title)')
        assert not any('補足資料' in t for t in titles), '採点の無い計画データなのに補足資料のページが出ています：' + str(titles)
        assert not s.errs, '画面の中で誤りが出ました：' + s.errs[0]
    finally:
        await s.b.close()

if __name__ == '__main__':
    sys.exit(run(test))
