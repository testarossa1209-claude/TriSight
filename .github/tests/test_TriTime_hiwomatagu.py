# -*- coding: utf-8 -*-
"""野木画面：日をまたぐ予定（休暇・出張など）（2026-12-16-02・宏史さんの依頼 2026-12-15・12-16再確認）の試験
・札を作る欄に「終わりの日」がある。入れると、始まりの日から終わりの日まで、カレンダーの各日に同じ札が出る（札は1件のまま）
・その札を消すと、全部の日から消える
・終わりの日が始まりの日より前なら保存せず、その旨を出す。終わりの日が空なら今までどおり1日
・目的の選択に「休暇」「出張」がある
・「iPhoneのカレンダーに入れる」（.ics）で、何日も続く1件の予定になる（終日＝DTSTART;VALUE=DATE、DTEND＝終わりの日の翌日／時刻あり＝その時刻）
・購読へ写す予定（op put）に、日をまたぐ札が endDate 付きで1件として載る（時刻が無くても載る）
・中継から取り込んだ声の予定（endDate 付き）も、何日も続く札になる
・続けた記録（予定を入れた日）は、何日も続く札でも「入れた日」1日・1件として数える"""
import sys, os, json, datetime, re
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS

A, B, C = '2027-01-12', '2027-01-13', '2027-01-14'   # 同じ月の中の3日
TODAY = datetime.date.today().isoformat()
INIT = ("localStorage.setItem('tritime_device', JSON.stringify({share:true, me:''}));"
        "localStorage.setItem('tritime_mkey','TESTKEY');localStorage.setItem('tritime_dept','office');"
        "sessionStorage.setItem('tritime_okey','TESTKEY');window.confirm=function(){return true;};")
VOICE = {'id': 'vcabcdefgh2345', 'date': '2027-01-20', 'endDate': '2027-01-22', 'time': '', 'end': '', 'ja': '大阪へ出張', 'en': 'Business trip to Osaka', 'cre': 1}

def day(d): return '[data-npday="%s"]' % d
NP = "(JSON.parse(localStorage.getItem('tritime_mgmt')||'[]').filter(function(x){return x.id==='own:ngplan';})[0]||{})"
ITEMS = NP + '.items || []'
MADE = "Object.values(" + NP + ".made || {}).filter(function(d){ return d === '%s'; }).length" % TODAY

async def test(p):
    st = {'inbox': [], 'puts': []}
    s = Screen(); pg = await s.open(p, 'TriTime.html', w=1300)
    async def gate(route):
        b = json.loads(route.request.post_data or '{}'); q = b.get('payload') or {}
        body = {'portal': True, 'ok': True, 'items': [], 'records': []}
        if b.get('task') == 'tritime_cal':
            if q.get('op') == 'inbox': body = {'ok': True, 'items': st['inbox']}; st['inbox'] = []
            elif q.get('op') == 'put': st['puts'].append(q)
        await route.fulfill(status=200, content_type='application/json', body=json.dumps(body))
    await pg.route('**/api/gate*', gate)
    await pg.clock.install()
    await pg.add_init_script(INIT); await pg.reload(); await pg.wait_for_timeout(2500)
    if await pg.is_visible('#ogGo'):
        await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
    await pg.wait_for_selector('#my_list', state='visible', timeout=15000)
    await pg.evaluate("['np_new','td_new'].forEach(function(i){ document.getElementById(i).open = true; })")   # 2026-12-30-17：ふだんはたたんである
    # 目的に休暇・出張
    opts = await pg.eval_on_selector_all('#np_purpose option', 'os => os.map(o => o.textContent)')
    assert '休暇' in opts and '出張' in opts, '目的に休暇・出張がありません：' + str(opts)
    assert await pg.query_selector('#np_endDate'), '終わりの日の欄がありません'
    made0 = await pg.evaluate(MADE)
    # 終わりの日が始まりの日より前 → 保存しない
    await pg.fill('#np_title', '逆の日付'); await pg.select_option('#np_purpose', '休暇')
    await pg.fill('#np_date', C); await pg.fill('#np_endDate', A); await pg.click('#np_save'); await pg.wait_for_timeout(300)
    assert '始まりの日より前' in await pg.inner_text('#np_msg'), '終わりの日が前なのに知らせが出ません'
    assert len(await pg.evaluate(ITEMS)) == 0, '終わりの日が前なのに保存しました'
    # 3日間の出張（時刻なし＝終日）
    await pg.fill('#np_title', '名古屋出張'); await pg.select_option('#np_purpose', '出張')
    await pg.fill('#np_date', A); await pg.fill('#np_endDate', C); await pg.click('#np_save'); await pg.wait_for_timeout(400)
    items = await pg.evaluate(ITEMS)
    assert len(items) == 1 and items[0]['endDate'] == C and items[0]['purpose'] == '出張', '札が1件になっていません：' + json.dumps(items, ensure_ascii=False)
    tid = items[0]['id']
    for d in (A, B, C):
        n = await pg.eval_on_selector_all(day(d) + ' [data-np="%s"]' % tid, 'x => x.length')
        assert n == 1, '%s に札が出ません（%d）' % (d, n)
    assert '1/12〜1/14' in await pg.inner_text(day(B)), '期間が札に出ません'
    n = await pg.eval_on_selector_all('[data-npday="2027-01-15"] [data-np="%s"]' % tid, 'x => x.length')
    assert n == 0, '終わりの日の次の日にも出ています'
    # 終わりの日が空なら1日
    await pg.fill('#np_title', '1日だけ'); await pg.fill('#np_date', B); await pg.fill('#np_endDate', ''); await pg.fill('#np_appo', '10:00'); await pg.click('#np_save'); await pg.wait_for_timeout(400)
    one = [x for x in await pg.evaluate(ITEMS) if x['title'] == '1日だけ'][0]
    assert not one.get('endDate'), '終わりの日が空なのに何日も続く札になりました'
    assert await pg.eval_on_selector_all(day(C) + ' [data-np="%s"]' % one['id'], 'x => x.length') == 0, '1日の札が次の日にも出ています'
    # 続けた記録：何日も続く札でも1件
    made1 = await pg.evaluate(MADE)
    assert made1 == made0 + 2, '続けた記録の数え方が違います：%d → %d' % (made0, made1)
    # 時刻ありの休暇（1/26 9:00〜1/28）
    await pg.fill('#np_title', '冬休み'); await pg.select_option('#np_purpose', '休暇'); await pg.select_option('#np_kind', 'noa')
    await pg.fill('#np_date', '2027-01-26'); await pg.fill('#np_endDate', '2027-01-28'); await pg.fill('#np_appo', '09:00'); await pg.click('#np_save'); await pg.wait_for_timeout(400)
    # .ics
    assert '2027年1月' in await pg.inner_text('#np_month'), '保存した日の月が出ていません'
    async with pg.expect_download() as dl:
        await pg.click('#np_shIcs')
    ics = open(await (await dl.value).path(), encoding='utf-8').read()
    ev = [e for e in ics.split('BEGIN:VEVENT')[1:] if 'UID:' + tid + '@' in e]
    assert len(ev) == 1, '日をまたぐ札が1件の予定になっていません（%d件）' % len(ev)
    assert 'DTSTART;VALUE=DATE:20270112' in ev[0] and 'DTEND;VALUE=DATE:20270115' in ev[0] and 'VALARM' not in ev[0], '終日の何日も続く予定の形が違います：' + ev[0]
    wid = [x for x in await pg.evaluate(ITEMS) if x['title'] == '冬休み'][0]['id']
    ev2 = [e for e in ics.split('BEGIN:VEVENT')[1:] if 'UID:' + wid + '@' in e]
    assert len(ev2) == 1 and 'DTSTART;TZID=Asia/Tokyo:20270126T090000' in ev2[0] and 'DTEND;TZID=Asia/Tokyo:20270128T235900' in ev2[0], '時刻ありの何日も続く予定の形が違います：' + str(ev2)
    # 購読へ写す予定
    await pg.clock.fast_forward('00:03'); await pg.wait_for_timeout(500)
    put = st['puts'][-1]['items']
    trip = [x for x in put if x['id'] == tid]
    assert len(trip) == 1 and trip[0]['endDate'] == C and trip[0]['date'] == A and trip[0]['time'] == '', '購読に日をまたぐ札が載りません：' + json.dumps(put, ensure_ascii=False)
    o1 = [x for x in put if x['id'] == one['id']][0]
    assert 'endDate' not in o1, '1日の札に endDate を付けています'
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        el = await pg.query_selector('#np_cal'); await el.scroll_into_view_if_needed(); await el.screenshot(path=os.path.join(SHOTS, 'TriTime_hiwomatagu.png'))
        el = await pg.query_selector('#np_new'); await el.scroll_into_view_if_needed(); await el.screenshot(path=os.path.join(SHOTS, 'TriTime_hiwomatagu_ran.png'))
    # 消すと全部の日から消える
    await pg.evaluate("s => document.querySelector(s).click()", day(B) + ' [data-np="%s"] .npEd' % tid); await pg.wait_for_timeout(200)
    assert await pg.input_value('#np_endDate') == C, '直すときに終わりの日が出ません'
    await pg.click('#np_del'); await pg.wait_for_timeout(300)
    for d in (A, B, C):
        assert await pg.query_selector(day(d) + ' [data-np="%s"]' % tid) is None, '%s に消した札が残っています' % d
    # 声で入れた何日も続く予定の取り込み
    st['inbox'] = [VOICE]
    await pg.clock.fast_forward('01:05'); await pg.wait_for_timeout(1500)
    v = [x for x in await pg.evaluate(ITEMS) if x['id'] == VOICE['id']]
    assert v and v[0]['endDate'] == '2027-01-22', '声の何日も続く予定が取り込めません：' + json.dumps(v, ensure_ascii=False)
    for d in ('2027-01-20', '2027-01-21', '2027-01-22'):
        assert await pg.query_selector(day(d) + ' [data-np="%s"]' % VOICE['id']), '%s に声の何日も続く予定が出ません' % d
    assert not s.errs, '画面の中で誤り：' + str(s.errs[:3])
    await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
