# -*- coding: utf-8 -*-
"""声の質問（2026-12-30 11:03・宏史さんの指摘）
① 絵を押すだけで聞き取りが始まり、🎤が赤く光って「聞いています」と大きく出る ② 話し終えると送り、答えを読み終えたら、押さなくても続けて聞く。文字で聞いたら止まる
③ 右下の赤いマイクは出ない。長い文の欄には「話して入力」が付く ④ Jグランツがつながらないことと、その言葉の意味を、なぎさに渡している。つながるときは渡さない"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO
LIS = "window.__l = []; const w = () => { if(!window.TriVoice){ setTimeout(w, 20); return; } TriVoice.listen = o => { __l.push(o); o.status(o.listeningMessage); }; }; w();"
async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required']); errs = []; ask = []
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
    async def gate(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    async def tts(r): await r.fulfill(status=200, content_type='audio/wav', headers=H, body='x')
    async def ai(r):
        if r.request.method != 'OPTIONS': ask.append(r.request.post_data or '')
        await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'content': [{'type': 'text', 'text': '試験の答えです。'}], 'choices': [{'message': {'content': '試験の答えです。'}}]}))
    try:
        c = await b.new_context(viewport={'width': 1366, 'height': 720}, service_workers='block'); await c.route('**/api/*', gate); await c.route('**/api/tts*', tts); await c.route('**/api/anthropic*', ai); await c.route('**/api/openai*', ai); await c.add_init_script(FAKE_AUDIO)
        pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); await pg.goto(base() + 'TriGate.html'); await pg.wait_for_timeout(1500)
        if await pg.query_selector('#ogGo'): await pg.click('#ogGo'); await pg.wait_for_timeout(2000)
        # ③
        assert not await pg.query_selector('.tv-dict-btn'), '右下の赤いマイクが残っています'
        assert await pg.evaluate("document.getElementById('premise').nextElementSibling.innerText") == '🎤 話して入力' and await pg.evaluate("document.querySelectorAll('.tv-fm-btn').length") == 1
        # ①
        await pg.evaluate("() => {" + LIS + "}"); await pg.evaluate("TriBanso.guide('会社を選んでください。', null)"); await pg.click('#tgBansoKao')
        await pg.wait_for_function("() => document.querySelector('.tgazMic').classList.contains('tgKiiteru')", timeout=6000); assert '聞いています' in await pg.inner_text('#tgAzSt')
        assert await pg.evaluate("TriBanso.say('案内')") is None, '聞いている間に案内の声が出ます'
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'koe_1.png'))
        # ②④
        await pg.evaluate("window.__tsJgDown = true; __l[0].onText('Jグランツの制度が見られないのはなぜですか')"); await pg.wait_for_function("() => __l.length === 2", timeout=15000)
        assert await pg.evaluate("document.querySelector('.tgazMic').classList.contains('tgKiiteru')") and '【Jグランツの状態】いま、Jグランツのサイトにつながらない' in ask[-1] and '電子申請サイトの名前' in ask[-1], ask[-1][:300]
        await pg.evaluate("window.__tsJgDown = false"); await pg.fill('#tgAzIn', '次は？'); await pg.click('.tgazSend'); await pg.wait_for_timeout(4000)
        assert await pg.evaluate("__l.length") == 2 and not await pg.query_selector('.tgKiiteru') and '【Jグランツの状態】いま' not in ask[-1], '文字で聞いた後も聞き続けています'
        await pg.click('.tgazMic'); await pg.wait_for_timeout(300); await pg.evaluate("__l[2].onEnd('nospeech')"); assert '聞き取りを止めました' in await pg.inner_text('#tgAzSt') and not await pg.query_selector('.tgKiiteru')
        await pg.click('.tgazMic'); await pg.wait_for_timeout(300); await pg.click('#tgAzBox .x'); assert not await pg.evaluate("!!window.tgAzKiki")
        assert not errs, str(errs[:3])
    finally: await b.close()
if __name__ == '__main__':
    sys.exit(run(test))
