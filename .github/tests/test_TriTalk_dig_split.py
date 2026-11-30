# -*- coding: utf-8 -*-
"""トライトーク 2026-11-30-08 の試験（宏史さんの決定「省庁を指定して件数が少ないときは、ほかに取れる制度も見出しを分けて出す。読み上げも分ける」）
トライゲイト（2026-11-30-05以降）が「国交省発出の制度5件（うち3件は予算到達で今年度の受付を終えた）」と「そのほかに取れる制度3件」を返したとき：
① 読み上げが「国交省発出の制度が5件、そのほかに取れる制度が3件見つかりました」と分かれている
② 予算到達で今年度の受付を終えた件数を添える
③ 文の途中で「。」で切って間を空けない（「見つかりました」のあとに続く）"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT

STUB = """<!doctype html><meta charset="utf-8"><script>
var q = new URLSearchParams(location.search);
if(q.get('talkdig')){
  var ch = new BroadcastChannel('tritalk_dig');
  localStorage.setItem('__dig_got', JSON.stringify({ kw: q.get('talkdig'), pref: q.get('talkpref') || '', src: q.get('talksrc') || '', ind: q.get('talkind') || '' }));
  ch.postMessage({ id: q.get('talkid'), stage: 'open' });
  setTimeout(function(){ ch.postMessage({ id: q.get('talkid'), kw: q.get('talkdig'), ok: true, n: 5, all: 8, nOther: 3, closedN: 3, titlesOther: ['試験の厚労省の制度'], src: q.get('talksrc') || '', titles: ['試験の制度A', '試験の制度B', '試験の制度C'] }); }, 300);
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
    g, lg, said, errs = await one(p, '東京の国交省発出補助金を発掘して')
    assert g and g['src'] == 'mlit', '発掘が始まりません：' + str(g)
    # 声は文ごとに分けて作られるので、つなげて確かめる
    k = [i for i, t in enumerate(said) if '国交省発出の制度が' in t]
    sv = [''.join(said[k[0]:])] if k else []
    assert sv, '①読み上げが分かれていません：' + str(said[-2:])
    assert '国交省発出の制度が5件、そのほかに取れる制度が3件見つかりました' in sv[0], '①読み上げ：' + sv[0]
    assert 'このうち国交省発出の3件は、今年度の受付を予算到達で終えています' in sv[0], '②受付を終えた件数：' + sv[0]
    assert '見つかりました。' in sv[0] and not sv[0].startswith('見つかりました。'), '③読み上げの区切り：' + sv[0]
    assert not errs, '画面の中で誤り：' + ' / '.join(errs[:3])

if __name__ == '__main__':
    sys.exit(run(test))
