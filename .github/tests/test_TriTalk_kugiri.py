# -*- coding: utf-8 -*-
"""トライトーク 2026-11-30-07 の試験（宏史さんの指摘「『東京の国交省発出の補助金を探して』が『発出』で区切れて、補助金を探さない」）
動画から自動で開いた状態（画面に触れず「話しかける」も押さない）で、Chromeの聞き取りが頼みを息継ぎで2つに割って確定させても：
① 「東京の国交省発出」＋0.6秒後「の補助金を探して」→ つなぎ合わせて、東京都・国土交通省の発掘が1回だけ始まる
② 前半の「東京の国交省発出」だけでは発掘を始めない"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT

STUB = """<!doctype html><meta charset="utf-8"><script>
var q = new URLSearchParams(location.search);
if(q.get('talkdig')){
  var ch = new BroadcastChannel('tritalk_dig');
  localStorage.setItem('__dig_got', JSON.stringify({ kw: q.get('talkdig'), pref: q.get('talkpref') || '', src: q.get('talksrc') || '', ind: q.get('talkind') || '' }));
  ch.postMessage({ id: q.get('talkid'), stage: 'open' });
  setTimeout(function(){ ch.postMessage({ id: q.get('talkid'), kw: q.get('talkdig'), ok: true, n: 2, all: 2, src: q.get('talksrc') || '', titles: ['試験の制度A', '試験の制度B'] }); }, 300);
}
</script>"""

def fake_sr(parts):
    return """
(function(){
  window.__srN = 0;
  function FakeSR(){}
  FakeSR.prototype.start = function(){
    var me = this, n = ++window.__srN; if(n > 1) return;
    var P = %s, acc = [];
    function ev(list){ return { resultIndex: list.idx, results: list.res }; }
    P.forEach(function(p, k){
      setTimeout(function(){
        if(!me.onresult) return;
        var r = Object.assign([{ transcript: p[1] }], { isFinal: !!p[2] });
        if(p[2]) acc.push(r);
        var res = acc.slice(); if(!p[2]) res.push(r);
        me.onresult({ resultIndex: p[2] ? acc.length - 1 : acc.length, results: res });
      }, p[0]);
    });
  };
  FakeSR.prototype.stop = function(){ if(this.onend) this.onend({}); };
  FakeSR.prototype.abort = function(){};
  window.SpeechRecognition = window.webkitSpeechRecognition = FakeSR;
})();""" % json.dumps(parts, ensure_ascii=False)

async def one(p, say):
    s = Screen(); said = []
    async def tts(route):
        try: said.append(json.loads(route.request.post_data or '{}').get('text', ''))
        except Exception: pass
        await route.fulfill(status=200, content_type='audio/mpeg', body=b'', headers={'x-tts-route': 'vertex'})
    async def ans(route):
        body = {'content': [{'type': 'text', 'text': '試験の答えです'}]} if 'anthropic' in route.request.url else {'choices': [{'message': {'content': '試験の答えです'}}]}
        await route.fulfill(status=200, content_type='application/json', body=json.dumps(body, ensure_ascii=False))
    async def gate(route):
        await route.fulfill(status=200, content_type='text/html; charset=utf-8', body=STUB)
    pg = await s.open(p, 'TriTalk.html')
    await pg.add_init_script(fake_sr(say))
    await pg.route('**/api/tts*', tts); await pg.route('**/api/anthropic*', ans); await pg.route('**/api/openai*', ans)
    await pg.route('**/TriGate.html*', gate)
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT); H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    await pg.goto('http://127.0.0.1:%d/TriTalk.html' % srv.server_address[1])
    # 入口の関所は、動画から開くときと同じく、認証コードが入った端末として通す（画面には触れない）
    await pg.evaluate("localStorage.removeItem('__dig_got')")
    g = None
    for _ in range(60):
        await pg.wait_for_timeout(250)
        g = json.loads(await pg.evaluate("localStorage.getItem('__dig_got')") or 'null')
        if g: break
    await pg.wait_for_timeout(1500)
    lg = await pg.inner_text('#log'); errs = list(s.errs)
    await s.close(); srv.shutdown()
    return g, lg, said, errs

async def test(p):
    parts = [[1500, '東京の', False], [1800, '東京の国交省発出', True], [2400, 'の補助', False], [2600, 'の補助金を探して', True]]
    g, lg, said, errs = await one(p, parts)
    assert g and g['pref'] == '東京都' and g['src'] == 'mlit', '①息継ぎで割れた頼みがつながらず、発掘が始まりません：' + str(g)
    assert not errs, '画面の中で誤り：' + ' / '.join(errs[:3])
    g, lg, said, errs = await one(p, [[1500, '東京の国交省発出', True]])
    assert not g, '②前半だけで発掘が始まっています：' + str(g)

if __name__ == '__main__':
    sys.exit(run(test))
