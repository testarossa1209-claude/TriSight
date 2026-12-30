# -*- coding: utf-8 -*-
"""野木画面の「私の1日」（2026-12-30-17・宏史さんの指摘 13:20）
① 開くといちばん上に今日が出る。予定がない日も出る。前の日・次の日に送れる
② 1行で入れると、その日に入り、その日が出る。日を書かなければ、出している日に入る。直後に「取り消す」が効く
③ 日や時刻がはっきりしないとき・つながらないときは入れず、言葉を残す
④ 細かい欄（やること・札）はたたんである。「直す」で開く
⑤ ふつうの画面の「1日の予定と地図」は、日付を変えると表が動く（やることの日付の欄と名前が重なっていた）。経営企画事務職では「私の1日を開く」が出る"""
import sys, os, json, datetime
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS
T = datetime.date.today(); A = (T + datetime.timedelta(days=6)).isoformat()
INIT = ("localStorage.setItem('tritime_device', JSON.stringify({share:true, me:''}));"
        "localStorage.setItem('tritime_mkey','TESTKEY');localStorage.setItem('tritime_dept','office');"
        "sessionStorage.setItem('tritime_okey','TESTKEY');")

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriTime.html', w=1300, h=850); ans = {}; sent = []
    async def ai(route):
        sent.append(route.request.post_data)
        if ans.get('ng'): await route.fulfill(status=500, body='{}'); return
        await route.fulfill(status=200, content_type='application/json', body=json.dumps({'content': [{'type': 'text', 'text': json.dumps(ans['o'], ensure_ascii=False)}]}))
    await pg.route('**/api/anthropic*', ai)
    await pg.add_init_script(INIT); await pg.reload(); await pg.wait_for_selector('#my_list', state='visible', timeout=15000)
    async def ireru(t): await pg.fill('#my_text', t); await pg.click('#my_go'); await pg.wait_for_function("() => !/入れています/.test(document.getElementById('my_msg').innerText)", timeout=8000)
    # ①
    await pg.wait_for_timeout(1200)
    assert '今日' in await pg.inner_text('#my_date') and 'まだありません' in await pg.inner_text('#my_list'), '予定がない日が出ません'
    assert await pg.evaluate("(function(r){ return r.top >= 0 && r.bottom < 850; })(document.getElementById('my_box').getBoundingClientRect())"), '最初の画面に収まっていません'
    assert not await pg.evaluate("document.getElementById('np_new').open || document.getElementById('td_new').open"), '細かい欄が開いています'
    await pg.click('#my_next'); assert await pg.input_value('#my_pick') == (T + datetime.timedelta(days=1)).isoformat(); await pg.click('#my_today')
    # ②
    ans['o'] = {'date': A, 'end_date': '', 'time': '14:00', 'end': '', 'title': '今井タクシーと打ち合わせ', 'kind': 'go', 'place': '', 'shurui': '打ち合わせ', 'fumei': False}
    await ireru('6日後の14時 今井タクシーと打ち合わせ')
    assert await pg.input_value('#my_pick') == A and '14:00' in await pg.inner_text('#my_list') and '今井タクシーと打ち合わせ' in await pg.inner_text('#my_list'), await pg.inner_text('#my_list')
    assert await pg.inner_text('#my_list .mySh >> nth=0') == '打ち合わせ' and '訪問' not in await pg.inner_text('#cardNgPlan'), '用件の種類が出ないか、「訪問」と書いてあります'
    assert '今井タクシー' in await pg.inner_text('[data-npday="%s"]' % A) and await pg.input_value('#my_text') == '', '月の表に出ません'
    ans['o'] = {'date': T.isoformat(), 'time': '', 'title': '年賀状の確認', 'kind': ''}   # 日が書かれていないのに、AIが今日を入れて返したとき（12-30 13:55 の指摘）
    assert '%d月%d日' % (int(A[5:7]), int(A[8:])) in await pg.inner_text('#my_saki'), '入れる先の日が出ていません'
    # 日を選び、時刻を選んで、用件だけ書く（12-30 14:36・14:39 の指摘）。AIは使わない
    n = len(sent); assert '月' not in await pg.get_attribute('#my_text', 'placeholder'), '入力例に日付を書かせています'
    assert await pg.is_disabled('#my_t2'); await pg.select_option('#my_t1', '10:30'); assert await pg.input_value('#my_t2') == '11:30', '終わりが1時間後になりません'; await pg.select_option('#my_t2', '12:00'); await ireru('渋谷さんと面談')
    t = await pg.inner_text('#my_list'); assert '10:30〜12:00' in t and '渋谷さんと面談' in t and len(sent) == n and await pg.input_value('#my_pick') == A and await pg.input_value('#my_t1') == '', t
    # 重なり（12-30 14:40 の要望）：予定のある時刻に印が出て、重なるときは入れる前に知らせる
    assert '予定あり' in await pg.inner_text('#my_t1 option[value="11:30"]') and '予定あり' not in await pg.inner_text('#my_t1 option[value="12:00"]'), '予定のある時刻の印が違います'
    await pg.select_option('#my_t1', '11:30'); await pg.fill('#my_text', '役員会'); await pg.click('#my_go'); await pg.wait_for_timeout(200)
    t = await pg.inner_text('#my_msg'); assert 'まだ入れていません' in t and '10:30〜12:00 渋谷さんと面談' in t and '役員会' not in await pg.inner_text('#my_list'), t
    if SHOTS: await pg.evaluate("window.scrollTo(0, document.getElementById('cardNgPlan').getBoundingClientRect().top + scrollY - 60)"); await pg.wait_for_timeout(400); await pg.screenshot(path=os.path.join(SHOTS, 'watashi_6.png'))
    await pg.click('#my_msg button:has-text("重なったまま入れる")'); assert '役員会' in await pg.inner_text('#my_list'); await pg.click('#my_msg button:has-text("取り消す")')
    await pg.select_option('#my_t1', '12:00'); await ireru('昼の会議'); assert '昼の会議' in await pg.inner_text('#my_list'), '続きの時刻なのに重なりと言っています'; await pg.click('#my_msg button:has-text("取り消す")')
    assert await pg.evaluate("['今井タクシーと打合せ','役員会','トライゲイトの商談','介護セミナー','大阪出張','年賀状'].map(ttMyShurui)") == ['打ち合わせ', '会議', '営業', '研修・セミナー', '出張', '']
    await ireru('12時 会議'); assert len(sent) == n + 1, '用件に時刻を書いたときに、AIへ聞いていません'; await pg.click('#my_msg button:has-text("取り消す")')
    await ireru('年賀状の確認'); t = await pg.inner_text('#my_list'); assert '年賀状の確認' in t and '時刻なし' in t and await pg.input_value('#my_pick') == A, t
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True); await pg.evaluate("window.scrollTo(0, document.getElementById('cardNgPlan').getBoundingClientRect().top + scrollY - 20)"); await pg.wait_for_timeout(500); await pg.screenshot(path=os.path.join(SHOTS, 'watashi_1.png'))
    await pg.click('#my_msg button:has-text("取り消す")'); assert '年賀状' not in await pg.inner_text('#my_list'), '取り消せません'
    got = await pg.evaluate("['金曜 渋谷さん来社','木曜9時 Zoom','来週火曜の3時に市役所','水曜 会議','今週の日曜','再来週の月曜 会議','1月5日火曜 会議','毎週月曜 朝礼'].map(function(t){ return ttMyYoubi(t, '2026-12-30'); })")
    assert got == ['2027-01-01', '2026-12-31', '2027-01-05', '2026-12-30', '2027-01-03', '2027-01-11', '', ''], '曜日の日付が違います：' + str(got)
    hi = await pg.evaluate("['年賀状の確認','14時 会議','日報を書く','3時から面談','明日 会議','１月５日 会議','1/8 会議','金曜 会議','来週の会議','十日 会議'].map(ttMyHi)")
    assert hi == [False, False, False, False, True, True, True, True, True, True], '日が書かれているかの見分けが違います：' + str(hi)
    # ⑦ 予定ごとに内容を書ける。やることは別の枠にたたみ、済みの印を付けられる。重なりの相手にしない（12-30 14:43）
    await pg.click('[data-mynk] >> nth=0'); await pg.fill('.myNai', '議題：来年度の予算\n持ち物：見積書'); await pg.click('[data-mynk] >> nth=0'); await pg.wait_for_timeout(200)
    assert await pg.inner_text('[data-mynk] >> nth=0') == '内容を見る' and '議題' not in await pg.inner_text('#my_list'), '内容が出たままです'
    hs = await pg.evaluate("[...document.querySelectorAll('#my_list > .myRow')].map(e => e.getBoundingClientRect().height)"); assert max(hs) <= 48, '1件が1行に収まっていません（表が間延びします・14:43 の指摘）：' + str(hs)
    await pg.evaluate("document.getElementById('td_new').open = true"); await pg.fill('#td_text', '年末の書類'); await pg.fill('#td_date', A); await pg.fill('#td_time', '16:00'); await pg.click('#td_save'); await pg.wait_for_timeout(300)
    assert '年末の書類' not in await pg.evaluate("[...document.querySelectorAll('#my_list > .myRow')].map(e => e.textContent).join()") and 'やること（あと 1 件）' in await pg.inner_text('.myTd summary'), 'やることが予定に混ざっています'
    assert '予定あり' not in await pg.inner_text('#my_t1 option[value="16:00"]'), 'やることを重なりの相手にしています'
    assert await pg.evaluate("document.querySelector('[data-npday=\"%s\"] .npCard.todo').getBoundingClientRect().height" % A) <= 24, 'カレンダーのやることが1行に収まっていません'
    await pg.click('.myTd summary'); await pg.click('[data-mydone]'); await pg.wait_for_timeout(200); assert 'すべて済み' in await pg.inner_text('.myTd summary') and await pg.is_visible('[data-mydone]')
    if SHOTS: await pg.evaluate("window.scrollTo(0, document.getElementById('cardNgPlan').getBoundingClientRect().top + scrollY - 60)"); await pg.wait_for_timeout(400); await pg.screenshot(path=os.path.join(SHOTS, 'watashi_7.png'))
    await pg.reload(); await pg.wait_for_selector('#my_list', state='visible', timeout=15000); await pg.fill('#my_pick', A); await pg.dispatch_event('#my_pick', 'change'); await pg.click('[data-mynk] >> nth=0'); assert await pg.input_value('.myNai') == '議題：来年度の予算\n持ち物：見積書', '開き直すと内容が消えます'
    if SHOTS: await pg.wait_for_timeout(300); await pg.screenshot(path=os.path.join(SHOTS, 'watashi_8.png'))
    await pg.click('[data-mynk] >> nth=0')
    # ③
    ans['o'] = {'title': '会議', 'fumei': True}; await ireru('そのうち10時 会議'); assert 'はっきりしません' in await pg.inner_text('#my_msg') and await pg.input_value('#my_text') == 'そのうち10時 会議'
    ans['ng'] = 1; await ireru('17時 会議'); assert '入れられませんでした' in await pg.inner_text('#my_msg') and await pg.input_value('#my_text') == '17時 会議'
    assert '会議' not in await pg.inner_text('#my_list')
    # ④
    await pg.click('[data-myed]'); await pg.wait_for_timeout(300); assert await pg.input_value('#np_title') == '渋谷さんと面談' and await pg.is_visible('#np_title')
    await pg.set_viewport_size({'width': 390, 'height': 780}); await pg.wait_for_timeout(300)
    assert await pg.evaluate("[...document.querySelectorAll('#my_box *')].every(e => { const r = e.getBoundingClientRect(); return !r.width || r.right <= 391; })"), 'iPhoneの幅ではみ出しています'
    if SHOTS: await pg.evaluate("document.getElementById('my_box').scrollIntoView()"); await pg.screenshot(path=os.path.join(SHOTS, 'watashi_2.png'))
    assert not s.errs, '画面の中で誤り：' + str(s.errs[:3])
    await s.close()
    # ⑤
    s = Screen(); pg = await s.open(p, 'TriTime.html', w=1300, h=850)
    assert await pg.evaluate("[...document.querySelectorAll('[id=tdy_date],[id=td_date]')].length") == 2
    await pg.evaluate("localStorage.setItem('tritime_dept','office'); localStorage.setItem('tritime_staff', JSON.stringify([{id:'n1', name:'野木　宏史', emp:'常勤', job:'代表社員', dept:'経営企画事務職', mgr:true, upd:Date.now()}])); localStorage.setItem('tritime_device', JSON.stringify({share:true, me:'n1'}))")
    await pg.reload(); await pg.wait_for_timeout(2000)
    assert await pg.input_value('#tdy_date') == T.isoformat(), '1日の予定の日付が空です'
    await pg.fill('#tdy_date', A); await pg.dispatch_event('#tdy_date', 'change'); await pg.wait_for_timeout(300)
    assert '%d月%d日' % (int(A[5:7]), int(A[8:])) in await pg.evaluate("document.getElementById('td_list').textContent + document.getElementById('td_week').textContent"), '日付を変えても表が動きません'
    await pg.evaluate("localStorage.setItem('tritime_zreg','1')"); await pg.reload(); await pg.wait_for_timeout(2000)
    if SHOTS: await pg.evaluate("document.getElementById('cardToday').scrollIntoView()"); await pg.screenshot(path=os.path.join(SHOTS, 'watashi_3.png'))
    t = await pg.inner_text('#cardToday'); assert await pg.is_visible('#my_open') and '私の予定' in t and '訪問' not in t, '宏史さんの画面に「訪問」が出ています：' + t
    # ⑥ 宏史さんの端末では「ご要望」「使い方」を出さず、自分の予定のページでは「対照表」「2名体制」も出さない（12-30 14:17）
    TAB = "['rqTab','kpTab','nmTab','mnTab'].filter(function(i){ return document.getElementById(i).offsetParent; })"
    assert await pg.evaluate(TAB) == [], 'ふつうの画面のつまみが違います：' + str(await pg.evaluate(TAB))
    if SHOTS: await pg.evaluate("window.scrollTo(0,0)"); await pg.wait_for_timeout(300); await pg.screenshot(path=os.path.join(SHOTS, 'watashi_4.png'))
    await pg.click('#deptBar button:has-text("訪問看護部")'); await pg.wait_for_timeout(600)
    assert await pg.evaluate(TAB) == ['kpTab', 'nmTab'], '訪問看護部を選んだときのつまみが違います：' + str(await pg.evaluate(TAB))
    await pg.click('#deptBar button:has-text("経営企画")'); await pg.evaluate("localStorage.setItem('tritime_mkey','TESTKEY'); sessionStorage.setItem('tritime_okey','TESTKEY')"); await pg.reload(); await pg.wait_for_selector('#my_list', state='visible', timeout=15000)
    assert await pg.evaluate(TAB) == [], '野木画面のつまみが違います：' + str(await pg.evaluate(TAB))
    if SHOTS: await pg.wait_for_timeout(800); await pg.screenshot(path=os.path.join(SHOTS, 'watashi_5.png'))
    await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
