# -*- coding: utf-8 -*-
"""仮スケジュール表の引き出しが、選んだ部門の職員の表を出す（2026-12-15・宏史さんの指示）の試験
・ふつうの画面：使う部署で訪問看護部を選ぶと看護部の職員の表、経営企画事務職を選ぶと経営企画事務職の表（看護部の職員は出ない）
・野木画面：引き出しの上の「見る部門」で部門を選べ、選んだ部門の職員の表が出る
・画面の中で誤りが出ない"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS
from test_TriTime_hijoukin import ADD
from test_TriTime_nogi_todo import INIT

async def ss_text(pg):
    await pg.evaluate("document.getElementById('ssTab').click()"); await pg.wait_for_timeout(600)
    t = await pg.inner_text('#ssPanel'); await pg.evaluate("document.getElementById('ssClose').click()"); await pg.wait_for_timeout(200)
    return t

async def dept(pg, k):
    await pg.evaluate("localStorage.setItem('tritime_dept', '%s')" % k); await pg.reload(); await pg.wait_for_timeout(2000)

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriTime.html', w=1400)
    await pg.evaluate("document.querySelector('#tabs button[data-tab=setup]').click()"); await pg.wait_for_timeout(400)
    await pg.evaluate(ADD, {'name':'看護 一子', 'dept':'訪問看護部', 'job':'看護師（正看）', 'emp':'常勤'})
    await dept(pg, 'nurse')
    t = await ss_text(pg); assert '看護 一子' in t, '訪問看護部を選んでいるのに看護部の職員が出ません：' + t[:200]
    await dept(pg, 'office')
    t = await ss_text(pg); assert '経営企画事務職' in t and '看護 一子' not in t, '経営企画事務職を選んでいるのに看護部の職員が出ます：' + t[:200]
    assert not await pg.is_visible('#ssDeptWrap'), 'ふつうの画面に「見る部門」が出ています'
    # 野木画面
    await pg.add_init_script(INIT); await pg.reload(); await pg.wait_for_timeout(2500)
    assert await pg.evaluate("document.body.classList.contains('ngMode')"), '野木画面が開いていません'
    await pg.evaluate("document.getElementById('ssTab').click()"); await pg.wait_for_timeout(600)
    assert await pg.is_visible('#ssDeptSel'), '野木画面の仮スケジュール表に「見る部門」がありません'
    opts = await pg.evaluate("[].map.call(document.querySelectorAll('#ssDeptSel option'), function(o){ return o.textContent; })")
    assert '訪問看護部' in opts and '経営企画事務職' in opts, '見る部門の選択肢が足りません：' + str(opts)
    await pg.select_option('#ssDeptSel', label='訪問看護部'); await pg.wait_for_timeout(500)
    assert '看護 一子' in await pg.inner_text('#ssPanel'), '野木画面で訪問看護部を選んでも看護部の職員が出ません'
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True); el = await pg.query_selector('#ssPanel'); await el.screenshot(path=os.path.join(SHOTS, 'TriTime_kari_bumon_nogi.png'))
    await pg.select_option('#ssDeptSel', label='経営企画事務職'); await pg.wait_for_timeout(500)
    t = await pg.inner_text('#ssPanel'); assert '看護 一子' not in t and '経営企画事務職' in t, '野木画面で経営企画事務職を選んでも看護部の職員が出ます'
    assert not s.errs, '画面の中で誤り：' + str(s.errs[:3])
    await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
