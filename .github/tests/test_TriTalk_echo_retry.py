# -*- coding: utf-8 -*-
"""トライトーク 2026-11-30-03 の試験（宏史さんの指摘の再発防止）
① 「どうぞお話しください」が2回出る件：名前を呼んで返事をした直後に、自分の返事の声を拾った文
   （「あずさです。」「どうぞお話しください」）が届いても、二度目の返事をしない
② 返事から時間がたった後に名前だけ呼べば、ふつうに返事をする（直しで返事が止まりきらないこと）
③ トライゲイトが1回で開かない件：1回目にトライゲイトが開かなくても（「開きました」が来ない）、トライトークが40秒後に自分で開き直し、
   発掘の結果まで進む（人が頼み直さなくてよい）"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT

async def test(p):
    s = Screen(); gates = []
    async def tt(route):
        await route.fulfill(status=200, content_type='audio/mpeg', body=b'', headers={'x-tts-route': 'vertex'})
    async def ai(route):
        body = {'content': [{'type': 'text', 'text': '普通の答えです'}]} if 'anthropic' in route.request.url else {'choices': [{'message': {'content': '普通の答えです'}}]}
        await route.fulfill(status=200, content_type='application/json', body=json.dumps(body, ensure_ascii=False))
    STUB = """<!doctype html><meta charset="utf-8"><script>
var q = new URLSearchParams(location.search), ch = new BroadcastChannel('tritalk_dig');
ch.postMessage({ id: q.get('talkid'), stage: 'open' });
setTimeout(function(){ ch.postMessage({ id: q.get('talkid'), kw: q.get('talkdig'), ok: true, n: 1, all: 1, src: q.get('talksrc') || '', titles: ['試験の制度'] }); }, 300);
</script>"""
    async def gate(route):
        u = route.request.url.split('TriGate.html')[-1]; gates.append(u)
        # 1回目は開かない（何も知らせない画面）。開き直し（retry=2）からは、ふつうに開いて結果を返す
        body = STUB if 'retry=' in u else '<!doctype html><meta charset="utf-8"><p>開かない</p>'
        await route.fulfill(status=200, content_type='text/html', body=body)
    pg = await s.open(p, 'TriTalk.html')
    await pg.route('**/api/tts*', tt); await pg.route('**/api/anthropic*', ai); await pg.route('**/api/openai*', ai)
    await pg.route('**/TriGate.html*', gate)
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT); H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    await pg.goto('http://127.0.0.1:%d/TriTalk.html' % srv.server_address[1]); await pg.wait_for_timeout(1200)
    if await pg.query_selector('#ogGo'):
        await pg.click('#ogGo'); await pg.wait_for_timeout(2000)
    def cnt(t): return t.count('どうぞお話しください')
    try:
        await pg.uncheck('#chimeOn')
        # ① 名前だけ → 返事 → 自分の声の拾い直し2つ
        await pg.evaluate("void TriTalk._handle('なぎさ', true)"); await pg.wait_for_timeout(1200)
        lg = await pg.inner_text('#log'); assert cnt(lg) == 1 and 'はい、なぎさです' in lg, '①名前を呼んでも返事をしません'
        for echo in ('なぎさです。', 'どうぞお話しください。'):
            await pg.evaluate("void TriTalk._handle(%s, true)" % json.dumps(echo, ensure_ascii=False)); await pg.wait_for_timeout(1200)
        lg = await pg.inner_text('#log')
        assert cnt(lg) == 1, '①自分の返事の声を拾って、もう一度「どうぞお話しください」と言いました'
        assert '普通の答えです' not in lg, '①自分の返事の声を、質問として秘書へ送りました'
        # ② 時間がたった後（返事の印を古くする）に名前だけ → ふつうに返事
        await pg.evaluate("TriTalk._greetAge && TriTalk._greetAge()")
        await pg.evaluate("void TriTalk._handle('つかさ', true)"); await pg.wait_for_timeout(1200)
        lg = await pg.inner_text('#log')
        assert cnt(lg) == 2 and 'はい、つかさです' in lg, '②時間がたった後に名前を呼んでも返事をしません'
        # ③ 1回目が開かない → 25秒後に自分で開き直して、結果まで進む
        await pg.evaluate("void TriTalk._handle('東京の国交省発出補助金を発掘して')")
        # 開き直しは40秒後（2026-11-30-05）。点検の機械が遅くても間に合うよう、最大70秒待つ
        for _ in range(140):
            await pg.wait_for_timeout(500)
            if await pg.evaluate("document.getElementById('digRead').classList.contains('on')"): break
        assert len([g for g in gates if 'talkdig' in g]) >= 2 and any('retry=2' in g for g in gates), '③開き直していません：' + str(gates)
        assert await pg.evaluate("document.getElementById('digRead').classList.contains('on')"), '③開き直した後、結果まで進みません'
        assert not s.errs, '画面の中で誤り：' + ' / '.join(s.errs[:3])
        await s.shot('#log', 'TriTalk_echo_warm.png')
    finally:
        await s.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
