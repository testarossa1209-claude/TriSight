# -*- coding: utf-8 -*-
"""トライサイト本体 2026-12-21-01（「秘書と話す」の音声伴走）の試験。中継（返答・声）は試験の側で答える。製品の画面は変えない。
① 声の会話中：中継が少しずつ返したとき、吹き出しに全文が出る。受け止めの一言「はい。」と最初の一文の声（/api/tts）が、
   流れが終わる前に頼まれている。頼みは stream で、声の答えの決まり（最初の一文で結論・2〜3文）が添えられている
② 文字で送ったとき：答えは出るが声は頼まない（今までどおり）。声の答えの決まりは添えない
③ トライゲイトの控え（trisight_dig_saved）があると、問いに関係するとき system に「【トライゲイトの記録】」が入る（共通部品 TriLearn.js）
④ 新しいモデルが失敗したとき：前のモデルを呼ばず、状態欄に「自動の切り替えは行いません」が出て、秘書が声で知らせる（/api/tts に失敗の知らせの文）
⑤ 本体のワークフローの口（tsCallAnthropic）が失敗したときも、秘書が声で知らせる
⑥ 画面の中で誤りが起きない"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT

INIT = r"""
(function(){
  var of = window.fetch;
  window.__log = []; window.__bodies = []; window.__mode = 'sse';
  window.fetch = function(u, o){
    var s = typeof u === 'string' ? u : ((u && u.url) || '');
    window.__log.push({ u: s, t: performance.now(), b: String((o && o.body) || '') });
    if(s.indexOf('/api/anthropic') >= 0 || s.indexOf('/api/openai') >= 0){
      var body = JSON.parse(o.body), isA = s.indexOf('anthropic') >= 0;
      window.__bodies.push(body);
      if(window.__mode === 'fail')
        return Promise.resolve(new Response(JSON.stringify({ error: { message: '試験の失敗' } }), { status: 500, headers: { 'Content-Type': 'application/json' } }));
      if(!body.stream){
        var j = isA ? { content: [{ type: 'text', text: 'JSONの答えです。' }] } : { choices: [{ message: { content: 'JSONの答えです。' } }] };
        return Promise.resolve(new Response(JSON.stringify(j), { status: 200, headers: { 'Content-Type': 'application/json' } }));
      }
      var parts = ['結論から言うと、できます。', '理由は二つあります。一つ目は準備が整っていることで、', '二つ目は予算があることです。'];
      var enc = new TextEncoder();
      var rs = new ReadableStream({ start: function(c){
        var i = 0;
        function step(){
          if(i < parts.length){
            var ev = isA ? { type: 'content_block_delta', delta: { type: 'text_delta', text: parts[i] } } : { choices: [{ delta: { content: parts[i] } }] };
            c.enqueue(enc.encode('data: ' + JSON.stringify(ev) + '\n\n')); i++; setTimeout(step, 700);
          } else {
            window.__streamEnd = performance.now();
            c.enqueue(enc.encode(isA ? 'data: {"type":"message_stop"}\n\n' : 'data: [DONE]\n\n')); c.close();
          }
        }
        step();
      } });
      return Promise.resolve(new Response(rs, { status: 200, headers: { 'Content-Type': 'text/event-stream' } }));
    }
    return of.apply(this, arguments);
  };
  localStorage.setItem('trisight_dig_saved', JSON.stringify({ rows: [{ id: 'x1', title: '試験用の事業再構築補助金', amount: '上限500万円' }] }));
})();
"""

async def test(p):
    s = Screen()
    pg = await s.open(p, 'TriSight_v5.html')
    await pg.add_init_script(INIT)
    async def tt(route):
        await route.fulfill(status=200, content_type='audio/mpeg', body=b'', headers={'x-tts-route': 'vertex'})
    await pg.route('**/api/tts*', tt)
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT); H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        await pg.goto('http://127.0.0.1:%d/TriSight_v5.html' % srv.server_address[1]); await pg.wait_for_timeout(1500)
        await pg.evaluate("(function(){var g=document.getElementById('openGate'); if(g) g.remove(); document.documentElement.className=document.documentElement.className.replace(/\\s*openLocked/g,'');})()")
        await pg.evaluate("document.getElementById('tkOpen').click()")
        # ① 声の会話：聞き取りは試験の側で1回だけ質問を渡す
        await pg.evaluate("""(function(){
          window.__heard = 0;
          TriVoice.listen = function(o){ if(window.__heard++ === 0) setTimeout(function(){ o.onText('事業再構築補助金は取れますか'); }, 100); };
          TriVoice.stopListen = function(){};
        })()""")
        await pg.evaluate("document.getElementById('tkTalk').click()")
        await pg.wait_for_timeout(4500)
        log = await pg.evaluate("window.__log"); end = await pg.evaluate("window.__streamEnd || 0")
        tts = [x for x in log if '/api/tts' in x['u']]
        assert any('はい。' in x['b'] for x in tts), '受け止めの一言「はい。」の声を頼んでいません：' + str([x['b'][:40] for x in tts])
        first = [x for x in tts if '結論から言うと' in x['b']]
        assert first and end and first[0]['t'] < end, '最初の一文の声が、流れが終わる前に頼まれていません'
        bubble = await pg.evaluate("Array.prototype.map.call(document.querySelectorAll('#tkLog .tk-ai'), function(d){ return d.textContent; }).join('|')")
        assert '二つ目は予算があることです。' in bubble and '結論から言うと' in bubble, '吹き出しに全文が出ていません：' + bubble
        b0 = (await pg.evaluate("window.__bodies"))[0]
        sysText = b0.get('system') or (b0.get('messages') or [{}])[0].get('content', '')
        assert b0.get('stream') is True, '中継へ stream で頼んでいません'
        assert '最初の一文で結論' in sysText, '声の答えの決まりが添えられていません'
        # ③ トライゲイトの記録
        assert '【トライゲイトの記録】' in sysText and '試験用の事業再構築補助金' in sysText, 'トライゲイトの記録が秘書に渡っていません'
        await pg.evaluate("document.getElementById('tkTalk').click()")   # 会話を終える
        await pg.wait_for_timeout(300)
        # ② 文字で送ったとき
        n0 = len([x for x in await pg.evaluate("window.__log") if '/api/tts' in x['u']])
        await pg.evaluate("(function(){ document.getElementById('tkText').value = '補助金の締切はいつですか'; document.getElementById('tkSend').click(); })()"); await pg.wait_for_timeout(3500)
        log = await pg.evaluate("window.__log")
        n1 = len([x for x in log if '/api/tts' in x['u']])
        assert n1 == n0, '文字で送ったのに声を頼んでいます'
        b1 = (await pg.evaluate("window.__bodies"))[-1]
        sys1 = b1.get('system') or (b1.get('messages') or [{}])[0].get('content', '')
        assert '最初の一文で結論' not in sys1, '文字で送ったのに声の答えの決まりが添えられています'
        bubble = await pg.evaluate("Array.prototype.map.call(document.querySelectorAll('#tkLog .tk-ai'), function(d){ return d.textContent; }).join('|')")
        assert bubble.count('二つ目は予算があることです。') >= 2, '文字で送った答えが出ていません'
        # ④ 新しいモデルが失敗したとき
        await pg.evaluate("window.__mode = 'fail'; window.__bodies = []; window.__tsFailSaidAt = 0")
        await pg.evaluate("(function(){ document.getElementById('tkText').value = '失敗の試験です'; document.getElementById('tkSend').click(); })()"); await pg.wait_for_timeout(2500)
        bodies = await pg.evaluate("window.__bodies"); prim = await pg.evaluate("TS_MODELS.nagisa.primary")
        assert [b.get('model') for b in bodies] == [prim], '失敗のとき前のモデルも呼んでいます：' + str([b.get('model') for b in bodies])
        st = await pg.evaluate("document.getElementById('tkStatus').textContent")
        assert '自動の切り替えは行いません' in st, '状態欄に止めた知らせが出ていません：' + st
        log = await pg.evaluate("window.__log")
        assert any('/api/tts' in x['u'] and '切り替えずに' in x['b'] for x in log), '失敗を秘書の声で知らせていません'
        # ⑤ ワークフローの口の失敗も声で知らせる
        await pg.evaluate("window.__log = []; window.__tsFailSaidAt = 0")
        msg = await pg.evaluate("(async function(){ try{ await tsCallAnthropic('nagisa', 's', 'u'); return 'NOERR'; }catch(e){ return String(e.message); } })()")
        assert '自動の切り替えは行いません' in msg, 'ワークフローの口が止まっていません：' + msg
        await pg.wait_for_timeout(800)
        log = await pg.evaluate("window.__log")
        assert any('/api/tts' in x['u'] and 'なぎさです' in x['b'] for x in log), 'ワークフローの失敗を秘書の声で知らせていません'
        assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
        print('秘書と話す：書きながら話す・「はい。」・トライゲイトの記録・失敗の声の知らせ を確認')
    finally:
        srv.shutdown(); await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
