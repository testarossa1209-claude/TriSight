# -*- coding: utf-8 -*-
"""トライサイト本体 2026-12-22-03（アゴラの進め方・「昇華させる」・TriAgora.js 1.5）の試験。中継は試験の側で答える（札と中身は作り物）。
① 「昇華させる」：いまどこかを画面に出し、済むたびに中身を出す。終わると、まとめ・第三者委員会・ゼウスの判断が出る。途中の中身は折りたたみで残る
② 1回の頼みに1つずつ。済んだ分の一覧・資料・会議のここまでを付ける。数えた回数と上限が報告に出る
③ 途中で失敗したら止めて知らせ、もう一度押すと済んだ所の続きから進む。前のAIは呼ばない
④ 話を続けると前のまとめ（途中の中身ごと）は「前のまとめ」に残り、v1.9 から判断の欄は無い。秘書には案が渡り、第三者の意見は渡らない
⑤ AIだけの会議も同じ進め方で進み、閉じても続きから進む
⑥ 中継が新しくないとき：「昇華させる」は使えない旨を出す。AIだけの会議は前の進め方で終わり、その旨が記録に残る
⑦ 前の形の記録が開ける。画面で誤りが出ない"""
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
        var o2 = { ok: true, step: { s: 's' + at, k: ks[at], n: (at + 1) + 'つ目', t: '中身' + at }, next: nx(at + 1), max: 9 };
        if(at === 2){ o2.sum = '結論の案\n新しい案。\n昇華した考え\n生まれた考え。'; o2.by = 'azusa'; o2.plan = '新しい案。'; } if(at === 3) o2.third = '条件付きでよい。第三者の印。';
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
        await opn(); await ev("(function(){localStorage.setItem('__relay','here');localStorage.setItem('trisight_access_code','x')})()"); await opn()
        await pg.click('#tkOpen'); await say('なぎさ、アゴラで話そ')
        await pg.click('#agBar button:has-text("昇華させる")'); await pg.wait_for_timeout(200); assert '議題を話してから' in await pg.inner_text('#tkStatus'), '話が無いのに始まりました'
        await say('みんなアゴラに来て'); await say('来期の人材確保をどうするか')
        # ③ 3つ目で止まる
        await ev("window.__dfail=2; window.__b=[]; window.__dwait=500"); await pg.click('#agBar button:has-text("昇華させる")'); await pg.wait_for_timeout(1300)
        assert '2つ目（2／4）' in await pg.inner_text('#tkStatus') and '中身0' in await pg.inner_text('#agLog'), 'いまどこかが出ていません：' + await pg.inner_text('#tkStatus')
        await shot('dan_1.png'); await pg.wait_for_timeout(1900); await ev("window.__dwait=60")
        t = await pg.inner_text('#tkStatus'); assert '試験の失敗' in t and '続きから進みます' in t, '失敗を知らせていません：' + t
        r = await ev("TriAgora.all()[0]"); assert len(r['dan']['steps']) == 2 and not r['dan']['fin'] and not r['sum'] and r['dan']['calls'] == 4, '途中の記録が違います：' + json.dumps(r['dan'], ensure_ascii=False)
        assert not await ev("window.__b.length"), '失敗のあとに別の口でAIを呼んでいます'
        # ①② 続きから
        await ev("window.__dfail=-1; window.__dan=[]"); await pg.click('#agBar button:has-text("昇華させる")'); await pg.wait_for_timeout(1000)
        q = [x for x in await ev("window.__dan") if not x.get('peek')]; assert [len(x['done']) for x in q] == [2, 3], '続きから進んでいません'
        assert '来期の人材確保' in q[0]['before'] and q[0]['ex'] and q[0]['done'][0] == {'s': 's0', 't': '中身0'}, '渡している中身が違います'
        t = await pg.inner_text('#agLog'); assert all(x in t for x in ['新しい案。', '第三者の印', '起案の材料にする', '途中の中身を見る（4件）']), '終わった画面がそろっていません：' + t
        await pg.wait_for_timeout(400); await shot('dan_2.png')
        r = await ev("TriAgora.all()[0]"); assert r['dan']['fin'] and r['dan']['calls'] == 6 and r['third'], '記録が違います'
        # ④
        await ev("window.__b=[]"); await say('その案の費用は'); b = await ev("window.__b"); assert b and '昇華させた案：新しい案。' in b[0]['usr'] and not any('第三者の印' in x['usr'] for x in b), '次の話に案が渡っていないか、第三者の意見が渡っています'
        r = await ev("TriAgora.all()[0]"); assert r['past'][0]['dan']['fin'] and 'dan' not in r and not r['sum'] and await pg.locator('.ag-zeus').count() == 0, '前のまとめの残し方が違います'
        await say('まとめて'); await pg.wait_for_timeout(700); assert '総意' in (await ev("TriAgora.all()[0].sum")), '「まとめる」が前と変わりました'
        await pg.click('#agBar button:has-text("報告と記録")'); await pg.click('#agLog .ag-item'); await pg.wait_for_timeout(300)
        assert '1回目のまとめ' in await pg.inner_text('#agLog') and await pg.locator('#agLog details.ag-dan').count() == 1, '前の中身が記録から見られません'
        await pg.click('#agBar button:has-text("戻る")'); await pg.click('#agBar button:has-text("アゴラを出る")')
        # ⑤
        await ev("window.__dfail=1"); await say('夜勤の負担を減らす案を、アゴラで話し合っておいて'); await pg.wait_for_timeout(700)
        r = await ev("TriAgora.all()[0]"); assert r['state'] == 'fail' and '試験の失敗' in r['err'] and len(r['dan']['steps']) == 1, 'AIだけの会議が失敗で止まっていません'
        await ev("(function(){var r=TriAgora.all()[0]; r.state='run'; localStorage.setItem('trisight_agora_r_'+r.id, JSON.stringify(r))})()"); await opn(); await pg.wait_for_timeout(1200)
        r = await ev("TriAgora.all()[0]"); assert r['state'] == 'done' and len(r['dan']['steps']) == 4 and r['sum'] and r['third'], '閉じた会議が続きから進んでいません：' + json.dumps(r, ensure_ascii=False)
        await pg.wait_for_timeout(200); await pg.click('#agLeft'); await pg.click('#agDraw .ag-item >> nth=0'); await pg.wait_for_timeout(400)
        t = await pg.inner_text('#agLog'); assert 'AIを呼んだ回数' in t and '上限9回' in t and '起案の材料にする' in t, '報告に回数か材料の欄がありません：' + t
        await pg.click('#agLog details.ag-dan summary'); assert '中身0' in await pg.inner_text('#agLog'); await shot('dan_3.png'); await pg.click('#agBar button:has-text("戻る")')
        # ⑥
        await ev("localStorage.setItem('__relay','old')"); await opn(); await pg.click('#tkOpen'); await say('つかさ、アゴラで話そ'); await say('研修の進め方')
        await pg.click('#agBar button:has-text("昇華させる")'); await pg.wait_for_timeout(400); assert '中継がまだ新しくない' in await pg.inner_text('#tkStatus'), await pg.inner_text('#tkStatus')
        await pg.click('#agBar button:has-text("アゴラを出る")'); await say('送迎の組み方を、アゴラで話し合っておいて'); await pg.wait_for_timeout(1500)
        r = await ev("TriAgora.all()[0]"); assert r['state'] == 'done' and '総意' in r['sum'] and any('前の進め方' in m['t'] for m in r['log']) and 'dan' not in r, '前の進め方で終わっていません：' + json.dumps(r, ensure_ascii=False)
        # ⑦
        await say('アゴラの記録を見せて'); await pg.wait_for_timeout(300); assert '総意' in await pg.inner_text('#agLog')
        assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
        print('昇華させる・AIだけの会議の新しい進め方・続きから・前の形 を確認')
    finally:
        srv.shutdown(); await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
