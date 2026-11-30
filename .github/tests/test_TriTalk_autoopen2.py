# -*- coding: utf-8 -*-
"""トライトーク 2026-11-30-06 の試験（12/2実演・宏史さんの指摘の2回目）
動画から自動で開いた状態（画面に一度も触れていない・「話しかける」も押さない）で、開いた時点から動いている聞き取りだけで：
① 名乗りを付けた頼み「久富です。東京の国交省発出補助金を発掘して」→ 東京都・国土交通省の発掘が始まり、名乗りは条件に入らない
② あずさの結果の読み上げが「見つかりました、」で続けて始まる（「見つかりました。」で切らない）
③ 野木の合言葉「野木です。自動発掘開始」→ 東京都・国土交通省・タクシーの自動発掘が始まる"""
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

def fake_sr(say):
    return """
(function(){
  window.__srN = 0;
  function FakeSR(){}
  FakeSR.prototype.start = function(){
    var me = this, n = ++window.__srN; if(n > 1) return;
    setTimeout(function(){ if(me.onresult) me.onresult({ resultIndex: 0, results: [Object.assign([{ transcript: %s }], { isFinal: true })] }); }, 1500);
  };
  FakeSR.prototype.stop = function(){ if(this.onend) this.onend({}); };
  FakeSR.prototype.abort = function(){};
  window.SpeechRecognition = window.webkitSpeechRecognition = FakeSR;
})();""" % json.dumps(say, ensure_ascii=False)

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
    g, lg, said, errs = await one(p, '久富です。東京の国交省発出補助金を発掘して')
    assert g and g['pref'] == '東京都' and g['src'] == 'mlit', '①開いた時点からの聞き取りで、発掘の頼みが受け付けられません：' + str(g)
    assert '久富' not in g['kw'], '①名乗りが発掘の条件（検索する語）に入っています：' + g['kw']
    tri = [t for t in lg.split('\n') if 'トライゲイトで' in t and '探します' in t]
    assert tri and '久富' not in tri[0], '①あずさの言葉に名乗りが入っています：' + str(tri[:1])
    sv = [t for t in said if t.startswith('見つかりました')]
    assert sv and sv[0].startswith('見つかりました、'), '②「見つかりました」のあとが読点でつながっていません：' + str(sv[:1] or said[-2:])
    assert not errs, '画面の中で誤り：' + ' / '.join(errs[:3])
    g, lg, said, errs = await one(p, '野木です。自動発掘開始')
    assert g and g['pref'] == '東京都' and g['src'] == 'mlit' and g['ind'] == 'タクシー', '③野木の合言葉で自動発掘が始まりません：' + str(g)
    assert not errs, '画面の中で誤り：' + ' / '.join(errs[:3])

if __name__ == '__main__':
    sys.exit(run(test))
