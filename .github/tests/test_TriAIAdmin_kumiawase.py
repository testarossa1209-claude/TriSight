# -*- coding: utf-8 -*-
"""AI構成の登録：組み合わせ一覧表（2026-12-24 宏史さんの指摘「後ろに組み合わせ一覧表が必要じゃないですか」）
① 管理用コードを入れなくても表が見える（5つの組み合わせ・6つのAI）。どの組み合わせも検証AIが理論・評価と別の会社
② 押すと上の3つの欄に入る。中継へは何も送らない（登録はしない）　③ 選べるAIの名前が、本体の部品 TriAIPick.js と同じ"""
import sys, os, re
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT, SHOTS

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriAIAdmin.html'); sent = []
    async def api(route): sent.append(route.request.post_data); await route.fulfill(status=200, content_type='application/json', body='{}')
    await pg.route('**/api/gemini*', api)
    try:
        await pg.evaluate("(function(){var g=document.getElementById('openGate'); if(g) g.remove(); document.documentElement.classList.remove('openLocked');})()")
        t = await pg.inner_text('#kumiList'); assert await pg.locator('#kumiList tbody tr').count() == 5 and '検証AIが' not in t and '重なり無し' in t, '①' + t
        assert await pg.locator('#aiList tbody tr').count() == 6
        await pg.click('[data-kumi="1"]')
        v = await pg.evaluate("['p_azusa','p_nagisa','p_tsukasa'].map(function(i){return document.getElementById(i).value;})")
        assert v == ['openai-std', 'claude-std', 'gemini-std'] and not sent and 'まだ登録していません' in await pg.inner_text('#saveMsg'), '②%s %s' % (v, sent)
        a = await pg.inner_text('#aiList')
        for m in re.findall(r"id: '[\w-]+'.*?primary: '([\w.-]+)'", open(os.path.join(ROOT, 'TriAIPick.js'), encoding='utf-8').read()): assert m in a, '③本体の %s が表にありません' % m
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await (await pg.query_selector('#kumiSec')).screenshot(path=os.path.join(SHOTS, 'kumiawase.png'))
        assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
    finally:
        await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
