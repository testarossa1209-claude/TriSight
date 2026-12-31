/*! ===========================================================================
 *  TriVoiceEngine.js  —  TriSight® 横串・共通音声エンジン（正）  v2.14（2026-12-30：右下のマイクの言葉を先に画面へ渡す before・1回押すだけの auto／2026-12-25：会話で先に文字にし始める early／2026-11-30：会議室向けの聞き取り room／2026-11-26：声の保存用 synth／声の会話 listen・speak／2026-11-15：録音の取り消し・元に戻す・今入れた分を取り消す／2026-10-28：欄ごとの「話して入力」fieldMics／2026-10-15：小さいマイク small）
 *  ---------------------------------------------------------------------------
 *  役割：録音 → リレー → 文字起こし(OpenAI) → ［任意］AI構造化(Claude) → 落とし込み
 *  構成：iPad Safari でも確実に動く MediaRecorder 方式。
 *        ブラウザの音声認識(Web Speech API)は使わない。
 *
 *  落とす先は3つ（録音・文字起こしの仕組みは1つを共有する）：
 *    ① スキーマモード … 多欄フォーム（看護記録・キャンセル記録 等）。
 *                       schema を渡すと STT→AI構造化→各DOM欄へ自動振り分け。   TriVoice.init({schema:…})
 *    ② 素通しモード   … 単一入力欄（本体あずさ・看護メモ 等）。
 *                       onText を渡すと STT結果をそのまま渡す（AI構造化は省く）。 TriVoice.init({onText:…})
 *    ③ 口述モード     … どの画面でも使う汎用の音声入力（2026-10-15 追加）。
 *                       画面右下にマイクを1つ出し、最後に押した入力欄へ、話した文字をカーソル位置に入れる。
 *                       TriVoice.dictation({ exclude:'#r_職員名簿' })
 *                       small:true で小さいマイク（直径34px）。入力の邪魔をしたくない画面向け（v2.1）。
 *                       exclude に当たる欄（個人情報を送らない約束の欄）には入れない。
 *
 *  2026-10-15：トライケア（看護部採用）の看護記録・看護メモが、それぞれ画面の中に別の録音の仕組みを
 *  持っていたのを、この部品へ一本化した。どのシステムでも同じ部品で音声入力できることを共通エンジンの条件とする。
 *
 *  依存なし。①②は1ページ1フォーム。③は①②と同じページでも使えるが、録音は同時に1つだけ。
 * ========================================================================= */
(function (global) {
  'use strict';

  /* ---- 既定値（必要なら init / dictation で上書き） ---------------------- */
  var DEFAULTS = {
    relay:       'https://trisight-relay.vercel.app',
    sttPath:     '/api/transcribe',
    aiPath:      '/api/anthropic',
    sttModel:    'gpt-transcribe',   /* 2026-12-25：前の whisper-1 は 2027-02-26 に提供終了（OpenAI公式）。後継へ替えた */
    aiModel:     'claude-sonnet-4-6',
    language:    'ja',
    filledClass: 'ai-filled',
    maxTokens:   2000
  };

  /* ===== TriSight 認証コード（リレー保護・2026-07-11導入） ===== */
  function tsCode(){
    var c = localStorage.getItem('trisight_access_code');
    if(c && /[^\x21-\x7E]/.test(c)){ localStorage.removeItem('trisight_access_code'); c = null; }
    while(!c){
      c = prompt('TriSight 認証コードを入力してください（この端末での初回のみ・半角英数字）');
      if(c === null){ return ''; }
      c = c.trim();
      if(c === '' || /[^\x21-\x7E]/.test(c)){
        alert('認証コードは半角英数字で入力してください（全角文字・日本語・空白は使えません）。\n日本語入力（IME）をオフにして、打ち直してください。');
        c = null;
        continue;
      }
      localStorage.setItem('trisight_access_code', c);
    }
    return c;
  }
  function tsAuthFail(status){
    if(status === 401){
      localStorage.removeItem('trisight_access_code');
      alert('TriSight認証コードが未入力または不一致です。ページを再読み込みして、正しいコードを入力し直してください。');
      return true;
    }
    return false;
  }

  /* ---- ユーティリティ --------------------------------------------------- */
  function el(sel){ return (typeof sel === 'string') ? document.querySelector(sel) : sel; }
  function merge(opts){ var c = {}; for(var k in DEFAULTS){ c[k] = (opts && k in opts) ? opts[k] : DEFAULTS[k]; } return c; }

  function pickMime(){
    var prefs = ['audio/mp4', 'audio/aac', 'audio/webm']; // iOS Safari は mp4
    if(global.MediaRecorder){
      for(var i=0;i<prefs.length;i++){
        try{ if(MediaRecorder.isTypeSupported(prefs[i])) return prefs[i]; }catch(e){}
      }
    }
    return ''; // 未指定＝ブラウザ既定に委ねる
  }

  /* =====================================================================
     録音器（全モード共通・同時に1つだけ）
     rec.start(owner) … owner = { button, status(t), recordingMessage, conf, onText(txt) }
     ===================================================================== */
  var rec = { mr:null, chunks:[], stream:null, owner:null };

  function stopStream(){
    if(rec.stream){ rec.stream.getTracks().forEach(function(t){ t.stop(); }); rec.stream = null; }
  }
  function isRecording(){ return !!(rec.mr && rec.mr.state !== 'inactive'); }

  /* 録音中なら止める（止めた分は文字起こしへ回る）。印刷・クリア前などに外部から呼べる */
  function stopRec(){
    if(isRecording()){ try{ rec.mr.stop(); }catch(e){} }
    else { stopStream(); if(rec.owner && rec.owner.button){ rec.owner.button.classList.remove('listening'); } rec.owner = null; }
  }

  /* ---- 2026-11-15（宏史さんの指示）：取り消し3つ ---------------------------------
     ① 録音中だけ「取り消す」を出す。押すと録った音を文字にせず止める
     ② 取り消した音は10秒だけ手元に残し、「元に戻す」で文字にする（誤って取り消したとき）
     ③ 文字が欄に入るたびに「今入れた分を取り消す」を出す（直前に入った分だけ欄から消す）
     置き場所は画面の右下・マイクの上に少し離して（マイクのすぐ隣には置かない） */
  var act = null, held = null, lastIns = null;
  function actBox(){
    if(act) return act;
    var css = document.createElement('style');
    css.textContent = '.tv-act{position:fixed;right:16px;bottom:150px;z-index:2147483001;display:none;flex-direction:column;align-items:flex-end;gap:6px;max-width:min(320px,calc(100vw - 32px))}'+
      '.tv-act button{font:inherit;font-size:14px;font-weight:700;padding:8px 16px;border-radius:999px;cursor:pointer;box-shadow:0 2px 10px rgba(0,0,0,.25)}'+
      '.tv-act .tv-cancel{background:#fff;color:#c0392b;border:2px solid #c0392b}'+
      '.tv-act .tv-undo{background:#1f2328;color:#fff;border:0}'+
      '.tv-act .tv-msg{background:#1f2328;color:#fff;font-size:13px;line-height:1.5;padding:6px 12px;border-radius:8px}'+
      '@media print{.tv-act{display:none !important}}';
    document.head.appendChild(css);
    var box = document.createElement('div'); box.className = 'tv-act'; box.setAttribute('role', 'status');
    document.body.appendChild(box);
    act = { box: box, timer: null };
    return act;
  }
  function actShow(html, ms){
    var a = actBox(); clearTimeout(a.timer);
    a.box.innerHTML = html; a.box.style.display = html ? 'flex' : 'none';
    if(html && ms) a.timer = setTimeout(function(){ a.box.style.display = 'none'; a.box.innerHTML = ''; held = null; }, ms);
    return a.box;
  }
  function actCancelBtn(){
    var b = actShow('<button type="button" class="tv-cancel" id="tvCancel">取り消す（いまの録音を入れない）</button>');
    b.querySelector('#tvCancel').addEventListener('click', function(){ cancelRec(); });
  }
  function cancelRec(){
    if(!isRecording()) return;
    rec.cancel = true;
    try{ rec.mr.stop(); }catch(e){}
  }
  function heldUndoBox(){
    var b = actShow('<div class="tv-msg">録音を取り消しました。</div><button type="button" class="tv-undo" id="tvRedo">元に戻す（取り消した録音を入れる）</button>', 10000);
    b.querySelector('#tvRedo').addEventListener('click', function(){
      var h = held; held = null; actShow('');
      if(h) transcribe(h.blob, h.mime, h.owner);
    });
  }
  /* 欄に文字を入れたら呼ぶ。直前に入った分だけを取り消せるように覚えておく */
  function noteInsert(n, beforeVal){
    lastIns = { n: n, before: beforeVal, after: n.value };
    var b = actShow('<button type="button" class="tv-undo" id="tvUndoIns">今入れた分を取り消す</button>', 60000);
    b.querySelector('#tvUndoIns').addEventListener('click', function(){
      var L = lastIns; lastIns = null; actShow('');
      if(!L || !document.body.contains(L.n)) return;
      if(L.n.value === L.after){ L.n.value = L.before; }
      else { var add = L.after.slice(L.before.length); var i = L.n.value.lastIndexOf(add); if(add && i >= 0) L.n.value = L.n.value.slice(0, i) + L.n.value.slice(i + add.length); }
      L.n.dispatchEvent(new Event('input', { bubbles:true })); L.n.dispatchEvent(new Event('change', { bubbles:true }));
    });
  }

  function startRec(owner){
    var say = owner.status || function(){};
    if(!global.MediaRecorder || !navigator.mediaDevices){
      say('この端末は録音に未対応です（手入力・印刷は可能です）。'); return;
    }
    if(isRecording()){
      var same = (rec.owner === owner);
      stopRec();
      if(same) return;                 // トグル：録音中の再押下で停止
    }
    navigator.mediaDevices.getUserMedia({ audio: true }).then(function(stream){
      rec.stream = stream;
      var mime = pickMime(), mr;
      try{ mr = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream); }
      catch(e){ say('録音を開始できません：' + e.message); stopStream(); return; }
      rec.mr = mr; rec.chunks = []; rec.owner = owner; rec.cancel = false; held = null;
      if(owner.button) owner.button.classList.add('listening');
      say(owner.recordingMessage);
      actCancelBtn();
      mr.ondataavailable = function(ev){ if(ev.data && ev.data.size) rec.chunks.push(ev.data); };
      mr.onstop = function(){
        if(owner.button) owner.button.classList.remove('listening');
        var usedMime = mr.mimeType || mime || 'audio/mp4';
        var blob = new Blob(rec.chunks, { type: usedMime });
        rec.chunks = []; stopStream(); rec.owner = null;
        if(rec.cancel){ rec.cancel = false; held = { blob: blob, mime: usedMime, owner: owner }; say(''); heldUndoBox(); return; }
        actShow('');
        transcribe(blob, usedMime, owner);
      };
      mr.start();
    }).catch(function(e){
      say(micShirase(e));
    });
  }

  /* マイクが使えない時の知らせ（2026-12-31：宏史さんのPCにマイクの機器が無く「マイクを使用できません（端末設定でマイク許可を確認）：NotFoundError」と出て、何をすればよいか分からなかった） */
  function micShirase(e){
    var n = String(e && e.name || '');
    if(/NotFound|DevicesNotFound|Overconstrained/.test(n)) return 'この端末にマイクが見つかりません。マイクをつなぐか、文字で書いてください。';
    if(/NotAllowed|PermissionDenied|Security/.test(n)) return 'マイクの使用が許可されていません。ブラウザか端末の設定でマイクを「許可」にして、もう一度押してください。文字でも書けます。';
    if(/NotReadable|TrackStart|Abort/.test(n)) return 'マイクを使えませんでした。ほかのアプリがマイクを使っていないか確かめて、もう一度押してください。文字でも書けます。';
    return 'マイクを使えませんでした。文字で書いてください。（' + (n || '原因は分かりません') + '）';
  }

  /* ---- 文字起こし（OpenAI gpt-transcribe・全モード共通） ------------------------------ */
  function sttSend(blob, mime, c, signal){
    var ext = mime.indexOf('mp4') >= 0 ? 'mp4' : (mime.indexOf('webm') >= 0 ? 'webm' : 'm4a');
    var fd = new FormData();
    fd.append('file', blob, 'audio.' + ext);
    fd.append('model', c.sttModel);
    [].concat(c.language).forEach(function(l){ fd.append('languages[]', l); });   /* 2026-12-31：秘書が話せる言葉（TriSecretaries.kikitori）を、配列で何語でも渡せる。日本語の聞き取りは、候補を足しても変わらないことを確かめた。
       2026-12-25：新しいモデルは、言語をこの欄の名前で受け取る */
    fd.append('response_format', 'json');
    /* 2026-11-29：聞き取りに使う語のヒント（画面側が sttPrompt で渡す）。「神奈川」が「花川」、「助成金」が「女性菌」と
       文字にされた（宏史さんのラップトップ）ため、よく使う固有の語を先に知らせる */
    if(c.sttPrompt) fd.append('prompt', String(c.sttPrompt).slice(0, 400));
    return fetch(c.relay + c.sttPath, { method:'POST', headers:{ 'x-trisight-code': tsCode() }, body:fd, signal: signal })
      .then(function(resp){ return resp.json().then(function(d){ return { ok:resp.ok, status:resp.status, d:d }; }); });
  }
  /* ready：先に頼んでおいた文字起こし（listen の early・2026-12-25）。使えない答えだったときは、全部の録音を同じモデルで頼む */
  function transcribe(blob, mime, owner, ready){
    var c = owner.conf, say = owner.status || function(){};
    say('送信中… 文字起こしを待っています。');
    var full = function(){ return sttSend(blob, mime, c); };
    (ready ? ready.then(function(r){ return (r && r.ok && !r.d.error && String(r.d.text || '').trim()) ? r : full(); }, full) : full())
      .then(function(r){
        if(tsAuthFail(r.status)){ say('認証コード不一致。再読み込みして入力し直してください。'); if(owner.onFail) owner.onFail('error'); return; }
        if(!r.ok || r.d.error){ say('文字起こし失敗：' + (r.d.error || ('HTTP ' + r.status))); if(owner.onFail) owner.onFail('error'); return; }
        var txt = (r.d.text || '').trim();
        if(!txt){ say('音声を認識できませんでした。もう一度お試しください。'); if(owner.onFail) owner.onFail('empty'); return; }
        owner.onText(txt);
      })
      .catch(function(e){ say('通信エラー：' + e.message); if(owner.onFail) owner.onFail('error'); });
    /* 2026-11-30：onFail は会議室向けの聞き取り（room）だけが渡す。渡さない画面の動きは従来どおり */
  }

  /* =====================================================================
     ①② フォーム（init）
     ===================================================================== */
  var form = null;   // { conf, owner, statusTarget, … }

  function formStatus(t){
    if(!form || !form.statusTarget) return;
    var s = form.statusTarget;
    if(typeof s === 'function'){ try{ s(t); }catch(e){} }
    else if(s.textContent !== undefined){ s.textContent = t; }
  }

  function distribute(txt){
    var cfg = form.conf;
    var schemaText = cfg.schema.map(function(f){ return f.id + ' (' + f.t + '): ' + f.d; }).join('\n');
    var prompt =
      cfg.promptIntro + '\n\n' +
      '規則：\n'+
      '1) 出力はJSONオブジェクトのみ。前置き・説明・コードフェンスは付けない。\n'+
      '2) キーは項目のid。値はテキスト項目は文字列、(check)項目は該当すれば true。\n'+
      '3) 文字起こしに述べられていない項目はキーごと省く。推測で埋めない。\n'+
      '4) 数値項目は単位を付けず数字だけ。\n'+
      '5) どの欄にも当てはまらない内容は ' + cfg.overflowId + ' にまとめる。\n'+
      '6) 実名や住所など個人を特定する情報は出力に含めない（イニシャルは可）。\n\n'+
      '【項目一覧】\n' + schemaText + '\n\n【文字起こし】\n' + txt;

    fetch(cfg.relay + cfg.aiPath, {
      method:'POST', headers:{ 'Content-Type':'application/json', 'x-trisight-code': tsCode() },
      body: JSON.stringify({ model: cfg.aiModel, max_tokens: cfg.maxTokens, messages:[{ role:'user', content: prompt }] })
    })
      .then(function(resp){ return resp.json(); })
      .then(function(j){
        var out = (j && j.content && j.content[0] && j.content[0].text) || '';
        var obj = parseJSONLoose(out);
        if(!obj){ formStatus('AIの振り分け結果を読み取れませんでした。聞き取り全文から手入力してください。'); return; }
        applyFields(obj);
      })
      .catch(function(e){ formStatus('AI振り分けの通信エラー：' + e.message + '（聞き取り全文は残っています）'); });
  }

  function parseJSONLoose(t){
    if(!t) return null;
    t = t.replace(/```json/gi,'').replace(/```/g,'').trim();
    var a = t.indexOf('{'), b = t.lastIndexOf('}');
    if(a >= 0 && b > a){ t = t.slice(a, b+1); }
    try{ return JSON.parse(t); }catch(e){ return null; }
  }

  function applyFields(obj){
    var cfg = form.conf, n = 0;
    cfg.schema.forEach(function(f){
      if(!(f.id in obj)) return;
      var node = document.getElementById(f.id); if(!node) return;
      var v = obj[f.id];
      if(f.t === 'check'){
        if(v === true || v === 'true' || v === 1 || v === '1'){ node.checked = true; node.classList.add(cfg.filledClass); n++; }
      }else{
        if(v != null && String(v).trim() !== ''){
          node.value = String(v).trim();
          node.dispatchEvent(new Event('input'));
          node.classList.add(cfg.filledClass); n++;
        }
      }
    });
    if(cfg.banner){ cfg.banner.style.display = n ? '' : 'none'; }
    formStatus(n ? ('AIが ' + n + ' 項目を下書きしました。色のついた欄を必ず確認・修正してください。')
                 : 'AIは該当項目を見つけられませんでした。聞き取り全文を見て手入力してください。');
    if(typeof cfg.onApply === 'function'){ try{ cfg.onApply(n); }catch(e){} }
  }

  function init(opts){
    opts = opts || {};
    var cfg = merge(opts);

    /* モード判定：onText があれば素通し、schema があればスキーマ */
    if(typeof opts.onText === 'function'){ cfg.mode = 'passthrough'; cfg.onText = opts.onText; }
    else if(opts.schema && opts.schema.length){ cfg.mode = 'schema'; }
    else { console.warn('[TriVoice] schema も onText も無いため初期化を中止しました。'); return; }

    cfg.schema      = opts.schema || [];
    cfg.promptIntro = opts.promptIntro ||
      'あなたは記録入力の補助です。次の【文字起こし】を読み、下の【項目一覧】の各欄に該当する情報だけを抜き出し、JSONオブジェクトとして返してください。';
    cfg.overflowId  = opts.overflowId || 't_other';
    cfg.onApply     = opts.onApply || null;
    cfg.rawBox      = el(opts.rawBox) || null;
    cfg.rawDetails  = el(opts.rawDetails) || null;
    cfg.banner      = el(opts.banner) || null;
    var bannerClose = el(opts.bannerClose) || null;

    if(form && form.owner && rec.owner === form.owner){ stopRec(); }
    form = { conf: cfg, statusTarget: (typeof opts.status === 'function') ? opts.status : (el(opts.status) || null) };
    var micEl = el(opts.micButton) || null;
    form.owner = {
      button: micEl, conf: cfg, status: formStatus,
      recordingMessage: opts.recordingMessage || '録音中… 観察したこと・バイタル・ケアを続けて話してください。終わったらもう一度マイクを押します。',
      onText: function(txt){
        if(cfg.rawBox){ cfg.rawBox.value = txt; }
        if(cfg.rawDetails){ cfg.rawDetails.open = true; }
        if(cfg.mode === 'passthrough'){
          formStatus('文字起こし完了。');
          try{ cfg.onText(txt); }catch(e){ formStatus('受け渡しエラー：' + e.message); }
        }else{
          formStatus('文字起こし完了。AIが各欄へ振り分けています…');
          distribute(txt);
        }
      }
    };

    /* マイクボタン配線：トグル＋押下時にキーボードを畳む（iPad対策） */
    if(micEl){
      micEl.addEventListener('click', function(){
        if(rec.owner === form.owner && isRecording()){ stopRec(); return; }
        if(document.activeElement && document.activeElement.blur){ document.activeElement.blur(); }
        startRec(form.owner);
      });
    }
    if(bannerClose && cfg.banner){
      bannerClose.addEventListener('click', function(){ cfg.banner.style.display = 'none'; });
    }

    /* 手で直したら下書き色を外す（確認済みの合図）— スキーマモードのみ */
    if(cfg.mode === 'schema'){
      document.querySelectorAll('[data-v]').forEach(function(node){
        var ev = (node.type === 'checkbox') ? 'change' : 'input';
        node.addEventListener(ev, function(){ node.classList.remove(cfg.filledClass); });
      });
    }

    formStatus(global.MediaRecorder ? (opts.readyMessage || '準備完了。マイクを押して話してください。')
                                    : 'この端末は録音に未対応です（手入力・印刷は可能です）。');
  }

  /* =====================================================================
     ③ 口述モード（dictation）— どの画面でも使う汎用の音声入力（2026-10-15）
     ===================================================================== */
  var dict = null;   // { owner, btn, tip, last, selS, selE, exclude }

  var TEXT_TYPES = { '':1, text:1, search:1, email:1, tel:1, url:1 };
  function isTextField(n){
    if(!n || !n.tagName) return false;
    if(n.disabled || n.readOnly) return false;
    if(n.tagName === 'TEXTAREA') return true;
    if(n.tagName === 'INPUT') return !!TEXT_TYPES[(n.getAttribute('type') || '').toLowerCase()];
    return false;
  }
  function excluded(n){
    if(!dict || !dict.exclude) return false;
    try{ return !!n.closest(dict.exclude); }catch(e){ return false; }
  }

  function dictTip(t, kind){
    if(!dict) return;
    var tip = dict.tip;
    tip.textContent = t || '';
    tip.style.display = t ? 'block' : 'none';
    tip.setAttribute('data-kind', kind || '');
    clearTimeout(dict.tipTimer);
    if(t && kind === 'done'){ dict.tipTimer = setTimeout(function(){ tip.style.display = 'none'; }, 6000); }
  }

  function insertText(n, txt){
    var v = n.value || '';
    var beforeVal = v;
    var s = (typeof dict.selS === 'number' && dict.last === n) ? dict.selS : v.length;
    var e = (typeof dict.selE === 'number' && dict.last === n) ? dict.selE : v.length;
    if(s > v.length) s = v.length; if(e > v.length) e = v.length;
    var before = v.slice(0, s), after = v.slice(e);
    var add = txt;
    if(before && !/[\s　、。,.\n]$/.test(before)){ add = (n.tagName === 'TEXTAREA' ? '\n' : '　') + add; }
    n.value = before + add + after;
    var pos = (before + add).length;
    try{ n.setSelectionRange(pos, pos); }catch(e){}
    dict.selS = dict.selE = pos;
    n.dispatchEvent(new Event('input', { bubbles:true }));
    noteInsert(n, beforeVal);
    n.dispatchEvent(new Event('change', { bubbles:true }));
    n.classList.add('tv-dict-filled');
    setTimeout(function(){ n.classList.remove('tv-dict-filled'); }, 2500);
  }

  function dictation(opts){
    opts = opts || {};
    if(dict) return;                        // 1ページ1つ
    var cfg = merge(opts);

    var css = document.createElement('style');
    css.textContent =
      '.tv-dict-btn{position:fixed;right:16px;bottom:16px;z-index:2147483000;width:56px;height:56px;border-radius:50%;border:0;'+
      'background:#c0392b;color:#fff;font-size:26px;line-height:56px;text-align:center;cursor:pointer;box-shadow:0 2px 10px rgba(0,0,0,.3);padding:0}'+
      '.tv-dict-btn.listening{background:#e74c3c;animation:tvDictPulse 1s infinite}'+
      '@keyframes tvDictPulse{0%{box-shadow:0 0 0 0 rgba(231,76,60,.6)}100%{box-shadow:0 0 0 16px rgba(231,76,60,0)}}'+
      '.tv-dict-tip{position:fixed;right:16px;bottom:80px;z-index:2147483000;max-width:min(340px,calc(100vw - 32px));display:none;'+
      'background:#1f2328;color:#fff;font-size:13px;line-height:1.6;padding:8px 12px;border-radius:8px;box-shadow:0 2px 10px rgba(0,0,0,.3)}'+
      '.tv-dict-tip[data-kind="warn"]{background:#9a3412}'+
      '.tv-dict-filled{outline:2px solid #c0392b !important;outline-offset:1px}'+
      '@media print{.tv-dict-btn,.tv-dict-tip{display:none !important}}';
    if(opts.small){
      css.textContent +=
        '.tv-dict-btn.tv-small{width:34px;height:34px;font-size:16px;line-height:34px;right:12px;bottom:12px;opacity:.85}'+
        '.tv-dict-btn.tv-small:hover{opacity:1}'+
        '.tv-dict-tip.tv-small{right:12px;bottom:54px}';
    }
    document.head.appendChild(css);

    var btn = document.createElement('button');
    btn.type = 'button'; btn.className = 'tv-dict-btn' + (opts.small ? ' tv-small' : ''); btn.textContent = '🎤';
    btn.title = '音声入力：文字を入れたい欄を押してから、このボタンを押して話します。もう一度押すと止まり、話した文字がその欄に入ります';
    btn.setAttribute('aria-label', '音声入力');
    var tip = document.createElement('div'); tip.className = 'tv-dict-tip' + (opts.small ? ' tv-small' : ''); tip.setAttribute('role', 'status');
    document.body.appendChild(tip); document.body.appendChild(btn);

    dict = { btn: btn, tip: tip, last: null, lastEx: false, selS: null, selE: null, exclude: opts.exclude || '' };

    /* 最後に押した入力欄と、カーソルの位置を覚えておく */
    function remember(n){
      if(!isTextField(n)) return;
      if(excluded(n)){ dict.last = null; dict.lastEx = true; return; }
      dict.last = n; dict.lastEx = false;
      try{ dict.selS = n.selectionStart; dict.selE = n.selectionEnd; }catch(e){ dict.selS = dict.selE = null; }
    }
    document.addEventListener('focusin', function(ev){ remember(ev.target); }, true);
    document.addEventListener('focusout', function(ev){ if(ev.target === dict.last){ remember(ev.target); dict.blurAt = Date.now(); } }, true);
    document.addEventListener('keyup', function(ev){ if(ev.target === dict.last) remember(ev.target); }, true);
    document.addEventListener('mouseup', function(ev){ if(ev.target === dict.last) remember(ev.target); }, true);
    document.addEventListener('selectionchange', function(){ if(dict.last && document.activeElement === dict.last) remember(dict.last); });
    /* マイクを押しても入力欄から外れないようにする（カーソル位置を保つ） */
    btn.addEventListener('mousedown', function(ev){ ev.preventDefault(); });

    dict.owner = {
      button: btn, conf: cfg,
      status: function(t){ dictTip(t, /失敗|エラー|できません|ません。|ませんでした|未対応|不一致|認識できません/.test(t) ? 'warn' : ''); },
      recordingMessage: '録音中… 話し終えたら、もう一度マイクを押してください。',
      onText: function(txt){
        var n = dict.last;
        if(!n || !document.body.contains(n) || !isTextField(n) || excluded(n)){
          dictTip('文字を入れる欄が見つかりませんでした。聞き取った文字：' + txt, 'warn'); return;
        }
        insertText(n, txt);
        dictTip('「' + (txt.length > 40 ? txt.slice(0, 40) + '…' : txt) + '」を入れました。違っていれば手で直してください。', 'done');
      }
    };

    btn.addEventListener('click', function(){
      if(rec.owner === dict.owner && isRecording()){ stopRec(); return; }
      if(document.activeElement && isTextField(document.activeElement)) remember(document.activeElement);
      var n = dict.last;
      /* 2026-10-27：ボタンを1つに。文字の欄を押した直後でなければ「声で操作」として聞く（command を一緒に使っているときだけ） */
      var fresh = n && document.body.contains(n) && (document.activeElement === n || (Date.now() - (dict.blurAt || 0)) < 2000);
      /* 2026-12-30：携帯では、1回押して話せば、話し終わりで自動で止める（もう一度押さなくてよい） */
      if(!fresh && cmd && cmd.merged && cmd.auto && cmd.auto()){ autoListen(btn); return; }
      if(!fresh && cmd && cmd.merged){ cmd.owner.button = btn; startRec(cmd.owner); return; }
      if(!n && dict.lastEx){
        dictTip('この欄は音声入力の対象外です（個人の情報を外へ送らない欄のため）。手で入力してください。', 'warn'); return;
      }
      if(!n || !document.body.contains(n) || !isTextField(n)){
        dictTip('文字を入れたい欄を先に押してから、マイクを押してください。', 'warn'); return;
      }
      if(excluded(n)){
        dictTip('この欄は音声入力の対象外です（個人の情報を外へ送らない欄のため）。手で入力してください。', 'warn'); return;
      }
      startRec(dict.owner);
    });
  }

  /* =====================================================================
     ④ 声で操作（command）— 画面のボタン・タブ・選び欄・日付を声で操作する（2026-10-27）
     話した言葉を文字にし、いま画面に見えているボタン・タブ・見出し・選び欄の文字と照らし合わせて、
     いちばん近いものを押す（選ぶ）。文字にするところだけリレー（Whisper）を使い、照らし合わせは端末の中で行う。
     ===================================================================== */
  var cmd = null;
  function normJa(t){
    return String(t || '').replace(/[\s　、。,.・「」（）()！!？?…:：]/g, '').replace(/[Ａ-Ｚａ-ｚ０-９]/g, function(c){ return String.fromCharCode(c.charCodeAt(0) - 0xFEE0); })
      .replace(/(を|に|が)?(押して|押す|おして|開いて|開く|開け|ひらいて|見せて|みせて|見せる|見たい|みたい|出して|だして|出す|表示して|表示する|選んで|えらんで|して|する|ください|下さい|ちょうだい|お願いします|おねがいします|頼む)+$/g, '').replace(/(ボタン|タブ)$/g, '');
  }
  function bigrams(s){ var a = []; for(var i = 0; i < s.length - 1; i++) a.push(s.slice(i, i + 2)); return a.length ? a : [s]; }
  function dice(a, b){ if(!a || !b) return 0; var A = bigrams(a), B = bigrams(b).slice(), hit = 0; A.forEach(function(x){ var i = B.indexOf(x); if(i >= 0){ hit++; B.splice(i, 1); } }); return 2 * hit / (A.length + bigrams(b).length); }
  function visible(n){ if(!n || n.disabled) return false; var r = n.getBoundingClientRect(); if(!r.width && !r.height) return false; var s = getComputedStyle(n); return s.visibility !== 'hidden' && s.display !== 'none'; }
  function labelOf(n){
    if(n.id){ var l = document.querySelector('label[for="' + n.id + '"]'); if(l) return l.textContent; }
    var p = n.closest('label'); if(p) return p.textContent;
    var prev = n.parentNode && n.parentNode.querySelector('label.f'); return prev ? prev.textContent : '';
  }
  function cmdTip(t, kind, picks){
    var tip = cmd.tip; tip.innerHTML = ''; tip.setAttribute('data-kind', kind || ''); tip.style.display = t ? 'block' : 'none';
    var d = document.createElement('div'); d.textContent = t || ''; tip.appendChild(d);
    (picks || []).forEach(function(p){ var b = document.createElement('button'); b.type = 'button'; b.className = 'tv-cmd-pick'; b.textContent = p.t; b.onclick = function(){ tip.style.display = 'none'; doAct(p); }; tip.appendChild(b); });
    clearTimeout(cmd.timer); if(t && kind === 'done') cmd.timer = setTimeout(function(){ tip.style.display = 'none'; }, 5000);
  }
  function doAct(a){
    if(a.k === 'click'){ a.n.scrollIntoView && a.n.scrollIntoView({ block:'center', behavior:'smooth' }); a.n.click(); a.n.classList.add('tv-cmd-hit'); setTimeout(function(){ a.n.classList.remove('tv-cmd-hit'); }, 2000); cmdTip('「' + a.t + '」を押しました。', 'done'); }
    else if(a.k === 'sel' || a.k === 'date'){ a.n.value = a.v; a.n.dispatchEvent(new Event('input', { bubbles:true })); a.n.dispatchEvent(new Event('change', { bubbles:true })); a.n.classList.add('tv-cmd-hit'); setTimeout(function(){ a.n.classList.remove('tv-cmd-hit'); }, 2000); cmdTip('「' + a.lab + '」を「' + a.t + '」にしました。', 'done'); }
  }
  function runCommand(txt){
    var u = normJa(txt), acts = [];
    if(!u){ cmdTip('聞き取れませんでした。もう一度お試しください。', 'warn'); return; }
    /* 日付：「11月2日」「明日」「今日」 */
    var dm = txt.match(/(\d{1,2})\s*月\s*(\d{1,2})\s*日/), dd = null, now = new Date();
    if(dm){ var y = now.getFullYear(), mo = +dm[1]; if(mo < now.getMonth() + 1 - 6) y++; dd = y + '-' + ('0' + mo).slice(-2) + '-' + ('0' + dm[2]).slice(-2); }
    else if(/明日|あした/.test(txt)){ var t1 = new Date(now.getTime() + 864e5); dd = t1.getFullYear() + '-' + ('0' + (t1.getMonth() + 1)).slice(-2) + '-' + ('0' + t1.getDate()).slice(-2); }
    else if(/今日|きょう/.test(txt)){ dd = now.getFullYear() + '-' + ('0' + (now.getMonth() + 1)).slice(-2) + '-' + ('0' + now.getDate()).slice(-2); }
    if(dd){
      var ds = [].slice.call(document.querySelectorAll('input[type=date]')).filter(visible);
      if(ds.length){ var best = ds[0], bs = -1; ds.forEach(function(n){ var s = dice(u, normJa(labelOf(n))); if(s > bs){ bs = s; best = n; } }); acts.push({ k:'date', n:best, v:dd, t:dd.replace(/^(\d+)-0?(\d+)-0?(\d+)$/, '$2月$3日'), lab:normJa(labelOf(best)) || '日付', sc:2 }); }
    }
    /* 選び欄：選択肢の文字が言葉に含まれていれば、その欄をその選択肢にする */
    [].slice.call(document.querySelectorAll('select')).filter(visible).forEach(function(n){
      if(cmd.exclude && n.closest(cmd.exclude)) return;
      var lab = normJa(labelOf(n)), ls = lab ? dice(u, lab) : 0;
      [].slice.call(n.options).forEach(function(o){
        var ot = normJa(o.textContent); if(!ot || ot.length < 2 || !o.value) return;
        var core = normJa(String(o.textContent || '').replace(/[（(].*$/, ''));
        if(u.indexOf(ot) >= 0 || (core.length >= 2 && u.indexOf(core) >= 0)) acts.push({ k:'sel', n:n, v:o.value, t:o.textContent.trim(), lab:lab || '選び欄', sc:1 + ls + core.length / 20 });
      });
    });
    /* ボタン・タブ・見出し（開く・閉じる） */
    var clicks = [].slice.call(document.querySelectorAll('button, summary, [role=button]')).filter(function(n){ return visible(n) && !n.classList.contains('tv-dict-btn') && !n.classList.contains('tv-cmd-btn') && !n.classList.contains('tv-cmd-pick') && !(cmd.exclude && n.closest(cmd.exclude)); });
    clicks.forEach(function(n){
      var t = normJa(n.textContent); if(!t) return;
      var sc = u === t ? 3 : (u.indexOf(t) >= 0 && t.length >= 2 ? 1.5 + t.length / 40 : (t.indexOf(u) >= 0 && u.length >= 2 ? 1.0 + u.length / 40 : dice(u, t)));
      if(sc >= 0.45) acts.push({ k:'click', n:n, t:n.textContent.trim().replace(/\s+/g, ' '), sc:sc });
    });
    if(!acts.length){ cmdTip('当てはまるボタンや欄が、いまの画面に見つかりませんでした。聞き取った言葉：「' + txt + '」', 'warn'); return; }
    /* 日付・選び欄は全部当てる（例：「11月2日の看護一郎さん」）。ボタンはいちばん近い1つ */
    /* 日付は1つ、選び欄は「いちばん近い1つ」だけ（同じ点なら画面の上にあるもの） */
    var pos = function(n){ var r = n.getBoundingClientRect(); return r.top + window.scrollY; };
    var dts = acts.filter(function(a){ return a.k === 'date'; }), box = function(n){ return n.closest('.card, section, form') || document.body; };
    /* 日付も言ったときは、その日付の欄と同じカードの選び欄を先にする（例：「11月2日の看護一郎さん」→1日の予定の職員） */
    var sls = acts.filter(function(a){ return a.k === 'sel'; }).map(function(a){ if(dts.length && box(a.n) === box(dts[0].n)) a.sc += 1; return a; })
      .sort(function(a, b){ return (b.sc - a.sc) || (pos(a.n) - pos(b.n)); });
    var sets = dts.concat(sls.length ? [sls[0]] : []);
    sets.forEach(function(a){ doAct(a); });
    var cl = acts.filter(function(a){ return a.k === 'click'; }).sort(function(a, b){ return b.sc - a.sc; });
    if(!cl.length) return;
    if(sets.length && cl[0].sc < 1.2) return;
    if(cl.length > 1 && cl[0].sc < 1 && cl[1].sc > cl[0].sc - 0.1){ cmdTip('どれを押しますか（聞き取った言葉：「' + txt + '」）', '', cl.slice(0, 3)); return; }
    if(cl[0].sc < 0.6){ cmdTip('「' + cl[0].t + '」でよければ押してください（聞き取った言葉：「' + txt + '」）', '', cl.slice(0, 3)); return; }
    setTimeout(function(){ doAct(cl[0]); }, sets.length ? 300 : 0);
  }
  /* 2026-12-30（宏史さんの承認 15:07「予定の声入力をトライタイム1つにまとめる」）：
     before(言葉) … ボタンを探す前に画面側へ渡す。画面が引き受けたら、知らせる文（または true）を返す。返さなければ、これまでどおりボタンを探す
     auto() … true を返す端末では、1回押すだけで聞き取り、話し終わりで自動で止める */
  function cmdText(txt){
    var r = null; try{ r = cmd.before ? cmd.before(txt) : null; }catch(e){ r = null; }
    if(r){ cmdTip(r === true ? '' : r, 'done'); return; }
    runCommand(txt);
  }
  function autoListen(btn){
    if(lis){ stopListen(false); btn.classList.remove('listening'); return; }
    btn.classList.add('listening');
    listen({ sttPath: cmd.owner.conf.sttPath, relay: cmd.owner.conf.relay, endSilenceMs: 2500, hint: cmd.sttPrompt || '', status: function(t){ cmdTip(t, /失敗|エラー|できません|ません。|ませんでした|未対応|不一致|認識できません/.test(t) ? 'warn' : ''); },
      listeningMessage: cmd.listeningMessage || '聞いています… 話し終えると自動で入ります。',
      onText: function(t){ btn.classList.remove('listening'); cmdText(t); },
      onEnd: function(why){ btn.classList.remove('listening'); if(why === 'nospeech' || why === 'noise') cmdTip('声が聞こえませんでした。もう一度マイクを押して話してください。', 'warn'); } });
  }
  function command(opts){
    opts = opts || {};
    if(cmd) return;
    var cfg = merge(opts);
    var css = document.createElement('style');
    css.textContent =
      '.tv-cmd-btn{position:fixed;right:84px;bottom:16px;z-index:2147483000;height:56px;padding:0 16px;border-radius:28px;border:0;background:#1f4e79;color:#fff;font-size:15px;font-weight:700;cursor:pointer;box-shadow:0 2px 10px rgba(0,0,0,.3)}'+
      '.tv-cmd-btn.listening{background:#2e6da4;animation:tvDictPulse 1s infinite}'+
      '.tv-cmd-tip{position:fixed;right:84px;bottom:80px;z-index:2147483000;max-width:min(380px,calc(100vw - 32px));display:none;background:#1f2328;color:#fff;font-size:13px;line-height:1.6;padding:8px 12px;border-radius:8px;box-shadow:0 2px 10px rgba(0,0,0,.3)}'+
      '.tv-cmd-tip[data-kind="warn"]{background:#9a3412}.tv-cmd-pick{display:block;margin:6px 0 0;width:100%;text-align:left;background:#fff;color:#1f2328;border:0;border-radius:6px;padding:6px 8px;font-size:13px;cursor:pointer}'+
      '.tv-cmd-hit{outline:3px solid #1f4e79 !important;outline-offset:2px}@media print{.tv-cmd-btn,.tv-cmd-tip{display:none !important}}';
    document.head.appendChild(css);
    var merged = !!opts.mergeWithDictation && !!dict;
    var btn = document.createElement('button'); btn.type = 'button'; btn.className = 'tv-cmd-btn'; btn.textContent = '🗣 声で操作';
    if(merged){ btn.style.display = 'none'; dict.btn.title = '文字を入れたい欄を押してから話すと、その欄に文字が入ります。欄を押さずに話すと、「予定タブ」「組み方を出す」のように、言ったボタンやタブを押します'; }
    btn.title = '押してから「予定タブ」「組み方を出す」「11月2日」「看護一郎さん」のように、押したいボタンや選びたいものの名前を話し、もう一度押します';
    var tip = document.createElement('div'); tip.className = 'tv-cmd-tip'; tip.setAttribute('role', 'status');
    document.body.appendChild(tip); document.body.appendChild(btn);
    cmd = { btn:btn, tip:tip, exclude:opts.exclude || '', merged:merged, before:opts.before || null, auto:opts.auto || null, sttPrompt:opts.sttPrompt || '', listeningMessage:opts.listeningMessage || '' };
    if(merged) tip.style.right = '16px';
    cmd.owner = { button:btn, conf:cfg, recordingMessage:merged ? '聞いています… 押したいボタンやタブの名前を話し、もう一度マイクを押してください。（文字を入れたいときは、先に欄を押してからマイクを押します）' : '聞いています… 押したいボタンや選びたいものの名前を話し、もう一度「声で操作」を押してください。',
      status:function(t){ cmdTip(t, /失敗|エラー|できません|ません。|ませんでした|未対応|不一致|認識できません/.test(t) ? 'warn' : ''); }, onText:cmdText };
    btn.addEventListener('click', function(){ if(rec.owner === cmd.owner && isRecording()){ stopRec(); return; } startRec(cmd.owner); });
  }

  /* =====================================================================
     ⑤ 欄ごとの「話して入力」（fieldMics）— 2026-10-28・宏史さんの指示
     「すべての欄に話して入力ボタンをつけてください」。右下のマイクを押して欄を選ぶ手順を省き、
     欄のすぐ下に、その欄専用の「🎤 話して入力」を付ける。押すと録音、もう一度押すと止まり、話した文字がその欄の末尾に入る。
     within に当たる場所の文字の欄だけに付ける。後から画面に出た欄にも付く。exclude（個人情報を送らない欄）には付けない。
       TriVoice.fieldMics({ within:'#tab-pt, #tab-intake', exclude:'#st_name' })
     ===================================================================== */
  var fm = null;
  function fieldMics(opts){
    opts = opts || {};
    if(fm) return;
    var cfg = merge(opts);
    var css = document.createElement('style');
    css.textContent =
      '.tv-fm-btn{display:inline-block;margin:4px 0 2px;font:inherit;font-size:12.5px;font-weight:700;line-height:1.4;padding:4px 10px;border-radius:999px;'+
      'border:1px solid #c0392b;background:#fff;color:#c0392b;cursor:pointer}'+
      '.tv-fm-btn.listening{background:#e74c3c;color:#fff;border-color:#e74c3c;animation:tvDictPulse 1s infinite}'+
      '.tv-fm-st{font-size:12px;color:#57606a;margin-left:6px}.tv-fm-st.warn{color:#9a3412}'+
      '@media print{.tv-fm-btn,.tv-fm-st{display:none !important}}';
    document.head.appendChild(css);
    fm = { within: opts.within || 'body', exclude: opts.exclude || '' };
    function skip(n){ if(!isTextField(n)) return true; try{ if(fm.exclude && n.closest(fm.exclude)) return true; }catch(e){} return n.hasAttribute('data-tv-fm') || n.hasAttribute('data-no-voice'); }
    function attach(n){
      if(skip(n)) return;
      n.setAttribute('data-tv-fm', '1');
      var wrap = document.createElement('div'); wrap.className = 'tv-fm';
      var b = document.createElement('button'); b.type = 'button'; b.className = 'tv-fm-btn'; b.textContent = '🎤 話して入力';
      b.title = '押して話し、もう一度押すと止まります。話した文字がこの欄に入ります';
      var st = document.createElement('span'); st.className = 'tv-fm-st';
      wrap.appendChild(b); wrap.appendChild(st);
      n.parentNode.insertBefore(wrap, n.nextSibling);
      var owner = { button: b, conf: cfg,
        recordingMessage: '録音中… 話し終えたら、もう一度押してください。',
        status: function(t){ st.textContent = t || ''; st.className = 'tv-fm-st' + (/失敗|エラー|できません|ません。|ませんでした|未対応|不一致|認識できません/.test(t) ? ' warn' : ''); },
        onText: function(txt){
          if(!document.body.contains(n) || n.disabled || n.readOnly){ owner.status('この欄には入れられませんでした。聞き取った文字：' + txt); return; }
          if(dict){ if(dict.last === n){ dict.selS = dict.selE = null; } dict.last = null; insertText(n, txt); }
          else { var v = n.value || ''; n.value = v + (v && !/[\s　、。\n]$/.test(v) ? (n.tagName === 'TEXTAREA' ? '\n' : '　') : '') + txt;
            n.dispatchEvent(new Event('input', { bubbles:true })); n.dispatchEvent(new Event('change', { bubbles:true })); noteInsert(n, v); }
          owner.status('入れました。違っていれば手で直してください。');
          setTimeout(function(){ if(st.textContent === '入れました。違っていれば手で直してください。') st.textContent = ''; }, 6000);
        } };
      b.addEventListener('mousedown', function(ev){ ev.preventDefault(); });
      b.addEventListener('click', function(){ if(rec.owner === owner && isRecording()){ stopRec(); return; } startRec(owner); });
    }
    function scan(){
      var roots = []; try{ roots = [].slice.call(document.querySelectorAll(fm.within)); }catch(e){ roots = [document.body]; }
      roots.forEach(function(r){ [].slice.call(r.querySelectorAll('input, textarea')).forEach(attach); });
    }
    scan();
    var t = null;
    if(global.MutationObserver) new MutationObserver(function(){ clearTimeout(t); t = setTimeout(scan, 150); }).observe(document.body, { childList:true, subtree:true });
  }

  /* =====================================================================
     ⑥ 声の会話（2026-11-26：宏史さんの決定）
     ・listen … 1回押せば聞き取りを始め、話の区切り（無音が続いたところ）で自動で止めて文字にする。
                送る前の確認はしない。雑音が入る前提で、最初に周りの音の大きさを測ってから基準を決める。
     ・speak  … 返答を声で読み上げる。声はリレーの /api/tts で作る（会社と声の名前は画面側が渡す）。
     ===================================================================== */
  /* 文字起こしが雑音から作りがちな決まり文句（話していないのに出る文）は捨てる */
  var NOISE_PHRASES = ['ご視聴ありがとうございました','ご清聴ありがとうございました','チャンネル登録','字幕','おやすみなさい','ありがとうございました'];
  function isNoiseText(t){
    var s = String(t || '').replace(/[\s　。、．，！？!?…・「」]/g, '');
    if(s.length < 2) return true;
    /* 2026-12-31：ほかの言葉でも、動画の締めの決まり文句は捨てる */
    if(/thank(s| you)( so much| very much)? for watching|请不吝点赞|谢谢观看|謝謝觀看|obrigad[oa] por assistir|gracias por ver|merci d.avoir regard|sous-titr(es|age)|grazie per (aver guardato|la visione)|sottotitoli|untertitel|спасибо за просмотр|субтитр/i.test(String(t))) return true;
    for(var i = 0; i < NOISE_PHRASES.length; i++){ if(s === NOISE_PHRASES[i].replace(/[\s　。、]/g, '')) return true; }
    /* 2026-11-28：話していないのに「最後までご視聴いただきありがとうございます」が送られ、秘書が会話を終わらせた（宏史さんのラップトップ）。
       動画の締めの決まり文句は、言い回しが少し違っても雑音として捨てる。人がトライサイトに話しかけるときには使わない言葉のため */
    if(/ご視聴|ご清聴|チャンネル登録|高評価/.test(s)) return true;
    /* 2026-11-29（宏史さんのラップトップ・12/2実演の練習中）：話していないのに「ご覧いただきありがとうございます」
       「次の動画でお会いしましょう」が送られ、秘書が自分の発掘結果を取り消した。動画の決まり文句は言い回しが違っても捨てる */
    if(/ご覧いただき(ありがとう|まして)|次の動画|動画でお会い|またお会いしましょう|それではまた|最後までご覧|ご覧くださいましてありがとう|いいね|動画をご覧|お楽しみに/.test(s)) return true;
    return false;
  }
  /* 語のヒントを渡すと、無音や雑音のときにヒントの文そのものが返ることがある。それは人が言った文ではないので捨てる */
  function isPromptEcho(t, pr){
    if(!pr) return false;
    var s = String(t || '').replace(/[\s　。、．，！？!?…・「」]/g, ''), p = String(pr).replace(/[\s　。、．，！？!?…・「」]/g, '');
    if(s.length >= 6 && p.indexOf(s) >= 0) return true;
    return /あずさ[、,\s　]*なぎさ[、,\s　]*つかさ/.test(String(t || '')) && /トライトークの会話/.test(String(t || ''));
  }
  /* 2026-11-30（会議室向けのみ）：同じ短い言い回しが3回以上くり返される文は、雑音を文字にしたときの崩れ方なので捨てる。
     決まり文句を一つずつ登録する方式だけに頼らないための網 */
  function isRepeatText(t){
    var s = String(t || '').replace(/[\s　。、．，！？!?…・「」]/g, '');
    if(s.length < 6) return false;
    for(var n = 1; n <= Math.floor(s.length / 3); n++){
      var u = s.slice(0, n), k = 0, i = 0;
      while(s.slice(i, i + n) === u){ k++; i += n; }
      if(k >= 3 && i >= s.length - n) return true;
    }
    return false;
  }
  var lis = null;   // 会話の聞き取り（同時に1つだけ）
  /* 2026-11-30：画面のどこかを触ったら（クリック・キー）、止まっている音の解析を動かす */
  try{ ['pointerdown','keydown','touchstart'].forEach(function(ev){ global.addEventListener(ev, function(){ try{ if(lis && lis.ctx && lis.ctx.state !== 'running') lis.ctx.resume(); }catch(e){} }, true); }); }catch(e){}
  function stopListen(silent){
    if(!lis) return;
    var L = lis; lis = null;
    try{ cancelAnimationFrame(L.raf); }catch(e){}
    try{ L.ctx.close(); }catch(e){}
    try{ if(L.srec){ L.srec.onend = null; L.srec.abort(); } }catch(e){}
    L.discard = !!silent;
    try{ if(L.mr.state !== 'inactive') L.mr.stop(); }catch(e){}
    try{ L.stream.getTracks().forEach(function(t){ t.stop(); }); }catch(e){}
  }
  function listen(opts){
    opts = opts || {};
    var c = merge(opts), say = opts.status || function(){};
    if(opts.hint) c.sttPrompt = opts.hint;   /* 2026-12-30：語の手がかり。sttPrompt で渡しても merge で落ちて届いていないため、右下のマイク（auto）はこちらで渡す */
    var endMs = opts.endSilenceMs || 1300, waitMs = opts.noSpeechMs || 12000, maxMs = opts.maxMs || 90000;
    if(!global.MediaRecorder || !navigator.mediaDevices || !(global.AudioContext || global.webkitAudioContext)){
      say('この端末は声の会話に未対応です（文字で入力してください）。'); if(opts.onEnd) opts.onEnd('unsupported'); return;
    }
    if(isRecording()) stopRec();
    stopListen(true);
    navigator.mediaDevices.getUserMedia({ audio: { echoCancellation:true, noiseSuppression:true, autoGainControl:true } }).then(function(stream){
      var mime = pickMime(), mr;
      /* 2026-12-25：先に文字にし始める（early）ときは、途中まででも開ける webm で録る（Chromeは mp4 でも録れるようになり、そのままでは mp4 が選ばれる） */
      try{ if(opts.early && MediaRecorder.isTypeSupported('audio/webm;codecs=opus')) mime = 'audio/webm;codecs=opus'; }catch(e){}
      try{ mr = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream); }
      catch(e){ say('録音を開始できません：' + e.message); stream.getTracks().forEach(function(t){ t.stop(); }); if(opts.onEnd) opts.onEnd('error'); return; }
      var AC = global.AudioContext || global.webkitAudioContext, ctx = new AC();
      var src = ctx.createMediaStreamSource(stream), an = ctx.createAnalyser();
      an.fftSize = 1024; src.connect(an);
      var buf = new Float32Array(an.fftSize), chunks = [];
      var L = { mr: mr, stream: stream, ctx: ctx, raf: 0, discard: false, srMode: false, srec: null, srHeard: false, srFinal: false, srLast: 0 };
      lis = L;
      /* 2026-12-25（宏史さん「前から比べると遅い」）：opts.early のとき、黙って0.6秒たった所で、そこまでの声を先に文字にし始める。
         区切りの長さ（endSilenceMs）は変えない。続けて話したら、先の分は捨てて、これまでどおり最後に全部を文字にする（話は途中で切れない）。
         先に頼むのは1回の聞き取りで3回まで・録音1分まで（呼びすぎを防ぐ）。webm で録れるブラウザだけ（途中までの録音をそのまま開けるため） */
      var EARLY_MS = 600, pre = null, preN = 0, preLoud = 0, tVoice = Date.now();
      function preDrop(){ if(pre){ var p = pre; pre = null; try{ p.ac.abort(); }catch(e){} } preLoud = 0; }
      function preStart(){
        if(!opts.early || pre || preN >= 3 || Date.now() - t0 > 60000 || !/webm/.test(mr.mimeType || mime || '') || mr.state !== 'recording') return;
       preN++; var p = pre = { ac: new AbortController(), job: null, wait: true };
        try{ mr.requestData(); }catch(e){ pre = null; }
      }
      function preSend(){   /* 途中までの録音が手元に届いた所で送る */
       if(!pre || !pre.wait) return; pre.wait = false;
        pre.job = sttSend(new Blob(chunks, { type: mr.mimeType || mime }), mr.mimeType || mime, c, pre.ac.signal); pre.job.catch(function(){});
      }
      /* 2026-11-30（宏史さんの指摘「動画から自動で開いたトライトークに話しかけても動かない。F5で開き直すと動く」）：
         Chromeは、画面で一度もクリック・キー操作がない間、音の解析（AudioContext）を止めたままにする。
         動画の再生用ページから自動で切り替わった直後はこの状態で、声の大きさが0のまま＝話していないと判断されて終わっていた。
         音の解析が動いていないときは、Chromeの聞き取りの仕組み（合言葉と同じもの）で「話し始め」と「区切り」を見分け、
         録音はこれまでどおり文字起こしへ送る。画面のどこかを触れば、そこから先は音の解析に戻る */
      try{ if(ctx.state !== 'running' && ctx.resume) ctx.resume(); }catch(e){}
      setTimeout(function(){
        if(lis !== L || ctx.state === 'running') return;
        var SRc = global.SpeechRecognition || global.webkitSpeechRecognition; if(!SRc) return;
        var r; try{ r = new SRc(); }catch(e){ return; }
        r.lang = 'ja-JP'; r.continuous = true; r.interimResults = true;
        r.onspeechstart = function(){ L.srHeard = true; };
        r.onresult = function(ev){
          for(var i = ev.resultIndex; i < ev.results.length; i++){
            var t = String((ev.results[i][0] || {}).transcript || '').trim();
            if(t){ L.srHeard = true; L.srLast = Date.now(); tVoice = L.srLast; preDrop(); }
            if(ev.results[i].isFinal && t) L.srFinal = true;
          }
        };
        r.onerror = function(){};
        r.onend = function(){ if(lis === L){ try{ r.start(); }catch(e){} } };
        L.srec = r; L.srMode = true;
        try{ r.start(); }catch(e){ L.srMode = false; }
      }, 400);
      var t0 = Date.now(), floor = 0, nFloor = 0, thr = 0.02, spoke = false, loudSince = 0, quietSince = 0;
      /* 2026-11-30：会議室向け（opts.room）。12/2全タク役員会で、空調・他の方の声がある部屋でも区切りが来るようにする。
         room を渡さない画面（トライトーク・本体）は従来どおり（下の else 側）で、動きは変わらない。
         ①周りの音は「最初の0.5秒の平均」ではなく、聞いている間ずっと静かな側へ追いかけて測る（押してすぐ話しても基準が上がらない）
         ②区切りは、話している本人の声の大きさを基準にする（本人の声の35%より小さい音は「黙った」と見なす＝離れた所の声・空調は区切りを邪魔しない）
         ③声が合計0.3秒に満たない録音（咳・相づち・物音）は文字にせず捨てる（無音を文字にすると決まり文句が出る、の元を断つ）
         ④一回の聞き取りは最長 room.maxMs（既定30秒）。区切りが来なくても30秒で送る */
      var room = opts.room ? (typeof opts.room === 'object' ? opts.room : {}) : null;
      if(room){ maxMs = room.maxMs || 30000; }
      var rFloor = -1, rFrames = [], peak = 0, loudMs = 0, lastNow = t0, onsetMs = room ? 250 : 180;
      function level(){ an.getFloatTimeDomainData(buf); var s = 0; for(var i = 0; i < buf.length; i++) s += buf[i] * buf[i]; return Math.sqrt(s / buf.length); }
      function tick(){
        if(lis !== L) return;
        var v = level(), now = Date.now(), el = now - t0, dt = Math.min(100, now - lastNow); lastNow = now;
        if(L.srMode && ctx.state !== 'running'){
          /* 音の解析が止まっている間：Chromeの聞き取りの「話し始め」「言い終わり」で区切る（上の 2026-11-30 の注記） */
          if(L.srHeard && !spoke){ spoke = true; }
          if(L.srHeard){ loudMs = Math.max(loudMs, 1000); }
          if(opts.onLevel) opts.onLevel(L.srHeard ? 0.05 : 0, thr, spoke);
          /* 2026-11-30（宏史さんの指摘「『東京の国交省発出の補助金を探して』が『発出』で区切れる」）：
             Chromeの聞き取りは短い息継ぎでも一文を確定させるため、最初の確定で止めると頼みが途中で切れていた。
             確定のあとも、新しい言葉が 1.8秒（endSilenceMs がそれより長ければその長さ）来ないことを確かめてから区切る */
          if(L.srFinal && now - L.srLast > EARLY_MS) preStart();
          if(L.srFinal && now - L.srLast > Math.max(endMs, 1800)){ stopListen(false); return; }
          if(!spoke && el > waitMs){ stopListen(true); if(opts.onEnd) opts.onEnd('nospeech'); return; }
          if(el > maxMs){ stopListen(false); return; }
          L.raf = requestAnimationFrame(tick); return;
        }
        if(room){
          if(el < 500){ if(v > 1e-4) rFrames.push(v); }   // マイクが温まる前の「完全な無音（0）」は周りの音に数えない
          else {
            if(rFloor < 0){   // 最初の0.5秒の静かな側（下から1割）＝言葉の切れ目を基準にする
              var srt = rFrames.slice().sort(function(a, b){ return a - b; });
              rFloor = srt.length ? srt[Math.floor(srt.length * 0.1)] : 0.006;
            }
            if(v > 1e-4){   // 静かな側へは速く追い、うるさい側へはゆっくり追う（話している最中は、黙った瞬間だけ追う）
              if(v < rFloor) rFloor = rFloor * 0.7 + v * 0.3;
              else if(!spoke) rFloor = rFloor * 0.99 + v * 0.01;
              else if(!loudSince) rFloor = rFloor * 0.998 + v * 0.002;
            }
            thr = Math.max(0.015, rFloor * 2.5);
            /* 押してすぐ話し続けた場合：基準が後から下がったときに、最初の0.5秒が声だったと分かれば、話し始めとして数え直す */
            if(!spoke && rFrames.length){
              var per = 500 / rFrames.length, hit = 0;
              for(var j = 0; j < rFrames.length; j++){ if(rFrames[j] > thr) hit += per; }
              if(hit > onsetMs){ spoke = true; loudMs += hit; peak = Math.max(peak, Math.max.apply(null, rFrames)); rFrames = []; }
            }
            var qThr = spoke ? Math.max(thr, peak * 0.35) : thr;
            if(v > qThr){
              if(!loudSince) loudSince = now;
              if(!spoke && now - loudSince > onsetMs){ spoke = true; loudMs += now - loudSince; }   // 話し始めの分も声の長さに数える
              else if(spoke){ loudMs += dt; }
              if(spoke){ peak = Math.max(peak * 0.995, v); }
              quietSince = 0;
            } else { loudSince = 0; if(!quietSince) quietSince = now; }
            if(opts.early && spoke){
              /* 捨てるかどうかは、区切りの線（qThr）より低い線で見る。小さな声の続きも聞き逃さない */
              if(v > thr){ tVoice = now; preLoud += dt; if(preLoud > 60) preDrop(); }
              else { if(!pre) preLoud = 0; if(now - tVoice > EARLY_MS && loudMs >= (room.minSpeechMs || 300)) preStart(); }
            }
          }
        }
        else if(el < 500){ floor += v; nFloor++; thr = Math.max(0.015, (floor / nFloor) * 2.5); }   // 最初の0.5秒で周りの音の大きさを測る
        else if(v > thr){ if(!loudSince) loudSince = now; if(now - loudSince > 180) spoke = true; quietSince = 0; }
        else { loudSince = 0; if(!quietSince) quietSince = now; }
        if(opts.onLevel) opts.onLevel(v, thr, spoke);
        if(spoke && quietSince && now - quietSince > endMs){ stopListen(false); return; }      // 話の区切り
        if(!spoke && el > waitMs){ stopListen(true); if(opts.onEnd) opts.onEnd('nospeech'); return; } // 話し始めがない
        if(el > maxMs){ stopListen(false); return; }
        L.raf = requestAnimationFrame(tick);
      }
      mr.ondataavailable = function(ev){ if(ev.data && ev.data.size) chunks.push(ev.data); if(mr.state !== 'inactive') preSend(); };
      mr.onstop = function(){
        if(L.discard){ preDrop(); return; }
        var ready = pre && pre.job ? pre.job : null, tStop = Date.now();
        if(room && loudMs < (room.minSpeechMs || 300)){ preDrop(); say(''); if(opts.onEnd) opts.onEnd('noise'); return; }   // ③ 声が短すぎる録音は送らない
        var usedMime = mr.mimeType || mime || 'audio/mp4';
        var blob = new Blob(chunks, { type: usedMime });
        transcribe(blob, usedMime, { conf: c, status: say,
          /* 2026-11-30（room のみ）：文字起こしが失敗・空のとき、会話が黙って止まったままにならないよう画面へ知らせる */
          onFail: room ? function(kind){ if(opts.onEnd) opts.onEnd(kind === 'empty' ? 'unheard' : 'error'); } : null,
          onText: function(txt){
          /* 2026-11-30（room のみ）：声はあったのに意味のある文にならなかったときは 'unheard'（聞き取れなかった）として知らせる。
             咳などの短い音は 'noise' のまま（画面はそのまま聞き取りを続ける） */
          if(isNoiseText(txt) || isPromptEcho(txt, c.sttPrompt) || (room && isRepeatText(txt))){ say(''); if(opts.onEnd) opts.onEnd(room ? 'unheard' : 'noise'); return; }
          if(opts.onText) opts.onText(txt, { wait: tStop - tVoice, stt: Date.now() - tStop, early: !!ready });   /* 2つ目＝かかった時間（ミリ秒） */
        }}, ready);
      };
      mr.start();
      say(opts.listeningMessage || 'どうぞ、お話しください。話し終えると自動で送ります。');
      L.raf = requestAnimationFrame(tick);
    }).catch(function(e){
      say(micShirase(e)); if(opts.onEnd) opts.onEnd('error');
    });
  }
  var speaking = null;
  function stopSpeak(){ if(speaking){ try{ speaking.pause(); }catch(e){} speaking = null; } }
  /* v = { vendor:'openai'|'google', voice:'marin', model:'…', instructions:'…' }
     synth … 声を作るだけ（再生しない）。{ blob, route } を返す。route は声を作った経路（openai／vertex／gemini-api）。
             公開用の声を保存する画面は、Googleの声が vertex 以外の経路で作られたものを保存しないこと（2026-11-26）。 */
  /* 2026-12-30（宏史さんの指摘「あずさがあさみになってます」）：声では「あずさ」の名前を言わせない。
     Googleの声は同じ文でも毎回作り直すため、名前の読みが揺れる（ひらがな→「あさ」、カタカナ→「あそこ」、漢字の梓→「あさみ」と聞こえた）。
     読み方を指定する欄も公式の説明に見当たらないので、声にする文からだけ名前を外し、違う名前を名乗らないようにする。画面の文字は変えない。
     名前を名乗るのは、耳で確かめた録音（TriBanso.js のご挨拶）だけ。
     own＝あずさ本人の声か（違うときは「私」ではなく「構想担当」と言う）。opts.raw＝名前を外さない（聞き比べ・録音の画面） */
  function nameOff(text, own){
    var N = '(?:あずさ|アズサ|梓(?![一-龠々]))(?:さん|ちゃん)?', D = '(?:です|でございます|と申します)', me = own ? '私' : '構想担当', t = String(text || '');
    function r(p, f){ t = t.replace(new RegExp(p, 'g'), f); }
    if(!/あずさ|アズサ|梓/.test(t)) return t;
    r('(ナビゲーター|秘書|構想担当)(?:の|、|[\\s　])?' + N, '$1');                               /* ナビゲーターのあずさです → ナビゲーターです */
    r('(はい|こんにちは|こんばんは|おはようございます|もしもし|どうも)[、,]\\s*' + N + D + '(?=[。！!]|$)', '$1');   /* はい、あずさです。 → はい。 */
    if(own){
      r('(^|[。！？!?\\n])[\\s　]*' + N + D + '(?:[。！!]|$)', '$1');                                /* 〜。あずさです。 → 〜。 */
      r('(は[、,]?)' + N + '(?=' + D + ')', '$1秘書');                                             /* 私の名前は、あずさです → …は、秘書です */
      r('(私|わたし)[、,]?[\\s　]*' + N, '$1');                                                  /* 私、あずさが → 私が */
    }
    /* 残り。前が漢字のとき（職員・利用者の姓に続く「あずさ」さん、梓を含む言葉）は別の方の名前なので、そのまま */
    t = t.replace(new RegExp(N, 'g'), function(m, i, all){ return /[一-龠々]/.test(all.charAt(i - 1)) ? m : me; });
    return t.trim() || 'はい。';
  }
  /* 2026-12-30（宏史さんの指摘 11:25「自分の名前が表示されているのに言ってません」）：新しいモデル（gemini-3.8-flash-tts）に、ひらがなの「あずさ」で渡すと正しく読む。
     宏史さんのChromeで声を作って文字起こしに掛け、挨拶・名乗りの文で確かめた。漢字の梓は「あさみ」と読み違えるので、ひらがなに直して渡す。ほかの声・前のモデルでは、これまでどおり名前を外す */
  function namae(text, v){
    var own = !!v && v.voice === 'Sulafat';
    if(own && v.model === 'gemini-3.8-flash-tts') return String(text || '').replace(/アズサ|梓(?![一-龠々])/g, function(m, i, all){ return /[一-龠々]/.test(all.charAt(i - 1)) ? m : 'あずさ'; });
    return nameOff(text, own);
  }
  function synth(text, v, opts){
    opts = opts || {};
    if(!opts.raw) text = namae(text, v);
    var c = merge(opts);
    return fetch(c.relay + (opts.ttsPath || '/api/tts'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'x-trisight-code': tsCode() },
      body: JSON.stringify({ text: String(text || '').replace(/宏史/g, 'ひろし').slice(0, 3800), vendor: v.vendor, voice: v.voice, model: v.model || '', instructions: v.instructions || '', language: 'ja-JP' })
    }).then(function(r){
      if(tsAuthFail(r.status)) throw new Error('認証コードが合いません');
      if(r.status === 404) throw new Error('声の窓口（リレーの /api/tts）がまだ用意されていません');
      if(!r.ok) return r.json().catch(function(){ return {}; }).then(function(d){ throw new Error((d && d.error) || ('HTTP ' + r.status)); });
      var route = r.headers.get('x-tts-route') || '';
      return r.blob().then(function(b){ return { blob: b, route: route }; });
    });
  }
  function speak(text, v, opts){
    stopSpeak();
    var B = global.TriBanso;   /* 2026-12-30：伴走の付いた画面では、帯の「音量」に合わせて鳴らす */
    return synth(text, v, opts).then(function(o){ return B && B.fit ? B.fit(o.blob) : o.blob; }).then(function(blob){
      return new Promise(function(res){
        var url = URL.createObjectURL(blob), a = new Audio(url); if(B && B.tune) B.tune(a);
        speaking = a;
        a.onended = a.onerror = function(){ URL.revokeObjectURL(url); if(speaking === a) speaking = null; res(); };
        a.play().catch(function(){ res(); });
      });
    });
  }

  /* ---- 公開API --------------------------------------------------------- */
  global.TriVoice = {
    init:      init,        // ①② フォーム初期化
    dictation: dictation,   // ③ 汎用の音声入力（画面右下のマイク）
    command:   command,     // ④ 声で操作（画面のボタン・タブ・選び欄・日付）
    fieldMics: fieldMics,   // ⑤ 欄ごとの「話して入力」（2026-10-28）
    _runCommand: function(t){ if(cmd) runCommand(t); },  // 試験用：文字で渡して照らし合わせだけ行う
    stop:      function(){ stopRec(); stopListen(true); stopSpeak(); },  // 録音・聞き取り・読み上げを止める（印刷・クリア前に呼ぶ）
    listen:    listen,      // ⑥ 声の会話：話の区切りで自動で止めて文字にする（2026-11-26）
    stopListen: function(){ stopListen(true); },
    endListen: function(){ if(lis) stopListen(false); },   // 2026-11-30（v2.9）：聞き取りをここで締めて、ここまでの声を文字にして送る（トライトークの「✅ 依頼終了」）
    namae:     namae,       // 声に合わせて「あずさ」の名前を整える（読める声はひらがなで、読めない声は外す）
    nameOff:   nameOff,     // 声にする文から「あずさ」の名前を外す（2026-12-30・読み違い対策）
    speak:     speak,       // ⑥ 声の会話：返答を声で読み上げる（リレーの /api/tts）
    synth:     synth,       // ⑥ 声を作るだけ（保存用）。{ blob, route } を返す（2026-11-26）
    stopSpeak: stopSpeak,
    version:   '2.15'
  };

})(window);
