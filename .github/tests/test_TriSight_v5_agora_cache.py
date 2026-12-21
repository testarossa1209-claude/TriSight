# -*- coding: utf-8 -*-
"""トライサイト本体 2026-12-21-05（保管庫の控え・TriLearn.js 1.3）の試験。中継（返答・声・端末の区分）とフォルダは試験の側で答える。
宏史さんの指示（12/21 18:14）「一度SSDから引いた情報は、そのPC独自で保存して答える。再度聞かれてもSSDへ見に行かず、そのPC内で答えを持っている形に。
SSDをつなぐのはトライサイトPCとラップトップだけ」を確かめる。
① 管理用の端末（区分が「管理」で始まる）：SSDを抜いた（フォルダが読めない）ときも、前に読んだ控えで答える。保管庫の欄に「前回〇月〇日〇時に読んだ控え」と出る
② 管理用の端末：画面を開き直して（フォルダの場所が無くても）控えで答える。マル秘の控えも使う
③ 管理用の端末：SSDから消えた資料は、読み直したときに控えからも消える
④ 管理用でない端末（区分「利用」）：控えが残らない（残っていた控えも消える）。SSDが無ければ資料は渡らない
⑤ 画面で誤りが出ない"""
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
      var t = '答えです。';
      var j = isA ? { content: [{ type: 'text', text: t }] } : { choices: [{ message: { content: t } }] };
      return Promise.resolve(new Response(JSON.stringify(j), { status: 200, headers: { 'Content-Type': 'application/json' } }));
    }
    return of.apply(this, arguments);
  };
  function file(name, text){ return { kind: 'file', name: name, getFile: async function(){ return new File([text], name, { lastModified: 1 }); } }; }
  function dir(name, slot){ return { kind: 'directory', name: name, queryPermission: async function(){ return 'granted'; }, requestPermission: async function(){ return 'granted'; },
    values: async function*(){
      if(localStorage.getItem('__ssd') === 'off') throw new DOMException('not found', 'NotFoundError');
      var fs = JSON.parse(localStorage.getItem('__files_' + slot) || '{}');
      for(var n in fs) yield file(n, fs[n]);
    } }; }
  window.showDirectoryPicker = async function(o){ var sec = !!(o && /sec/.test(o.id)); return dir(sec ? 'AI秘書学習_マル秘' : 'AI秘書学習', sec ? 'sec' : 'gen'); };
})();
"""
UNLOCK = "(function(){var g=document.getElementById('openGate'); if(g) g.remove(); document.documentElement.className=document.documentElement.className.replace(/\\s*openLocked/g,'');})()"
GEN = {'野木宏史.txt': '野木宏史は合同会社トライサイトの開発責任者で、ノアの代表社員。秘書に紹介するための資料です。'}
SEC = {'ラディックス.txt': '野木宏史の取引先ラディックスとの共同施策。マル秘の中身として扱う資料です。'}

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriSight_v5.html', w=1366, h=768); await pg.add_init_script(INIT)
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT)); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ev = pg.evaluate
    async def setfs(ssd, gen, sec):
        await ev("(a)=>{ localStorage.setItem('__ssd', a[0]); localStorage.setItem('__files_gen', JSON.stringify(a[1])); localStorage.setItem('__files_sec', JSON.stringify(a[2])); }", [ssd, gen, sec])
    async def say(t, w=1200):
        await pg.fill('#tkText', t); await pg.click('#tkSend'); await pg.wait_for_timeout(w)
    async def opn(kind, first=False):
        if first: await pg.goto('http://127.0.0.1:%d/TriSight_v5.html' % srv.server_address[1])
        await ev("(k)=>{ Object.keys(localStorage).forEach(function(x){ if(x.indexOf('trisight_agora_')===0) localStorage.removeItem(x); }); if(k) localStorage.setItem('__kind',k); else localStorage.removeItem('__kind'); }", kind)
        await pg.reload(); await pg.wait_for_timeout(1500); await ev(UNLOCK)
        await pg.click('#tkOpen'); await say('なぎさ、アゴラで話そ', 800)
    async def ask():
        await ev("window.__b=[]"); await say('野木宏史のことをなぎさに紹介して。ラディックスとの共同施策も')
        return ' '.join(b['sys'] for b in await ev("window.__b"))
    async def vault_db():
        return await ev("""(async function(){ var d = await indexedDB.databases(); if(!d.some(function(x){ return x.name === 'trilearn_vault'; })) return 0;
          return await new Promise(function(res){ var r = indexedDB.open('trilearn_vault', 1); r.onupgradeneeded = function(){ r.result.createObjectStore('docs'); };
            r.onsuccess = function(){ var db = r.result; var q = db.transaction('docs').objectStore('docs').count(); q.onsuccess = function(){ db.close(); res(q.result); }; q.onerror = function(){ db.close(); res(-1); }; };
            r.onerror = function(){ res(-1); }; }); })()""")
    try:
        # ① 管理用の端末：読んだあとにSSDを抜いても控えで答える
        await pg.goto('http://127.0.0.1:%d/TriSight_v5.html' % srv.server_address[1]); await setfs('on', GEN, SEC)
        await opn('管理クローム')
        await pg.click('#agVault button:has-text("一般の学習フォルダを選ぶ")'); await pg.wait_for_timeout(600)
        await pg.click('#agVault button:has-text("マル秘の学習フォルダを選ぶ")'); await pg.wait_for_timeout(600)
        n = await vault_db(); assert n == 2, '管理用の端末なのに控えが残っていません：' + str(n)
        await setfs('off', GEN, SEC); await ev("TriLearn.rescan(false)"); await pg.wait_for_timeout(600)
        v = await pg.inner_text('#agVault')
        assert 'SSDはつながっていません' in v and '前回' in v and '控え（1件）で答えています' in v, 'SSDが無いときの控えの表示が出ていません：' + v
        sy = await ask()
        assert '【学習フォルダの資料「野木宏史」】' in sy and '【マル秘の学習資料「ラディックス」】' in sy, 'SSDが無いのに控えで答えていません'
        # ② 開き直しても（フォルダの場所が無くても）控えで答える
        await opn('管理クローム')
        sy = await ask()
        assert '【学習フォルダの資料「野木宏史」】' in sy and '【マル秘の学習資料「ラディックス」】' in sy, '開き直したあと控えで答えていません'
        v = await pg.inner_text('#agVault'); assert '控え' in v, '開き直したあと控えの表示がありません：' + v
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'agora_cache.png'))
        # ③ SSDから消えた資料は控えからも消える
        await setfs('on', {'別資料.txt': '野木宏史の別の資料。紹介の補足として秘書が使う中身です。'}, SEC)
        await ev("TriLearn.pick('gen')"); await pg.wait_for_timeout(600)
        await setfs('off', {}, {}); await opn('管理クローム')
        sy = await ask()
        assert '【学習フォルダの資料「別資料」】' in sy and '【学習フォルダの資料「野木宏史」】' not in sy, 'SSDから消えた資料が控えに残っています'
        # ④ 管理用でない端末：控えが残らず、残っていた控えも消える
        await setfs('on', GEN, SEC); await opn('利用'); await pg.wait_for_timeout(500)
        n = await vault_db(); assert n == 0, '利用の端末で控えが消えていません：' + str(n)
        await ev("TriLearn.pick('gen')"); await pg.wait_for_timeout(600)
        n = await vault_db(); assert n == 0, '利用の端末に控えが残りました：' + str(n)
        sy = await ask(); assert '【学習フォルダの資料「野木宏史」】' in sy, '利用の端末で、SSDがつながっているのに資料が渡っていません'
        await setfs('off', GEN, SEC); await opn('利用')
        sy = await ask(); assert '【学習フォルダの資料' not in sy, '利用の端末で、SSDが無いのに資料が渡りました（控えが残っています）'
        assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
        print('保管庫の控え（管理用の端末だけ・SSDが無くても答える・消えた資料は消える）を確認')
    finally:
        srv.shutdown(); await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
