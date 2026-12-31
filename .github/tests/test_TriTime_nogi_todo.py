# -*- coding: utf-8 -*-
"""野木画面「野木の予定（1か月）」の改修（2026-12-15・宏史さんの指示）の試験
・野木専用の予定表で表示する：押すと左右の引き出しのつまみが消え（2026-12-31：会社予定のつまみだけは残す）、開き直しても消えたまま。元に戻すと引き出しが戻る
・カレンダーの7つの曜日は、長い札があっても同じ幅（2026-12-16-05）
・やること（todo）：やること・日にち・開始の時刻・時間（短・中・長・終日はどれか1つ）・業務（ノア・トライサイト・営業・会議・セミナー・情報収集は複数可）
  入れるとカレンダーの日に札が出る。直すと、その1件だけが変わる。日にちを空けると置き場に入る
・画面の中で誤りが出ない"""
import sys, os, datetime
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS

D = (datetime.date.today() + datetime.timedelta(days=2)).isoformat()
INIT = ("localStorage.setItem('tritime_device', JSON.stringify({share:true, me:''}));"
        "localStorage.setItem('tritime_mkey','TESTKEY');localStorage.setItem('tritime_dept','office');"
        "sessionStorage.setItem('tritime_okey','TESTKEY');")

async def tabs(pg):
    return await pg.evaluate("[].filter.call(document.querySelectorAll('.sideTabs .ssTab'), function(e){ return e.offsetParent; }).map(function(e){ return e.id; })")

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriTime.html', w=1300)
    await pg.add_init_script(INIT); await pg.reload(); await pg.wait_for_timeout(2500)
    assert await pg.evaluate("document.body.classList.contains('ngMode')"), '野木画面（経営企画部ページ）が開いていません'
    before = await tabs(pg); assert before, '引き出しのつまみが最初から出ていません'
    await pg.click('#np_onlyBtn'); await pg.wait_for_timeout(300)
    assert await tabs(pg) == ['kcTab', 'koTab'], '野木専用の表示で、会社予定と購入の記録のほかの引き出しのつまみが残っています：' + str(await tabs(pg))
    await pg.reload(); await pg.wait_for_timeout(2500)
    assert await tabs(pg) == ['kcTab', 'koTab'], '開き直すと野木専用の表示が外れました'
    await pg.click('#np_onlyBtn'); await pg.wait_for_timeout(300)
    assert await tabs(pg) == before, '元に戻しても引き出しが戻りません：' + str(await tabs(pg))
    # やること
    await pg.evaluate("['np_new','td_new'].forEach(function(i){ document.getElementById(i).open = true; })")   # 2026-12-30-17：ふだんはたたんである
    await pg.fill('#td_text', '試験のやること'); await pg.fill('#td_date', D); await pg.fill('#td_time', '10:00')
    await pg.click('#td_dur input[value=s]'); await pg.click('#td_dur input[value=m]')
    assert await pg.evaluate("[].map.call(document.querySelectorAll('#td_dur input:checked'), function(c){ return c.value; })") == ['m'], '時間が2つ選べてしまいます'
    await pg.click('#td_cat input[value=ノア]'); await pg.click('#td_cat input[value=会議]')
    await pg.click('#td_save'); await pg.wait_for_timeout(300)
    day = '[data-npday="%s"]' % D
    t = await pg.inner_text(day); assert '10:00 ［中］試験のやること' in t, 'カレンダーにやることが出ません：' + t
    # 2026-12-16-05（宏史さんの指摘「予定のない曜日の幅が細くなるのは見にくい」）：長い札があっても7つの曜日は同じ幅
    await pg.fill('#td_text', 'とても長いやることの名前。今井タクシー様の契約書と見積書の最終確認と送付'); await pg.fill('#td_date', D); await pg.click('#td_save'); await pg.wait_for_timeout(300)
    ws = await pg.evaluate("[].slice.call(document.querySelectorAll('#np_cal .npDay'), 0, 7).map(function(e){ return Math.round(e.getBoundingClientRect().width); })")
    assert max(ws) - min(ws) <= 1, '曜日の幅がそろっていません：' + str(ws)
    await pg.evaluate("document.querySelector('%s .npEd').click()" % day.replace('"', '\\"')); await pg.wait_for_timeout(300)
    got = await pg.evaluate("[].map.call(document.querySelectorAll('#td_dur input:checked,#td_cat input:checked'), function(c){ return c.value; })")
    assert got == ['m', 'ノア', '会議'] and await pg.input_value('#td_time') == '10:00', '直す欄にその1件の中身が戻りません：' + str(got)
    await pg.click('#td_dur input[value=all]'); await pg.click('#td_save'); await pg.wait_for_timeout(300)
    t = await pg.inner_text(day); assert '［終日］試験のやること' in t and '［中］' not in t, '直した中身が出ません：' + t
    await pg.fill('#td_text', '日にちの無いやること'); await pg.click('#td_save'); await pg.wait_for_timeout(300)
    assert '日にちの無いやること' in await pg.inner_text('#np_tray'), '日にちの無いやることが置き場に入りません'
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        await pg.click('#np_onlyBtn'); await pg.wait_for_timeout(300)
        await pg.screenshot(path=os.path.join(SHOTS, 'TriTime_nogi_senyou.png'))
        el = await pg.query_selector('#td_new'); await el.screenshot(path=os.path.join(SHOTS, 'TriTime_nogi_todo_form.png'))
        el = await pg.query_selector('#np_cal'); await el.scroll_into_view_if_needed(); await el.screenshot(path=os.path.join(SHOTS, 'TriTime_nogi_todo_cal.png'))
    assert not s.errs, '画面の中で誤り：' + str(s.errs[:3])
    await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
