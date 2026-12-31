# -*- coding: utf-8 -*-
"""表の施策づくり（試作）のマイク（2026-12-31 20:25 の宏史さんの指摘「マイクボタンは？」）の試験。声の部品の聞き取りだけを、試験の側で差し替える
① 困りごとの欄に、話した言葉が書き足される。勝手には送らない ② もう一度押すと、話し終えたことが伝わる
③ 途中の質問にも声で答えられ、その言葉が送られる ④ 前の質問への声が、次の質問の欄に入らない ⑤ 声が無いとき・文字にできなかったときは、そう出てもう一度押せる
⑥ 聞き取りの途中で送ろうとしても、声を捨てない"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}

async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox']); sent = []; errs = []
    async def gate(r):
        if r.request.method == 'OPTIONS': await r.fulfill(status=200, headers=H); return
        q = json.loads(r.request.post_data or '{}'); pl = q.get('payload') or {}; sent.append(pl); d = [x['s'] for x in pl.get('done', [])]
        n = {'fin': '見えない'} if 'a1' in d else {'kiku': 'a1', 'toi': [{'q': '一つ目の質問', 'rei': ['はい']}, {'q': '二つ目の質問', 'rei': ['はい']}, {'q': '三つ目の質問', 'rei': ['はい']}]}
        await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'ok': True, 'next': n, 'kimari': None}))
    try:
        c = await b.new_context(viewport={'width': 1000, 'height': 800}, service_workers='block'); await c.route('**/api/**', gate); await c.add_init_script("localStorage.setItem('trisight_access_code','TEST')")
        pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); await pg.goto(base() + 'TriOmote.html')
        assert await pg.evaluate("!!(window.TriVoice && TriVoice.listen && TriVoice.endListen && TriVoice.stopListen)"), '声の部品が読み込まれていません'
        await pg.evaluate("() => { window.__L = []; window.__owari = 0; window.TriVoice = Object.assign({}, window.TriVoice, { listen: function(x){ window.__L.push(x); x.status(x.listeningMessage); }, stopListen: function(){}, endListen: function(){ window.__owari++; } }); }")
        koe = lambda t: pg.evaluate("t => window.__L[window.__L.length - 1].onText(t)", t)
        await pg.click('button.mic'); assert await pg.inner_text('button.mic') == '■ 話し終えた' and '聞いています' in await pg.inner_text('main')
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'mic_1.png'))
        await pg.click('button.mic'); assert await pg.evaluate('window.__owari') == 1; await koe('利用者さんが増えない')
        assert await pg.input_value('#hanashi') == '利用者さんが増えない' and await pg.inner_text('button.mic') == '🎤 声で話す' and await pg.is_enabled('button.mic')
        await pg.click('button.mic'); await koe('紹介が来ない'); assert await pg.input_value('#hanashi') == '利用者さんが増えない\n紹介が来ない' and not sent, '話しただけで送っています'
        await pg.click('button.mic'); await pg.evaluate("() => window.__L[window.__L.length - 1].onEnd('nospeech')"); assert '声が聞こえませんでした' in await pg.inner_text('main') and await pg.inner_text('button.mic') == '🎤 声で話す'
        await pg.click('button.mic'); await pg.evaluate("() => window.__L[window.__L.length - 1].status('文字起こし失敗：HTTP 500')"); assert '文字起こし失敗' in await pg.inner_text('main') and await pg.inner_text('button.mic') == '🎤 声で話す', '失敗したのに、聞き取り中のままです'
        await pg.click('button.mic'); await pg.click('button:text-is("この内容で相談する")'); assert not sent and await pg.evaluate('window.__owari') == 2, '聞き取り中の声を捨てて送っています'; await koe('困った'); assert (await pg.input_value('#hanashi')).endswith('困った'); await pg.fill('#hanashi', '利用者さんが増えない\n紹介が来ない')
        if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, 'mic_2.png'))
        await pg.click('button:text-is("この内容で相談する")'); await pg.wait_for_selector('text=一つ目の質問'); assert sent[0]['hanashi'] == '利用者さんが増えない\n紹介が来ない'
        await pg.click('button.mic'); await koe('断ったことは無いです')
        if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, 'mic_3.png'))
        await pg.click('button:text-is("この答えで進む")'); await pg.wait_for_selector('text=二つ目の質問'); await pg.click('button.mic'); await pg.click('button:text-is("はい")'); await pg.wait_for_selector('text=三つ目の質問'); await koe('遅れて届いた声')
        assert await pg.input_value('#toi textarea') == '', '前の質問への声が、次の質問の欄に入っています'
        await pg.click('button:text-is("はい")'); await pg.wait_for_function("() => /前の試し|確かめて|の話/.test(document.body.innerText)"); await pg.wait_for_timeout(400)
        a = json.loads([x for x in sent if any(y['s'] == 'a1' for y in x['done'])][0]['done'][-1]['t'])['答え']; assert a[0]['a'] == '断ったことは無いです' and a[1]['a'] == 'はい', a
        assert not errs, errs
    finally:
        await b.close()

if __name__ == '__main__':
    sys.exit(run(test))
