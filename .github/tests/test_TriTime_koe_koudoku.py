# -*- coding: utf-8 -*-
"""野木画面：声で入れた予定の取り込みと、iPhoneの購読（2026-12-16-01・宏史さんの決定 2026-12-16 09:01／追加の指示 09:06）の試験
・中継に届いた声の予定を、野木の予定（own:ngplan の items）へ取り込み、手で作った札と同じカレンダーの並びに出す
・手入力の画面（札を作る：np_new・np_title・np_date・np_appo・np_save）は残り、これまでどおり札が作れる
・予定の写し（op put）に、手で作った札・やること・声の予定が載る。載せる欄は予定名・時刻だけ（目的のほかの中身・メモ・行き先は載せない）。取り込んだ声の予定は took で返す
・声の画面で取り消された予定（del:1）は、野木の予定から外す
・「iPhoneで購読する」で二次元コードと webcal のアドレスが出る。アドレスの鍵は中継から受け取る（画面に埋め込まない）。作り直すと新しい鍵に替わる
・「iPhoneのカレンダーに入れる」（.ics）の知らせの文は英語（In 1 hour: / In 30 minutes:）"""
import sys, os, json, datetime
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS, ROOT

D = (datetime.date.today() + datetime.timedelta(days=2)).isoformat()
INIT = ("localStorage.setItem('tritime_device', JSON.stringify({share:true, me:''}));"
        "localStorage.setItem('tritime_mkey','TESTKEY');localStorage.setItem('tritime_dept','office');"
        "sessionStorage.setItem('tritime_okey','TESTKEY');window.confirm=function(){return true;};")
VOICE = {'id': 'vcabcdefgh2345', 'date': D, 'time': '09:30', 'end': '', 'ja': '声の打ち合わせ', 'en': 'Voice meeting', 'cre': 1}

async def test(p):
    st = {'inbox': [VOICE], 'puts': [], 'tok': 'T' * 43}
    s = Screen(); pg = await s.open(p, 'TriTime.html', w=1300)
    async def gate(route):
        b = json.loads(route.request.post_data or '{}'); t = b.get('task'); q = b.get('payload') or {}
        body = {'portal': True, 'ok': True, 'items': [], 'records': []}
        if t == 'tritime_cal':
            op = q.get('op')
            if op == 'inbox':
                body = {'ok': True, 'items': st['inbox']}
                if not st.get('keep'): st['inbox'] = []   # 取り消しの知らせは、取り込んだと返すまで中継に残る（本物と同じ）
            elif op == 'put': st['puts'].append(q); body = {'ok': True}
            elif op == 'key': body = {'ok': True, 'token': st['tok'], 'seen': st.get('seen', 0)}
            elif op == 'rotate': st['tok'] = 'R' * 43; body = {'ok': True, 'token': st['tok']}
        await route.fulfill(status=200, content_type='application/json', body=json.dumps(body))
    await pg.route('**/api/gate*', gate)
    await pg.clock.install()   # 開いている間の1分ごとの取り込みを、試験では時計を進めて起こす
    await pg.add_init_script(INIT); await pg.reload(); await pg.wait_for_timeout(2500)
    if await pg.is_visible('#ogGo'):   # 認証コードの入口が出たとき（読み込みの早さによる）は通す
        await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
    await pg.wait_for_selector('#my_list', state='visible', timeout=15000)
    await pg.evaluate("['np_new','td_new'].forEach(function(i){ document.getElementById(i).open = true; })")   # 2026-12-30-17：ふだんはたたんである
    assert await pg.evaluate("document.body.classList.contains('ngMode')"), '野木画面が開いていません'
    # 手入力の画面が残っている
    for sel in ['#np_new', '#np_title', '#np_date', '#np_appo', '#np_save', '#td_new', '#td_save']:
        assert await pg.query_selector(sel), '手入力の欄が消えています：' + sel
    day = '[data-npday="%s"]' % D
    sel = day.replace('"', '\\"')
    # 開いた直後は、共有が一度済んでから取り込む（空の予定で上書きしないため）
    await pg.wait_for_function("(document.querySelector('%s')||{}).textContent && document.querySelector('%s').textContent.indexOf('声の打ち合わせ') >= 0" % (sel, sel), timeout=30000)
    t = await pg.inner_text(day)
    assert '09:30 声の打ち合わせ' in t, '声の予定が野木の予定に入りません：' + t
    # 手で札を作る（これまでどおり）
    await pg.fill('#np_title', '手で作った札'); await pg.fill('#np_date', D); await pg.fill('#np_appo', '14:00')
    await pg.fill('#np_memo', '外へ出さないメモ'); await pg.click('#np_save'); await pg.wait_for_timeout(300)
    t = await pg.inner_text(day)
    assert '14:00' in t and '手で作った札' in t and '09:30 声の打ち合わせ' in t, '手で作った札と声の予定が同じ並びに出ません：' + t
    assert t.index('09:30') < t.index('14:00'), '時刻の順に並びません'
    # やること（開始の時刻あり）
    await pg.fill('#td_text', '時刻のあるやること'); await pg.fill('#td_date', D); await pg.fill('#td_time', '16:00')
    await pg.click('#td_dur input[value=s]'); await pg.click('#td_save'); await pg.wait_for_timeout(2500)
    put = st['puts'][-1]
    ids = {x['id']: x for x in put['items']}
    assert VOICE['id'] in ids, '声の予定が購読に載りません'
    man = [x for x in put['items'] if x['ja'].endswith('手で作った札')]
    assert man and man[0]['time'] == '14:00' and man[0]['date'] == D, '手で作った札が購読に載りません：' + json.dumps(put['items'], ensure_ascii=False)
    todo = [x for x in put['items'] if x['ja'] == '時刻のあるやること']
    assert todo and todo[0]['end'] == '17:00', 'やることが購読に載りません'
    for x in put['items']:
        assert set(x.keys()) <= {'id', 'date', 'time', 'end', 'ja', 'en', 'cre'}, '余計な欄を送っています：' + str(x.keys())
    assert '外へ出さないメモ' not in json.dumps(put, ensure_ascii=False), 'メモを中継へ送っています'
    assert VOICE['id'] in sum([q.get('took', []) for q in st['puts']], []), '取り込んだ声の予定を took で返していません'
    # 購読
    await pg.click('#np_sub'); await pg.wait_for_timeout(500)
    href = await pg.get_attribute('#np_subLink', 'href')
    assert href == 'webcal://trisight-relay.vercel.app/api/gate?cal=' + 'T' * 43, '購読のアドレスが違います：' + str(href)
    assert await pg.query_selector('#np_subQR svg'), '二次元コードが出ません'
    src = open(os.path.join(ROOT, 'TriTime.html'), encoding='utf-8').read()
    assert 'T' * 43 not in src and '?cal=' not in src.replace("'?cal='", ''), '購読の鍵が画面に埋め込まれています'
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        el = await pg.query_selector('#np_subBox'); await el.scroll_into_view_if_needed(); await el.screenshot(path=os.path.join(SHOTS, 'TriTime_koudoku.png'))
        el = await pg.query_selector(day); await el.screenshot(path=os.path.join(SHOTS, 'TriTime_koe_te_narabi.png'))
    # 2026-12-16-04：iPhoneが一度読みに来ていれば、二次元コードの代わりに「登録は済んでいます」を出す。別のiPhone用にコードも出せる
    st['seen'] = 1765875600000
    await pg.click('#np_sub'); await pg.wait_for_timeout(300); await pg.click('#np_sub'); await pg.wait_for_timeout(500)
    assert await pg.is_visible('#np_subDone') and not await pg.is_visible('#np_subQR'), '登録済みなのに二次元コードが出ます'
    assert '購読の登録は済んでいます' in await pg.inner_text('#np_subDone'), '登録済みの知らせが出ません'
    if SHOTS:
        el = await pg.query_selector('#np_subBox'); await el.screenshot(path=os.path.join(SHOTS, 'TriTime_koudoku_sumi.png'))
    await pg.click('#np_subAgain'); await pg.wait_for_timeout(300)
    assert await pg.is_visible('#np_subQR'), '「二次元コードを出す」を押してもコードが出ません'
    await pg.click('#np_subRot'); await pg.wait_for_timeout(500)
    assert (await pg.get_attribute('#np_subLink', 'href')).endswith('R' * 43), '作り直しても新しい鍵に替わりません'
    # .ics の知らせは英語
    if not await pg.evaluate("document.getElementById('np_month').textContent.indexOf('%d月') >= 0" % int(D[5:7])):
        await pg.click('#np_next'); await pg.wait_for_timeout(300)
    async with pg.expect_download() as dl:
        await pg.click('#np_shIcs')
    ics = open(await (await dl.value).path(), encoding='utf-8').read()
    assert 'In 1 hour: ' in ics and 'In 30 minutes: ' in ics and '1時間後：' not in ics and '30分後：' not in ics, '.ics の知らせが英語になっていません'
    # 声の画面で取り消された予定を外す
    st['inbox'] = [{'id': VOICE['id'], 'del': 1}]; st['keep'] = True
    await pg.clock.fast_forward('01:05'); await pg.wait_for_timeout(1500)   # 開いている間は1分ごとに取りに行く
    t = await pg.inner_text(day)
    assert '声の打ち合わせ' not in t and '手で作った札' in t, '取り消した声の予定が残っています：' + t
    assert not s.errs, '画面の中で誤り：' + str(s.errs[:3])
    await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
