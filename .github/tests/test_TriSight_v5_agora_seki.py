# -*- coding: utf-8 -*-
"""トライサイト本体 2026-12-23-03（アゴラの使う人の席・新しい議題・起案の印・空の会議の案内・TriAgora.js 1.8）の試験。中継は試験の側で答える。
① 登録端末では「宏史」、使えない利用者では「あなた」。空の会議に案内が2行出て、記録は残らない
② 席に着いて送る→一緒に話す（案内は消える）。外して送る→AIだけの会議が始まる
③ AIが1人のとき席を外すと、足りないAIが席に着き、その旨が出る。2人からは減らせない
④ 「新しい議題」：前の会議は記録に残り、席は引き継がれ、空の会議になる。記録を見ているときも出る。裏の会議は続く
⑤ 話の途中で席を外して送ると、最初の議題と、ここまでの話が渡る。記録を見ているときに送っても、勝手に会議を始めない
⑥ 「昇華させる」の最中の「新しい議題」は、先に止めるよう知らせる
⑦ 前からある空の記録は一覧に出さない（消さない）。起案の印は前の記録にも出る。AIの起案も名前で出せる。画面で誤りが出ない"""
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
      if(q.op === 'dan'){
        var js = function(x, st){ return new Promise(function(r){ setTimeout(function(){ r(new Response(JSON.stringify(x), { status: st || 200 })); }, window.__dwait || 60); }); };
        if(m === 'old') return js({ error: '指定が正しくありません' }, 400);
        window.__dan = (window.__dan || []).concat([q]); var ks = ['azusa','nagisa','tsukasa','third'], N = 4, at = q.done.length, nx = function(i){ return i < N ? { n: (i + 1) + 'つ目', k: ks[i], at: i + 1, of: N } : null; };
        if(q.peek) return js({ ok: true, next: nx(at), max: 9 });
        if(window.__dfail === at) return js({ error: 'アゴラの受け渡しでエラー: 試験の失敗' }, 502);
        if(at === 1 && !q.again && !window.__noagain) return js({ ok: true, again: true, next: nx(at), max: 9 });
        var o2 = { ok: true, step: { s: 's' + at, k: ks[at], n: (at + 1) + 'つ目', t: '中身' + at + (window.__long ? '\n長い行'.repeat(40) : '') }, next: nx(at + 1), max: 9 };
        if(window.__doff === at && !q.pass){ o2.next = null; o2.stop = 'off'; o2.sum = '途中で会議を止めました\n別の話になりました。'; o2.by = 'azusa'; o2.plan = '止めました。'; return js(o2); }
        if(at === 2){ o2.sum = '結論の案\n新しい案。\n昇華した考え\n生まれた考え。'; o2.by = 'azusa'; o2.plan = '新しい案。'; } if(at === 3 && q.pass){ o2.sum = '結論の案\n新しい案。'; o2.by = 'azusa'; o2.plan = '新しい案。'; } if(at === 3) o2.third = '条件付きでよい。第三者の印。';
        return js(o2);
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
    try:
        await opn(); await ev("(function(){localStorage.setItem('__relay','here');localStorage.setItem('trisight_access_code','x')})()"); await opn(); await ev("window.__noagain=1")
        L = "document.getElementById('agLog')"; rec = "TriAgora.all()[0]"
        async def txt(q): return await pg.inner_text(q)
        # ①
        await pg.click('#tkOpen'); await pg.click('#agEnter'); await pg.wait_for_timeout(400)
        t = await txt('#agGuide'); assert t.count('\n') == 1 and '「宏史」が濃い色' in t, '案内が違います：' + t
        assert (await txt('#agMe')).replace('\n', '') == '宏史起案' and 'AIだけで話し合う' not in await txt('#agBar') and await ev("TriAgora.all().length") == 0, await txt('#agBar')
        assert await ev("document.querySelector('#agBar .ag-seat').id") == 'agMe', '席が一番左にありません'
        await shot('seki_1.png')
        # ③
        await pg.click('#agMe'); await pg.wait_for_timeout(200); t = await txt('#tkStatus'); assert 'あずさ・なぎさ・つかさだけで' in t and 'あずさ・つかさも席に着けました' in t, t
        assert await pg.locator('#agBar .ag-seat.on').count() == 3
        await pg.click('#agBar .ag-seat:has-text("つかさ")'); await pg.click('#agBar .ag-seat:has-text("なぎさ")'); assert '2人以上' in await txt('#tkStatus') and await pg.locator('#agBar .ag-seat.on').count() == 2, await txt('#tkStatus')
        await pg.click('#agBar .ag-seat:has-text("つかさ")'); await pg.click('#agBar .ag-seat:has-text("つかさ")'); await pg.wait_for_timeout(100)
        # ② 外して送る
        await ev("window.__dwait=500; window.__dan=[]"); await say('看護師に長く続けてもらうには'); r = await ev(rec); assert r['mode'] == 'back' and r['state'] == 'run' and r['topic'] == '看護師に長く続けてもらうには' and r['by'] == 'me' and len(r['who']) == 3, json.dumps(r, ensure_ascii=False)
        assert '起案：宏史' in await txt('#agLog') and await pg.locator('#agNow').count() == 1, await txt('#agLog'); await shot('seki_2.png')
        # ⑤ 記録を見ているとき
        await say('別の話'); assert len(await ev("TriAgora.all()")) == 1 and '「新しい議題」を押してから' in await txt('#tkStatus') and await pg.input_value('#tkText') == '別の話', await txt('#tkStatus')
        # ④ 裏の会議は続く
        await pg.click('#agBar button:has-text("新しい議題")'); await pg.wait_for_timeout(200); assert await pg.locator('#agGuide').count() == 1 and await pg.locator('#agBar .ag-seat.on').count() == 3 and not await ev("document.getElementById('agMe').classList.contains('on')")
        await pg.wait_for_timeout(2300); assert (await ev(rec))['state'] == 'done', '裏の会議が止まりました'
        await ev("(function(){var b=document.querySelector('#agReport button:last-child'); if(b) b.click()})()")
        # ② 着いて送る
        await pg.click('#agMe'); await ev("window.__dwait=60; window.__b=[]"); await say('来期の人材確保をどうするか'); await pg.wait_for_timeout(500)
        r = await ev(rec); assert r['mode'] == 'live' and len(await ev("window.__b")) == 3 and await pg.locator('#agGuide').count() == 0, json.dumps(r, ensure_ascii=False)
        # ⑤ 途中で外す
        await pg.click('#agMe'); await ev("window.__dan=[]"); await say('続きを詰めておいて'); await pg.wait_for_timeout(700)
        q = (await ev("window.__dan"))[0]; assert q['topic'].startswith('来期の人材確保をどうするか') and '続きを詰めておいて' in q['topic'] and 'なぎさの意見です' in q['before'], json.dumps(q, ensure_ascii=False)
        await ev("(function(){var b=document.querySelector('#agReport button:last-child'); if(b) b.click()})()")
        # ⑥
        await pg.click('#agMe'); await ev("window.__dwait=500"); await pg.click('#agBar button:has-text("昇華させる")'); await pg.wait_for_timeout(300); await pg.click('#agBar button:has-text("新しい議題")')
        assert '先に「会議を止める」' in await txt('#tkStatus') and '来期の人材確保' in await txt('#agLog'), await txt('#tkStatus')
        await pg.click('#agStop'); await pg.wait_for_timeout(900); n = len(await ev("TriAgora.all()")); await pg.click('#agBar button:has-text("新しい議題")'); await pg.click('#agBar button:has-text("新しい議題")')
        assert len(await ev("TriAgora.all()")) == n and await pg.locator('#agGuide').count() == 1, '空の会議が記録に残りました'
        # ⑦
        await ev("""(function(){ var P = 'trisight_agora_r_', b = { at: Date.now() + 5000, mode: 'live', who: ['nagisa'], obs: '', topic: '', log: [{ k: 'note', t: 'なぎさがアゴラに来ました。' }], src: [], sum: '', third: '', state: 'live', seen: true, err: '' };
          b.id = 'kara_1'; localStorage.setItem(P + b.id, JSON.stringify(b)); b.id = 'mukashi_1'; b.topic = '昔の議題'; localStorage.setItem(P + b.id, JSON.stringify(b)); b.id = 'ai_1'; b.topic = 'AIの起案'; b.by = 'azusa'; localStorage.setItem(P + b.id, JSON.stringify(b)); })()""")
        await pg.click('#agBar button:has-text("報告と記録")'); t = await txt('#agLog'); assert '議題なし' not in t and '昔の議題' in t and await ev("!!localStorage.getItem('trisight_agora_r_kara_1')"), t
        await shot('seki_3.png'); await pg.click('#agLog .ag-item:has-text("昔の議題")'); assert '起案：宏史　席：宏史・なぎさ' in await txt('#agLog'), await txt('#agLog')
        await pg.click('#agBar button:has-text("報告と記録")'); await pg.click('#agLog .ag-item:has-text("AIの起案")'); assert '起案：あずさ' in await txt('#agLog')
        assert await pg.locator('#agBar button:has-text("新しい議題")').count() == 1
        # ① ほかの利用者
        await ev("localStorage.setItem('__relay','')"); await opn(); await pg.click('#tkOpen'); await pg.click('#agEnter'); await pg.wait_for_timeout(400); assert '「あなた」が濃い色' in await txt('#agGuide') and '宏史' not in await txt('#agBar'), await txt('#agBar')
        assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
        print('使う人の席・新しい議題・起案の印・案内 を確認')
    finally:
        srv.shutdown(); await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
