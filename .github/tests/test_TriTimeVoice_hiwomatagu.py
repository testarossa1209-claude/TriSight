# -*- coding: utf-8 -*-
"""声で予定を入れる画面：日をまたぐ予定（2026-12-16-02・宏史さんの依頼 2026-12-15・12-16再確認）の試験
AIは呼ばない：「12月20日から22日まで出張」を分けた答えは、試験の側から中継の答えとして渡す。
・終わりの日（end_date）のある答えは、時刻が無くても何日も続く1件の予定（endDate）として中継（add）へ入れる
・読み返しは「12月20日から12月22日まで、出張を入れました」
・終わりの日が始まりの日より前・読めないときは保存しない（今の作りと同じ）
・1日の予定は今までどおり、時刻が無ければ保存しない
・AIへ渡す決まりに、何日も続く予定の書き方（end_date）が入っている"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS
from test_TriTimeVoice_koe import INIT, setup

async def test(p):
    state = {'dev': {'name': '野木アイフォン（声の予定）', 'kind': '利用'}, 'cal': [], 'prompts': [], 'answer': ''}
    s = Screen(); pg = await s.open(p, 'TriTimeVoice.html', w=390, h=844)
    await setup(pg, state); await pg.add_init_script(INIT); await pg.reload(); await pg.wait_for_timeout(1500)
    adds = lambda: [c for c in state['cal'] if c.get('op') == 'add']
    state['answer'] = '{"ok":true,"date":"2026-12-20","end_date":"2026-12-22","time":"","end":"","title":"出張","title_en":"Business trip"}'
    await pg.evaluate("VC.handle('12月20日から22日まで出張')"); await pg.wait_for_timeout(600)
    assert 'end_date' in state['prompts'][-1], 'AIへ渡す決まりに終わりの日がありません'
    assert len(adds()) == 1, '何日も続く予定を中継へ入れていません'
    it = adds()[0]['item']
    assert it['date'] == '2026-12-20' and it['endDate'] == '2026-12-22' and it['time'] == '' and it['ja'] == '出張', '分け方が違います：' + str(it)
    say = await pg.inner_text('#vc_say')
    assert say.startswith('12月20日から12月22日まで、出張を入れました'), '読み返しの文が違います：' + say
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'TriTimeVoice_hiwomatagu.png'))
    # 時刻あり
    state['answer'] = '{"ok":true,"date":"2026-12-28","end_date":"2026-12-30","time":"09:00","end":"","title":"休暇","title_en":"Vacation"}'
    await pg.evaluate("VC.handle('12月28日朝9時から30日まで休暇')"); await pg.wait_for_timeout(600)
    it = adds()[-1]['item']
    assert it['time'] == '09:00' and it['endDate'] == '2026-12-30', '時刻ありの何日も続く予定が違います：' + str(it)
    assert (await pg.inner_text('#vc_say')).startswith('12月28日 午前9時から12月30日まで、休暇を入れました'), '時刻ありの読み返しが違います'
    # 保存しないもの
    n0 = len(adds())
    for ans in ['{"ok":true,"date":"2026-12-22","end_date":"2026-12-20","time":"","title":"逆"}',
                '{"ok":true,"date":"2026-12-20","end_date":"そのうち","time":"","title":"読めない"}',
                '{"ok":true,"date":"2026-12-20","end_date":"","time":"","title":"1日で時刻なし"}',
                '{"ok":true,"date":"2026-12-20","end_date":"2026-12-20","time":"","title":"同じ日で時刻なし"}']:
        state['answer'] = ans
        await pg.evaluate("VC.handle('出張')"); await pg.wait_for_timeout(500)
        assert len(adds()) == n0, '読めない日なのに保存しました：' + ans
        assert await pg.inner_text('#vc_say') == '日時が聞き取れませんでした。もう一度お話しください', 'あずさの言葉が違います：' + ans
    # 1日の予定はこれまでどおり（endDate を付けない）
    state['answer'] = '{"ok":true,"date":"2026-12-17","end_date":"","time":"10:00","end":"","title":"田中さんと打ち合わせ","title_en":"Meeting"}'
    await pg.evaluate("VC.handle('明日10時、田中さんと打ち合わせ')"); await pg.wait_for_timeout(600)
    it = adds()[-1]['item']
    assert 'endDate' not in it and it['time'] == '10:00', '1日の予定の形が変わっています：' + str(it)
    assert (await pg.inner_text('#vc_say')).startswith('12月17日 午前10時、田中さんと打ち合わせを入れました'), '1日の予定の読み返しが変わっています'
    assert not s.errs, '画面の中で誤り：' + str(s.errs[:3])
    await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
