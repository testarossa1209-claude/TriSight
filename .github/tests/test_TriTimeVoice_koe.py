# -*- coding: utf-8 -*-
"""声で予定を入れる画面（TriTimeVoice.html・2026-12-16-01・宏史さんの決定 2026-12-16 09:01）の試験
AIは呼ばない：日時と件名に分けた答えは、試験の側から中継の答えとして渡す。
・開くとすぐ聞き取りを始める（聞き取りの部品が呼ばれる）。画面いっぱいの大きなボタンがある
・分けた答えを、日・時刻・件名・英訳で中継（task tritime_cal の add）へ入れる。保存ボタンは無い
・読み返しの文「12月17日 午前10時、田中さんと打ち合わせを入れました。今週は3件目です。」を画面に出す（あずさの声は中継の /api/tts）
・日時が読めない答え（ok:false・時刻なし）は保存せず「日時が聞き取れませんでした。もう一度お話しください」
・「取り消し」のボタンと、声の「取り消し」で、直前の1件を中継から消す
・「明日」「来週火曜」は端末の今日（日本時間）から作った日付の表で決める（表をAIへ渡す）
・宏史さんの登録端末でなければ使えない。認証コードは画面に埋め込まない"""
import sys, os, json, re
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS, ROOT

INIT = ("window.__VC_TODAY='2026-12-16';"
        "if(sessionStorage.getItem('nocode')){localStorage.removeItem('trisight_access_code');localStorage.removeItem('trisight_open_tritime_code');}"
        "Object.defineProperty(window,'TriVoice',{configurable:true,set:function(v){v.listen=function(o){window.__ln=(window.__ln||0)+1;window.__lo=o;};this.__tv=v;},get:function(){return this.__tv;}});")

async def setup(pg, state):
    async def gate(route):
        b = json.loads(route.request.post_data or '{}'); t = b.get('task'); p = b.get('payload') or {}
        if t == 'whoami':
            body = {'ok': True, 'dev': state['dev']}
        elif t == 'tritime_cal':
            state['cal'].append(p)
            body = {'ok': True, 'week': 3, 'item': p.get('item')} if p.get('op') == 'add' else {'ok': True}
        else:
            body = {'ok': True, 'portal': True}
        await route.fulfill(status=200, content_type='application/json', body=json.dumps(body))
    async def ai(route):
        state['prompts'].append(json.loads(route.request.post_data)['messages'][0]['content'])
        await route.fulfill(status=200, content_type='application/json', body=json.dumps({'content': [{'type': 'text', 'text': state['answer']}]}))
    async def tts(route):
        await route.fulfill(status=404, content_type='application/json', body='{}')
    await pg.route('**/api/gate*', gate); await pg.route('**/api/anthropic*', ai); await pg.route('**/api/tts*', tts)

async def test(p):
    state = {'dev': {'name': '野木アイフォン（声の予定）', 'kind': '利用'}, 'cal': [], 'prompts': [], 'answer': ''}
    s = Screen(); pg = await s.open(p, 'TriTimeVoice.html', w=390, h=844)
    await setup(pg, state); await pg.add_init_script(INIT); await pg.reload(); await pg.wait_for_timeout(1500)
    assert await pg.evaluate('window.__ln') == 1, '開いても聞き取りが始まりません'
    h = await pg.evaluate("document.getElementById('vc_big').getBoundingClientRect().height / innerHeight")
    assert h > 0.4, '大きなボタンが画面いっぱいになっていません：%.2f' % h
    src = open(os.path.join(ROOT, 'TriTimeVoice.html'), encoding='utf-8').read()
    assert not re.search(r'tri-[a-z]{1,3}-\d{4}', src) and 'x-trisight-code\':\'' not in src, '認証コードが画面に埋め込まれています'
    assert await pg.query_selector('button:has-text("保存")') is None, '保存ボタンがあります'
    # 1件入れる
    state['answer'] = '{"ok":true,"date":"2026-12-17","time":"10:00","end":"","title":"田中さんと打ち合わせ","title_en":"Meeting with Mr. Tanaka"}'
    await pg.evaluate("VC.handle('明日10時、田中さんと打ち合わせ')"); await pg.wait_for_timeout(600)
    pr = state['prompts'][-1]
    assert '【今日】2026-12-16' in pr and '2026-12-17（木）明日' in pr and '2026-12-22（火）［来週］' in pr, '日付の表が今日から作られていません'
    adds = [c for c in state['cal'] if c.get('op') == 'add']
    assert len(adds) == 1, '中継へ入れていません'
    it = adds[0]['item']
    assert it['date'] == '2026-12-17' and it['time'] == '10:00' and it['ja'] == '田中さんと打ち合わせ' and it['en'] == 'Meeting with Mr. Tanaka' and it['id'].startswith('vc'), '分け方が違います：' + str(it)
    say = await pg.inner_text('#vc_say')
    assert say == '12月17日 午前10時、田中さんと打ち合わせを入れました。今週は3件目です。', '読み返しの文が違います：' + say
    assert await pg.is_visible('#vc_undo'), '取り消しのボタンが出ません'
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'TriTimeVoice_yomikaeshi.png'))
    # 取り消し（ボタン）
    await pg.click('#vc_undo'); await pg.wait_for_timeout(500)
    dels = [c for c in state['cal'] if c.get('op') == 'del']
    assert len(dels) == 1 and dels[0]['id'] == it['id'], '直前の1件が取り消されません：' + str(dels)
    assert await pg.inner_text('#vc_say') == '田中さんと打ち合わせを取り消しました', '取り消しの読み返しが違います'
    # 日時が読めない
    n0 = len([c for c in state['cal'] if c.get('op') == 'add'])
    for ans in ['{"ok":false,"date":"","time":"","title":"田中さんと打ち合わせ"}', '{"ok":true,"date":"2026-12-17","time":"","title":"田中さん"}', '{"ok":true,"date":"2026-11-01","time":"10:00","title":"過去"}', 'わかりません']:
        state['answer'] = ans
        await pg.evaluate("VC.handle('そのうち田中さんと打ち合わせ')"); await pg.wait_for_timeout(500)
        assert len([c for c in state['cal'] if c.get('op') == 'add']) == n0, '日時が読めないのに保存しました：' + ans
        assert await pg.inner_text('#vc_say') == '日時が聞き取れませんでした。もう一度お話しください', 'あずさの言葉が違います：' + ans
    # 午後の読み返しと、声の「取り消し」
    state['answer'] = '{"ok":true,"date":"2026-12-22","time":"15:30","title":"今井タクシー訪問","title_en":"Visit Imai Taxi"}'
    await pg.evaluate("VC.handle('来週火曜の午後3時半、今井タクシー訪問')"); await pg.wait_for_timeout(500)
    assert (await pg.inner_text('#vc_say')).startswith('12月22日 午後3時30分、今井タクシー訪問を入れました'), '午後の読み返しが違います'
    last = [c for c in state['cal'] if c.get('op') == 'add'][-1]['item']['id']
    await pg.evaluate("VC.handle('取り消し')"); await pg.wait_for_timeout(500)
    assert [c for c in state['cal'] if c.get('op') == 'del'][-1]['id'] == last, '声の「取り消し」で消えません'
    # 登録端末でない
    state['dev'] = {'name': '島さんのタブレット', 'kind': '利用'}
    await pg.reload(); await pg.wait_for_timeout(1500)
    assert await pg.is_visible('#vc_block') and await pg.evaluate('window.__ln') is None, '野木さんの端末でないのに使えます'
    # 認証コードが無い端末は入口を出す
    await pg.evaluate("sessionStorage.setItem('nocode','1')"); await pg.reload(); await pg.wait_for_timeout(1000)
    assert await pg.is_visible('#vc_gate'), '認証コードの入口が出ません'
    assert not s.errs, '画面の中で誤り：' + str(s.errs[:3])
    await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
