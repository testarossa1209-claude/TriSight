# -*- coding: utf-8 -*-
"""トライトーク 2026-11-30-05（TriVoiceEngine v2.8）の試験：動画から自動で開いたときの聞き取り
（11/30 11:34 宏史さんの指摘「動画の前半が終わってトライトークが自動で開いたとき、話しかけても動かなかった。F5で開き直すと動いた」）
原因：Chromeは、画面に一度もクリック・キー操作がない間、音の解析（AudioContext）を止めたままにする。
この試験では、音の解析が止まった状態をわざと作り（声の大きさは0のまま）、Chromeの聞き取りの仕組みは試験の側で動かす。
① 画面に触れずに、合言葉「トライトーク、起動」で聞き取りが始まる
② 「東京の国交省発出補助金を発掘して」と話すと、話し終わりで区切られて文字起こしへ送られ、
   東京都・国土交通省の発掘がトライゲイトへ渡る
③ 厚生労働省を指定した頼みは、厚生労働省（mhlw）として渡る
④ 画面の中で誤りが起きない"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT
from test_TriTalk_room_voice import STUB

SUSPENDED = """
(function(){
  /* 音の解析が止まったまま（画面に触れていない状態）を作る */
  try{ Object.defineProperty(BaseAudioContext.prototype, 'state', { get: function(){ return 'suspended'; }, configurable: true }); }catch(e){}
  AudioContext.prototype.resume = function(){ return Promise.resolve(); };
  AnalyserNode.prototype.getFloatTimeDomainData = function(buf){ for(var i = 0; i < buf.length; i++) buf[i] = 0; };
  var md = navigator.mediaDevices || {};
  md.getUserMedia = function(){ var c = new AudioContext(); return Promise.resolve(c.createMediaStreamDestination().stream); };
  try{ Object.defineProperty(navigator, 'mediaDevices', { value: md, configurable: true }); }catch(e){}
  /* Chromeの聞き取りの仕組みの代わり：聞き取りの部品から呼ばれたら、1秒後に話し始め、2秒後に言い終わる */
  window.__srN = 0;
  function FakeSR(){ this.lang = ''; }
  FakeSR.prototype.start = function(){
    var me = this, n = ++window.__srN;
    /* 1つ目は合言葉を待つ聞き取り（「トライトーク、起動」と聞こえる）。2つ目からは聞き取りの部品の区切り用（頼みの言葉が聞こえる） */
    var say = n === 1 ? 'トライトーク、起動' : '東京の国交省発出補助金を発掘して';
    /* 頼みは1回だけ言う（聞き取りが開き直すたびに同じ頼みを言い直すと、③の厚労省の頼みのあとに国交省の発掘がもう一度走り、点検の機械で落ちていた） */
    if(n > 1){ if(window.__digSaid) return; window.__digSaid = true; }
    if(n > 3) return;
    setTimeout(function(){ if(me.onspeechstart) me.onspeechstart({}); }, n === 1 ? 1500 : 1000);
    setTimeout(function(){ if(me.onresult) me.onresult({ resultIndex: 0, results: [Object.assign([{ transcript: say }], { isFinal: true })] }); }, n === 1 ? 2000 : 2000);
  };
  FakeSR.prototype.stop = function(){ if(this.onend) this.onend({}); };
  FakeSR.prototype.abort = function(){};
  window.SpeechRecognition = window.webkitSpeechRecognition = FakeSR;
})();
"""

async def test(p):
    s = Screen(); stt = []; STT_TEXT = ['東京の国交省発出補助金を発掘して']
    async def tr(route):
        stt.append(1)
        await route.fulfill(status=200, content_type='application/json', body=json.dumps({'text': STT_TEXT[0]}, ensure_ascii=False))
    async def ans(route):
        body = {'content': [{'type': 'text', 'text': '試験の答えです'}]} if 'anthropic' in route.request.url else {'choices': [{'message': {'content': '試験の答えです'}}]}
        await route.fulfill(status=200, content_type='application/json', body=json.dumps(body, ensure_ascii=False))
    async def tts(route):
        await route.fulfill(status=200, content_type='audio/mpeg', body=b'', headers={'x-tts-route': 'vertex'})
    async def gate(route):
        await route.fulfill(status=200, content_type='text/html; charset=utf-8', body=STUB)
    pg = await s.open(p, 'TriTalk.html')
    await pg.add_init_script(SUSPENDED)
    await pg.route('**/api/transcribe*', tr); await pg.route('**/api/anthropic*', ans)
    await pg.route('**/api/openai*', ans); await pg.route('**/api/tts*', tts); await pg.route('**/TriGate.html*', gate)
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT); H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    await pg.goto('http://127.0.0.1:%d/TriTalk.html' % srv.server_address[1]); await pg.wait_for_timeout(1200)
    if await pg.query_selector('#ogGo'):
        await pg.click('#ogGo'); await pg.wait_for_timeout(1500)
    async def got():
        return json.loads(await pg.evaluate("localStorage.getItem('__dig_got')") or 'null')
    try:
        await pg.evaluate("localStorage.removeItem('__dig_got')")
        # ①② 画面に触れず（クリックなし）、合言葉「トライトーク、起動」→ 発掘の頼み
        for _ in range(60):
            await pg.wait_for_timeout(250)
            if await got(): break
        assert stt, '音の解析が止まった状態で、話し終わりを見分けられず、文字起こしへ送っていません'
        g = await got()
        assert g and g['pref'] == '東京都' and g['src'] == 'mlit', '①②東京都・国交省の発掘がトライゲイトへ渡りません：' + str(g)
        await pg.click('#digPaneClose')
        # ③ 厚生労働省
        # 2026-12-30：トライトークは答えている最中に届いた頼みを受けない決まり。前の発掘の返事が終わるのを待ってから頼む
        #（待たずに頼むと、頼みが受け付けられず「渡りません：None」で落ちる。夜の巡回 #376・#389）
        await pg.wait_for_function("!TriTalk._wakeState().busy", timeout=60000)
        await pg.evaluate("localStorage.removeItem('__dig_got')")
        await pg.evaluate("void TriTalk._handle('東京の厚生労働省の助成金を発掘して', true)")
        # 前の発掘（国交省）の遅れた書き込みが混ざることがあるため、厚生労働省の分が届くまで待つ（点検の機械で一度起きた）
        for _ in range(240):   # あずさの返事のあとにトライゲイトが開くため、遅い機械でも待てるよう最長60秒
            await pg.wait_for_timeout(250)
            g = await got()
            if g and g.get('src') == 'mhlw': break
        g = await got()
        assert g and g['src'] == 'mhlw' and g['pref'] == '東京都', '③厚生労働省の指定が渡りません：' + str(g)
        assert not s.errs, '画面の中で誤り：' + ' / '.join(s.errs[:3])
    finally:
        await s.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
