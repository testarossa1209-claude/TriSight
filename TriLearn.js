/* ============================================================
   TriLearn.js — 秘書の学習フォルダ（SSD）とトライゲイトの記録の共通部品（2026-12-21）
   ------------------------------------------------------------
   ・トライトーク（TriTalk.html）とトライサイト本体の「秘書と話す」（TriSight_v5.html）が同じものを使う（音声伴走の改修・宏史さんの決定）。
     片方だけ直して食い違うのを防ぐため、学習フォルダの読み方・トライゲイトの記録の渡し方はここだけを直す。
   ・学習フォルダ（SSD）：
       SSDに一般の学習フォルダとマル秘の学習フォルダ（BitLockerで鍵のかかった区画）を置き、各PCで最初に1回だけ選ぶ（選ぶ口はトライトークの学習窓）。
       選んだフォルダの「場所の札」だけを、この端末の IndexedDB（'tritalk_folders'）に残す（中身は残さない）。同じ画面の置き場の画面どうしで札を共有する。
       開いたときと、開いている間は5分ごとに中を見に行く。更新日時と大きさが前と同じファイルは読み直さない（PCの中で読むだけなのでトークンは使わない）。
       読んだ中身は画面のメモリにだけ置く。localStorage には入れない（マル秘の資料を、鍵の外の端末に残さないため）。
       マル秘の区画に鍵がかかっている・SSDが挿さっていないときは、その資料を使わず、画面にその旨を出す。
   ・トライゲイトの記録：同じ端末のトライゲイトが残している控え（画面の一覧・制度の詳細・公募要領の読み取りの記憶）から、
       問いに関係する部分だけを秘書に渡す。控えを読むだけで、トライゲイトの中身は書き換えない。
   ・2026-12-21 v1.2（アゴラの保管庫・宏史さんの指示）：
       ① needAsk()：選んだフォルダのうち、読む許可が切れているものがあるか。アゴラでは、宏史さんの最初の操作のときに rescan(true) で許可を求め直す（ボタンを探させない）。
       ② parts の opts.vault：保管庫（学習フォルダ）が紐付いていない・中身が空のとき、秘書に「何が足りないかを具体的に言う」決まりを渡す。
       ③ count(slot)：読んでいる資料の件数（画面の表示用）。
   ・2026-12-21 v1.3（保管庫の控え・宏史さんの指示「一度SSDから引いた情報は、そのPC独自で保存して答える。
       再度聞かれてもSSDへ見に行かず、そのPC内で答えを持っている形に。SSDをつなぐのはトライサイトPCとラップトップだけ」）：
       ① checkTrust()：管理用の端末か（中継の task 'whoami' の区分が「管理」で始まる＝トライサイトPC・トライサイトラップトップ）を一度だけ聞く。
          呼ぶのはトライサイト本体（アゴラ）だけ。トライトークは呼ばないので、トライトークの動きは v1.2 と同じ（控えは使わず・残さず、端末の名前も問い合わせない）。
       ② 管理用の端末では、学習フォルダ（一般・マル秘）から読み取った文字を、そのPCのブラウザの中（IndexedDB 'trilearn_vault'）に控えとして残す。
          SSDがつながっていない・マル秘の区画が開けない・許可が切れているときは、その控えで答え、状態欄に「前回〇月〇日〇時に読んだ控え（〇件）で答えています」と出す。
          SSDがつながったときは従来どおり見に行き、変わった資料だけ読み直して控えも新しくする。SSDから消えた資料は控えからも消す。
       ③ 管理用でない端末（区分が「管理」で始まらない・登録の無い端末）では控えを一切残さず、残っていれば消す（従来どおり画面のメモリだけ）。
          中継に聞けなかったとき（通信の失敗など）は、控えを使わず、消しもしない（確かめられないまま消さないため）。
       ④ cached(slot)：控えで答えているときは控えの時刻（ミリ秒）、そうでなければ 0。chosen(slot) は控えで答えているときも真。
   ・2026-12-22 v1.4（パスワードのメモが混ざったフォルダを選んだとき、秘書へ渡る資料に入ってしまうおそれがあったため）：
       ① isMemo(名前)：パスワード・ID・APIキーのメモらしい名前のファイルと、そういう名前のフォルダの中身は、開かず読まない（名前だけで見分ける。中身は見ない）。
          迷う名前は外す側に倒す。「継承記録」「継承資料」と付いた名前は必ず読む。
       ② 控え（trilearn_vault）に前から入っていた分も、控えを使うときに外して書き直す。
       ③ 外した件数を状態の文に出す（skipped(slot) でも取れる）。1つのフォルダから読む上限（300件）に、外したものは数えない。
   ============================================================ */
(function(global){
  'use strict';
  var SLOTS = ['gen', 'sec'], NAME = { gen: '一般の学習フォルダ', sec: 'マル秘の学習フォルダ' };
  var H = { gen: null, sec: null }, DOCS = { gen: {}, sec: {} }, OK = { gen: false, sec: false };
  var busy = false, cache = { key: '', chunks: [] }, onState = function(){}, started = false;
  var EXT = /\.(pdf|docx|txt|md|csv|json)$/i, MAX_FILES = 300, MAX_DOC = 200000;
  var TRUST = null, trustP = null, CACHED = { gen: 0, sec: 0 }, SKIP = { gen: 0, sec: 0 }, GATE = 'https://trisight-relay.vercel.app/api/gate';

  /* ---- v1.4 パスワード・ID・APIキーのメモらしい名前か（フォルダ名・ファイル名の1つずつを見る） ---- */
  var MEMO = [
    /パスワード|パスコード|暗証|合言葉|合い言葉|認証コード|秘密鍵|シークレット|ログイン情報|アカウント情報|password|passwd|passcode|credential|secret/i,
    /ID[\s・･.,_\-\/&と]*(PW|PD|PASS)/i,                      /* IDPW・ID・PW・ID PW */
    /(^|[^A-Za-z])PW(?![A-Za-z])/i, /[a-z]PW(?![A-Za-z])/,     /* 〇〇 pw・〇〇のPW */
    /api[\s_\-・]*(key|キー|鍵|new|old|新|旧)/i, /(^|[^A-Za-z])api[\s_\-()\d]*$/i,
    /(アクセス|access)[\s_\-]*(キー|key|トークン|token)/i,
    /(^|[^A-Z])ID(?=\s|[_\-()\d]*$)/, /(^|[^A-Za-z])id[\s_\-()\d]*$/i   /* 〇〇ID・〇〇ID 会社名（「〇〇IDの利用方法」は読む） */
  ];
  function isMemo(name){
    var n = String(name || ''); try{ n = n.normalize('NFKC'); }catch(_){}
    n = n.replace(EXT, '').trim();
    if(/継承(記録|資料)/.test(n)) return false;
    return MEMO.some(function(r){ return r.test(n); });
  }
  function memoPath(path){ return String(path).split('/').some(isMemo); }
  function skipSay(slot){ return SKIP[slot] ? '。パスワードなどのメモらしいもの' + SKIP[slot] + '件は読んでいません' : ''; }

  /* ---- 資料の文字を読む（PDF・Word・テキスト）。読み取りの部品が無い画面では、使うときに読み込む ---- */
  var libP = {};
  function lib(name, src){
    if(global[name]) return Promise.resolve(global[name]);
    if(typeof document === 'undefined') return Promise.resolve(null);
    if(!libP[src]) libP[src] = new Promise(function(res){
      var sc = document.createElement('script'); sc.src = src;
      sc.onload = function(){ res(global[name] || null); }; sc.onerror = function(){ res(null); };
      document.head.appendChild(sc);
    });
    return libP[src];
  }
  async function readFile(f){
    var n = f.name, ext = (n.split('.').pop() || '').toLowerCase();
    if(ext === 'pdf'){
      var pdfjsLib = await lib('pdfjsLib', 'pdf.min.js');
      if(!pdfjsLib) throw new Error('PDFの読み取り部品が読み込めていません');
      if(!pdfjsLib.GlobalWorkerOptions.workerSrc) pdfjsLib.GlobalWorkerOptions.workerSrc = 'pdf.worker.min.js';
      var pdf = await pdfjsLib.getDocument({ data: await f.arrayBuffer() }).promise, out = [];
      for(var i = 1; i <= pdf.numPages; i++){ var pg = await pdf.getPage(i), tc = await pg.getTextContent(); out.push(tc.items.map(function(x){ return x.str + (x.hasEOL ? '\n' : ''); }).join('')); }
      return { kind: 'PDF', text: out.join('\n') };
    }
    if(ext === 'docx'){
      var mammoth = await lib('mammoth', 'mammoth.browser.min.js');
      if(!mammoth) throw new Error('Wordの読み取り部品が読み込めていません');
      var r = await mammoth.extractRawText({ arrayBuffer: await f.arrayBuffer() });
      return { kind: 'Word', text: r.value };
    }
    if(ext === 'doc') throw new Error('古い形式のWord（.doc）は読めません。Wordで「名前を付けて保存」から .docx にしてください');
    return { kind: 'テキスト', text: await f.text() };
  }

  /* ---- 場所の札（IndexedDB） ---- */
  function db(){ return new Promise(function(res, rej){ var r = indexedDB.open('tritalk_folders', 1); r.onupgradeneeded = function(){ r.result.createObjectStore('h'); }; r.onsuccess = function(){ res(r.result); }; r.onerror = function(){ rej(r.error); }; }); }
  async function get(k){ try{ var d = await db(); return await new Promise(function(res){ var q = d.transaction('h').objectStore('h').get(k); q.onsuccess = function(){ res(q.result || null); }; q.onerror = function(){ res(null); }; }); }catch(_){ return null; } }
  async function put(k, v){ try{ var d = await db(); return await new Promise(function(res){ var t = d.transaction('h', 'readwrite'); t.objectStore('h').put(v, k); t.oncomplete = function(){ res(true); }; t.onerror = function(){ res(false); }; }); }catch(_){ return false; } }
  function say(slot, t, warn){ try{ onState(slot, t, !!warn); }catch(_){} }

  /* ---- v1.3 保管庫の控え（管理用の端末だけ。IndexedDB 'trilearn_vault'。localStorage は使わない） ---- */
  function vdb(){ return new Promise(function(res, rej){ var r = indexedDB.open('trilearn_vault', 1); r.onupgradeneeded = function(){ r.result.createObjectStore('docs'); }; r.onsuccess = function(){ res(r.result); }; r.onerror = function(){ rej(r.error); }; }); }
  async function vget(slot){ try{ var d = await vdb(); return await new Promise(function(res){ var q = d.transaction('docs').objectStore('docs').get(slot); q.onsuccess = function(){ res(q.result || null); }; q.onerror = function(){ res(null); }; }); }catch(_){ return null; } }
  async function vput(slot, v){ if(TRUST !== true) return false; try{ var d = await vdb(); return await new Promise(function(res){ var t = d.transaction('docs', 'readwrite'); t.objectStore('docs').put(v, slot); t.oncomplete = function(){ res(true); }; t.onerror = function(){ res(false); }; }); }catch(_){ return false; } }
  function vclear(){ return new Promise(function(res){ try{ var r = indexedDB.deleteDatabase('trilearn_vault'); r.onsuccess = r.onerror = r.onblocked = function(){ res(true); }; }catch(_){ res(false); } }); }
  function when(at){ var d = new Date(at); return (d.getMonth() + 1) + '月' + d.getDate() + '日' + d.getHours() + '時' + ('0' + d.getMinutes()).slice(-2) + '分'; }
  /* 控えで答える。管理用の端末で控えがあるときだけ真 */
  async function fromCache(slot, why){
    if(TRUST !== true) return false;
    var c = await vget(slot);
    if(!c || !c.docs) return false;
    /* v1.4：前の版で控えに入ってしまったメモを、使う前に控えそのものから外す */
    var drop = Object.keys(c.docs).filter(memoPath);
    if(drop.length){ drop.forEach(function(k){ delete c.docs[k]; }); c.skip = (c.skip || 0) + drop.length; await vput(slot, c); }
    if(!Object.keys(c.docs).length) return false;
    DOCS[slot] = c.docs; OK[slot] = true; CACHED[slot] = c.at || 1; SKIP[slot] = c.skip || 0; cache.key = '';
    say(slot, why + '前回' + when(c.at) + 'に読んだ控え（' + Object.keys(c.docs).length + '件）で答えています' + skipSay(slot) + '。', false);
    return true;
  }
  async function keep(slot){ CACHED[slot] = 0; if(TRUST === true) await vput(slot, { at: Date.now(), docs: DOCS[slot], skip: SKIP[slot] }); }
  /* 管理用の端末か。中継に一度だけ聞く。true／false、聞けなかったときは null */
  function checkTrust(){
    if(trustP) return trustP;
    trustP = (async function(){
      var c = ''; try{ c = global.localStorage.getItem('trisight_access_code') || ''; }catch(_){}
      if(!c) return TRUST;
      try{
        var r = await fetch(GATE, { method: 'POST', headers: { 'Content-Type': 'application/json', 'x-trisight-code': c }, body: JSON.stringify({ task: 'whoami' }) });
        if(!r.ok) return TRUST;
        var j = await r.json();
        TRUST = !!(j && j.dev && /^管理/.test(String(j.dev.kind || '')));
      }catch(_){ return TRUST; }
      if(TRUST === false){ await vclear(); return false; }
      for(var i = 0; i < SLOTS.length; i++){
        var sl = SLOTS[i];
        if(OK[sl] && !CACHED[sl]) await keep(sl);   /* 見分けがつく前に読めた分も控えに残す */
        else if(!OK[sl]) await fromCache(sl, H[sl] ? (sl === 'sec' ? 'マル秘の区画が開けません（SSDがつながっていないか、鍵がかかっています）。' : 'SSDはつながっていません。') : 'フォルダの場所が選ばれていません。');
      }
      return true;
    })();
    return trustP;
  }

  /* memo：メモらしい名前のフォルダの中（数えるだけで読まない） */
  async function walk(dir, path, out, memo){
    for await (var h of dir.values()){
      if(out.length >= MAX_FILES) return;
      var m = memo || isMemo(h.name);
      if(h.kind === 'directory') await walk(h, path + h.name + '/', out, m);
      else if(EXT.test(h.name)){ if(m) out.skip = (out.skip || 0) + 1; else out.push({ path: path + h.name, h: h }); }
    }
  }
  async function scan(slot, ask){
    var h = H[slot];
    if(!h){ if(await fromCache(slot, 'フォルダの場所が選ばれていません。')) return; OK[slot] = false; DOCS[slot] = {}; return; }
    var p = 'denied';
    try{ p = await h.queryPermission({ mode: 'read' }); if(p !== 'granted' && ask) p = await h.requestPermission({ mode: 'read' }); }catch(_){}
    if(p !== 'granted'){ if(await fromCache(slot, '「' + h.name + '」を読む許可が切れています（「いま読み直す」で許可できます）。')) return; OK[slot] = false; DOCS[slot] = {}; say(slot, '「' + h.name + '」を読む許可がまだありません。「いま読み直す」を押して許可してください。', true); return; }
    var list = [];
    try{ await walk(h, '', list, isMemo(h.name)); }
    catch(e){
      if(await fromCache(slot, slot === 'sec' ? 'マル秘の区画が開けません（SSDがつながっていないか、鍵がかかっています）。' : 'SSDはつながっていません。')) return;
      OK[slot] = false; DOCS[slot] = {};
      say(slot, slot === 'sec'
        ? '「' + h.name + '」が開けません。SSDが挿さっていないか、マル秘の区画に鍵がかかっています。パスワードで区画を開いてから「いま読み直す」を押してください。それまで秘書はマル秘の資料を使いません。'
        : '「' + h.name + '」が見つかりません。SSDが挿さっているか確かめてから「いま読み直す」を押してください。', true);
      return;
    }
    var old = DOCS[slot], now = {}, fresh = 0, bad = 0;
    for(var i = 0; i < list.length; i++){
      var f; try{ f = await list[i].h.getFile(); }catch(_){ bad++; continue; }
      var key = list[i].path, o = old[key];
      if(o && o.mod === f.lastModified && o.size === f.size){ now[key] = o; continue; }
      try{
        var r = await readFile(f), tx = String(r.text || '').replace(/\r/g, '').replace(/[ \t　]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').trim();
        if(tx.length >= 20){ now[key] = { name: key.replace(/\.[^.]+$/, ''), mod: f.lastModified, size: f.size, text: tx.slice(0, MAX_DOC) }; fresh++; } else bad++;
      }catch(_){ bad++; }
    }
    DOCS[slot] = now; OK[slot] = true; SKIP[slot] = list.skip || 0; cache.key = '';
    await keep(slot);   /* v1.3：管理用の端末では控えも新しくする（SSDから消えた資料は控えからも消える） */
    var d = new Date();
    say(slot, '「' + h.name + '」：' + Object.keys(now).length + '件の資料を読んでいます' + (fresh ? '（今回新しく読んだもの' + fresh + '件）' : '') + (bad ? '。文字を読み取れなかったもの' + bad + '件' : '') + skipSay(slot) + '。最後に見た時刻 ' + d.getHours() + '時' + ('0' + d.getMinutes()).slice(-2) + '分', false);
  }
  async function rescan(ask){
    if(busy) return; busy = true;
    try{ for(var i = 0; i < SLOTS.length; i++) await scan(SLOTS[i], ask); } finally { busy = false; }
  }
  /* 画面を開いたときに1回呼ぶ。opts.onState(slot, 文, 注意か) で状態を画面に出す */
  async function start(opts){
    if(opts && typeof opts.onState === 'function') onState = opts.onState;
    if(started) return; started = true;
    if(!global.showDirectoryPicker){ SLOTS.forEach(function(slot){ say(slot, 'このブラウザではフォルダを選べません（パソコンのChromeで使えます）。', true); }); return; }
    for(var i = 0; i < SLOTS.length; i++){ var h = await get(SLOTS[i]); if(h) H[SLOTS[i]] = h; }
    await rescan(false);
    setInterval(function(){ rescan(false); }, 5 * 60 * 1000);
  }
  /* フォルダを選ぶ（トライトークの学習窓のボタンから）。返り値：選べなかったときの理由の文（選べた・取りやめたときは空） */
  async function pick(slot){
    if(!global.showDirectoryPicker) return 'このブラウザではフォルダを選べません。パソコンのChromeで開いてください。';
    try{
      var h = await global.showDirectoryPicker({ id: 'tritalk_' + slot, mode: 'read' });
      H[slot] = h; await put(slot, h);
      say(slot, '「' + h.name + '」を読んでいます…', false);
      await scan(slot, true);
      return '';
    }catch(e){ if(e && e.name === 'AbortError') return ''; return NAME[slot] + 'を選べませんでした：' + (e && e.message); }
  }
  function chosen(slot){ return !!H[slot] || !!CACHED[slot]; }
  function cached(slot){ return CACHED[slot] || 0; }
  function count(slot){ return OK[slot] ? Object.keys(DOCS[slot]).length : 0; }
  async function needAsk(){
    for(var i = 0; i < SLOTS.length; i++){ var h = H[SLOTS[i]]; if(!h) continue; try{ if(await h.queryPermission({ mode: 'read' }) !== 'granted') return true; }catch(_){} }
    return false;
  }
  function chunks(){
    var key = SLOTS.map(function(sl){ return OK[sl] ? Object.keys(DOCS[sl]).map(function(k){ return k + ':' + DOCS[sl][k].mod; }).join('|') : '-'; }).join('#');
    if(key === cache.key) return cache.chunks;
    var out = [];
    SLOTS.forEach(function(sl){
      if(!OK[sl]) return;
      Object.keys(DOCS[sl]).forEach(function(k){ var d = DOCS[sl][k], tag = sl === 'sec' ? '【マル秘の学習資料「' : '【学習フォルダの資料「';
        for(var i = 0; i < d.text.length; i += 600) out.push({ text: tag + d.name + '」】' + d.text.slice(Math.max(0, i - 100), i + 600) }); });
    });
    cache = { key: key, chunks: out }; return out;
  }

  /* ---- トライゲイトの記録 ---- */
  function lj(k, d){ try{ var v = JSON.parse(localStorage.getItem(k) || 'null'); return v == null ? d : v; }catch(_){ return d; } }
  function brief(o, n){ var t = ''; try{ t = JSON.stringify(o, function(k, v){ return (k && k.charAt(0) === '_') ? undefined : v; }); }catch(_){ t = String(o); } return t.length > n ? t.slice(0, n) + '…' : t; }
  function gateChunks(){
    var out = [];
    var sv = lj('trisight_dig_saved', null), rows = (sv && Array.isArray(sv.rows)) ? sv.rows : [];
    rows.slice(0, 200).forEach(function(it){ if(it && (it.title || it.name)) out.push({ text: '【トライゲイトで掘った一覧の制度】' + brief(it, 600) }); });
    var wi = lj('trisight_dig_web_items', {}) || {};
    Object.keys(wi).slice(0, 300).forEach(function(id){ out.push({ text: '【トライゲイトが控えた制度の詳細】' + brief(wi[id], 700) }); });
    var rm = lj('trisight_read_memo', {}) || {};
    Object.keys(rm).forEach(function(k){ var t = String((rm[k] && rm[k].t) || ''); for(var i = 0; i < t.length && i < 6000; i += 600) out.push({ text: '【トライゲイトで読み取った公募要領】' + t.slice(i, i + 700) }); });
    return out;
  }

  /* 秘書へ渡す知識の部分（学習フォルダ・マル秘が開けない旨・トライゲイトの記録）。pickFn は TriTalkKnowledge.pick */
  /* opts.noSecret（2026-12-21 v1.1）：マル秘の資料を渡さない。中身が端末の記録に残るアゴラで使う */
  function parts(q, pickFn, opts){
    var ns = !!(opts && opts.noSecret);
    var out = [];
    if(typeof pickFn !== 'function') return out;
    var fc = pickFn(q, ns ? chunks().filter(function(c){ return c.text.indexOf('【マル秘') !== 0; }) : chunks(), 4000);
    if(fc.length) out.push('【学習フォルダの資料】宏史さんがSSDの学習フォルダに入れた資料から、問いに関係する部分の抜き出し。答えに使うときは、どの資料かを名前で示す。「マル秘」と付いた資料は、秘密を守る約束のある相手の資料なので、相手先の外へ出す文案などには写さない。\n' + fc.map(function(c){ return c.text; }).join('\n'));
    if(ns && H.sec) out.push('【マル秘の学習フォルダ】この場は話した中身が記録に残るため、マル秘の資料は使っていない。マル秘の資料にあるはずのことを聞かれたら、ここでは使えないと伝える。');
    else if(H.sec && !OK.sec) out.push('【マル秘の学習フォルダ】いまは鍵がかかっている等で開けないため、マル秘の資料は使っていない。マル秘の資料にあるはずのことを聞かれたら、資料が開けていないと伝える。');
    /* v1.2：保管庫（学習フォルダ）が紐付いていない・空のとき。資料に無いことを、知らないままぼかして答えないため */
    if(opts && opts.vault && !(count('gen') + (ns ? 0 : count('sec'))))
      out.push('【保管庫（学習フォルダ）】' + (H.gen || H.sec ? '紐付いているが、いまは読める資料が無い（SSDが挿さっていない・許可が切れている・フォルダが空のどれか）。' : 'まだ紐付いていない。') + '起案者（宏史さん）本人のこと・会社のこと・取引先のことなど、資料が要る問いには推測で答えず、「保管庫に〇〇の資料が無い」と、何の資料が足りないかを具体的に言う。');
    else if(opts && opts.vault && !fc.length)
      out.push('【保管庫（学習フォルダ）】この問いに関係する資料は保管庫に見当たらなかった。資料が要る問いには推測で答えず、「保管庫に〇〇の資料が無い」と、何の資料が足りないかを具体的に言う。');
    var gc = pickFn(q, gateChunks(), 3500);
    if(gc.length) out.push('【トライゲイトの記録】この端末のトライゲイトが実際に掘り、読み取って控えた制度の記録から、問いに関係する部分の抜き出し。補助金・助成金の中身はまずこれを根拠に答え、記録に無いことは記録に無いと言う。\n' + gc.map(function(c){ return c.text; }).join('\n'));
    return out;
  }

  global.TriLearn = { SLOTS: SLOTS, NAME: NAME, MAX_DOC: MAX_DOC, start: start, pick: pick, rescan: rescan, chosen: chosen, readFile: readFile, parts: parts, chunks: chunks, gateChunks: gateChunks, count: count, needAsk: needAsk, checkTrust: checkTrust, cached: cached, isMemo: isMemo, skipped: function(slot){ return OK[slot] ? SKIP[slot] : 0; }, trusted: function(){ return TRUST; }, version: '1.4' };
})(typeof window !== 'undefined' ? window : this);
