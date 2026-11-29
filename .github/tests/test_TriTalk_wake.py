# -*- coding: utf-8 -*-
"""TriTalk.html の合言葉「トライトーク、起動」（2026-11-29）の動かす試験。
Chromeの聞き取りは試験の側で差し替え（決めた文を聞き取ったことにする）。
① 印「「トライトーク、起動」で聞き取りを始める」が出て、最初は入っている
② 合言葉でない文では始まらない
③ 合言葉で、あずさが返事をして「■ 会話を終える」（聞き取り中）になる
④ 聞き違いの揺れ（トライトーク起動・とらいとーく きどう）も受け、関係ない文は受けない
⑤ 印を外すと、合言葉を待たない
⑥ 画面の中で誤りが起きない"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT

FAKE = """
window.__sr = [];
window.SpeechRecognition = window.webkitSpeechRecognition = function(){ var me = this; me.started = false; window.__sr.push(me);
  me.start = function(){ me.started = true; }; me.abort = function(){ me.started = false; if(me.onend) me.onend(); }; me.stop = me.abort; };
window.__say = function(t){ var r = window.__sr.filter(function(x){ return x.started; }).pop(); if(!r || !r.onresult) return false;
  r.onresult({ resultIndex: 0, results: [[{ transcript: t }]] }); return true; };
"""

async def test(p):
    s = Screen()
    async def tt(route): await route.fulfill(status=200, content_type='audio/mpeg', body=b'', headers={'x-tts-route': 'vertex'})
    pg = await s.open(p, 'TriTalk.html')
    await pg.add_init_script(FAKE)
    await pg.route('**/api/tts*', tt)
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT); H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    await pg.goto('http://127.0.0.1:%d/TriTalk.html' % srv.server_address[1]); await pg.wait_for_timeout(1500)
    if await pg.query_selector('#ogGo'):
        await pg.click('#ogGo'); await pg.wait_for_timeout(1500)
    await pg.evaluate("TriVoice.listen = function(o){ window.__listening = (window.__listening || 0) + 1; }; TriVoice.stopListen = function(){};")
    try:
        # ①
        assert await pg.is_visible('#wakeLbl'), '①合言葉の印が出ていません'
        assert await pg.is_checked('#wakeOn'), '①合言葉の印が最初から入っていません'
        await pg.wait_for_timeout(1800)
        # ②
        assert await pg.evaluate("window.__say('今日はいい天気ですね')"), '②合言葉を待っていません'
        await pg.wait_for_timeout(500)
        assert not await pg.evaluate("document.getElementById('talk').classList.contains('on')"), '②合言葉でない文で始まりました'
        # ③
        await pg.evaluate("window.__say('トライトーク、起動')"); await pg.wait_for_timeout(1500)
        assert await pg.evaluate("document.getElementById('talk').classList.contains('on')"), '③合言葉で聞き取りが始まりません'
        assert 'はい、起動しました' in await pg.inner_text('#log'), '③あずさが返事をしていません'
        assert await pg.evaluate("document.getElementById('sec_azusa').classList.contains('on')"), '③あずさが選ばれていません'
        assert await pg.evaluate("window.__listening || 0"), '③返事のあとに聞き取りが始まりません'
        # ④
        for t, ok in [('トライトーク起動', True), ('とらいとーく きどう', True), ('トライして話す', False), ('起動して', False)]:
            assert (await pg.evaluate("TriTalk._wakeTest(%s)" % json.dumps(t, ensure_ascii=False))) == ok, '④見分けが違います：' + t
        # ⑤
        await pg.click('#talk'); await pg.wait_for_timeout(300)
        await pg.uncheck('#wakeOn'); await pg.wait_for_timeout(1800)
        assert not await pg.evaluate("window.__say('トライトーク、起動')"), '⑤印を外しても合言葉を待っています'
        # ⑥
        assert not s.errs, '画面の中で誤りが起きました：' + ' / '.join(s.errs)
    finally:
        await s.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
