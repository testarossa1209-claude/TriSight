/* =====================================================================
   TriBanso.js — 声の伴走の共通部品（2026-12-29・宏史さんの決定「すべてのシステムに音声による伴走をつける」）

   あずさが「次に押す所」を、下の帯の文字・光る枠と赤い「→」・声の3つで案内する。
   もとはトライゲイト（TriGate.html 2026-12-16-10）の中にあった伴走。動きはそのまま、どの画面でも使える形に切り出した。

   ■ 分担
     この部品   … 声の順番待ち・読み方の置き換え・帯・光る枠・段の進め方・声の入／切
     各画面     … 案内の順番と言葉だけ（トライゲイトの制度の読み方・申請書の段などは TriGate.html に残してある）

   ■ 使い方（画面の側で書くもの）
       <script src="TriBanso.js"></script>
       TriBanso.setup({ voiceKey:"○○_koe", quiet:false, onAsk:function(){ …「あずさに聞く」を押したとき… } });
       TriBanso.tour([
         { key:"kaisha", when:function(){ return 今この段か; }, el:function(){ return 光らせる所; }, text:"「○○」を押してください。" },
         …
       ]);
     最初に、あずさが名乗ってご挨拶をする（2026-12-29・宏史さんの指示「機能の紹介よりもナビゲーターとして、あずさが自己紹介が最初」）。
     ご挨拶は、あずさの絵を大きく出した「ナビゲーターの画面」で行い（言葉は全部の画面で共通＝下の hello）、終わると閉じて段の案内に入る。
     案内の間は、帯の左にいつもあずさの絵が出ていて、絵を押すとすぐ質問できる（onAsk を渡した画面だけ）。絵は azusa.png。
     そのあと tour は上から順に when を見て、最初に当てはまった段を案内する。画面が進めば、段も自分で進む。
     当てはまる段が無い間は、いまの案内のまま待つ。声は段ごとに最初の1回だけ（戻ってきたときは文字と光る枠だけ）。
     ほかの案内（show・guide・seq・walk・waitTalk）が始まったら、tour は自分で退く。

   ■ 守り
     ・利用者のお名前や病状など、周りに聞かれて困る言葉は声に出さない。帯の文字と声を分けるときは、段に voice を書く
       （voice:"" なら声を出さない。voice を書かなければ text をそのまま読む）。
     ・声を作るのは中継（/api/tts）。認証コードを確かめる前の画面では使わない。
     ・案内の言葉は、画面に実際に出ているボタンの名前で書く。

   部品：TriVoiceEngine.js（声を作る）・TriSecretaries.js（あずさの声の設定）は、声を出すときに初めて読み込む。
   帯の名前（tgBanso 等）と光る枠の名前（tgGlow・tgArrow）は、トライゲイトのときのまま使う。
   ===================================================================== */
(function(){
  "use strict";
  if(window.TriBanso) return;

  var cfg = {
    hello: "こんにちは。ナビゲーターのあずさです。ここからは、あずさがアテンドしていきますので、安心してついてきてくださいね。",   /* 最初のご挨拶（"" なら無し） */
    voiceKey: "tribanso_koe",   /* 声の入・切を端末に覚える名前（"0" が切。初めは入） */
    quiet: false,               /* true なら声を一切出さない（夜の自動処理など） */
    stopButton: null,           /* 帯の外に置いた「読み上げを止める」（声が鳴っている間だけ出す） */
    onVoice: null,              /* 声の入・切が変わったとき（画面の側のスイッチを合わせる） */
    onAsk: null,                /* 「あずさに聞く」を押したとき。無ければボタンを出さない */
    onEnd: null                 /* 帯を閉じる（伴走を終える）とき */
  };

  /* ---------- 声 ---------- */
  function on(){ try{ return localStorage.getItem(cfg.voiceKey) !== "0"; }catch(_){ return true; } }
  function setVoice(v){
    try{ localStorage.setItem(cfg.voiceKey, v ? "1" : "0"); }catch(_){}
    if(!v) stop();
    drawVoice();
    if(cfg.onVoice) cfg.onVoice(!!v);
  }
  function load(src){
    return new Promise(function(ok, ng){
      var s = document.createElement("script"); s.src = src;
      s.onload = ok; s.onerror = function(){ ng(new Error(src + " を読み込めませんでした")); };
      document.head.appendChild(s);
    });
  }
  var ready = null;
  function parts(){
    if(!ready){
      ready = (window.TriVoice ? Promise.resolve() : load("TriVoiceEngine.js?v=2.9"))
        .then(function(){ return window.TriSecretaries ? null : load("TriSecretaries.js"); });
      ready.catch(function(){ ready = null; });
    }
    return ready;
  }
  /* 声は1本の列に並べ、押した順に1つずつ流す（2026-12-16-01「声がかぶる」）。声は並べた時点で作り始め、鳴らすのは前が終わってから。
     止めたときは、鳴っている声を終わったことにして列を空から始め直す（2026-12-16-04「あずさの声が全く出ない」） */
  var qChain = Promise.resolve(), qGen = 0, qWait = 0, qAudio = null, qDone = null;
  function stopBtn(show){ if(cfg.stopButton) cfg.stopButton.style.display = show ? "" : "none"; }
  function stop(){
    qGen++; qWait = 0;
    if(qAudio){ try{ qAudio.pause(); }catch(_){} qAudio = null; }
    if(qDone){ var d = qDone; qDone = null; d(); }
    qChain = Promise.resolve();
    try{ if(window.TriVoice) window.TriVoice.stopSpeak(); }catch(_){}
    stopBtn(false);
  }
  function play(blob, g){
    return new Promise(function(res){
      if(g !== qGen) return res();
      var url = URL.createObjectURL(blob), a = new Audio(url), fin = false;
      /* 少し遅く（声の高さは変えない）。2026-12-16-08「読み上げが早い」→ 2026-12-16-09「もう少しだけ早くてよい」で 0.92 */
      try{ a.playbackRate = 0.92; a.preservesPitch = true; }catch(_){}
      var end = function(){ if(fin) return; fin = true; URL.revokeObjectURL(url); if(qAudio === a) qAudio = null; if(qDone === end) qDone = null; res(); };
      qAudio = a; qDone = end;
      a.onended = a.onerror = end;
      a.play().catch(end);
    });
  }
  /* 声で読み違える言葉を、読み方に置き換えてから声にする（画面の文字はそのまま） */
  /* 名前は、声だけ漢字で読ませる（ひらがなだと「あさ」と読み違えるため・2026-11-29の宏史さんの案） */
  var YOMI = [[/あずさ/g, "梓"], [/申請の素/g, "申請のもと"], [/素情報/g, "もと情報"]];
  function yomi(t){ t = String(t || ""); YOMI.forEach(function(r){ t = t.replace(r[0], r[1]); }); return t; }
  function enqueue(text){
    text = yomi(text);
    var g = qGen;
    qWait++;
    stopBtn(true);
    var made = parts().then(function(){
      var sec = window.TriSecretaries && window.TriSecretaries.SEC && window.TriSecretaries.SEC.azusa;
      if(!window.TriVoice || !window.TriVoice.synth || !sec) return null;
      return window.TriVoice.synth(text, sec.voice);
    });
    made.catch(function(){});
    var mine = qChain.then(function(){ return made; }).then(function(o){ if(o && g === qGen) return play(o.blob, g); });
    function done(){ if(g === qGen){ qWait--; if(qWait <= 0){ qWait = 0; stopBtn(false); } } }
    mine.then(done, done);
    qChain = mine.catch(function(){});
    return mine;
  }
  /* 声が終わったら解ける約束を返す。声が切・読まないときは null */
  function say(text){
    if(cfg.quiet || !on() || !text) return null;
    return enqueue(text).catch(function(){});
  }
  /* 括弧の中身ごと読まない（2026-12-03-08「かっこ内は読まなくてもいい・途中で切れている」） */
  function short(t){
    var s = String(t || "");
    for(var i = 0; i < 3; i++) s = s.replace(/（[^（）]*）|\([^()]*\)|【[^【】]*】|〔[^〔〕]*〕|［[^［］]*］|\[[^\[\]]*\]/g, " ");
    s = s.replace(/[「」『』]/g, " ").replace(/\s+/g, " ").trim();
    return s.length > 60 ? s.slice(0, 60) : s;
  }

  /* ---------- 帯 ---------- */
  var css = document.createElement("style");
  css.textContent =
      ".tgGlow{outline:3px solid #f0a020!important;outline-offset:3px;border-radius:8px;animation:tgGlowA 1.2s ease-in-out infinite}"
    + ".tgArrow{display:inline-block;color:#d62828;font-weight:900;font-size:20px;line-height:1;margin:0 6px 0 0;vertical-align:middle;animation:tgArrowA .9s ease-in-out infinite}"
    + "@keyframes tgArrowA{0%,100%{transform:translateX(0)}50%{transform:translateX(5px)}}"
    + "@keyframes tgGlowA{0%,100%{box-shadow:0 0 0 0 rgba(240,160,32,.55)}50%{box-shadow:0 0 0 8px rgba(240,160,32,0)}}"
    + "#tgBanso{position:fixed;left:50%;bottom:14px;transform:translateX(-50%);z-index:10002;width:min(680px,94vw);box-sizing:border-box;background:#fff;border:2px solid #1f5aa6;border-radius:12px;box-shadow:0 8px 30px rgba(22,33,58,.25);padding:10px 14px;font-size:14px;line-height:1.7;color:var(--ink,#16213a)}"
    + "#tgBanso .who{font-weight:bold;color:#1f5aa6;margin-right:6px}"
    + "#tgBansoSub{font-size:12.5px;color:var(--muted,#5f6b7a)}"
    + "#tgBanso .btns{margin-top:6px;display:flex;flex-wrap:wrap;gap:6px;align-items:center}"
    + "#tgBanso button{font:inherit;font-size:13px;border:1px solid var(--line,#c9d1dc);background:#fff;color:inherit;border-radius:999px;padding:4px 14px;cursor:pointer}"
    + "#tgBanso button.go{background:var(--ink,#16213a);color:#fff;border-color:var(--ink,#16213a);font-weight:bold}"
    /* あずさの絵（帯の左・いつも出ている）と、ナビゲーターの画面 */
    + "#tgBanso{padding-left:132px;min-height:124px}"
    + ".tgKao{background:#e9eef6 url(azusa.png) 60% 0/167% no-repeat;border-radius:50%;border:3px solid #1f5aa6;box-sizing:border-box;display:block}"
    + "#tgBanso #tgBansoKao{position:absolute;left:14px;top:-22px;width:104px;border:0;background:none;padding:0;border-radius:12px;text-align:center;font-size:11.5px;font-weight:bold;color:#1f5aa6;line-height:1.4}"
    + "#tgBansoKao .tgKao{width:104px;height:104px;margin-bottom:4px;box-shadow:0 4px 14px rgba(22,33,58,.25)}"
    + "#tgBansoKao:not(:disabled):hover .tgKao{border-color:#f0a020}#tgBanso #tgBansoKao:disabled{cursor:default}"
    + "#tgNavi{position:fixed;inset:0;z-index:99999;display:flex;align-items:center;justify-content:center;padding:16px;box-sizing:border-box;background:rgba(12,24,48,.72);font-family:inherit}"
    + "#tgNavi>div{background:#fff;color:#16213a;border-radius:18px;width:min(560px,100%);max-height:100%;overflow:auto;box-sizing:border-box;padding:28px 28px 22px;text-align:center;box-shadow:0 26px 60px -20px rgba(0,0,0,.6)}"
    + "#tgNavi .tgKao{width:220px;height:220px;margin:0 auto 12px}"
    + "#tgNavi .nm{font-size:14px;color:#1f5aa6;font-weight:bold}#tgNaviMsg{text-wrap:balance;font-size:18px;line-height:1.8;margin:8px 0 4px}#tgNaviSub{font-size:13px;color:#5f6b7a;min-height:1.6em}"
    + "#tgNavi button{font:inherit;font-size:15px;border:1px solid #c9d1dc;background:#fff;color:#16213a;border-radius:999px;padding:9px 22px;margin:8px 4px 0;cursor:pointer}"
    + "#tgNavi button.go{background:#1f5aa6;border-color:#1f5aa6;color:#fff;font-weight:bold}"
    + "@media (max-width:560px){#tgBanso{padding-left:86px;min-height:92px}#tgBanso #tgBansoKao{left:10px;width:68px}#tgBansoKao .tgKao{width:68px;height:68px}#tgNavi .tgKao{width:150px;height:150px}}"
    + "@media print{#tgNavi{display:none!important}#tgBanso{display:none!important}.tgGlow{outline:none!important;animation:none!important}.tgArrow{display:none!important}}";
  document.head.appendChild(css);
  var bar = document.createElement("div");
  bar.id = "tgBanso"; bar.setAttribute("role", "status"); bar.setAttribute("aria-live", "polite"); bar.style.display = "none";
  bar.innerHTML = '<button type="button" id="tgBansoKao"><span class="tgKao" role="img" aria-label="あずさ"></span><span id="tgBansoKaoT"></span></button><span class="who">あずさ</span><span id="tgBansoMsg"></span><div id="tgBansoSub" style="display:none"></div>'
    + '<div class="btns"><span id="tgBansoNext"></span><button type="button" id="tgBansoStop">読み上げを止める</button>'
    + '<button type="button" id="tgBansoVoice"></button><button type="button" id="tgBansoEnd">閉じる</button></div>';
  (document.body || document.documentElement).appendChild(bar);
  function part(id){ return bar.querySelector("#" + id); }
  var msg = part("tgBansoMsg"), nx = part("tgBansoNext"), sub = part("tgBansoSub"), vb = part("tgBansoVoice"), kao = part("tgBansoKao"), kaoT = part("tgBansoKaoT");
  function drawVoice(){ vb.textContent = on() ? "声を切る" : "声を入れる"; vb.style.display = cfg.quiet ? "none" : "";
    kao.disabled = !cfg.onAsk; kaoT.textContent = cfg.onAsk ? "押すと質問できます" : ""; kao.title = cfg.onAsk ? "あずさに、声で質問します" : ""; }

  var SQ = null, WT = null, RP = null, W = null, T = null;   /* 順に光らせる案内・待ち時間の話・「もう一度読む」・段ごとの読み上げ・tour */
  function askb(){ return '<button type="button" data-bs="again">もう一度読む</button>' + (cfg.onAsk ? '<button type="button" data-bs="ask">あずさに聞く（声で聞けます）</button>' : ""); }
  function note(t){ if(!t) sub.removeAttribute("data-note"); sub.textContent = t || ""; sub.style.display = t ? "" : "none"; }
  function text(t){ msg.textContent = t; bar.style.display = ""; }
  function glow(el){
    [].forEach.call(document.querySelectorAll(".tgGlow"), function(x){ x.classList.remove("tgGlow"); });
    [].forEach.call(document.querySelectorAll(".tgArrow"), function(x){ x.remove(); });
    if(!el) return;
    el.classList.add("tgGlow");
    /* 説明している所の前に赤い「→」（つまみ等の固定の場所は付けない）。表の行・箇条書きの1つは、崩れないよう中の先頭に置く */
    if(el.parentNode && getComputedStyle(el).position !== "fixed"){
      var ar = document.createElement("span"); ar.className = "tgArrow"; ar.textContent = "→"; ar.setAttribute("aria-hidden", "true");
      var inTo = el.tagName === "TR" ? el.querySelector("td,th") : (el.tagName === "LI" ? el : null);
      if(inTo) inTo.insertBefore(ar, inTo.firstChild); else el.parentNode.insertBefore(ar, el);
    }
    if(el.scrollIntoView) el.scrollIntoView({ behavior: "smooth", block: "center" });
  }
  function pickEl(x){ return (typeof x === "function" ? x() : x) || null; }
  function endTour(){ if(T){ clearInterval(T.iv); naviClose(); cutTour(); T = null; } }
  /* 案内どおりに早く押したとき、済んだ段の声が後を引いて次の案内が遅れないよう、tour の声だけが鳴っている（待っている）ときは止める。
     ほかの声（発掘の結果の読み上げなど）が並んでいるときは止めない */
  function cutTour(){ if(T && T.talking && qWait === 1) stop(); if(T) T.talking = null; }

  /* 案内を1つ出す（next＝帯に並べるボタン）。声が終わったら解ける約束を返す（読まないときは null） */
  function show(t, next){
    endTour(); SQ = null; RP = null;
    note(""); text(t); nx.innerHTML = next || "";
    return say(t);
  }
  /* 案内を1つ出し、「もう一度読む」「あずさに聞く」を付け、押す所を光らせる */
  function guide(t, el){
    endTour(); SQ = null; WT = null; RP = function(){ guide(t, el); };
    note(""); text(t); nx.innerHTML = askb();
    var p = say(t);
    if(el) glow(el);
    return p;
  }
  /* 説明している箇所を、声に合わせて順に光らせる（声を切っているときは文の長さで待つ）。list＝[{ el, text }] */
  function seq(list){
    endTour();
    var my = {}; SQ = my; WT = null; RP = function(){ seq(list); };
    (function go(i){
      if(SQ !== my || i >= list.length) return;
      var x = list[i];
      note(""); text(x.text); nx.innerHTML = askb();
      if(x.el) glow(x.el);
      var p = say(x.text);
      if(i + 1 < list.length) Promise.resolve(p).then(function(){ setTimeout(function(){ go(i + 1); }, p ? 700 : Math.max(2500, x.text.length * 120)); });
    })(0);
  }
  /* 段ごとの読み上げ。st＝[{ name, last, subs:[{ el, text }] }]。段の中は声が終わったら自動で次へ、段の終わりで「次へ」を待つ（黙って止まって見えないよう、そう言って「次へ」を光らせる） */
  function walk(st){
    endTour();
    st.forEach(function(x, i){
      if(!x.last) x.subs.push({ el: function(){ return nx.querySelector('[data-bs="wnext"]'); },
        text: "確かめたら、帯の「次へ」を押してください。" + (st[i + 1] && st[i + 1].name ? st[i + 1].name + "へ進みます。" : "") });
    });
    W = { st: st, i: 0 }; SQ = null; WT = null;
    walkStep();
  }
  function walkStep(){
    if(!W) return;
    var w = W, x = W.st[W.i], my = {}; W.tok = my;
    nx.innerHTML = (x.last ? "" : '<button type="button" class="go" data-bs="wnext">次へ（' + (W.i + 1) + "／" + W.st.length + "）</button>") + askb();
    bar.style.display = ""; note("");
    RP = function(){ var keep = W; W = w; walkStep(); if(x.last) W = keep; };
    (function go(k){
      if(w.tok !== my || k >= x.subs.length) return;
      var u = x.subs[k];
      msg.textContent = u.text;
      glow(pickEl(u.el));
      var p = say(u.text);
      if(k + 1 < x.subs.length) Promise.resolve(p).then(function(){ setTimeout(function(){ go(k + 1); }, p ? 400 : Math.max(1800, u.text.length * 110)); });
    })(0);
    if(x.last) W = null;
  }
  /* 待ち時間も黙らない（2026-12-16-09）。下の1行に進み具合と経過の秒数を毎秒出し、今していることを順に話す。
     o＝{ line:今の進み具合の文字を返す, lines:話す文の並び, more:話し終えた後の文, done:終わったか } */
  function waitTalk(o){
    endTour();
    var my = { t0: Date.now() }, ti = 0; WT = my; SQ = null;
    var halt = function(){ if(WT === my) WT = null; clearInterval(tk); };
    var line = function(){ note(o.line() + "（" + Math.round((Date.now() - my.t0) / 1000) + "秒）"); };
    var tk = setInterval(function(){ if(WT !== my || o.done() || Date.now() - my.t0 > 600000){ halt(); return; } line(); }, 1000);
    line();
    (function talk(){
      if(WT !== my || o.done()) return;
      var t = ti < o.lines.length ? o.lines[ti++] : (o.more || "まだ作っています。止まってはいませんので、このままお待ちください。");
      text(t); nx.innerHTML = askb();
      Promise.resolve(say(t)).then(function(){ setTimeout(talk, ti <= o.lines.length ? 6000 : 20000); });
    })();
  }

  /* 開いた時からの伴走。steps＝[{ key, when, el, text, voice }]（使い方は冒頭） */
  function val(x){ return typeof x === "function" ? x() : x; }
  function tour(steps){
    endTour(); SQ = null; WT = null;
    var my = { cur: null, said: {}, talking: null, hi: !!cfg.hello, iv: 0, el: null, unlock: false }; T = my;
    /* 開いただけの画面では、ブラウザが音を止めることがある。止められているときは声を作らず、画面が一度押されてから話す */
    audioOk().then(function(ok){
      if(T !== my) return;
      if(my.hi){
        if(ok || !on() || cfg.quiet){ my.unlock = true; greet(); return; }
        my.wait = true;   /* 音が止められている：ボタンを押していただいてから、声で自己紹介を始める */
        navi.querySelector("#tgNaviGo").textContent = "あずさの案内をはじめる";
        navi.querySelector("#tgNaviSub").textContent = "押すと、あずさが声でお話しします。";
        return;
      }
      if(ok || !on() || cfg.quiet){ my.unlock = true; speak(); return; }
      note("画面のどこかを一度押すと、あずさの声が出ます。");
      var h = function(){
        document.removeEventListener("pointerdown", h, true); document.removeEventListener("keydown", h, true);
        if(T !== my) return;
        note(""); my.unlock = true;
        setTimeout(function(){ if(T === my) speak(); }, 900);   /* 押したボタンで段が進むことがあるので、進んだ後の段を話す */
      };
      document.addEventListener("pointerdown", h, true); document.addEventListener("keydown", h, true);
    });
    /* 自己紹介。声が終わったら（声が切・声が作れないときは、読める長さだけ待って）段の案内へ */
    function greet(){
      var t0 = Date.now(), p = say(cfg.hello); my.talking = p;
      Promise.resolve(p).then(function(){ if(my.talking === p) my.talking = null;
        setTimeout(function(){ if(T === my) begin(); }, Math.max(400, 5000 - (Date.now() - t0))); });
    }
    function begin(){ if(!my.hi) return; cutTour(); my.hi = false; my.unlock = true; naviClose(); look(); }
    if(my.hi){
      bar.style.display = "none"; glow(null);
      naviOpen(function(){
        if(T !== my) return;
        if(my.wait){ my.wait = false; this.textContent = "すぐに始める"; navi.querySelector("#tgNaviSub").textContent = ""; greet(); return; }
        begin();
      }, function(){ end(); });
    }
    function speak(again){
      var s = my.cur; if(!s || !my.unlock) return;
      if(my.said[s.key] && !again) return;
      if(!on() || cfg.quiet) return;
      my.said[s.key] = 1;
      var p = say(s.voice === undefined ? msg.textContent : val(s.voice)); my.talking = p;
      if(p) p.then(function(){ if(my.talking === p) my.talking = null; });
    }
    function look(){
      if(T !== my || my.hi) return;   /* 自己紹介の間は、案内を始めない */
      var s = null;
      for(var i = 0; i < steps.length; i++){ var hit = false; try{ hit = !!steps[i].when(); }catch(_){} if(hit){ s = steps[i]; break; } }
      if(!s) return;
      var t = val(s.text), el = pickEl(s.el);
      if(my.cur !== s){
        cutTour(); my.cur = s; text(t); nx.innerHTML = askb(); glow(el); my.el = el;
        RP = function(){ speak(true); };
        speak();
      }else{
        if(msg.textContent !== t) msg.textContent = t;   /* 会社を切り替えたとき等 */
        if(el !== my.el || (el && !el.classList.contains("tgGlow"))){ glow(el); my.el = el; }   /* 描き直されて光が消えたとき */
      }
    }
    my.iv = setInterval(look, 500);
    look();
  }
  /* ナビゲーターの画面（あずさの自己紹介） */
  var navi = null;
  function naviClose(){ if(navi){ navi.remove(); navi = null; } }
  function naviOpen(go, no){
    naviClose();
    navi = document.createElement("div"); navi.id = "tgNavi"; navi.setAttribute("role", "dialog"); navi.setAttribute("aria-modal", "true"); navi.setAttribute("aria-labelledby", "tgNaviMsg");
    navi.innerHTML = '<div><span class="tgKao" role="img" aria-label="あずさ"></span><div class="nm">ナビゲーター　あずさ</div><div id="tgNaviMsg"></div><div id="tgNaviSub"></div>'
      + '<button type="button" class="go" id="tgNaviGo">すぐに始める</button><button type="button" id="tgNaviNo">案内なしで使う</button></div>';
    navi.querySelector("#tgNaviMsg").textContent = cfg.hello;
    document.body.appendChild(navi);
    navi.querySelector("#tgNaviGo").addEventListener("click", go);
    navi.querySelector("#tgNaviNo").addEventListener("click", no);
    try{ navi.querySelector("#tgNaviGo").focus({ preventScroll: true }); }catch(_){}
  }
  function audioOk(){
    var ua = navigator.userActivation;
    if(ua && ua.hasBeenActive) return Promise.resolve(true);
    return new Promise(function(res){
      var AC = window.AudioContext || window.webkitAudioContext;
      if(!AC) return res(false);
      try{
        var c = new AC();
        setTimeout(function(){ var ok = c.state === "running"; try{ c.close(); }catch(_){} res(ok); }, 300);
      }catch(_){ res(false); }
    });
  }

  /* 帯を閉じる。keepVoice＝次の案内を続けて始めるとき（鳴っている声は最後まで流す） */
  function end(keepVoice){
    endTour(); SQ = null; WT = null; if(W) W.tok = null; W = null;
    if(cfg.onEnd) cfg.onEnd();
    glow(null); bar.style.display = "none"; if(!keepVoice) stop();
  }

  part("tgBansoStop").addEventListener("click", stop);
  part("tgBansoEnd").addEventListener("click", function(){ end(); });
  vb.addEventListener("click", function(){ var v = !on(); setVoice(v); if(v){ if(RP) RP(); else say(msg.textContent); } });
  kao.addEventListener("click", function(){ if(cfg.onAsk) cfg.onAsk(); });
  nx.addEventListener("click", function(ev){
    var k = ev.target && ev.target.getAttribute ? ev.target.getAttribute("data-bs") : "";
    if(k === "wnext" && W){ stop(); W.i++; walkStep(); }
    else if(k === "again"){ stop(); if(RP) RP(); else say(msg.textContent); }
    else if(k === "ask" && cfg.onAsk) cfg.onAsk();
  });

  window.TriBanso = {
    version: "1.0",
    setup: function(o){ for(var k in (o || {})) if(k in cfg) cfg[k] = o[k]; if(cfg.stopButton) cfg.stopButton.addEventListener("click", stop); drawVoice(); },
    /* 声 */
    voiceOn: on, setVoice: setVoice, enqueue: enqueue, say: say, stop: stop, yomi: yomi, short: short, parts: parts,
    /* 案内 */
    show: show, guide: guide, seq: seq, walk: walk, waitTalk: waitTalk, tour: tour, end: end,
    glow: glow, note: note, text: text,
    /* 帯の中の部品（ボタンを足す・文字を書くため） */
    el: { bar: bar, msg: msg, next: nx, sub: sub }
  };
  drawVoice();
})();
