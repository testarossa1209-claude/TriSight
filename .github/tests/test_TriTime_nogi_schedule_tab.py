# -*- coding: utf-8 -*-
"""野木画面の横の「スケジュール表」タブ（2026-12-15・宏史さんの指示）の試験
・野木画面を開くと、「野木画面」のタブの右に「スケジュール表」のタブが出る
・押すと「野木の予定（1か月）」「助成金・補助金の期限」「連絡板」だけが出て、各部署のようす・1日の予定と地図などは出ない。左右の引き出しのつまみも出ない
・ほかのタブ（予定）を押すと、3つの枠は元の場所（予定タブ・お知らせの引き出し）へ戻り、引き出しのつまみも戻る
・画面の中で誤りが出ない"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS
from test_TriTime_nogi_todo import INIT, tabs

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriTime.html', w=1300)
    await pg.add_init_script(INIT); await pg.reload(); await pg.wait_for_timeout(2500)
    names = await pg.evaluate("[].filter.call(document.querySelectorAll('#tabs button'), function(b){ return b.offsetParent; }).map(function(b){ return b.textContent; })")
    assert names[:2] == ['野木画面', 'スケジュール表'], '野木画面の右にスケジュール表のタブがありません：' + str(names)
    before = await tabs(pg)
    await pg.click('#tabs [data-tab="mysch"]'); await pg.wait_for_timeout(500)
    shown = await pg.evaluate("[].filter.call(document.querySelectorAll('section.tab.on > .card'), function(c){ return c.offsetParent; }).map(function(c){ return c.id; })")
    assert 'cardNgPlan' in shown and 'cardBoard' in shown, 'スケジュール表に予定表・連絡板が出ません：' + str(shown)
    assert set(shown) <= {'cardNgPlan', 'cardJsSoon', 'cardBoard'}, 'スケジュール表に余計な枠が出ています：' + str(shown)
    assert await pg.evaluate("document.getElementById('cardJsSoon').parentNode.id") == 'tab-mysch', '助成金・補助金の期限の枠がスケジュール表にありません'
    assert await tabs(pg) == [], 'スケジュール表で引き出しのつまみが出ています：' + str(await tabs(pg))
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'TriTime_schedule_tab.png'), full_page=True)
    await pg.click('#tabs [data-tab="plan"]'); await pg.wait_for_timeout(500)
    home = await pg.evaluate("[document.getElementById('cardNgPlan').parentNode.id, document.getElementById('cardJsSoon').parentNode.id, document.getElementById('cardBoard').parentNode.id]")
    assert home == ['tab-plan', 'tab-plan', 'osNgBody'], '予定タブへ戻っても枠が元の場所に戻りません：' + str(home)
    assert await tabs(pg) == before, '予定タブへ戻っても引き出しのつまみが戻りません'
    await pg.click('#tabs [data-tab="mysch"]'); await pg.wait_for_timeout(300)
    await pg.click('#tabs [data-tab="nogi"]'); await pg.wait_for_timeout(500)
    assert await pg.evaluate("document.getElementById('cardNgPlan').parentNode.id") == 'tab-plan', '野木画面のタブへ移ると予定表が元へ戻りません'
    assert not s.errs, '画面の中で誤り：' + str(s.errs[:3])
    await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
