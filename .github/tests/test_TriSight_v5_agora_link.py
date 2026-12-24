# -*- coding: utf-8 -*-
"""トライサイト本体 2026-12-24-06 の試験：「トライトークで開く」は「秘書と話す」でだけ出て、別の画面で開く。アゴラの間は出ず、出ると戻る。
アゴラの間も「会話を始める」（声の会議の入口）は出ている"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS
from test_TriSight_v5_agora import INIT, UNLOCK

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriSight_v5.html'); await pg.add_init_script(INIT); await pg.reload(); await pg.wait_for_timeout(1000); await pg.evaluate(UNLOCK)
    try:
        await pg.click('#tkOpen'); assert await pg.is_visible('#tkToTalk') and await pg.get_attribute('#tkToTalk', 'target') == '_blank', '「秘書と話す」のリンクが違います'
        await pg.fill('#tkText', 'あずさ、アゴラで話そ'); await pg.click('#tkSend'); await pg.wait_for_timeout(800)
        assert await pg.inner_text('#tkTitle') == 'アゴラ' and not await pg.is_visible('#tkToTalk'), 'アゴラの間も出ています'
        assert await pg.is_visible('#tkTalk'), '声の会議の入口がありません'
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'link_1.png'))
        await pg.click('#agBar button:has-text("アゴラを出る")'); assert await pg.is_visible('#tkToTalk'), '戻っても出ません'
        assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
    finally:
        await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
