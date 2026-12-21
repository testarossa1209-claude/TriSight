# -*- coding: utf-8 -*-
"""トライサイト本体 2026-12-22-02（アゴラのゼウスの判断・TriAgora.js 1.4）の試験。中継は試験の側で答える（鍵は作り物）。
① まとめの下に「上申中（まだ使えません）」と3つのボタン。使う側の確かめ（TriAgora.usable）は通らない。まとめを写すと頭に「上申中」が付く
② 「利用する」は毎回鍵を求める。違えば決まらない。端末が覚えている鍵（tritime_zkey）は読まない・送らない。合えば「利用できます」、関所も通る。打った鍵はどこにも残らない
③ まとめが書き換わったら上申中に戻り、関所も止める。話が続いたら前の判断は前のまとめに付いて残る
④ 却下・再考は理由が要る。理由は中継へ送らない。再考は理由を添えて秘書に戻せる
⑤ 「報告と記録」からも同じ判断ができる
⑥ 中継が古い・つながらないときは使えないまま。中継を使えない利用者（403）には欄を出さず、写しにも手を加えない
⑦ 画面で誤りが出ない"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT, SHOTS

INIT = r"""
(function(){
  var of = window.fetch; window.__b = []; window.__tts = []; window.__fail = false;
  window.fetch = function(u, o){
    var s = typeof u === 'string' ? u : ((u && u.url) || '');
    if(s.indexOf('/api/gate') >= 0 && String((o && o.body) || '').indexOf('"task":"agora"') >= 0){
      var q = JSON.parse(o.body).payload, m = localStorage.getItem('__relay') || ''; window.__ops = (window.__ops || []).concat([q.op]);
      if(!m) return Promise.resolve(new Response('{"error":"x"}', { status: 403 }));
      if(q.op.indexOf('zeus_') === 0){
        window.__z = (window.__z || []).concat([o.body]); var D = JSON.parse(localStorage.getItem('__zdb') || '{}'), rs = function(x, st){ return Promise.resolve(new Response(JSON.stringify(x), { status: st || 200 })); };
        if(m === 'old') return rs({ error: '指定が正しくありません' }, 400);
        if(q.op === 'zeus_get'){ var z = D[q.id] || null; return rs({ ok: true, z: z, usable: !!(z && z.v === 'use' && z.hash === q.hash) }); }
        if(q.v === 'use' && q.phrase !== 'つくりものの鍵です') return rs({ error: 'ゼウスキーが違います。あと4回間違えると、15分止まります。' }, 401);
        D[q.id] = { id: q.id, hash: q.hash, v: q.v, at: Date.now(), dev: '試験PC' }; localStorage.setItem('__zdb', JSON.stringify(D)); return rs({ ok: true, z: D[q.id], usable: q.v === 'use' });
      }
      var a = { ok: true }; if(q.op === 'put'){ a.to = m === 'pc' ? 'other' : 'here'; a.name = 'ラップトップ'; localStorage.setItem('__box', JSON.stringify([q.rec])); }
      if(q.op === 'list'){ a.me = m === 'lap'; a.name = 'ラップトップ'; a.recs = a.me ? JSON.parse(localStorage.getItem('__box') || '[]') : []; }
      if(q.op === 'ack') localStorage.removeItem('__box'); if(q.op === 'recv') a.me = true;
      return Promise.resolve(new Response(JSON.stringify(a), { status: 200 }));
    }
    if(s.indexOf('/api/tts') >= 0) window.__tts.push(String((o && o.body) || ''));
    if(s.indexOf('/api/anthropic') >= 0 || s.indexOf('/api/openai') >= 0){
      var b = JSON.parse(o.body), isA = s.indexOf('anthropic') >= 0, sys = isA ? b.system : b.messages[0].content, usr = b.messages[b.messages.length - 1].content;
      window.__b.push({ v: isA ? 'a' : 'o', model: b.model, sys: sys, usr: usr });
      if(window.__fail) return Promise.resolve(new Response(JSON.stringify({ error: { message: '試験の失敗' } }), { status: 500, headers: { 'Content-Type': 'application/json' } }));
      var w = (sys.match(/秘書「(.+?)」です/) || [])[1] || '委員会';
      var t = sys.indexOf('第三者委員会「') >= 0 ? '条件付きでよい。第三者の印。' : sys.indexOf('報告にまとめる役') >= 0 ? '総意\n進める。\n根拠\n話し合いのとおり。\n割れた点\n費用の見方。' : w + 'の意見です。';
      var j = isA ? { content: [{ type: 'text', text: t }] } : { choices: [{ message: { content: t } }] };
      return new Promise(function(r){ setTimeout(function(){ r(new Response(JSON.stringify(j), { status: 200, headers: { 'Content-Type': 'application/json' } })); }, 60); });
    }
    return of.apply(this, arguments);
  };
})();
"""
UNLOCK = "(function(){var g=document.getElementById('openGate'); if(g) g.remove(); document.documentElement.className=document.documentElement.className.replace(/\\s*openLocked/g,'');})()"

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriSight_v5.html'); await pg.add_init_script(INIT)
    async def tt(route): await route.fulfill(status=200, content_type='audio/mpeg', body=b'')
    await pg.route('**/api/tts*', tt)
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT)); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ev = pg.evaluate
    async def opn():
        await pg.goto('http://127.0.0.1:%d/TriSight_v5.html' % srv.server_address[1]); await pg.wait_for_timeout(1200); await ev(UNLOCK)
    async def say(t):
        await pg.fill('#tkText', t); await pg.click('#tkSend'); await pg.wait_for_timeout(900)
    async def shot(n):
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, n))
    KEY = 'つくりものの鍵です'
    async def zt(): return await pg.inner_text('#agLog .ag-zeus')
    async def btn(t): await pg.click('#agLog .ag-zeus button:has-text("%s")' % t); await pg.wait_for_timeout(350)
    async def use(k):
        await btn('利用する'); assert await pg.evaluate("getComputedStyle(document.querySelector('.zKey')).webkitTextSecurity") == 'disc', '鍵が伏せ字になっていません'
        await pg.fill('.zKey', k)
    async def ok(): return await ev("TriAgora.usable(TriAgora.all()[0].id).then(function(u){return u.ok})")
    async def copied(): return await ev("""(function(){ var b=document.querySelectorAll('#agLog .ag-sum'); b=b[b.length-1]; var s=getSelection(); s.removeAllRanges(); var r=document.createRange(); r.selectNodeContents(b); s.addRange(r);
      var d=new DataTransfer(), e=new ClipboardEvent('copy',{clipboardData:d,bubbles:true,cancelable:true}); b.dispatchEvent(e); return d.getData('text/plain'); })()""")
    try:
        await opn(); await ev("(function(){localStorage.setItem('__relay','here');localStorage.setItem('trisight_access_code','x');localStorage.setItem('tritime_zkey','OBOETA-KAGI')})()"); await opn()
        await pg.click('#tkOpen'); await say('なぎさ、アゴラで話そ'); await say('来期の人材確保をどうするか'); await say('まとめて'); await pg.wait_for_timeout(700)
        # ①
        t = await zt(); assert '上申中（まだ使えません）' in t and all(x in t for x in ['利用する', '却下する', '再考させる']), '上申中の表示か判断のボタンがありません：' + t
        assert not await ok(), '判断の前なのに使えてしまいます'
        assert (await copied()).startswith('【上申中'), '判断前のまとめを写しても断りが付きません'
        await shot('zeus_1.png')
        # ②
        await use('ちがう鍵ですよ'); await btn('決める'); t = await zt()
        assert '違います' in t and '上申中' in t and not await ok(), '違う鍵で決まったか、知らせが出ていません：' + t
        await use(KEY); await shot('zeus_2.png'); await btn('決める'); t = await zt()
        assert '利用できます' in t and await ok(), '正しい鍵で決まりません：' + t
        assert not (await copied()), '決まったまとめの写しに断りが付きました'
        await shot('zeus_3.png')
        await btn('利用する'); assert await pg.locator('.zKey').count() == 1 and (await pg.input_value('.zKey')) == '', '2回目に鍵を求めていません'
        await btn('やめる')
        z = await ev("window.__z.join()"); ls = await ev("(function(){var o={};for(var i=0;i<localStorage.length;i++){var k=localStorage.key(i);if(k!=='tritime_zkey')o[k]=localStorage.getItem(k)}return JSON.stringify(o)+document.body.innerHTML})()")
        assert 'OBOETA-KAGI' not in z, '端末が覚えている鍵を送っています'
        assert KEY not in ls, '打った鍵が端末か画面に残っています'
        assert '進める。' not in z, 'まとめの本文を中継へ送っています'
        # ③
        rid = await ev("TriAgora.all()[0].id")
        await ev("(function(){var r=TriAgora.all()[0]; r.sum+='足した'; localStorage.setItem('trisight_agora_r_'+r.id, JSON.stringify(r))})()")
        assert not await ok(), 'まとめが書き換わったのに使えてしまいます'
        await say('もう少し続けたい'); assert await pg.locator('.ag-zeus').count() == 0, '話が続いたのに前の判断が残っています'
        r = await ev("(i)=>TriAgora.load(i)", rid); assert r['past'][0]['zeus']['v'] == 'use' and 'zeus' not in r, '前の判断が前のまとめに付いていません'
        await say('まとめて'); await pg.wait_for_timeout(700); t = await zt(); assert '上申中（まだ使えません）' in t, '新しいまとめが上申中になっていません：' + t
        # ④
        await btn('却下する'); assert '理由を一言' in await zt(), '理由なしで却下できます'
        await pg.fill('.zNote', '費用の根拠が弱い'); await btn('却下する'); t = await zt(); assert '却下（使えません）' in t and '費用の根拠が弱い' in t and not await ok(), '却下になりません：' + t
        await pg.fill('.zNote', '現場の手間を見直す'); await btn('再考させる'); t = await zt(); assert '再考中' in t, '再考になりません：' + t
        assert '費用の根拠' not in await ev("window.__z.join()"), '理由を中継へ送っています'
        await btn('もう一度話し合わせる'); await pg.wait_for_timeout(700)
        r = await ev("(i)=>TriAgora.load(i)", rid); assert any('現場の手間を見直す' in m['t'] and m['k'] == 'me' for m in r['log']), '再考の理由が秘書に渡っていません'
        # ⑤
        await say('まとめて'); await pg.wait_for_timeout(700)
        await pg.click('#agBar button:has-text("アゴラを出る")'); await say('アゴラの記録を見せて'); await pg.click('#agLog .ag-item'); await pg.wait_for_timeout(400)
        assert '上申中（まだ使えません）' in await zt(), '記録の画面に判断の欄がありません'
        await pg.fill('.zNote', '順番を直す'); await btn('再考させる'); n = await ev("TriAgora.all().length"); await btn('もう一度話し合わせる'); await pg.wait_for_timeout(1500)
        q = await ev("TriAgora.all()"); assert len(q) == n + 1 and '順番を直す' in q[0]['topic'] and q[0]['mode'] == 'back', '記録から再考に戻せません'
        # ⑥
        await ev("localStorage.setItem('__relay','old')"); await opn(); await pg.click('#tkOpen'); await say('アゴラの記録を見せて'); await pg.click('#agBar button:has-text("報告と記録")'); await pg.click('#agLog .ag-item >> nth=-1'); await pg.wait_for_timeout(400)
        t = await zt(); assert '上申中' in t and '確かめられませんでした' in t and not await ok(), '中継が古いときに使えてしまいます：' + t
        await ev("localStorage.setItem('__relay','')"); await opn(); await pg.click('#tkOpen'); await say('アゴラの記録を見せて'); await pg.click('#agBar button:has-text("報告と記録")'); await pg.click('#agLog .ag-item >> nth=-1'); await pg.wait_for_timeout(400)
        assert await pg.locator('.ag-zeus').count() == 0 and not (await copied()), '中継を使えない利用者に判断の欄か断りが出ています'
        assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
        print('ゼウスの判断（毎回の鍵・上申中・関所・書き換え・却下・再考）を確認')
    finally:
        srv.shutdown(); await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
