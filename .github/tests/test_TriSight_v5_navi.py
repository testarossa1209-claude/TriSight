# -*- coding: utf-8 -*-
"""トライサイトを開いたときのナビゲーター（2026-12-29-01）の試験
① 自己紹介の画面に「必要」「不必要」が出て、押すまで勝手に進まない
② 「不必要」なら帯も案内も出ない
③ 「必要」なら、ワークフロー開始 → 目的 → 立ち位置 → インプット → 確かめ → 実行、の順に進む。書いている途中では次へ進まない
④ 受け渡しのボタンが出たら光り、段が変わるたびに案内する。3人の答えが出たら終わりの案内
⑤ あずさの絵を押すと「秘書と話す」があずさで開き、会話が始まる。帯や絵に重ならない"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS
MSG = "document.getElementById('tgBansoMsg').innerText"
async def shot(pg, f):
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(700); await pg.screenshot(path=os.path.join(SHOTS, f))

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriSight_v5.html', w=1300, h=850)
    async def step(sel, word):
        await pg.wait_for_function("([s, w]) => { const g = document.querySelector('.tgGlow'); return !!g && g.matches(s) && " + MSG + ".indexOf(w) >= 0; }", arg=[sel, word], timeout=8000)
    try:
        async def gate(route): await route.fulfill(status=200, content_type='application/json', body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
        await pg.context.route('**/api/gate*', gate)
        await pg.evaluate("localStorage.setItem('trisight_banso_koe','0')")
        await pg.reload(); await pg.wait_for_timeout(800); await s.unlock(); await pg.wait_for_selector('#tgNavi', timeout=15000)
        await pg.click('#tgNaviGo'); await pg.wait_for_function("() => document.getElementById('tgNaviMsg').innerText === 'ご案内は、必要ですか？'", timeout=5000)
        assert await pg.inner_text('#tgNaviGo') == '必要' and await pg.inner_text('#tgNaviNo') == '不必要', 'ボタンが「必要」「不必要」ではありません'
        await shot(pg, 'navi_trisight_1.png'); await pg.wait_for_timeout(6500)
        assert await pg.query_selector('#tgNavi'), '選んでいないのに、画面が閉じました'
        await pg.click('#tgNaviNo'); await pg.wait_for_timeout(1500)
        assert not await pg.is_visible('#tgBanso') and not await pg.query_selector('.tgGlow'), '「不必要」なのに案内が出ています'
        await pg.reload(); await pg.click('#tgNaviGo', timeout=15000); await pg.wait_for_function("() => document.getElementById('tgNaviMsg').innerText === 'ご案内は、必要ですか？'", timeout=5000); await pg.click('#tgNaviGo')
        await step('.launch-btn', 'ワークフロー開始'); await pg.click('.launch-btn')
        # 2026-12-30-16：欄ごとに、あずさの質問の窓が開く。「自分で書く」を選ぶと、欄そのものを案内する（質問の中身は test_TriSight_v5_kian_bansou.py）
        for k, w in (('purpose', '達成したい目的'), ('situation', '起案者の立ち位置'), ('input', '起案者インプット')):
            await step('#tknA', '答えを書いてください'); await pg.click('#tkn button:has-text("自分で書く")')
            await step('#' + k, w); await pg.fill('#' + k, '試験の' + w); await pg.focus('#' + k); await pg.wait_for_timeout(1300)
            assert w in await pg.evaluate(MSG), '書いている途中で次へ進んでいます'
            if k == 'purpose': await shot(pg, 'navi_trisight_2.png')
            await pg.evaluate("document.activeElement.blur()")
        await pg.click('#tkn button:has-text("確かめずに進む")', timeout=8000); await step('#btn', 'ワークフロー実行')
        await pg.evaluate("() => { document.getElementById('btn').disabled = true; }"); await pg.wait_for_function("() => /考えています/.test(" + MSG + ")", timeout=5000)
        await pg.evaluate("() => { tsHandoff('t', 'A', 'N', 'あずさ', 'なぎさ'); }"); await step('.ho-go', '「なぎさへ渡す」'); await shot(pg, 'navi_trisight_3.png')
        await pg.click('.ho-go'); await pg.wait_for_function("() => /考えています/.test(" + MSG + ")", timeout=5000)
        await pg.evaluate("() => { document.getElementById('outT').textContent = '試験の評価'; tsHandoff('t', 'T', '', 'つかさ', ''); }"); await step('.ho-go', '採用（確定）')
        await pg.click('.ho-go'); await pg.evaluate("() => { document.getElementById('btn').disabled = false; }")
        await pg.wait_for_function("() => /お疲れさまでした/.test(" + MSG + ")", timeout=5000)
        await pg.evaluate("() => { window.__lis = 0; TriVoice.listen = function(){ window.__lis++; }; }")
        await pg.click('#tgBansoKao'); await pg.wait_for_function("() => window.__lis > 0", timeout=5000)
        assert await pg.evaluate("document.querySelector('#tkSec .on').getAttribute('data-s')") == 'azusa', 'あずさにつながっていません'
        await shot(pg, 'navi_trisight_4.png')
        assert await pg.evaluate("() => { const a = document.getElementById('tkPanel').getBoundingClientRect(), b = document.getElementById('tgBansoKao').getBoundingClientRect(); return a.top >= 0 && a.height > 300 && a.bottom <= b.top; }"), '「秘書と話す」が絵に重なっています'
        assert not s.errs, '画面の中で誤りが出ました：' + s.errs[0]
    finally:
        await s.close()

if __name__ == '__main__':
    sys.exit(run(test, navi=True))
