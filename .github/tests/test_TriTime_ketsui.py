# -*- coding: utf-8 -*-
"""野木画面「さあ、やるぞ（決意と続けた記録）」の引き出し（2026-12-16-01・宏史さんの追加の決定 09:07）の試験
・ふだんは閉じている。開くと、今週入れた件数と続いている日数を、実際の記録（予定を入れた日の記録 made）から数えて出す。4週間の印を並べる
・手で作った札・やることを入れると、その日の記録が増える。札を消しても記録は消えない
・決意を残すと、日付付きで own:ngketsui に入る（購読へ写す予定の一覧には入らない）
・新しい決意を残すと、前の決意と、そのときに続いた日数を並べて見せる。責める文言・赤字は使わない"""
import sys, os, json, datetime
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS

T = datetime.date.today()
Y1, Y2 = (T - datetime.timedelta(days=1)).isoformat(), (T - datetime.timedelta(days=2)).isoformat()
MON = T - datetime.timedelta(days=T.weekday())
OLD = sum(1 for d in (Y1, Y2) if d >= MON.isoformat())   # 昨日・おとといのうち今週に入る数
# 昨日・おとといに予定を入れた記録（made：札のIDと入れた日。札そのものは消してある想定）を最初から持たせる
SEED = ("if(!localStorage.getItem('kt_seeded')){localStorage.setItem('kt_seeded','1');"
        "localStorage.setItem('tritime_mgmt', JSON.stringify([{id:'own:ngplan', items:[], made:{old1:'%s', old2:'%s'}, upd:1}]));}" % (Y1, Y2))
INIT = (SEED + "localStorage.setItem('tritime_device', JSON.stringify({share:true, me:''}));"
        "localStorage.setItem('tritime_mkey','TESTKEY');localStorage.setItem('tritime_dept','office');"
        "sessionStorage.setItem('tritime_okey','TESTKEY');window.confirm=function(){return true;};")
BAD = ['サボ', 'ダメ', '失敗', '警告', '途切れ', 'できませんでした', '三日坊主', '怠']

async def test(p):
    puts = []
    s = Screen(); pg = await s.open(p, 'TriTime.html', w=1300)
    async def gate(route):
        b = json.loads(route.request.post_data or '{}'); q = b.get('payload') or {}
        if b.get('task') == 'tritime_cal' and q.get('op') == 'put': puts.append(q)
        await route.fulfill(status=200, content_type='application/json', body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': [], 'token': 'T' * 43}))
    await pg.route('**/api/gate*', gate)
    await pg.add_init_script(INIT); await pg.reload(); await pg.wait_for_timeout(2500)
    if await pg.is_visible('#ogGo'):
        await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
    await pg.wait_for_selector('#my_list', state='visible', timeout=15000)
    await pg.evaluate("['np_new','td_new'].forEach(function(i){ document.getElementById(i).open = true; })")   # 2026-12-30-17：ふだんはたたんである
    assert not await pg.evaluate("document.getElementById('kt_box').open"), '引き出しが最初から開いています'
    # 札を2枚（手入力）と、やることを1件入れる
    for n in ['札その一', '札その二']:
        await pg.fill('#np_title', n); await pg.fill('#np_date', T.isoformat()); await pg.click('#np_save'); await pg.wait_for_timeout(200)
    await pg.fill('#td_text', 'やることその一'); await pg.click('#td_save'); await pg.wait_for_timeout(200)
    await pg.click('#kt_box summary'); await pg.wait_for_timeout(300)
    t = await pg.inner_text('#kt_streak')
    assert ('今週は%d件入れました' % (3 + OLD)) in t and '3日続いています' in t, '件数・続いた日数が記録と合いません：' + t
    assert await pg.evaluate("document.querySelectorAll('#kt_streak .ktDots span.on').length") == 3, '4週間の印が記録と合いません'
    await pg.fill('#kt_text', '毎朝、その日の予定を声で入れる'); await pg.click('#kt_save'); await pg.wait_for_timeout(300)
    assert await pg.inner_text('#kt_cmp') == '', '最初の決意なのに前の決意が出ています'
    # 札を1枚消しても記録は残る
    await pg.evaluate("document.querySelector('[data-npday=\"%s\"] .npEd').click()" % T.isoformat()); await pg.wait_for_timeout(200)
    await pg.click('#np_del'); await pg.wait_for_timeout(300)
    await pg.click('#kt_box summary'); await pg.click('#kt_box summary'); await pg.wait_for_timeout(300)
    assert ('今週は%d件入れました' % (3 + OLD)) in await pg.inner_text('#kt_streak'), '札を消すと記録が減ります'
    await pg.fill('#kt_text', '今年は営業の予定を全部入れる'); await pg.click('#kt_save'); await pg.wait_for_timeout(300)
    cmp = await pg.inner_text('#kt_cmp')
    assert '毎朝、その日の予定を声で入れる' in cmp and '1日' in cmp and '今年は営業の予定を全部入れる' in cmp, '前の決意と続いた日数が並びません：' + cmp
    lst = await pg.inner_text('#kt_list')
    assert lst.index('今年は営業') < lst.index('毎朝、その日'), 'これまでの決意が新しい順に並びません'
    txt = await pg.inner_text('#kt_box')
    for w in BAD:
        assert w not in txt, '責める言葉があります：' + w
    reds = await pg.evaluate("[].filter.call(document.querySelectorAll('#kt_box *'), function(e){ var c = getComputedStyle(e).color.match(/\\d+/g).map(Number); return c[0] > 150 && c[1] < 90 && c[2] < 90; }).length")
    assert reds == 0, '赤字があります'
    k = await pg.evaluate("(JSON.parse(localStorage.getItem('tritime_mgmt')||'[]').filter(function(x){return x.id==='own:ngketsui';})[0]||{}).list")
    assert k and len(k) == 2 and k[0]['at'] == T.isoformat(), '決意が own:ngketsui に日付付きで入りません：' + str(k)
    assert '今年は営業' not in json.dumps(puts, ensure_ascii=False), '決意が購読へ写されています'
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        el = await pg.query_selector('#kt_box'); await el.scroll_into_view_if_needed(); await el.screenshot(path=os.path.join(SHOTS, 'TriTime_ketsui.png'))
    assert not s.errs, '画面の中で誤り：' + str(s.errs[:3])
    await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
