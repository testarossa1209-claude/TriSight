# -*- coding: utf-8 -*-
"""野木画面：時刻の無い1日だけの札（休暇1日など）を iPhone のカレンダーへ出す（2026-12-16-03・宏史さんの指示 10:59）の試験
・「iPhoneのカレンダーに入れる」（.ics）に、時刻の無い1日だけの札が終日の1件の予定（DTSTART;VALUE=DATE＝その日、DTEND＝翌日）で載る。知らせ（VALARM）は付かない
・時刻の無い1日だけのやることも同じ形で載る（知らせなし）
・時刻のある札は今までどおり（TZID 付きの時刻・知らせあり）。何日も続く終日の札も今までどおり
・購読へ写す予定（op put）に、時刻の無い1日だけの札が time 空・endDate 無しで載る（中継で終日の予定にする）
・画面の中で誤りが出ない"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run

A, B, C, E = '2027-02-09', '2027-02-10', '2027-02-11', '2027-02-12'
INIT = ("localStorage.setItem('tritime_device', JSON.stringify({share:true, me:''}));"
        "localStorage.setItem('tritime_mkey','TESTKEY');localStorage.setItem('tritime_dept','office');"
        "sessionStorage.setItem('tritime_okey','TESTKEY');window.confirm=function(){return true;};")
NP = "(JSON.parse(localStorage.getItem('tritime_mgmt')||'[]').filter(function(x){return x.id==='own:ngplan';})[0]||{})"
ITEMS = NP + '.items || []'

def ev_of(ics, i):
    return [e for e in ics.split('BEGIN:VEVENT')[1:] if 'UID:' + i + '@' in e]

async def test(p):
    st = {'puts': []}
    s = Screen(); pg = await s.open(p, 'TriTime.html', w=1300)
    async def gate(route):
        b = json.loads(route.request.post_data or '{}'); q = b.get('payload') or {}
        body = {'portal': True, 'ok': True, 'items': [], 'records': []}
        if b.get('task') == 'tritime_cal':
            if q.get('op') == 'inbox': body = {'ok': True, 'items': []}
            elif q.get('op') == 'put': st['puts'].append(q)
        await route.fulfill(status=200, content_type='application/json', body=json.dumps(body))
    await pg.route('**/api/gate*', gate)
    await pg.clock.install()
    await pg.add_init_script(INIT); await pg.reload(); await pg.wait_for_timeout(2500)
    if await pg.is_visible('#ogGo'):
        await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
    await pg.wait_for_selector('#my_list', state='visible', timeout=15000)
    await pg.evaluate("['np_new','td_new'].forEach(function(i){ document.getElementById(i).open = true; })")   # 2026-12-30-17：ふだんはたたんである
    # 時刻の無い1日だけの休暇
    await pg.fill('#np_title', '休暇（1日）'); await pg.select_option('#np_purpose', '休暇')
    await pg.fill('#np_date', A); await pg.fill('#np_endDate', ''); await pg.fill('#np_appo', ''); await pg.click('#np_save'); await pg.wait_for_timeout(400)
    # 時刻のある1日の札
    await pg.fill('#np_title', '時刻のある会議'); await pg.select_option('#np_purpose', '会議')
    await pg.fill('#np_date', B); await pg.fill('#np_endDate', ''); await pg.fill('#np_appo', '10:00'); await pg.click('#np_save'); await pg.wait_for_timeout(400)
    # 何日も続く終日の札
    await pg.fill('#np_title', '出張（2日）'); await pg.select_option('#np_purpose', '出張')
    await pg.fill('#np_date', C); await pg.fill('#np_endDate', E); await pg.fill('#np_appo', ''); await pg.click('#np_save'); await pg.wait_for_timeout(400)
    # 時刻の無い1日だけのやること
    await pg.fill('#td_text', '時刻の無いやること'); await pg.fill('#td_date', B); await pg.fill('#td_time', ''); await pg.click('#td_save'); await pg.wait_for_timeout(400)
    items = await pg.evaluate(ITEMS)
    def idof(t): return [x for x in items if x.get('title') == t][0]['id']
    hid, kid, sid, tid = idof('休暇（1日）'), idof('時刻のある会議'), idof('出張（2日）'), idof('時刻の無いやること')
    assert '2027年2月' in await pg.inner_text('#np_month'), '保存した日の月が出ていません'
    async with pg.expect_download() as dl:
        await pg.click('#np_shIcs')
    ics = open(await (await dl.value).path(), encoding='utf-8').read()
    ev = ev_of(ics, hid)
    assert len(ev) == 1, '時刻の無い1日だけの札が .ics に1件で載りません（%d件）' % len(ev)
    assert 'DTSTART;VALUE=DATE:20270209' in ev[0] and 'DTEND;VALUE=DATE:20270210' in ev[0] and 'VALARM' not in ev[0] and '休暇（1日）' in ev[0], '終日の1日の予定の形が違います：' + ev[0]
    ev = ev_of(ics, tid)
    assert len(ev) == 1 and 'DTSTART;VALUE=DATE:20270210' in ev[0] and 'DTEND;VALUE=DATE:20270211' in ev[0] and 'VALARM' not in ev[0], '時刻の無いやることの形が違います：' + str(ev)
    ev = ev_of(ics, kid)
    assert len(ev) == 1 and 'DTSTART;TZID=Asia/Tokyo:20270210T100000' in ev[0] and 'VALARM' in ev[0], '時刻のある札が今までどおりではありません：' + str(ev)
    ev = ev_of(ics, sid)
    assert len(ev) == 1 and 'DTSTART;VALUE=DATE:20270211' in ev[0] and 'DTEND;VALUE=DATE:20270213' in ev[0] and 'VALARM' not in ev[0], '何日も続く終日の札が今までどおりではありません：' + str(ev)
    # 購読へ写す予定
    await pg.clock.fast_forward('00:03'); await pg.wait_for_timeout(500)
    put = {x['id']: x for x in st['puts'][-1]['items']}
    assert hid in put and put[hid]['date'] == A and put[hid]['time'] == '' and 'endDate' not in put[hid], '購読に時刻の無い1日だけの札が載りません：' + json.dumps(list(put.values()), ensure_ascii=False)
    assert tid in put and put[tid]['time'] == '' and put[tid]['end'] == '', '購読に時刻の無いやることが載りません'
    assert put[kid]['time'] == '10:00' and put[sid]['endDate'] == E, '時刻のある札・何日も続く札の写しが変わっています'
    for x in put.values():
        assert set(x.keys()) <= {'id', 'date', 'endDate', 'time', 'end', 'ja', 'en', 'cre'}, '余計な欄を送っています：' + str(x.keys())
    assert not s.errs, '画面の中で誤り：' + str(s.errs[:3])
    await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
