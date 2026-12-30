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
    assert await pg.inner_text('#my_list .mySh') == '打ち合わせ' and '訪問' not in await pg.inner_text('#cardNgPlan'), '用件の種類が出ないか、「訪問」と書いてあります'
    assert '今井タクシー' in await pg.inner_text('[data-npday="%s"]' % A) and await pg.input_value('#my_text') == '', '月の表に出ません'
    ans['o'] = {'date': T.isoformat(), 'time': '', 'title': '年賀状の確認', 'kind': ''}   # 日が書かれていないのに、AIが今日を入れて返したとき（12-30 13:55 の指摘）
    assert await pg.inner_text('#my_go') == '%d月%d日に入れる' % (int(A[5:7]), int(A[8:])), '入れる先の日がボタンに出ていません'
    await ireru('年賀状の確認'); t = await pg.inner_text('#my_list'); assert '年賀状の確認' in t and '時刻なし' in t and await pg.input_value('#my_pick') == A, t
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True); await pg.evaluate("window.scrollTo(0, document.getElementById('cardNgPlan').getBoundingClientRect().top + scrollY - 20)"); await pg.wait_for_timeout(500); await pg.screenshot(path=os.path.join(SHOTS, 'watashi_1.png'))
    await pg.click('#my_msg button:has-text("取り消す")'); assert '年賀状' not in await pg.inner_text('#my_list'), '取り消せません'
    got = await pg.evaluate("['金曜 渋谷さん来社','木曜9時 Zoom','来週火曜の3時に市役所','水曜 会議','今週の日曜','再来週の月曜 会議','1月5日火曜 会議','毎週月曜 朝礼'].map(function(t){ return ttMyYoubi(t, '2026-12-30'); })")
    assert got == ['2027-01-01', '2026-12-31', '2027-01-05', '2026-12-30', '2027-01-03', '2027-01-11', '', ''], '曜日の日付が違います：' + str(got)
    hi = await pg.evaluate("['年賀状の確認','14時 会議','日報を書く','3時から面談','明日 会議','１月５日 会議','1/8 会議','金曜 会議','来週の会議','十日 会議'].map(ttMyHi)")
    assert hi == [False, False, False, False, True, True, True, True, True, True], '日が書かれているかの見分けが違います：' + str(hi)
    # ③
    ans['o'] = {'title': '会議', 'fumei': True}; await ireru('そのうち会議'); assert 'はっきりしません' in await pg.inner_text('#my_msg') and await pg.input_value('#my_text') == 'そのうち会議'
    ans['ng'] = 1; await ireru('会議'); assert '入れられませんでした' in await pg.inner_text('#my_msg') and await pg.input_value('#my_text') == '会議'
    assert '会議' not in await pg.inner_text('#my_list')
    # ④
    await pg.click('[data-myed]'); await pg.wait_for_timeout(300); assert await pg.input_value('#np_title') == '今井タクシーと打ち合わせ' and await pg.is_visible('#np_title')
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
    # ⑥ 宏史さんの端末では「ご要望」を出さず、自分の予定のページでは「対照表」「2名体制」も出さない（12-30 14:17）
    TAB = "['rqTab','kpTab','nmTab','mnTab'].filter(function(i){ return document.getElementById(i).offsetParent; })"
    assert await pg.evaluate(TAB) == ['mnTab'], 'ふつうの画面のつまみが違います：' + str(await pg.evaluate(TAB))
    if SHOTS: await pg.evaluate("window.scrollTo(0,0)"); await pg.wait_for_timeout(300); await pg.screenshot(path=os.path.join(SHOTS, 'watashi_4.png'))
    await pg.click('#deptBar button:has-text("訪問看護部")'); await pg.wait_for_timeout(600)
    assert await pg.evaluate(TAB) == ['kpTab', 'nmTab', 'mnTab'], '訪問看護部を選んだときのつまみが違います：' + str(await pg.evaluate(TAB))
    await pg.click('#deptBar button:has-text("経営企画")'); await pg.evaluate("localStorage.setItem('tritime_mkey','TESTKEY'); sessionStorage.setItem('tritime_okey','TESTKEY')"); await pg.reload(); await pg.wait_for_selector('#my_list', state='visible', timeout=15000)
    assert await pg.evaluate(TAB) == ['mnTab'], '野木画面のつまみが違います：' + str(await pg.evaluate(TAB))
    if SHOTS: await pg.wait_for_timeout(800); await pg.screenshot(path=os.path.join(SHOTS, 'watashi_5.png'))
    await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
