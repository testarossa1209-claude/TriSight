# -*- coding: utf-8 -*-
"""つかさが、頼まれて画面を動かす（2026-12-30-24・宏史さんの指摘 14:56「自分でボタンを押さなければ予定表が出ないのであれば、なんのための音声装置なんですか」）
① 「一か月の予定をカレンダー方式で表示して」「１週間の予定を見せて」で、AIを待たずにすぐ画面が出る
② ほかの言い方は、AIの答えの中の操作で動く。操作の印は、画面にも声にも出ない。無い操作・無いタブは、できないと言う
③ 予定を入れるよう頼むと、入る。AIには予定の題名と時刻だけを渡し、内容は渡さない
④ 野木画面を閉じていても、頼めば開きに行く。野木画面を開けない端末（職員）には、宏史さんの予定の操作を渡さない"""
import sys, os, json, datetime
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS
T = datetime.date.today(); A = (T + datetime.timedelta(days=2)).isoformat()
BASE = ("localStorage.setItem('tritime_staff', JSON.stringify([{id:'n1', name:'野木　宏史', emp:'常勤', job:'代表社員', dept:'経営企画事務職', mgr:true, upd:Date.now()},{id:'k1', name:'試験 花子', emp:'常勤', job:'看護師（正看）', dept:'訪問看護部', upd:Date.now()}]));")
ZEUS = BASE + "localStorage.setItem('tritime_zreg','1');localStorage.setItem('tritime_device', JSON.stringify({share:true, me:'n1'}));localStorage.setItem('tritime_mkey','TESTKEY');localStorage.setItem('tritime_dept','office');sessionStorage.setItem('tritime_okey','TESTKEY');"
FAKE = """() => { window.__ai = []; window.__kotae = ''; window.TriVoice = Object.assign(window.TriVoice || {}, { listen: function(){}, stopListen: function(){} });
  window.TriSecretaries = Object.assign(window.TriSecretaries || {}, { ask: function(k, h, o){ window.__ai.push(o.extra); return Promise.resolve(window.__kotae); } }); TriBanso.setVoice(false); TriBanso.guide('試験の案内です。', null); }"""
SEEN = "s => { const r = document.querySelector(s).getBoundingClientRect(), t = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--tgH')) || 0; return r.height > 0 && r.top >= t - 2 && r.top < innerHeight * .75; }"

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriTime.html', w=1366, h=800)
    async def ai(route): await route.fulfill(status=200, content_type='application/json', body=json.dumps({'content': [{'type': 'text', 'text': json.dumps({'date': A, 'time': '14:00', 'end': '15:00', 'title': '今井タクシーと打ち合わせ', 'kind': 'go', 'shurui': '打ち合わせ', 'fumei': False}, ensure_ascii=False)}]}))
    await pg.route('**/api/anthropic*', ai)
    async def ran(sc): await pg.evaluate("localStorage.clear(); sessionStorage.clear(); localStorage.setItem('trisight_access_code','TEST'); localStorage.setItem('trisight_open_tritime','1');" + sc); await pg.reload(); await pg.wait_for_timeout(2500); await pg.evaluate(FAKE); await pg.click('#tgBansoKao'); await pg.wait_for_selector('#tgKiku')
    async def iu(t, k=''):
        await pg.evaluate("k => { window.__kotae = k; }", k); n = await pg.evaluate("document.querySelectorAll('#tgKikuLog p').length"); await pg.fill('#tgKiku input', t); await pg.click('#tgKiku [data-k=send]')
        await pg.wait_for_function("n => document.querySelectorAll('#tgKikuLog p').length >= n + 2", arg=n, timeout=8000); await pg.wait_for_timeout(700); return await pg.evaluate("[...document.querySelectorAll('#tgKikuLog p')].pop().textContent")
    # ①
    await ran(ZEUS); assert await pg.is_visible('#my_box'), '野木画面が開いていません'
    a = await iu('一か月の予定をカレンダー方式で表示してください'); assert '今月の予定を、カレンダーで出しました' in a and await pg.evaluate(SEEN, '#np_cal'), '1か月のカレンダーが出ません：' + a
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'sousa_1.png'))
    a = await iu('では１週間の予定をつかさに見せてください'); L = await pg.evaluate("[...document.querySelectorAll('.myWk .d')].map(e => e.textContent)")
    assert '今日から1週間の予定を出しました' in a and len(L) == 7 and L[0].startswith('%d月%d日' % (T.month, T.day)) and await pg.evaluate(SEEN, '#my_box'), '1週間の予定が出ません：' + a + str(L)
    a = await iu('来月の予定を見せて'); nx = (T.replace(day=1) + datetime.timedelta(days=32)); assert '%d年%d月' % (nx.year, nx.month) == await pg.inner_text('#np_month'), '来月が出ません'
    await iu('明日の予定は？見せて'); assert await pg.input_value('#my_pick') == (T + datetime.timedelta(days=1)).isoformat()
    assert await pg.evaluate("window.__ai.length") == 0, 'すぐ動かせる頼みで、AIを待っています'
    # ③
    a = await iu('%sの14時から15時まで、今井タクシーと打ち合わせを入れて' % A, 'はい、入れます。<<ireru|%s 14時から15時 今井タクシーと打ち合わせ>>' % A); await pg.wait_for_timeout(600)
    assert '<<' not in a and 'はい、入れます' in a and '14:00〜15:00' in await pg.inner_text('#my_list') and '今井タクシー' in await pg.inner_text('#my_list') and await pg.input_value('#my_pick') == A, a
    await pg.click('[data-mynk]'); await pg.fill('.myNai', '外に出さない内容'); await pg.click('[data-mynk]')
    # ②
    a = await iu('あさってから一週間をざっと眺めたい', 'かしこまりました。<<shuu|%s>>' % A); assert await pg.input_value('#my_pick') == A and len(await pg.query_selector_all('.myWk')) == 7 and '今井タクシー' in await pg.inner_text('#my_list'), a
    x = await pg.evaluate("window.__ai[window.__ai.length - 1]"); assert '今井タクシーと打ち合わせ' in x and '外に出さない内容' not in x and 'あなたは画面を動かせます' in x and 'tsuki' in x, 'AIに渡す文が違います'
    if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, 'sousa_2.png'))
    a = await iu('名簿を開いて', 'はい。<<hiraku|名簿・設定>>'); assert await pg.evaluate("document.querySelector('#tabs button.on').textContent.trim()") == '名簿・設定', a
    a = await iu('売上の表を開いて', 'はい。<<hiraku|売上の表>>'); assert '「売上の表」は、いまの画面にありません' in a, a
    # ④
    await ran(ZEUS.replace("sessionStorage.setItem('tritime_okey','TESTKEY');", '')); assert not await pg.is_visible('#my_box')
    await iu('1か月の予定を見せて'); await pg.wait_for_selector('#zeusGate', timeout=8000)
    await ran(BASE + "localStorage.setItem('tritime_device', JSON.stringify({share:false, me:'k1'}));localStorage.setItem('tritime_dept','nurse');"); a = await iu('1か月の予定を見せて', '1か月の表は、この画面にはありません。')
    x = await pg.evaluate("window.__ai[0]"); assert '宏史さん' not in x and 'hiraku' in x and 'この画面にはありません' in a, '職員の端末に、宏史さんの予定の操作を渡しています'
    a = await iu('今週の予定を見せて'); assert '今週の訪問の予定を、左に出しました' in a and await pg.evaluate("document.body.classList.contains('plOpen')"), a
    assert not s.errs, '画面の中で誤り：' + str(s.errs[:3])
    await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
