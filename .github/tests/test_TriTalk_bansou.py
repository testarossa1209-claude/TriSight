# -*- coding: utf-8 -*-
"""トライトーク 2026-12-21-01（音声伴走の改修）の試験。中継（返答・声）は試験の側で答える。製品の画面は変えない。
① 中継が text/event-stream で少しずつ返したとき、吹き出しに全文が出て会話の記録に残る。
   最初の一文の声（/api/tts）が、流れが終わる前に頼まれている。受け止めの一言「はい。」の声も頼まれる
② 中継が従来どおりJSONで一度に返したときも、答えが出る
③ トライゲイトの控え（trisight_dig_saved・trisight_read_memo）があると、問いに関係するとき system に「【トライゲイトの記録】」が入る
④ 学習フォルダ（偽のフォルダ選び）：一般のフォルダを読むと状態欄に件数が出て、問いに関係すれば「【学習フォルダの資料】」が入る。
   マル秘のフォルダが開けない（鍵がかかっている）ときは、状態欄に「開けません」が出て、
   「【マル秘の学習フォルダ】いまは鍵がかかっている」の一文が入り、マル秘の資料は入らない
⑤ 画面の中で誤りが起きない"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT

INIT = r"""
(function(){
  /* 中継の代わり：少しずつ返す（text/event-stream）か、従来どおり JSON で一度に返す */
  var of = window.fetch;
  window.__log = []; window.__bodies = []; window.__mode = 'sse';
  window.fetch = function(u, o){
    var s = typeof u === 'string' ? u : ((u && u.url) || '');
    window.__log.push({ u: s, t: performance.now(), b: String((o && o.body) || '') });
    if(s.indexOf('/api/anthropic') >= 0 || s.indexOf('/api/openai') >= 0){
      var body = JSON.parse(o.body), isA = s.indexOf('anthropic') >= 0;
      window.__bodies.push(body);
      if(window.__mode === 'json' || !body.stream){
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
  /* 学習フォルダの偽物：一般は .txt を1つ返す。マル秘は中を見ようとすると例外（鍵がかかっている区画の代わり） */
  window.showDirectoryPicker = async function(opt){
    var slot = String((opt && opt.id) || '').indexOf('sec') >= 0 ? 'sec' : 'gen';
    function file(name, text){ return { kind: 'file', name: name, getFile: async function(){ return new File([text], name, { type: 'text/plain', lastModified: 1000 }); } }; }
    return {
      kind: 'directory', name: slot === 'sec' ? 'AI秘書学習_マル秘' : 'AI秘書学習',
      queryPermission: async function(){ return 'granted'; }, requestPermission: async function(){ return 'granted'; },
      values: slot === 'sec'
        ? function(){ var it = {}; it[Symbol.asyncIterator] = function(){ return { next: async function(){ throw new DOMException('locked', 'NotReadableError'); } }; }; return it; }
        : async function*(){ yield file('就業規則メモ.txt', '当社の就業規則の要点：有給休暇は入社半年後に十日付与する。試験用の学習資料です。'); }
    };
  };
})();
"""

async def test(p):
    s = Screen()
    async def tt(route):
        await route.fulfill(status=200, content_type='audio/mpeg', body=b'', headers={'x-tts-route': 'vertex'})
    pg = await s.open(p, 'TriTalk.html')
    await pg.add_init_script(INIT)
    await pg.route('**/api/tts*', tt)
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT); H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    await pg.goto('http://127.0.0.1:%d/TriTalk.html' % srv.server_address[1]); await pg.wait_for_timeout(1200)
    await pg.evaluate("""localStorage.removeItem('tritalk_convs_v1');
      localStorage.setItem('trisight_dig_saved', JSON.stringify({ rows: [{ id: 'x1', title: '介護ロボット導入支援補助金', amount: '上限100万円' }] }));
      localStorage.setItem('trisight_read_memo', JSON.stringify({ k1: { t: '介護ロボット導入支援補助金の公募要領：申請の締め切りは1月末。', at: '2026-12-20T00:00:00Z' } }));""")
    await pg.reload(); await pg.wait_for_timeout(1500)
    if await pg.query_selector('#ogGo'):
        await pg.click('#ogGo'); await pg.wait_for_timeout(2000)
    try:
        await pg.uncheck('#chimeOn')
        # ① 少しずつ返る答え
        await pg.click('#sec_nagisa'); await pg.evaluate("window.__log = []")
        await pg.fill('#txt', 'この計画は実行できますか'); await pg.click('#send'); await pg.wait_for_timeout(4500)
        t = await pg.inner_text('#log')
        full = '結論から言うと、できます。理由は二つあります。一つ目は準備が整っていることで、二つ目は予算があることです。'
        assert full in t, '吹き出しに全文が出ません：' + t[-200:]
        conv = await pg.evaluate("localStorage.getItem('tritalk_convs_v1') || ''")
        assert full in conv, '会話の記録に答えが残っていません'
        log = await pg.evaluate("window.__log")
        end = await pg.evaluate("window.__streamEnd")
        tts = [x for x in log if '/api/tts' in x['u']]
        assert any('"text":"はい。"' in x['b'] for x in tts), '受け止めの一言「はい。」の声を頼んでいません：' + str([x['b'][:40] for x in tts])
        first = [x for x in tts if '結論から言うと' in x['b']]
        assert first, '最初の一文の声を頼んでいません：' + str([x['b'][:40] for x in tts])
        assert first[0]['t'] < end, '最初の一文の声が、流れが終わってから頼まれています'
        body = (await pg.evaluate("window.__bodies"))[-1]
        assert body.get('stream') is True, '中継へ少しずつ返す頼み（stream）になっていません'
        assert '最初の一文で結論' in body.get('system', ''), '声の会話の答え方（結論から2〜3文）が渡っていません'
        # ② 従来どおり JSON で返る中継
        await pg.evaluate("window.__mode = 'json'")
        await pg.fill('#txt', 'もう一つ聞きます'); await pg.click('#send'); await pg.wait_for_timeout(2000)
        assert 'JSONの答えです。' in await pg.inner_text('#log'), '中継が一度に返したときに答えが出ません'
        await pg.evaluate("window.__mode = 'sse'")
        # ③ トライゲイトの記録
        await pg.fill('#txt', '介護ロボット導入支援補助金の締め切りはいつですか'); await pg.click('#send'); await pg.wait_for_timeout(4000)
        sysm = (await pg.evaluate("window.__bodies"))[-1].get('system', '')
        assert '【トライゲイトの記録】' in sysm and '1月末' in sysm, 'トライゲイトの記録が渡っていません'
        # ④ 学習フォルダ
        await pg.click('.gkTab[data-k="win"]'); await pg.wait_for_timeout(300)
        await pg.click('#fdPick_gen'); await pg.wait_for_timeout(800)
        st = await pg.inner_text('#fdState_gen')
        assert '1件の資料を読んでいます' in st, '一般の学習フォルダの状態に件数が出ません：' + st
        await pg.click('#fdPick_sec'); await pg.wait_for_timeout(800)
        st2 = await pg.inner_text('#fdState_sec')
        assert '開けません' in st2, 'マル秘の学習フォルダが開けないことが出ません：' + st2
        await pg.click('#gk_win .gkClose'); await pg.wait_for_timeout(200)
        await pg.fill('#txt', '有給休暇は何日付与されますか'); await pg.click('#send'); await pg.wait_for_timeout(4000)
        sysm = (await pg.evaluate("window.__bodies"))[-1].get('system', '')
        assert '【学習フォルダの資料】' in sysm and '十日付与' in sysm, '学習フォルダの資料が渡っていません'
        assert '【マル秘の学習フォルダ】いまは鍵がかかっている' in sysm, 'マル秘が開けないことが秘書に渡っていません'
        assert 'マル秘の学習資料「' not in sysm, '開けていないマル秘の資料が渡っています'
        ls = await pg.evaluate("JSON.stringify(Object.keys(localStorage).map(function(k){ return localStorage.getItem(k); }))")
        assert '十日付与' not in ls, '学習フォルダの中身が端末（localStorage）に残っています'
        # ⑤
        assert not s.errs, '画面の中で誤り：' + str(s.errs)
    finally:
        srv.shutdown(); await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
