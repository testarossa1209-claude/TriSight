# -*- coding: utf-8 -*-
"""トライサイト本体 2026-12-23-01（アゴラの途中の関所・会議を止める・途中を見せる・TriAgora.js 1.6）の試験。中継は試験の側で答える（札と中身は作り物）。
① AIだけの会議：始めたらその場で途中が出て、1つ済むごとに足される。終わったら「報告を読む」で報告へ
② 読むために自分で送ったら、次が届いても画面を動かさない
③ 「会議を止める」：いまの1人が終わった所で止まり、報告は出ない。続きから再開できる
④ 中継が「議題から外れた」と答えたら止まり、報告で知らせる。「利用する」の欄は出ない。「続けさせる」で続きから進み、その旨を中継へ渡す
⑤ 起案者も入る会議（昇華させる）でも、止める・外れて止まる・続けさせる
⑥ 途中を見ているときに話しかけると「秘書と話す」へ戻る。画面で誤りが出ない"""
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
        await pg.click('#tkOpen'); await ev("window.__dwait=900"); await say('夜勤の負担を減らす案を、アゴラで話し合っておいて'); await pg.wait_for_timeout(300)
        t = await txt('#agLog'); assert 'いま：' in t and '中身0' not in t, '始めたのに途中が出ていません：' + t
        await pg.wait_for_timeout(900); t = await txt('#agLog'); assert '中身0' in t and '中身1' not in t and '（1件）' in t, '1つ目が足されていません：' + t
        await pg.wait_for_timeout(950); await shot('sekisho_1.png'); assert '中身1' in await txt('#agLog')
        await pg.wait_for_timeout(2300); t = await txt('#agLog'); assert '話し合いが終わりました' in t and '中身3' in t and await pg.locator('#agStop').count() == 0, '終わりが出ていません：' + t
        assert await pg.locator('#agReport').count() == 1, '報告の知らせが出ていません'
        await pg.click('#agNow button'); await pg.wait_for_timeout(300); assert '新しい案。' in await txt('#agLog') and '上申中' in await txt('#agLog')
        # ②
        await pg.click('#agBar button:has-text("戻る")'); await ev("window.__long=1"); await say('送迎の組み方を、アゴラで話し合っておいて'); await pg.wait_for_timeout(1900)
        await ev(L + ".scrollTop = 30"); await pg.wait_for_timeout(1100); assert await ev(L + ".scrollTop") == 30, '読んでいる所が動きました'
        await pg.wait_for_timeout(1500); await ev("window.__long=0"); assert (await ev(rec))['state'] == 'done'
        await ev("(function(){var b=document.querySelector('#agReport button:last-child'); if(b) b.click()})()"); await pg.click('#agBar button:has-text("戻る")')
        # ③
        await say('研修の進め方を、アゴラで話し合っておいて'); await pg.click('#agStop'); assert '止めています' in await txt('#agStop')
        await pg.wait_for_timeout(1300); r = await ev(rec); assert r['state'] == 'stop' and len(r['dan']['steps']) <= 2 and r['seen'], '止まっていません：' + json.dumps(r, ensure_ascii=False)
        n = len(r['dan']['steps']); await pg.wait_for_timeout(1200); assert len((await ev(rec))['dan']['steps']) == n and '止めました' in await txt('#agLog') and await pg.locator('#agReport').count() == 0
        await ev("window.__dwait=60; window.__dan=[]"); await pg.click('#agNow button'); await shot('sekisho_2.png'); await pg.click('#agLog button:has-text("続きから再開する")'); await pg.wait_for_timeout(1000)
        r = await ev(rec); assert r['state'] == 'done' and len((await ev("window.__dan"))[0]['done']) == n and r['third'], '続きから進んでいません'
        await ev("(function(){var b=document.querySelector('#agReport button:last-child'); if(b) b.click()})()"); await pg.click('#agBar button:has-text("戻る")')
        # ④
        await ev("window.__doff=1; window.__dwait=400"); await say('会議の進め方を、アゴラで話し合っておいて'); await pg.click('#agBar button:has-text("報告と記録")'); await pg.wait_for_timeout(900)
        r = await ev(rec); assert r['state'] == 'off' and r['dan']['stop'] == 'off' and not r['third'] and '議題から外れたため止めました' in await txt('#agReport'), '外れて止まっていません：' + json.dumps(r, ensure_ascii=False)
        await pg.click('#agReport button:has-text("報告を読む")'); await pg.wait_for_timeout(300); t = await txt('#agLog'); assert '途中の関所で止めました' in t and '上申中' not in t and await pg.locator('.ag-zeus').count() == 0, t
        assert not (await ev("TriAgora.usable(" + rec + ".id)"))['ok']; await shot('sekisho_3.png')
        await ev("window.__dan=[]; window.__dwait=60"); await pg.click('#agLog button:has-text("続けさせる")'); await pg.wait_for_timeout(800)
        r = await ev(rec); q = await ev("window.__dan"); assert r['state'] == 'done' and all(x.get('pass') for x in q) and len(q[0]['done']) == 2 and '新しい案' in r['sum'] and '試験' not in r['err'] and 'stop' not in r['dan'], '続けさせられません：' + json.dumps(r, ensure_ascii=False)
        await ev("(function(){var b=document.querySelector('#agReport button:last-child'); if(b) b.click()})()"); await pg.click('#agBar button:has-text("戻る")')
        # ⑤
        await say('なぎさ、アゴラで話そ'); await say('来期の人材確保をどうするか'); await ev("window.__dwait=500; window.__doff=-1"); await pg.click('#agBar button:has-text("昇華させる")'); await pg.wait_for_timeout(300)
        await pg.click('#agStop'); await pg.wait_for_timeout(1300); assert '止めました' in await txt('#tkStatus') and await pg.locator('#agStop').count() == 0, await txt('#tkStatus')
        await ev("window.__dwait=60; window.__doff=2"); await pg.click('#agBar button:has-text("昇華させる")'); await pg.wait_for_timeout(700)
        t = await txt('#agLog'); assert '途中の関所で止めました' in t and '続けさせる' in t and await pg.locator('.ag-zeus').count() == 0, t
        await pg.click('#agLog button:has-text("続けさせる")'); await pg.wait_for_timeout(800); r = await ev(rec); assert r['third'] and r['dan']['fin'] and '上申中' in await txt('#agLog'), json.dumps(r, ensure_ascii=False)
        await pg.click('#agBar button:has-text("アゴラを出る")')
        # ⑥
        await ev("window.__dwait=900; window.__doff=-1"); await say('備品の置き場所を、アゴラで話し合っておいて'); await ev("window.__b=[]"); await say('今日の予定は')
        assert await ev("window.__b.length") and await pg.is_visible('#tkLog'), '話しかけても「秘書と話す」へ戻りません'
        await pg.wait_for_timeout(3000); assert (await ev(rec))['state'] == 'done', '裏の会議が止まりました'
        # ⑦（2026-12-23-02）誰の言葉かが見出しで分かれる。前の形の会議の見出しは変えない
        await ev("""(function(){ var r = TriAgora.all()[0]; r.id = 'shin_1'; r.at = Date.now() + 1000; r.topic = '新しい形の報告'; r.sum = '答え\\n枝を出す前に、続けるかを決める。\\n\\n最初の一歩\\n一件で試す。\\n\\n起案者への確認\\nありません\\n\\nパトリオットの指摘への答え\\n1 直しました。'; r.third = 'アゴラへの指摘\\n1 答えになっていません。'; localStorage.setItem('trisight_agora_r_shin_1', JSON.stringify(r)); })()""")
        await say('アゴラの記録を見せて'); await pg.click('#agLog .ag-item:has-text("新しい形の報告")'); await pg.wait_for_timeout(300); t = await txt('#agLog')
        assert 'アゴラの答え（AIを' in t and '会議の外からの単独の意見' in t and 'から起案者へ' not in t, '見出しが分かれていません：' + t
        await shot('jiritsu_1.png'); await pg.click('#agBar button:has-text("報告と記録")'); await pg.click('#agLog .ag-item:has-text("備品の置き場所")'); await pg.wait_for_timeout(300)
        t = await txt('#agLog'); assert 'から起案者へ' in t and 'アゴラの答え' not in t, '前の形の見出しが変わりました'
        assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
        print('途中を見せる・止める・途中の関所で止まる・続けさせる を確認')
    finally:
        srv.shutdown(); await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
