# -*- coding: utf-8 -*-
"""トライサイト本体 2026-12-21-02（アゴラ）の試験。中継（返答・声）は試験の側で答える。
① 声かけの読み取り：来て／話そ／みんな／AIだけ／記録／出る。ふつうの話は「秘書と話す」のまま
② 起案者も入る会議：呼んだAIだけが来て順に答える。途中で名前を呼ぶと加わる。一言ごとに記録へ入る
③ まとめは「総意・根拠・割れた点」。第三者委員会の意見は秘書に一度も渡らず、起案者に出る
④ AIだけの会議：最初の意見は互いに見ない→相手の意見を読んで書く→まとめ→第三者委員会→報告あり
⑤ 開いたときに「アゴラ会議の報告があります」と英語の声。読んだら出なくなる
⑥ 途中で閉じた会議は続きから進む（書き終わった意見は頼み直さない）。失敗したら前のAIを呼ばずに止めて知らせる
⑦ マル秘の資料はアゴラへ渡らない（2026-12-21-04から：管理用の端末以外。管理用の端末は test_TriSight_v5_agora_vault.py）
⑧ 報告の受け渡し（2026-12-21-03）：受ける端末が別に決まっていれば、会議をした端末では出さずに渡す。受ける端末では、届いた報告を残してから受け取ったと答え、
   画面に出し、iPhoneへの知らせを1回頼む。中継が使えないときは会議をした端末で出す（①〜⑥は中継が使えない形）"""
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
        await opn()
        # ①
        for t, act, who in [('あずさ、アゴラで話そ', 'join', ['azusa']), ('アゴラに来て', 'join', []), ('なぎさとつかさ、アゴラに来て', 'join', ['nagisa', 'tsukasa']), ('みんなアゴラに来て', 'join', ['azusa', 'nagisa', 'tsukasa']),
                            ('来期の人材確保について、アゴラで話し合っておいて', 'back', []), ('AIだけでアゴラで会議して', 'back', []), ('アゴラの報告を見せて', 'records', None),
                            ('アゴラって何ですか', None, None), ('会議に来てくれる人が少ない', None, None), ('みんなの給料の話をしたい', None, None)]:
            c = await ev("(t)=>TriAgora.parse(t,false)", t)
            assert (c or {}).get('act') == act, '声かけの読み取りが違います：%s → %s' % (t, c)
            if who is not None: assert c['who'] == who, '呼ばれたAIが違います：%s → %s' % (t, c)
        assert (await ev("TriAgora.parse('AIだけでアゴラで会議して',false).topic")) == '', '議題が無いのに議題ありと読んでいます'
        for t in ['人が来て困っている', '売上をまとめて出す方法は', '結論が出ない']:
            assert (await ev("(t)=>TriAgora.parse(t,true)", t)) is None, 'アゴラの中のふつうの話を命令と読んでいます：' + t
        # ②
        await pg.click('#tkOpen'); await say('あずさ、アゴラで話そ')
        assert await pg.inner_text('#tkTitle') == 'アゴラ', 'アゴラに替わっていません'
        await say('来期の人材確保をどうするか'); 
        names = await ev("Array.prototype.map.call(document.querySelectorAll('#agLog .tk-ai b'),function(x){return x.textContent})")
        assert names == ['あずさ（構想）'], '呼んだAIだけが答えていません：' + str(names)
        await say('つかさ、どう思う？')
        r = await ev("TriAgora.all()[0]")
        assert r['who'] == ['azusa', 'tsukasa'] and [m['k'] for m in r['log'] if m['k'] != 'note'] == ['me', 'azusa', 'me', 'tsukasa'], '途中の参加か記録が違います：' + json.dumps(r, ensure_ascii=False)
        assert 'あずさの意見です' in (await ev("window.__b[window.__b.length-1].usr")), '先の発言が渡っていません'
        # 2026-12-21-04：アゴラでは文字で話しても、答えた秘書の声で読み上げる（詳しくは test_TriSight_v5_agora_vault.py）
        assert await ev("window.__tts.length"), 'アゴラで答えた秘書の声を頼んでいません'
        # ③
        await say('まとめて'); await pg.wait_for_timeout(500)
        r = await ev("TriAgora.all()[0]"); assert '割れた点' in r['sum'] and '第三者の印' in r['third'], 'まとめか第三者委員会がありません'
        th = [b for b in await ev("window.__b") if '第三者委員会「' in b['sys']][0]
        sm = [b for b in await ev("window.__b") if '報告にまとめる役' in b['sys']][0]
        assert '秘書「' not in th['sys'], '第三者委員会に秘書の役目が混ざっています'; assert th['v'] != sm['v'], '第三者委員会のAIの選び方が違います'
        await shot('agora_live.png'); n = await ev("window.__b.length"); await say('では次に費用の話')
        assert not any('第三者の印' in b['usr'] + b['sys'] for b in (await ev("window.__b"))[n:]), '第三者委員会の意見が秘書へ渡っています'
        r = await ev("TriAgora.all()[0]"); assert r['past'][0]['third'], '前のまとめが記録から消えています'
        await pg.click('#agBar button:has-text("アゴラを出る")'); assert await pg.inner_text('#tkTitle') == '秘書と話す'
        n = await ev("window.__b.length"); await say('アゴラって何ですか'); assert (await ev("document.querySelectorAll('#tkLog .tk-ai').length")) == 1, 'ふつうの話が「秘書と話す」に戻っていません'
        # ④
        await ev("window.__b=[]"); await say('夜勤の負担を減らす案を、アゴラで話し合っておいて'); await pg.wait_for_timeout(1500)
        r = await ev("TriAgora.all()[0]"); assert r['mode'] == 'back' and r['state'] == 'done' and r['sum'] and r['third'], 'AIだけの会議が終わっていません：' + json.dumps(r, ensure_ascii=False)
        assert [(m['k'], m['r']) for m in r['log'] if m['k'] != 'note'][3:] == [('azusa', 2), ('nagisa', 2), ('tsukasa', 2)], '話し合いの順が違います'
        b = await ev("window.__b"); assert len(b) == 8 and all('の意見です' not in x['usr'] for x in b[:3]) and 'つかさ（最初の意見）' in b[3]['usr'], '最初の意見が互いに見えているか、次に渡っていません'
        # ⑤ 触っていたのですぐ知らせる→読まずに開き直しても出る→読むと消える
        assert '未読1' in await pg.inner_text('#agLeft'), '札が出ていません'
        t0 = await ev("window.__tts")   # 2026-12-24：声は1つの報告につき1回だけ（終わった時に言ったら、開き直しても言わない）
        await opn(); await pg.wait_for_timeout(1500)
        assert '未読1' in await pg.inner_text('#agLeft'), '開いたときに札が出ていません'
        await pg.mouse.click(600, 5); await pg.wait_for_timeout(600)
        assert sum('Agora Meeting. Report Ready.' in x for x in t0 + await ev("window.__tts")) == 1, '英語の声が1回ではありません：' + str(await ev("window.__tts"))
        await shot('agora_report.png'); await pg.click('#agLeft'); await pg.click('#agDraw .ag-item >> nth=0'); await pg.wait_for_timeout(300)
        body = await pg.inner_text('#agLog'); assert all(x in body for x in ['総意', '第三者の印', 'なぎさの意見です']), '報告の中身がそろっていません'
        await shot('agora_record.png'); await opn(); await pg.wait_for_timeout(1500); assert '未読' not in (await pg.inner_text('#agLeft') if await pg.query_selector('#agLeft') else ''), '読んだのにまた出ています'
        # ⑥
        await ev("""(function(){ var r=TriAgora.all()[0]; r.id='zz1'; r.at=Date.now(); r.state='run'; r.seen=false; r.sum=''; r.third=''; r.log=r.log.filter(function(m){return m.k!=='note'}).slice(0,4); localStorage.setItem('trisight_agora_r_zz1',JSON.stringify(r)); })()""")
        await opn(); await pg.wait_for_timeout(1500); r = await ev("TriAgora.load('zz1')")
        assert r['state'] == 'done' and len(r['log']) == 6 and await ev("window.__b.length") == 4, '続きから進んでいません'
        await ev("window.__fail=true; window.__b=[]"); await pg.evaluate("document.getElementById('tkPanel').classList.add('open')")
        await say('研修の進め方を、アゴラで話し合っておいて'); await pg.wait_for_timeout(500)
        r = await ev("TriAgora.all()[0]"); assert r['state'] == 'fail' and '試験の失敗' in r['err'] and len(await ev("window.__b")) == 3, '失敗で止まっていません：' + json.dumps(r, ensure_ascii=False)
        await pg.click('#agTodo'); assert '途中で止まりました' in await pg.inner_text('#agDraw')
        # ⑧
        await ev("Object.keys(localStorage).forEach(function(k){ if(k.indexOf('trisight_agora_r_')===0) localStorage.removeItem(k); }); localStorage.setItem('__relay','pc')")
        await opn(); await pg.click('#tkOpen'); await say('送迎の組み方を、アゴラで話し合っておいて'); await pg.wait_for_timeout(1500)
        r = await ev("TriAgora.all()[0]"); assert r['state'] == 'done' and r['sent'] == 'ラップトップ' and not await pg.query_selector('#agLeft'), '受ける端末が別なのに、この端末で報告しています'
        await say('アゴラの記録を見せて'); assert '報告はこの端末で受ける' in await pg.inner_text('#agLog'); await shot('agora_list.png')
        await ev("Object.keys(localStorage).forEach(function(k){ if(k.indexOf('trisight_agora_r_')===0) localStorage.removeItem(k); }); localStorage.setItem('__relay','lap')")
        await opn(); await pg.wait_for_timeout(1800)
        assert await pg.query_selector('#agLeft'), 'ラップトップに報告が届いていません'; await pg.click('#agLeft'); assert '送迎の組み方' in await pg.inner_text('#agDraw'), 'ラップトップに報告が届いていません'
        ops = await ev("window.__ops"); assert ops.count('ring') == 1 and ops.index('ack') < ops.index('ring'), '受け取りの順か、iPhoneへの知らせの回数が違います：' + str(ops)
        await pg.click('#agDraw .ag-item >> nth=0'); assert '第三者の印' in await pg.inner_text('#agLog')
        # ⑦
        src = open(os.path.join(ROOT, 'TriSight_v5.html'), encoding='utf-8').read(); assert 'TL.parts(q, pk, { noSecret: !trusted, vault: true })' in src   # 2026-12-21-04：管理用の端末以外はマル秘を渡さない
        got = await ev("""(function(){ return TriLearn.parts('x', function(q,c){ return c; }, { noSecret:true }).join(''); })()"""); assert '【マル秘の学習資料' not in got
        assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
        print('アゴラ：声かけ・会議・まとめ・第三者委員会・AIだけの会議・報告・続きから・失敗 を確認')
    finally:
        srv.shutdown(); await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
