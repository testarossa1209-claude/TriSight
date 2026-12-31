# -*- coding: utf-8 -*-
"""野木画面の横の「スケジュール表」タブ（2026-12-15・宏史さんの指示）の試験
・野木画面を開くと、「野木画面」のタブの右に「スケジュール表」のタブが出る
・押すと「野木の予定（1か月）」「助成金・補助金の期限」「連絡板」だけが出て、各部署のようす・1日の予定と地図などは出ない。左右の引き出しのつまみも出ない（2026-12-31：会社予定のつまみだけは残す）
・ほかのタブ（予定）を押すと、3つの枠は元の場所（予定タブ・お知らせの引き出し）へ戻り、引き出しのつまみも戻る
・2026-12-16-03 追加：使う部署を選び直しても（経営企画事務職＝全体、ほかの部署）「スケジュール表」のタブが消えない
  （部署ごとにタブを出し分ける applyDept の一覧に mysch が無く、選び直すと隠れていた）。押すと3つの枠が出る。野木画面を閉じるとタブが消える
・画面の中で誤りが出ない"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS
from test_TriTime_nogi_todo import INIT, tabs

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriTime.html', w=1300)
    await pg.add_init_script(INIT); await pg.reload(); await pg.wait_for_timeout(2500)
    if await pg.is_visible('#ogGo'):   # 認証コードの入口が出たとき（読み込みの早さによる）は通す
        await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
    await pg.wait_for_selector('#tabs [data-tab="nogi"]', state='visible', timeout=15000)
    names = await pg.evaluate("[].filter.call(document.querySelectorAll('#tabs button'), function(b){ return b.offsetParent; }).map(function(b){ return b.textContent; })")
    assert names[:2] == ['野木画面', 'スケジュール表'], '野木画面の右にスケジュール表のタブがありません：' + str(names)
    before = await tabs(pg)
    await pg.click('#tabs [data-tab="mysch"]'); await pg.wait_for_timeout(500)
    shown = await pg.evaluate("[].filter.call(document.querySelectorAll('section.tab.on > .card'), function(c){ return c.offsetParent; }).map(function(c){ return c.id; })")
    assert 'cardNgPlan' in shown and 'cardBoard' in shown, 'スケジュール表に予定表・連絡板が出ません：' + str(shown)
    assert set(shown) <= {'cardNgPlan', 'cardJsSoon', 'cardBoard'}, 'スケジュール表に余計な枠が出ています：' + str(shown)
    assert await pg.evaluate("document.getElementById('cardJsSoon').parentNode.id") == 'tab-mysch', '助成金・補助金の期限の枠がスケジュール表にありません'
    assert await tabs(pg) == ['kcTab', 'koTab'], 'スケジュール表で、会社予定と購入の記録のほかの引き出しのつまみが出ています：' + str(await tabs(pg))
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'TriTime_schedule_tab.png'), full_page=True)
    await pg.click('#tabs [data-tab="plan"]'); await pg.wait_for_timeout(500)
    home = await pg.evaluate("[document.getElementById('cardNgPlan').parentNode.id, document.getElementById('cardJsSoon').parentNode.id, document.getElementById('cardBoard').parentNode.id]")
    assert home == ['tab-plan', 'tab-plan', 'osNgBody'], '予定タブへ戻っても枠が元の場所に戻りません：' + str(home)
    assert await tabs(pg) == before, '予定タブへ戻っても引き出しのつまみが戻りません'
    await pg.click('#tabs [data-tab="mysch"]'); await pg.wait_for_timeout(300)
    await pg.click('#tabs [data-tab="nogi"]'); await pg.wait_for_timeout(500)
    assert await pg.evaluate("document.getElementById('cardNgPlan').parentNode.id") == 'tab-plan', '野木画面のタブへ移ると予定表が元へ戻りません'
    # 2026-12-16-03：使う部署を選び直しても、スケジュール表のタブが出たまま（宏史さんのラップトップの状態＝全体（経営企画事務職））
    VIS = "[].filter.call(document.querySelectorAll('#tabs button'), function(b){ return b.offsetParent; }).map(function(b){ return b.getAttribute('data-tab'); })"
    others = await pg.evaluate("[].map.call(document.querySelectorAll('#deptSel option'), function(o){ return o.value; }).filter(function(v){ return v !== 'office'; })")
    for dept in ['office'] + others[:1]:
        await pg.select_option('#deptSel', dept); await pg.wait_for_timeout(800)
        vis = await pg.evaluate(VIS)
        assert vis[:2] == ['nogi', 'mysch'], '使う部署を「%s」にすると、スケジュール表のタブが消えます：%s' % (dept, vis)
        await pg.click('#tabs [data-tab="mysch"]'); await pg.wait_for_timeout(500)
        shown = await pg.evaluate("[].filter.call(document.querySelectorAll('section.tab.on > .card'), function(c){ return c.offsetParent; }).map(function(c){ return c.id; })")
        assert 'cardBoard' in shown and set(shown) <= {'cardNgPlan', 'cardJsSoon', 'cardBoard'}, '部署「%s」でスケジュール表の中身が違います：%s' % (dept, shown)
        if dept == 'office':   # 野木の予定（1か月）・助成金の期限は、経営企画事務職のときだけ出る作り（npApply・applyDept）
            assert 'cardNgPlan' in shown and 'cardJsSoon' in shown, '経営企画事務職で野木の予定・助成金・補助金の期限が出ません：' + str(shown)
            # 部署を選び直しても、スケジュール表を開いたまま
            await pg.select_option('#deptSel', 'office'); await pg.wait_for_timeout(800)
            assert await pg.evaluate("(document.querySelector('#tabs button.on')||{}).getAttribute('data-tab')") == 'mysch', 'スケジュール表を開いたまま部署を選び直すと、別のタブへ移ります'
        await pg.click('#tabs [data-tab="nogi"]'); await pg.wait_for_timeout(300)
    await pg.select_option('#deptSel', 'office'); await pg.wait_for_timeout(800)
    # 野木画面を閉じると消える
    await pg.click('#zeusClose'); await pg.wait_for_timeout(800)
    assert await pg.query_selector('#tabs [data-tab="mysch"]') is None and await pg.query_selector('#tab-mysch') is None, '野木画面を閉じてもスケジュール表のタブが残っています'
    assert not s.errs, '画面の中で誤り：' + str(s.errs[:3])
    await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
