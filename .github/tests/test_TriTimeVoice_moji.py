# -*- coding: utf-8 -*-
"""声で予定を入れる画面：文字でも入れられる欄（2026-12-25-01・宏史さんの承認 2026-12-25 12:20）の試験
AIは呼ばない：分けた答えは、試験の側から中継の答えとして渡す。
・欄に文字を入れて「入れる」を押すと、声と同じ形で中継（add）へ1件入り、欄は空になる
・日時が読めないときは保存せず、欄の文字を残し、文字用の言葉を出す
・文字で入れたときは声を作らない（読み返しは画面の文だけ）。声で入れたときの言葉は変わらない
・取り消しは声と同じく直前の1件を消す
・iPhoneの幅で、欄とボタンが画面の外へはみ出さない"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS
from test_TriTimeVoice_koe import INIT, setup

async def test(p):
    state = {'dev': {'name': '野木アイフォン（声の予定）', 'kind': '利用'}, 'cal': [], 'prompts': [], 'answer': ''}
    s = Screen(); pg = await s.open(p, 'TriTimeVoice.html', w=390, h=844)
    await setup(pg, state); await pg.add_init_script(INIT); await pg.reload(); await pg.wait_for_timeout(1500)
    adds = lambda: [c for c in state['cal'] if c.get('op') == 'add']
    await pg.evaluate("window.__syn = 0; var _s = TriVoice.synth; TriVoice.synth = function(){ window.__syn++; return _s ? _s.apply(this, arguments) : Promise.reject(); }; window.__stop = 0; var _t = TriVoice.stopListen; TriVoice.stopListen = function(){ window.__stop++; if(_t) return _t.apply(this, arguments); }")
    for sel in ('#vc_text', '#vc_send'):
        b = await pg.locator(sel).bounding_box()
        assert b and b['x'] >= 0 and b['x'] + b['width'] <= 390 and b['y'] + b['height'] <= 844, sel + ' が画面の外へ出ています：' + str(b)
    # 読めないとき：保存せず、文字を残す
    state['answer'] = '{"ok":false}'
    await pg.click('#vc_text'); assert await pg.evaluate('window.__stop') > 0, '欄を押しても聞き取りが止まりません'
    await pg.fill('#vc_text', '幹部会'); await pg.click('#vc_send'); await pg.wait_for_timeout(600)
    assert not adds(), '日時が無いのに保存しました'
    assert await pg.input_value('#vc_text') == '幹部会', '欄の文字が消えています'
    assert (await pg.inner_text('#vc_say')).startswith('日時が読み取れませんでした'), '文字用の言葉ではありません'
    # 入るとき
    state['answer'] = '{"ok":true,"date":"2027-01-19","end_date":"","time":"11:00","end":"13:00","title":"幹部会","title_en":"Management meeting"}'
    await pg.fill('#vc_text', '1月19日 11時から13時 幹部会'); await pg.press('#vc_text', 'Enter'); await pg.wait_for_timeout(600)
    assert len(adds()) == 1, '中継へ1件入っていません：' + str(adds())
    it = adds()[0]['item']
    assert (it['date'], it['time'], it['end'], it['ja']) == ('2027-01-19', '11:00', '13:00', '幹部会'), '中身が違います：' + str(it)
    assert '1月19日 11時から13時 幹部会' in state['prompts'][-1], '入れた文字がAIへ渡っていません'
    assert await pg.input_value('#vc_text') == '', '入ったあと欄が空になっていません'
    say = await pg.inner_text('#vc_say'); assert '1月19日' in say and '幹部会を入れました' in say, '読み返しの文が違います：' + say
    assert await pg.evaluate('window.__syn') == 0, '文字で入れたのに声を作っています'
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'TriTimeVoice_moji.png'))
    # 取り消し
    await pg.click('#vc_undo'); await pg.wait_for_timeout(600)
    assert [c for c in state['cal'] if c.get('op') == 'del' and c.get('id') == it['id']], '取り消しが中継へ届いていません'
    # 声の言葉は今までどおり
    state['answer'] = '{"ok":false}'
    await pg.evaluate("VC.handle('そのうち')"); await pg.wait_for_timeout(600)
    assert await pg.inner_text('#vc_say') == '日時が聞き取れませんでした。もう一度お話しください', '声のときの言葉が変わっています'
    assert not s.errs, '画面の中で誤り：' + str(s.errs[:3])
    await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
