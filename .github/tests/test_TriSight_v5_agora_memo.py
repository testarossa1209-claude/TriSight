# -*- coding: utf-8 -*-
"""トライサイト本体 2026-12-22-01（TriLearn.js 1.4・TriAgora.js 1.3）の試験。中継とフォルダは試験の側で答える（名前はすべて作り物）。
① パスワード・ID・APIキーのメモらしい名前のファイルと、そういう名前のフォルダの中身は開かれず、秘書に渡らない。継承記録・ふつうの文書は読む
② 外した件数が保管庫の欄に出る。外したものは上限300件に数えない
③ 控えに前から入っていたメモは、控えからも外れる。フォルダの場所が無く控えだけのときも、残りの控えで答える
④ アゴラ：途中で話題を変えると、その話題の資料が渡る。「もっと詳しく」のような続きの問いでも、一つ前の話題と議題の資料が残る
⑤ まとめ・AIだけの会議でも資料が渡る ⑥ 画面で誤りが出ない"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT, SHOTS

INIT = r"""
(function(){
  var of = window.fetch; window.__b = [];
  window.fetch = function(u, o){
    var s = typeof u === 'string' ? u : ((u && u.url) || '');
    var body = String((o && o.body) || '');
    if(s.indexOf('/api/gate') >= 0 && body.indexOf('"task":"whoami"') >= 0){
      var k = localStorage.getItem('__kind'); return Promise.resolve(new Response(JSON.stringify({ ok: true, dev: k ? { name: '試験', kind: k } : null }), { status: 200 }));
    }
    if(s.indexOf('/api/gate') >= 0 && body.indexOf('"task":"agora"') >= 0) return Promise.resolve(new Response('{"error":"x"}', { status: 403 }));
    if(s.indexOf('/api/tts') >= 0) return Promise.resolve(new Response(new Blob([]), { status: 200, headers: { 'Content-Type': 'audio/mpeg' } }));
    if(s.indexOf('/api/anthropic') >= 0 || s.indexOf('/api/openai') >= 0){
      var b = JSON.parse(o.body), isA = s.indexOf('anthropic') >= 0, sys = isA ? b.system : b.messages[0].content;
      window.__b.push({ sys: sys });
      var t = sys.indexOf('報告にまとめる役') >= 0 ? '総意\n進める。\n根拠\n話し合いのとおり。\n割れた点\n無し。' : '答えです。';
      var j = isA ? { content: [{ type: 'text', text: t }] } : { choices: [{ message: { content: t } }] };
      return Promise.resolve(new Response(JSON.stringify(j), { status: 200, headers: { 'Content-Type': 'application/json' } }));
    }
    return of.apply(this, arguments);
  };
  function file(name, text){ return { kind: 'file', name: name, getFile: async function(){ (window.__opened = window.__opened || []).push(name); return new File([text], name, { lastModified: 1 }); } }; }
  function sub(name, fs){ return { kind: 'directory', name: name, values: async function*(){ for(var n in fs) yield (typeof fs[n] === 'string') ? file(n, fs[n]) : sub(n, fs[n]); } }; }
  function dir(name, slot){ return { kind: 'directory', name: name, queryPermission: async function(){ return 'granted'; }, requestPermission: async function(){ return 'granted'; },
    values: async function*(){
      if(localStorage.getItem('__ssd') === 'off') throw new DOMException('not found', 'NotFoundError');
      var fs = JSON.parse(localStorage.getItem('__files_' + slot) || '{}');
      for(var n in fs) yield (typeof fs[n] === 'string') ? file(n, fs[n]) : sub(n, fs[n]);
    } }; }
  window.showDirectoryPicker = async function(o){ var sec = !!(o && /sec/.test(o.id)); return dir(sec ? 'AI秘書学習_マル秘' : 'AI秘書学習', sec ? 'sec' : 'gen'); };
})();
"""
UNLOCK = "(function(){var g=document.getElementById('openGate'); if(g) g.remove(); document.documentElement.className=document.documentElement.className.replace(/\\s*openLocked/g,'');})()"
MEMO = '見本太郎の合図は かきくけこ です。人材確保の打ち合わせでも使うメモの中身。'
PAD = '（ここは資料の量を増やすための文です。訪問の記録と会議の控えを並べています。）'
def fs():
    d = {'見本ポータルID・PW.txt': MEMO, '見本メールのパスワード.txt': MEMO, 'mihon api.txt': MEMO, '見本AI API-NEW.txt': MEMO, '見本カードID.txt': MEMO,
         '全部のIDPW': {'見本店.txt': MEMO, '奥': {'見本会員.txt': MEMO}}, 'mihon APIkey': {'控え.txt': MEMO}}
    d.update({'多い%03d_PW.txt' % i: MEMO for i in range(300)})
    d['継承記録No99_パスワードの扱い.txt'] = '継承記録。見本太郎が合図の扱いを決めた経緯を残す。'
    d['見本IDの利用方法.txt'] = '見本IDを使うときの手引き。申し込みの順番を説明する資料です。'
    d['人材確保の計画.txt'] = '来期の人材確保の計画。訪問看護師の採用と定着を進める。' + PAD
    d['車両の更新.txt'] = '社用車の更新。電気自動車のリース料と充電設備の比較。' + PAD * 13
    for i in range(12): d['採用の控え%02d.txt' % i] = '来期の人材確保。採用の面談の控え%02d。' % i + PAD * 14
    return d

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriSight_v5.html', w=1366, h=768); await pg.add_init_script(INIT)
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT)); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ev = pg.evaluate; url = 'http://127.0.0.1:%d/TriSight_v5.html' % srv.server_address[1]
    async def say(t, w=1200):
        await ev("window.__b=[]"); await pg.fill('#tkText', t); await pg.click('#tkSend'); await pg.wait_for_timeout(w)
        return [b['sys'] for b in await ev("window.__b")]
    async def opn():
        await pg.reload(); await pg.wait_for_timeout(1500); await ev(UNLOCK); await pg.click('#tkOpen'); await say('なぎさ、アゴラで話そ', 800)
    try:
        await pg.goto(url); await ev("(f)=>{ localStorage.setItem('__kind','管理クローム'); localStorage.setItem('__ssd','on'); localStorage.setItem('__files_gen', JSON.stringify(f)); }", fs())
        await opn()
        # ①②
        await pg.click('#agVault button:has-text("一般の学習フォルダを選ぶ")'); await pg.wait_for_timeout(1200)
        op = await ev("window.__opened")
        assert not [n for n in op if 'PW' in n or 'api' in n.lower() or n in ('見本メールのパスワード.txt', '見本カードID.txt', '見本店.txt', '見本会員.txt', '控え.txt')], 'メモらしいものを開いています：' + str(op)
        v = await pg.inner_text('#agVault')
        assert '一般の学習フォルダ 16件' in v and 'メモらしいもの308件は読んでいません' in v, '件数の表示が違います：' + v
        sy = ' '.join(await say('見本太郎の合図を教えて'))
        assert 'かきくけこ' not in sy and '【学習フォルダの資料「継承記録No99_パスワードの扱い」】' in sy, 'メモが渡ったか、継承記録が渡っていません'
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'agora_memo.png'))
        # ④
        await opn(); await ev("TriLearn.pick('gen')"); await pg.wait_for_timeout(1000)
        CAR = '【学習フォルダの資料「車両の更新」】'; JIN = '人材確保'
        sy = ' '.join(await say('来期の人材確保をどうするか。採用の面談の控えも見て')); assert JIN in sy and CAR not in sy, '最初の問いの資料が違います'
        sy = ' '.join(await say('電気自動車のリース料と充電設備はどう')); assert CAR in sy, '話題を変えたのに、その話題の資料が渡っていません'
        assert '【学習フォルダの資料「人材確保の計画」】' in sy or '【学習フォルダの資料「採用の控え' in sy, '議題の資料が失われています'
        sy = ' '.join(await say('もっとくわしく')); assert CAR in sy, '続きの問いで、一つ前の話題の資料が失われています'
        if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, 'agora_erabi.png'))
        # ⑤
        await say('電気自動車の充電設備は要るか'); bs = await say('まとめて', 2500)
        assert any('報告にまとめる役' in b and CAR in b for b in bs), 'まとめに直近の話題の資料が渡っていません'
        r = await ev("TriAgora.all()[0]"); assert CAR in r['src'] and any('採用の控え' in x or '人材確保' in x for x in r['src']), '記録の「配った資料」が足されていません：' + str(r['src'])
        await ev("window.__b=[]"); await pg.fill('#tkText', '社用車の更新についてAIだけでアゴラで会議して'); await pg.click('#tkSend'); await pg.wait_for_timeout(4000)
        bs = [b['sys'] for b in await ev("window.__b")]; r = [x for x in await ev("TriAgora.all()") if x['mode'] == 'back'][0]
        assert r['state'] == 'done' and bs and any(CAR in b for b in bs), 'AIだけの会議で資料が渡っていないか、終わっていません：' + r['state']
        # ③ 前の版の控え（メモ入り・フォルダの場所なし）
        await ev("""(m)=>new Promise(function(res){ var q=indexedDB.open('trilearn_vault',1); q.onupgradeneeded=function(){ q.result.createObjectStore('docs'); }; q.onsuccess=function(){ var d=q.result, t=d.transaction('docs','readwrite'), f=function(n,x){ return {name:n,mod:1,size:1,text:x}; };
          t.objectStore('docs').put({ at: Date.now(), docs: { '見本ID・PW.txt': f('見本ID・PW', m), '全部のIDPW/見本店.txt': f('全部のIDPW/見本店', m), '継承記録No1.txt': f('継承記録No1','継承記録。見本太郎が始めた理由を残す。') } }, 'gen'); t.oncomplete=function(){ d.close(); res(1); }; }; })""", MEMO)
        await ev("localStorage.setItem('__ssd','off')"); await opn()
        v = await pg.inner_text('#agVault'); assert '1件' in v and '控え（1件）で答えています' in v and 'メモらしいもの2件は読んでいません' in v, '控えだけのときの表示が違います：' + v
        sy = ' '.join(await say('見本太郎の合図を教えて')); assert 'かきくけこ' not in sy and '【学習フォルダの資料「継承記録No1」】' in sy, '控えのメモが渡ったか、継承記録で答えていません'
        ks = await ev("""()=>new Promise(function(res){ var q=indexedDB.open('trilearn_vault',1); q.onsuccess=function(){ var d=q.result, g=d.transaction('docs').objectStore('docs').get('gen'); g.onsuccess=function(){ d.close(); res(Object.keys(g.result.docs)); }; }; })""")
        assert ks == ['継承記録No1.txt'], '控えにメモが残っています：' + str(ks)
        assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
        print('メモらしい名前を読まない・控えからも外す・問いごとに資料を選び直す を確認')
    finally:
        srv.shutdown(); await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
