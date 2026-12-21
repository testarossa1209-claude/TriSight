# -*- coding: utf-8 -*-
"""トライサイト本体 2026-12-21-04（アゴラの保管庫・大きな窓・秘書の声）の試験。中継（返答・声・端末の区分）とフォルダは試験の側で答える。
① 管理用の端末（区分が「管理」で始まる）：アゴラで秘書へ、一般の学習フォルダとマル秘の学習フォルダの両方の資料が渡る
② それ以外の端末（区分「利用」）：一般は渡り、マル秘は渡らない
③ 保管庫が紐付いていないとき：アゴラの画面に「まだ紐付いていません」と選ぶボタンが出て、秘書に「何が足りないかを具体的に言う」決まりが渡る
④ アゴラの文字で話す欄が4行以上の高さ／パネルが画面のほぼ全体
⑤ 答えが出たら、一番下ではなく答えの頭が見える位置に送る
⑥ 答えた秘書の声で読み上げる。2人続けて答えるときは、前の秘書の声の後に次の秘書の声を頼む。まとめはまとめを書いた秘書（なぎさ）の声。第三者委員会は声にしない
⑦ 画面で誤りが出ない"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT, SHOTS

INIT = r"""
(function(){
  var of = window.fetch; window.__b = []; window.__tts = [];
  var LONG = '。この行は長い答えの試しです。'.repeat(160);
  window.fetch = function(u, o){
    var s = typeof u === 'string' ? u : ((u && u.url) || '');
    var body = String((o && o.body) || '');
    if(s.indexOf('/api/gate') >= 0 && body.indexOf('"task":"whoami"') >= 0){
      var k = localStorage.getItem('__kind'); return Promise.resolve(new Response(JSON.stringify({ ok: true, dev: k ? { name: '試験', kind: k } : null }), { status: 200 }));
    }
    if(s.indexOf('/api/gate') >= 0 && body.indexOf('"task":"agora"') >= 0) return Promise.resolve(new Response('{"error":"x"}', { status: 403 }));
    if(s.indexOf('/api/tts') >= 0){ var j0 = {}; try{ j0 = JSON.parse(body); }catch(_){} window.__tts.push({ v: j0.voice || '', t: j0.text || j0.input || body.slice(0, 200), at: performance.now() }); }
    if(s.indexOf('/api/anthropic') >= 0 || s.indexOf('/api/openai') >= 0){
      var b = JSON.parse(o.body), isA = s.indexOf('anthropic') >= 0, sys = isA ? b.system : b.messages[0].content;
      window.__b.push({ v: isA ? 'a' : 'o', sys: sys });
      var w = (sys.match(/秘書「(.+?)」です/) || [])[1] || '委員会';
      var t = sys.indexOf('第三者委員会「') >= 0 ? '条件付きでよい。第三者の印。' : sys.indexOf('報告にまとめる役') >= 0 ? '総意\n進める。\n根拠\n話し合いのとおり。\n割れた点\n費用の見方。' : w + 'の答えの頭です' + LONG;
      var j = isA ? { content: [{ type: 'text', text: t }] } : { choices: [{ message: { content: t } }] };
      return new Promise(function(r){ setTimeout(function(){ r(new Response(JSON.stringify(j), { status: 200, headers: { 'Content-Type': 'application/json' } })); }, 40); });
    }
    return of.apply(this, arguments);
  };
  function file(name, text){ return { kind: 'file', name: name, getFile: async function(){ return new File([text], name, { lastModified: 1 }); } }; }
  function dir(name, files){ return { kind: 'directory', name: name, queryPermission: async function(){ return 'granted'; }, requestPermission: async function(){ return 'granted'; },
    values: async function*(){ for(var i = 0; i < files.length; i++) yield files[i]; } }; }
  window.showDirectoryPicker = async function(o){
    return (o && /sec/.test(o.id)) ? dir('AI秘書学習_マル秘', [file('ラディックス.txt', '野木宏史の取引先ラディックスとの共同施策。マル秘の中身として扱う資料です。')])
                                   : dir('AI秘書学習', [file('野木宏史.txt', '野木宏史は合同会社トライサイトの開発責任者で、ノアの代表社員。秘書に紹介するための資料です。')]);
  };
})();
"""
UNLOCK = "(function(){var g=document.getElementById('openGate'); if(g) g.remove(); document.documentElement.className=document.documentElement.className.replace(/\\s*openLocked/g,'');})()"

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriSight_v5.html', w=1366, h=768); await pg.add_init_script(INIT)
    async def tt(route): await route.fulfill(status=200, content_type='audio/mpeg', body=b'')
    await pg.route('**/api/tts*', tt)
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT)); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ev = pg.evaluate
    async def opn(kind):
        await pg.goto('http://127.0.0.1:%d/TriSight_v5.html' % srv.server_address[1])
        await ev("(k)=>{ Object.keys(localStorage).forEach(function(x){ if(x.indexOf('trisight_agora_')===0) localStorage.removeItem(x); }); if(k) localStorage.setItem('__kind',k); else localStorage.removeItem('__kind'); }", kind)
        await pg.reload(); await pg.wait_for_timeout(1500); await ev(UNLOCK)
    async def say(t, w=1500):
        await pg.fill('#tkText', t); await pg.click('#tkSend'); await pg.wait_for_timeout(w)
    async def shot(n):
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, n))
    try:
        # ③ 紐付いていない
        await opn('管理クローム'); await pg.click('#tkOpen'); await say('なぎさ、アゴラで話そ', 800)
        v = await pg.inner_text('#agVault')
        assert 'まだ紐付いていません' in v and '一般の学習フォルダを選ぶ' in v and 'マル秘の学習フォルダを選ぶ' in v, '紐付いていない旨と選ぶボタンが出ていません：' + v
        await ev("window.__b=[]"); await say('私のことを紹介して')
        assert any('【保管庫（学習フォルダ）】' in b['sys'] and 'まだ紐付いていない' in b['sys'] for b in await ev("window.__b")), '足りない資料を言う決まりが秘書に渡っていません'
        await shot('agora_vault_none.png')
        # ④ 窓の大きさ
        ta = await ev("(function(){ var t=document.getElementById('tkText'), p=document.getElementById('tkPanel'), lh=parseFloat(getComputedStyle(t).lineHeight)||25; return { h: t.offsetHeight, lh: lh, pw: p.offsetWidth, ph: p.offsetHeight, ww: innerWidth, wh: innerHeight }; })()")
        assert ta['h'] >= ta['lh'] * 4, '文字で話す欄が4行に足りません：' + str(ta)
        assert ta['pw'] >= ta['ww'] * 0.9 and ta['ph'] >= ta['wh'] * 0.9, 'アゴラのパネルが画面の大部分を使っていません：' + str(ta)
        await pg.fill('#tkText', '一\n二\n三\n四\n五\n六\n七\n八'); await pg.dispatch_event('#tkText', 'input')
        h2 = await ev("document.getElementById('tkText').offsetHeight"); assert h2 > ta['h'], '打つにつれて欄が伸びていません'
        await pg.fill('#tkText', '')
        # ① 管理用の端末：両方の資料が渡る
        await pg.click('#agVault button:has-text("一般の学習フォルダを選ぶ")'); await pg.wait_for_timeout(600)
        await pg.click('#agVault button:has-text("マル秘の学習フォルダを選ぶ")'); await pg.wait_for_timeout(600)
        v = await pg.inner_text('#agVault'); assert '一般の学習フォルダ 1件' in v and 'マル秘の学習フォルダ 1件' in v, '保管庫の件数が出ていません：' + v
        await ev("window.__b=[]"); await say('野木宏史のことをなぎさに紹介して。ラディックスとの共同施策も')
        sy = ' '.join(b['sys'] for b in await ev("window.__b"))
        assert '【学習フォルダの資料「野木宏史」】' in sy and '【マル秘の学習資料「ラディックス」】' in sy, '管理用の端末なのに資料がそろって渡っていません'
        # ⑤ 答えの頭
        pos = await ev("(function(){ var L=document.getElementById('agLog'), a=L.querySelectorAll('.tk-ai'), x=a[a.length-1]; return { top: L.scrollTop, head: x.offsetTop, max: L.scrollHeight - L.clientHeight }; })()")
        assert 0 <= pos['head'] - pos['top'] <= 40 and pos['top'] < pos['max'] - 20, '答えの頭ではなく一番下へ送っています：' + str(pos)
        await shot('agora_vault_big.png')
        # ⑥ 秘書の声（なぎさ1人）
        assert any(t['v'] == 'Achernar' and 'なぎさの答えの頭' in t['t'] for t in await ev("window.__tts")), 'なぎさの声で答えを読んでいません：' + json.dumps(await ev("window.__tts"), ensure_ascii=False)[:400]
        # ② 区分「利用」の端末：マル秘は渡らない
        await opn('利用'); await pg.click('#tkOpen'); await say('なぎさ、アゴラで話そ', 800)
        v = await pg.inner_text('#agVault'); assert 'マル秘の学習フォルダを選ぶ' not in v, '利用の端末にマル秘を選ぶボタンが出ています'
        await pg.evaluate("TriLearn.pick('gen')"); await pg.evaluate("TriLearn.pick('sec')"); await pg.wait_for_timeout(600)
        await ev("window.__b=[]"); await say('野木宏史のことを紹介して。ラディックスとの共同施策も')
        sy = ' '.join(b['sys'] for b in await ev("window.__b"))
        assert '【学習フォルダの資料「野木宏史」】' in sy and '【マル秘の学習資料' not in sy and 'マル秘の資料は使っていない' in sy, '利用の端末でマル秘の扱いが違います'
        # ⑥ 2人続けて答える：あずさの声の後に、なぎさの声。まとめはなぎさの声、第三者委員会は声にしない
        await opn('管理クローム'); await pg.click('#tkOpen'); await say('あずさとなぎさ、アゴラに来て', 800)
        await ev("window.__tts=[]"); await say('来期の人材確保をどうするか', 2500)
        tt_ = await ev("window.__tts"); vs = [t['v'] for t in tt_ if t['v'] in ('Sulafat', 'Achernar')]
        assert 'Sulafat' in vs and 'Achernar' in vs and max(i for i, x in enumerate(vs) if x == 'Sulafat') < min(i for i, x in enumerate(vs) if x == 'Achernar'), '声が順番になっていません：' + str(vs)
        await ev("window.__tts=[]"); await say('まとめて', 2500)
        tt_ = await ev("window.__tts")
        assert any(t['v'] == 'Achernar' and '総意' in t['t'] for t in tt_), 'まとめをまとめた秘書の声で読んでいません：' + json.dumps(tt_, ensure_ascii=False)[:400]
        assert not any('第三者の印' in t['t'] for t in tt_), '第三者委員会の意見を声にしています'
        assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
        print('アゴラの保管庫・大きな窓・答えの頭・秘書の声 を確認')
    finally:
        srv.shutdown(); await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
