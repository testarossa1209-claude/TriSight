/* =====================================================================
   TriBanso.js — 声の伴走の共通部品（2026-12-29・宏史さんの決定「すべてのシステムに音声による伴走をつける」）

   あずさが「次に押す所」を、上の帯の文字・光る枠と赤い「→」・声の3つで案内する。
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
     ご挨拶は、あずさの絵を大きく出した「ナビゲーターの画面」で行い（言葉は全部の画面で共通＝下の hello）、終わると閉じて段の案内に入る。初めてのときは呼び名を聞き、2回目からは名前でご挨拶をする。
     案内の間は、帯の左にいつもあずさの絵が出ていて、絵を押すとすぐ質問できる（onAsk を渡した画面だけ）。絵・名前・声は担当（tantou）ごとに変わる。この説明で「あずさ」と書いている所は、担当の秘書のこと。
     必要な方だけを案内する画面では TriBanso.tour(steps, { ask:true })。ナビゲーターの画面に「必要」「不必要」のボタンが出て、
     「必要」を押したときだけ案内する（トライサイト・2026-12-29 17:47 の宏史さんの指示）。
     段を画面の状態で決めないとき（使い方をひと回り案内するだけなど）は TriBanso.hello(function(){ TriBanso.walk([…]); })。
     「あずさに聞く」の窓が無い画面は、onAsk に TriBanso.askBox({ rule:"…", context:function(){ return 渡す説明; } }) を渡すと、共通の窓が使える。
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

  /* 担当（2026-12-30 9:04 の宏史さんの指示「トライサイトはあずさ、トライゲイトはなぎさ、トライタイムはつかさ、その他はすべてあずさ。仕事はすべて同じで、ナビゲーターだけ担当を変える」）。
     画面の側は TriBanso.setup({ tantou:"nagisa" }) と書くだけ。名前・絵・声・返事をする秘書が、ここから決まる。文の中の {名} は担当の名前になる。kao＝絵と、顔の写る所の切り方 */
  var TANTOU = {
    azusa:   { name: "あずさ", kao: "url(azusa.png) 60% 0/167%" },
    nagisa:  { name: "なぎさ", kao: "url(nagisa.png) 60% 0/167%" },
    tsukasa: { name: "つかさ", kao: "url(tsukasa.png) 50% 0/104%" }   /* もとの絵で顔が大きく写っているため、拡大しない */
  };
  /* 名乗り（2026-12-31 6:09 の宏史さんの指示「自己紹介は各システム名をいうのではなく、あずさは一本化して、トライサイトシステムメインナビゲーターのあずさでいい。それぞれのシステムナビとすると利用者は混乱する」）。
     あずさは、どの画面でも同じ名乗り。画面の名前は、名乗りの後の紹介（こちらは、〇〇です）で言う。{係} がこの肩書きになる。
     なぎさ・つかさは、2回目からのご挨拶で、受け持つ画面の名前を言う（2026-12-30 9:26 の宏史さんの指示） */
  var KAKARI = { azusa: "トライサイトシステムメインナビゲーター" };
  var GAMEN = { TriGate: "トライゲイト", TriTime: "トライタイム" };
  function nanoriBun(){ return na((KAKARI[cfg.tantou] ? "" : GAMEN[(location.pathname.split("/").pop() || "").replace(/\.html$/, "")] || "") + "{係}の{名}です。"); }
  function na(t){ return String(t || "").replace(/\{係\}/g, KAKARI[cfg.tantou] || "ナビゲーター").replace(/\{名\}/g, TANTOU[cfg.tantou].name).replace(/(の中の)?「ナビはいらない」を押して/g, function(m, x){ return x ? m : "「設定」の中の「ナビはいらない」を押して"; }); }   /* ボタンは「設定」の中（2026-12-30） */

  var cfg = {
    tantou: "azusa",            /* 案内の担当：azusa／nagisa／tsukasa */
    hello: "こんにちは。{係}の{名}です。ここからは、{名}がアテンドしていきますので、安心してついてきてくださいね。",   /* 最初のご挨拶（"" なら無し） */
    who: null,                  /* 使う人が分かる画面だけ：{ id, name } を返す（呼び名を人ごとに分ける） */
    busy: null,                 /* true を返す間は案内の声を出さない（ご本人があずさと話している最中など） */
    voiceKey: "tribanso_koe",   /* 声の入・切を端末に覚える名前（"0" が切。初めは入） */
    quiet: false,               /* true なら声を一切出さない（夜の自動処理など） */
    stopButton: null,           /* 帯の外に置いた「読み上げを止める」（声が鳴っている間だけ出す） */
    onVoice: null,              /* 声の入・切が変わったとき（画面の側のスイッチを合わせる） */
    onAsk: null,                /* 「あずさに聞く」を押したとき。無ければボタンを出さない */
    nanori: "",                 /* 挨拶が済んで画面が変わったとき、最初の案内の前に言う名乗り（「こちらは、（目的の分かるシステム名）、〇〇です。それでは、〜に参りましょう。」。システム名は 2026-12-30 9:30 の宏史さんの指示） */
    henji: null,                /* ご挨拶に返事の窓を出す画面だけ：{ namae:画面の名前, honrai:本題, hajime:「〇〇を始めましょう。」, hoka:{ 名:[画面の名前, ファイル, 受け持ち] } } */
    machi: 30000,               /* 段の説明が終わってから、操作が無いまま何ミリ秒たったら、あずさから声をかけるか（0 なら声をかけない） */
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
      ready = (window.TriVoice ? Promise.resolve() : load("TriVoiceEngine.js?v=2.16"))
        .then(function(){ return window.TriSecretaries ? null : load("TriSecretaries.js?v=1.9"); });
      ready.catch(function(){ ready = null; });
    }
    return ready;
  }
  /* ---------- 音量（2026-12-30・宏史さんの指示「様々な人が利用するのでボリュームボタンは必須」） ----------
     0〜100 を端末に覚える。同じ端末なら、伴走の付いた画面すべてで同じ音量になる。初めは 50。
     耳の感じ方に合わせ、つまみの値を2乗して鳴らす（50 は元の音の4分の1の強さ。100 で元の音のまま） */
  var VK = "trisight_koe_onryo", live = [];
  function volume(){ var v = NaN; try{ v = parseInt(localStorage.getItem(VK), 10); }catch(_){} if(isNaN(v)) v = memVol; return Math.min(100, Math.max(0, v)); }
  var memVol = 50;
  function gain(){ var v = volume() / 100; return v * v; }
  /* iPhone・iPad は、画面の側から音量を変えられない（音量の値を受け付けない）。そのときは声のデータそのものを小さくする */
  var canVol = (function(){ try{ var a = new Audio(); a.volume = 0.5; return a.volume === 0.5; }catch(_){ return true; } })();
  /* 鳴らす音に今の音量を付ける。鳴っている途中でつまみを動かしたときも、すぐ変わる */
  function tune(a){
    live = live.filter(function(x){ return !x.ended && !x.paused; }); live.push(a);
    try{ a.volume = gain(); }catch(_){}
    return a;
  }
  function fit(blob){
    var g = gain();
    if(canVol || g >= 1 || !blob || !blob.arrayBuffer) return Promise.resolve(blob);
    return blob.arrayBuffer().then(function(buf){
      var d = new DataView(buf), n = d.byteLength, i = 12;
      if(n < 44 || d.getUint32(0) !== 0x52494646) return blob;   /* WAV でなければそのまま */
      while(i + 8 <= n && d.getUint32(i) !== 0x64617461) i += 8 + d.getUint32(i + 4, true) + (d.getUint32(i + 4, true) % 2);
      for(i += 8; i + 1 < n; i += 2) d.setInt16(i, Math.round(d.getInt16(i, true) * g), true);
      return new Blob([buf], { type: "audio/wav" });
    }).catch(function(){ return blob; });
  }
  function setVolume(v){
    memVol = Math.min(100, Math.max(0, Math.round(v)));
    try{ localStorage.setItem(VK, String(memVol)); }catch(_){}
    live.forEach(function(a){ try{ a.volume = gain(); }catch(_){} });
    drawVol();
  }
  function volHtml(){
    return '<span class="tgVol" role="group" aria-label="声の音量">音量 <button type="button" data-vol="-10" aria-label="声を小さくする">－</button>'
      + '<input type="range" min="0" max="100" step="5" aria-label="声の音量"><button type="button" data-vol="10" aria-label="声を大きくする">＋</button><b></b></span>';
  }
  function drawVol(){
    var v = volume();
    [].forEach.call(document.querySelectorAll(".tgVol"), function(w){
      w.style.display = cfg.quiet ? "none" : "";
      w.querySelector("input").value = v; w.querySelector("b").textContent = v ? String(v) : "音なし";
      w.querySelector('[data-vol="-10"]').disabled = v <= 0; w.querySelector('[data-vol="10"]').disabled = v >= 100;
    });
  }
  function wireVol(box){
    var w = box.querySelector(".tgVol");
    w.addEventListener("click", function(ev){ var k = ev.target.getAttribute && ev.target.getAttribute("data-vol"); if(k) setVolume(volume() + Number(k)); });
    w.querySelector("input").addEventListener("input", function(){ setVolume(Number(this.value)); });
    drawVol();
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
  function play(blob0, g, hayasa, miru){   /* hayasa＝相手の声ごとの速さ（koe.rate）。miru＝窓が隠れている間は鳴らさない */
    return fit(blob0).then(function(blob){ return miru ? deru().then(function(){ return blob; }) : blob; }).then(function(blob){ return new Promise(function(res){
      if(g !== qGen) return res();
      var url = URL.createObjectURL(blob), a = new Audio(url), fin = false;
      /* 少し遅く（声の高さは変えない）。2026-12-16-08「読み上げが早い」→ 2026-12-16-09「もう少しだけ早くてよい」で 0.92 */
      try{ a.playbackRate = hayasa || 0.92; a.preservesPitch = true; }catch(_){}
      tune(a);
      /* dame＝鳴らせなかった。止めた時・最後まで鳴った時は付けない */
      var end = function(dame){ if(fin) return; fin = true; URL.revokeObjectURL(url); if(qAudio === a) qAudio = null; if(qDone === owaru) qDone = null; res(dame === true ? { dame: "oto" } : undefined); };
      var owaru = function(){ end(); }, nido = false;
      /* 鳴らせなかったら、1回だけやり直す。iPhone・iPad では、押した時に開けておいた再生器（AU）で鳴らす（2026-12-31） */
      var yarinaosu = function(){
        if(fin || g !== qGen) return end();
        if(nido) return end(true);
        nido = true;
        setTimeout(function(){
          if(fin || g !== qGen) return end();
          if(AU){ a.onended = a.onerror = null; a = AU; a.src = url; try{ a.playbackRate = hayasa || 0.92; a.preservesPitch = true; }catch(_){} tune(a); a.__miru = !!miru; a.__tomari = false; qAudio = a; a.onended = owaru; a.onerror = yarinaosu; }
          a.play().catch(yarinaosu);
        }, 300);
      };
      a.__miru = !!miru; a.__tomari = false; qAudio = a; qDone = owaru;
      a.onended = owaru; a.onerror = yarinaosu;
      a.play().catch(yarinaosu);
    }); });
  }
  /* iPhone・iPad は、押した瞬間に一度鳴らした再生器でないと、後から音を出せないことがある（TriTimeVoice.html と同じ手当て）。最初に押された時に、無音を鳴らして1つ開けておく */
  var AU = null;
  if(!canVol) document.addEventListener("click", function aku(){
    if(AU || qAudio || !on()) return;   /* 声を切ってある時は鳴らさない（聞いている音楽を止めないため・2027-01-02） */
    try{ var a = new Audio("data:audio/wav;base64,UklGRiYAAABXQVZFZm10IBAAAAABAAEAQB8AAIA+AAACABAAZGF0YQIAAAAAAA=="); a.play().then(function(){ AU = a; document.removeEventListener("click", aku, true); }, function(){}); }catch(_){}
  }, true);
  /* 声で読み違える言葉を、読み方に置き換えてから声にする（画面の文字はそのまま） */
  /* 「あずさ」の名前は、声を作る側（TriVoiceEngine.js の namae）で整える。読み違える声のときだけ、名前を外す（2026-12-30） */
  var YOMI = [[/申請の素/g, "申請のもと"], [/素情報/g, "もと情報"]];
  function yomi(t){ t = String(t || ""); YOMI.forEach(function(r){ t = t.replace(r[0], r[1]); }); return t; }
  /* ご挨拶は、宏史さんが耳で確かめて選んだ録音を鳴らす（作り直さないので、名前の読みが揺れない・2026-12-30）。
     録音は TriVoiceSample.html の「あずさのご挨拶の声を選ぶ」で作る。ファイルがまだ無い間と、ご挨拶の言葉を変えたときは、名前を外した声になる */
  var ROKUON = {};
  ROKUON[nanoriBun()] = "azusa_nanori.wav";   /* あずさの録音。ほかの担当は、ご挨拶の言葉が違うので当たらず、声を作る */
  function rokuon(text){
    var f = ROKUON[na(text)]; if(!f) return Promise.resolve(null);
    return fetch(f, { cache: "no-cache" }).then(function(r){ return r.ok ? r.blob() : null; }).then(function(b){ return b && b.size > 44 ? { blob: b } : null; }).catch(function(){ return null; });
  }
  /* 決まった言葉の声を、この端末に置いておき、次からはすぐ鳴らす（2026-12-31 8:10・8:15 の宏史さんの指示「挨拶を始めるのをもう少し早く」「ボタンを押した後の反応が鈍い」。声が出来るまで4〜8秒待っていた）。
     置くのは画面に書いてある決まった言葉だけ（AIの答えやご本人の言葉は置かない）。置く所はこの端末の中だけ。
     担当の名前が入る言葉は、読み違えた声が残り続けないよう、鳴らすたびに裏で作り直して入れ替える */
  var OKU_MAX = 120;
  function okiba(moto, koe){ return window.caches ? caches.open("tribanso-koe").then(function(c){ return { c: c, k: "koe/" + encodeURIComponent((koe ? koe.voice + (koe.iro || "") : cfg.tantou) + "|" + voc(moto)) }; }) : Promise.resolve(null); }
  function oite(moto, koe){ return Promise.all([okiba(moto, koe).catch(function(){ return null; }), tsukuru(moto, koe ? { koe: koe } : undefined)]).then(function(a){
    var p = a[0], x = a[1]; if(!p || !x || !x.blob || x.blob.size <= 44) return x;
    return p.c.put(p.k, new Response(x.blob)).then(function(){ return p.c.keys(); }).then(function(l){ return Promise.all(l.slice(0, Math.max(0, l.length - OKU_MAX)).map(function(r){ return p.c.delete(r); })); }).then(function(){ return x; }, function(){ return x; });
  }); }
  function okiAru(moto, koe){ return okiba(moto, koe).then(function(p){ return p ? p.c.match(p.k) : null; }).then(function(r){ return r ? r.blob() : null; }).then(function(b){ return b ? { blob: b } : null; }).catch(function(){ return null; }); }
  function okiKoe(moto, koe){
    return rokuon(moto).then(function(r){ return r || okiAru(moto, koe).then(function(x){
      if(!x) return oite(moto, koe);
      if(na(moto).indexOf(TANTOU[cfg.tantou].name) >= 0) setTimeout(function(){ oite(moto, koe).catch(function(){}); }, 6000);
      return x;
    }); });
  }
  /* 挨拶（ほかの時間帯も）と受け止めの「はい、わかりました。」を、まだ無ければ作って置く */
  function okuAisatsu(){ [HAI, HAI_KOE, "おはようございます{呼}。", "こんにちは{呼}。", "こんばんは{呼}。"].forEach(function(t){ okiAru(t).then(function(x){ return x || oite(t); }).catch(function(){}); }); }
  /* ボタンを押したら、答えを考えている間に、まず受け止める */
  /* 2027-01-01（宏史さんの指摘 17:22「『はい』の一言ですが、もうすこし『はい、わかりました。』とか『聞き取りました。』などを言ってほしい」）：文字で送った時と、声で話した時で言い分ける */
  var HAI = "はい、わかりました。", HAI_KOE = "はい、聞き取りました。";
  function hai(koe, kikitori){ return say(kikitori === true ? HAI_KOE : HAI, koe ? { oku: true, koe: koe } : { oku: true }); }
  /* 声を作る（鳴らさない）。raw＝あずさの名前を外さない。oku＝端末に置いた声を使う */
  function tsukuru(moto, o){
    if(o && o.oku) return okiKoe(moto, o.koe);
    moto = na(moto);
    /* 呼び名を入れて読む文は、ご本人の呼び名があずさの名前と同じ字でも外さない（raw）。
       そのため、文の中のあずさの名乗りは、呼び名を入れる前に整えておく（2026-12-30：ご挨拶に名乗りが入ったため） */
    var koe = o && o.koe, raw = !!(o && o.raw), yobu = /\{呼\}/.test(moto);
    return rokuon(moto).then(function(o){ return o || parts().then(function(){
      var sec = window.TriSecretaries && window.TriSecretaries.SEC && window.TriSecretaries.SEC[cfg.tantou];
      if(!window.TriVoice || !window.TriVoice.synth || !sec) return null;
      var bun = moto, voice = koe || sec.voice;
      /* 「あずさ」の名前は、名乗りの一文だけで言う。ほかの文では「私」と言い、読み違いを減らす（2026-12-31 8:11 の宏史さんの指摘「あずさをあさはと言ってます」） */
      if(!koe && cfg.tantou === "azusa" && !raw && moto !== nanoriBun() && window.TriVoice.nameOff) bun = window.TriVoice.nameOff(bun, true);
      if(yobu && !raw){ if(window.TriVoice && window.TriVoice.namae) bun = window.TriVoice.namae(bun, voice); raw = true; }
      var text = yomi(voc(bun));
      return window.TriVoice.synth(text, voice, raw ? { raw: true } : undefined);
    }); });
  }
  /* 次に話す文の声を、前の話の間に作っておく（2026-12-30 6:54 の宏史さんの指摘「挨拶と説明の間が空きすぎ」）。使うのは1回だけ。作れていなければ、その場で作る */
  var mae = {};
  function sakini(t, kotei){   /* kotei＝決まった言葉（端末にも置く） */
    if(cfg.quiet || !on() || !t || mae[t]) return;
    mae[t] = okiAru(t).then(function(x){ return x || (kotei ? oite(t) : tsukuru(t)); }).catch(function(){ return null; });
  }
  function enqueue(text, o){
    var g = qGen, hayasa = o && (o.koe && o.koe.rate || o.hayasa), m = !(o && (o.koe || o.raw)) && mae[text] || null;
    if(m) delete mae[text];
    qWait++;
    stopBtn(true);
    var made = m ? m.then(function(x){ return x || tsukuru(text, o); }) : tsukuru(text, o);
    made.catch(function(){});
    /* 声を作れなかったら、1回だけ作り直す（2026-12-31 13:11 の宏史さんの指摘「飛ばす説明があったり」）。それでも作れなければ、これまでどおり誤りとして返す。
       鳴らせなかったときは { dame: "oto" } を返す。o.tomaru＝だめだった時に、後ろに並んでいる声も止める */
    function dame(){ if(g === qGen && o && o.tomaru) stop(); }
    var mine = qChain.then(function(){ return made; }).catch(function(e){
      if(g !== qGen || /認証コード/.test(e && e.message)) throw e;
      return new Promise(function(r){ setTimeout(r, 800); }).then(function(){ return g === qGen ? tsukuru(text, o) : null; });
    }).then(function(x){ if(g !== qGen) return; return x && x.blob ? play(x.blob, g, hayasa, o && o.miru) : { dame: "koe" }; })
      .then(function(k){ if(k && k.dame) dame(); return k; }, function(e){ dame(); throw e; });
    function done(){ if(g === qGen){ qWait--; if(qWait <= 0){ qWait = 0; stopBtn(false); } } }
    mine.then(done, done);
    qChain = mine.catch(function(){});
    return mine;
  }
  /* 声が終わったら解ける約束を返す。やり直しても声が出なかったときは { dame:"koe"（作れない）／"oto"（鳴らせない） } を渡す。声が切・読まないときは null */
  /* 2026-12-31 22:11 の宏史さんの指摘「トライタイムの画面がでていない上に〜つかさが話まくってますよ。ちょっと怖いわ」：
     案内の声は、窓が隠れている間（最小化・別のタブ・ほかの窓の下）は止め、出てきたら続きから話す。
     enqueue で直接頼む知らせ（トライゲイトの「発掘が終わりました」など、離れて待つ方に知らせる声）は、隠れていても話す */
  function deru(){ return !document.hidden ? Promise.resolve() : new Promise(function(r){ document.addEventListener("visibilitychange", function f(){ if(document.hidden) return; document.removeEventListener("visibilitychange", f); r(); }); }); }
  document.addEventListener("visibilitychange", function(){
    var a = qAudio; if(!a || !a.__miru) return;
    if(document.hidden){ a.__tomari = true; try{ a.pause(); }catch(_){} return; }
    if(a.__tomari){ a.__tomari = false; tune(a); a.play().catch(function(){ if(a.onerror) a.onerror(); }); }
  });
  function say(text, o){   /* o.koe＝案内の担当とは別の声で話すとき（起案作成窓の相手・2026-12-31） */
    if(cfg.quiet || !on() || !text || (cfg.busy && cfg.busy())) return null;
    o = Object.assign({}, o, { miru: true });
    /* o.wake＝長い答えは、初めの一文だけ先に声にして、残りを作る間に話し始める（2026-12-31 8:15） */
    if(o && o.wake){ var l = wakeru(text); if(l.length > 1) return minna([enqueue(l[0], o).catch(damekoe), enqueue(l[1], o).catch(damekoe)]); }
    return enqueue(text, o).catch(damekoe);
  }
  /* 続けて並べた声が全部終わったら解ける。1つでも出なかったら { dame:… } */
  function minna(l){ return Promise.all(l).then(function(r){ return r.filter(function(x){ return x && x.dame; })[0]; }); }
  /* 帯の案内で声が出なかった時（2026-12-31 21:10 の宏史さんの指摘「最初の挨拶が終わった次のアナウンスが飛ぶんですよ」）：黙って次へ進まず、止まって、押すのを待つ */
  var TOMARI = null;
  function tomaru(mou, tsugi){
    TOMARI = { mou: mou, tsugi: tsugi }; note("声が出ませんでした。「もう一度聞く」を押すか、上の文を読んで「次へ進む」を押してください。");
    nx.innerHTML = '<button type="button" data-bs="tmou">もう一度聞く</button><button type="button" class="go" data-bs="ttsugi">次へ進む</button>';
  }
  function damekoe(){ return { dame: "koe" }; }   /* 声を作れなかった、と呼んだ側に知らせる */
  function wakeru(t){
    t = String(t); if(t.length < 26) return [t];
    var l = t.match(/[^。！？!?]+[。！？!?]*/g) || [t], a = "";
    while(l.length && a.length < 8) a += l.shift();
    return l.join("").trim() ? [a, l.join("")] : [t];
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
    /* 2026-12-30（宏史さんの指摘 13:21・13:25）：帯は画面のいちばん上に横長で置き、画面のほうを帯の分だけ下げる（帯で画面を隠さない）。
       左に絵、真ん中に案内と会話、右に「次へ」などその時に押すものと「設定」「音量」だけ。ほかのボタンは「設定」の中 */
    + "#tgBanso{position:fixed;left:0;right:0;top:0;z-index:10002;box-sizing:border-box;background:#fff;border-bottom:2px solid #1f5aa6;box-shadow:0 4px 16px rgba(22,33,58,.18);padding:8px 16px;font-size:16px;line-height:1.6;color:#16213a;text-align:left;display:flex;gap:14px;align-items:flex-start;font-family:'Noto Sans JP','Hiragino Sans','Yu Gothic UI',Meiryo,sans-serif}"
    + "#tgBanso .tgMid{flex:1;min-width:0;max-width:1100px;align-self:center}#tgBansoLine{max-height:5em;overflow:auto}"
    + "#tgBanso .tgSide{position:relative;flex:0 0 auto;display:flex;flex-wrap:wrap;gap:6px;align-items:center;justify-content:flex-end;max-width:46%;padding-top:18px}"
    + "#tgBansoNext{display:contents}"
    + "#tgBanso .who{font-weight:bold;color:#1f5aa6;margin-right:8px}"
    + "#tgBansoSub{font-size:13.5px;color:#5f6b7a}"
    + "#tgBanso button{font:inherit;font-size:14px;border:1px solid #c9d1dc;background:#fff;color:#16213a;border-radius:999px;padding:6px 16px;cursor:pointer}"
    + "#tgBanso button.go{background:#16213a;color:#fff;border-color:#16213a;font-weight:bold}"
    + ".tgPop{position:absolute;right:0;top:calc(100% + 8px);z-index:2;background:#fff;border:1px solid #1f5aa6;border-radius:12px;box-shadow:0 12px 30px rgba(22,33,58,.28);padding:10px;min-width:210px}.tgPop[hidden]{display:none}"
    + "#tgBanso #tgSetBox button{display:block;width:100%;text-align:left;border:0;border-radius:8px;padding:10px 12px;font-size:15px}#tgBanso #tgSetBox button:hover{background:#eef4fc}#tgBanso #tgSetBox #tgBansoEnd{border-top:1px solid #dfe5ec;border-radius:0 0 8px 8px;color:#b42318}"
    + ".tgVol{display:inline-flex;align-items:center;gap:4px;font-size:13px;color:#16213a;white-space:nowrap}.tgVol input{width:110px;margin:0;accent-color:#1f5aa6}.tgVol b{min-width:3em;text-align:left;color:#1f5aa6}"
    + "#tgBanso .tgVol button,#tgNavi .tgVol button{font-size:17px;font-weight:bold;line-height:1;width:34px;height:34px;padding:0;margin:0;border-radius:50%}.tgVol button:disabled{opacity:.4;cursor:default}"
    + "#tgNavi .mid{font-size:14px}#tgNavi .toi{font-size:18px;font-weight:bold;color:#1f5aa6;margin:4px 0}#tgNavi label{display:block;max-width:340px;margin:4px 0 0;text-align:left;font-size:13px;color:#5f6b7a}#tgNavi label input{display:block;width:100%;box-sizing:border-box;font:inherit;font-size:17px;padding:8px 10px;border:1px solid #c9d1dc;border-radius:8px;color:#16213a;background:#fff}"
    + "#tgNavi .mt{font-size:12.5px;color:#5f6b7a;margin-top:4px}#tgNavi button.mini{font-size:13px;padding:5px 14px;color:#1f5aa6}"
    + "#tgHenji{margin:6px 0 0;max-width:640px}#tgHenji .gyo{display:flex;gap:6px;margin-top:4px}#tgHjT{flex:1;min-width:0;font:inherit;font-size:16px;padding:9px 12px;border:1px solid #afb8c1;border-radius:10px;background:#fff;color:#16213a}#tgNavi #tgHjS{margin:0;padding:8px 18px}#tgHjL{display:block;width:max-content;max-width:100%;box-sizing:border-box;margin:4px 0 8px;padding:9px 22px;border-radius:999px;background:#1f7a4a;color:#fff;font-weight:bold;text-decoration:none}"
    + "#tgNavi .tgVol{margin:4px 0 0}#tgNavi .tgVol+.ft{display:none}#tgNavi .tgVol{margin-right:12px}"
    + "#tgNavi .mid{display:flex;flex-wrap:wrap;gap:4px 8px;align-items:center}#tgNavi .mid #tgHenji{order:-1;flex:1 1 560px;min-width:0;max-width:760px;margin:0}#tgNavi .mid button.mini{margin:0}"
    /* あずさの絵（帯の左・いつも出ている）と、ナビゲーターの画面 */
    + ".tgKao{background:#e9eef6 var(--tgKaoE) no-repeat;border-radius:50%;border:3px solid #1f5aa6;box-sizing:border-box;display:block}"
    + "#tgBanso #tgBansoKao{flex:0 0 auto;width:84px;border:0;background:none;padding:0;border-radius:12px;text-align:center;font-size:11px;font-weight:bold;color:#1f5aa6;line-height:1.3}"
    + "#tgBansoKao .tgKao{width:72px;height:72px;margin:0 auto 2px}"
    + "#tgBansoKao:not(:disabled):hover .tgKao{border-color:#f0a020}#tgBanso #tgBansoKao:disabled{cursor:default}"
    + "#tgNavi{position:fixed;left:0;right:0;top:0;z-index:99999;font-family:'Noto Sans JP','Hiragino Sans','Yu Gothic UI',Meiryo,sans-serif}"
    + "#tgNavi>div{position:relative;background:#fff;color:#16213a;border-bottom:2px solid #1f5aa6;width:100%;max-height:60vh;overflow:auto;box-sizing:border-box;padding:12px 20px 12px 164px;min-height:152px;text-align:left;box-shadow:0 4px 16px rgba(22,33,58,.18)}"
    + "#tgNavi .tgKao{position:absolute;left:20px;top:12px;width:126px;height:126px}"
    + "#tgNavi .nm{font-size:14px;color:#1f5aa6;font-weight:bold}#tgNaviMsg{font-size:18px;line-height:1.6;margin:2px 0 4px;max-width:1100px}#tgNaviSub{font-size:13px;color:#5f6b7a}#tgNaviSub:empty{display:none}"
    + "#tgNavi button{font:inherit;font-size:15px;border:1px solid #c9d1dc;background:#fff;color:#16213a;border-radius:999px;padding:7px 20px;margin:6px 6px 0 0;cursor:pointer}"
    + "#tgNavi button.go{background:#1f5aa6;border-color:#1f5aa6;color:#fff;font-weight:bold}"
    /* 共通の「あずさに聞く」の窓 */
    + "#tgKiku{position:fixed;left:16px;right:16px;bottom:14px;z-index:10003;box-sizing:border-box;background:#fff;color:#16213a;border:1px solid #1f5aa6;border-radius:12px;font-size:15px;line-height:1.6;overflow:hidden}"
    + "#tgKiku .hd{display:flex;align-items:center;justify-content:space-between;padding:4px 12px;background:#eef4fc;font-weight:bold}#tgKikuLog{overflow:auto;padding:4px 12px}"
    + "#tgBanso #tgKiku,#tgBanso #tgAzBox{position:static;width:auto;max-width:none;margin-top:6px;border:1px solid #c9d6ea;border-radius:10px;box-shadow:none;font-size:15px}#tgBanso #tgAzBox .ft,#tgBanso #tgKiku .ft{padding:6px 12px}#tgBanso #tgAzBox .hd{padding:4px 12px}#tgBanso .hd button{padding:4px 16px!important;min-height:34px!important;font-size:14px!important}#tgBanso #tgKiku .hd,#tgBanso #tgAzBox .hd{padding:2px 12px;font-size:13px}#tgBanso #tgAzBox .hd+div+.ft{display:inline-flex;vertical-align:middle;border:0}#tgBanso #tgAzBox .ft+.ft{display:inline-flex;vertical-align:middle;border:0;width:calc(100% - 280px);box-sizing:border-box}"
    + "@media (max-width:900px){#tgBanso #tgAzBox .ft+.ft{width:100%}}"
    + "html.tgUe{scroll-padding-top:calc(var(--tgH,0px) + 12px)}html.tgUe #zeusBar,html.tgUe #tgSugu,html.tgUe #tgSch,html.tgUe #tgMoto,html.tgUe #tgYz,html.tgUe #tgNight,html.tgUe .ssPanel,html.tgUe .gkPanel,html.tgUe .kb-map-modal,html.tgUe body>.bar{top:var(--tgH,0px)!important}"
    + "#tgKikuLog p{margin:6px 0}#tgKikuLog b{color:#1f5aa6;margin-right:6px}#tgKikuSt{min-height:1.6em;padding:0 14px;font-size:12.5px;color:#5f6b7a}"
    + "#tgKiku .ft{display:flex;gap:6px;padding:8px 14px 12px}#tgKiku input{flex:1;min-width:0;font:inherit;font-size:16px;padding:7px 10px;border:1px solid #c9d1dc;border-radius:8px;background:#fff;color:#16213a}"
    + "#tgKiku button{font:inherit;border:1px solid #c9d1dc;background:#fff;color:#16213a;border-radius:8px;padding:6px 12px;cursor:pointer}"
    /* 2026-12-31（宏史さんの指摘 17:28「3分の1くらい、あずさの帯が出ています」）：ご挨拶の帯を詰める。名前と挨拶を続けて書き、返事の欄に「声で答える」まで、その下の1段に残りのボタンと音量を全部並べる */
    + "#tgNavi>div{display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;padding:8px 16px 8px 112px;min-height:112px}#tgNavi .tgKao{left:16px;top:8px;width:80px;height:80px}"
    + "#tgNavi .nm{position:absolute;left:0;top:90px;width:112px;text-align:center;font-size:10px;white-space:nowrap}#tgNaviMsg{flex:1 1 100%;font-size:16px;line-height:1.5;margin:0}#tgNaviSub{flex:1 1 100%}"
    + "#tgNavi .kikoe{order:6;flex:1 1 100%;font-size:12.5px;line-height:1.4;color:#5f6b7a}#tgNaviMsg{order:-2}#tgNaviSub{order:5}#tgNavi .mid{display:contents}#tgNavi .mid #tgHenji{order:-1;flex:1 1 100%;max-width:none;display:flex;flex-wrap:wrap;gap:4px 8px;align-items:center}#tgHenji .mt{flex:1 1 100%;margin:0}#tgHenji .mt:empty{display:none}#tgHenji .gyo{flex:1 1 260px;margin:0;max-width:620px}#tgHenji .gyo+button{flex:none}"
    + "#tgNavi .mid label{flex:0 1 300px;margin:0}#tgNavi .mt,#tgNavi .toi{flex:1 1 100%;margin:0}#tgNavi button,#tgNavi .tgVol{margin:0}#tgNavi button{font-size:14px;padding:5px 16px}#tgNavi #tgHjS{padding:6px 16px}#tgHjT{padding:6px 12px}"
    + "@media (max-width:640px){#tgBanso{flex-wrap:wrap;gap:6px 10px;padding:6px 10px;font-size:15px}#tgBanso #tgBansoKao{width:56px;font-size:0}#tgBansoKao .tgKao{width:52px;height:52px}#tgBanso .tgMid{flex:1 1 60%}#tgBanso .tgSide{flex:1 1 100%;max-width:none}#tgNavi>div{padding:8px 10px 8px 10px;min-height:0;max-height:70vh}#tgNavi .nm{display:none}#tgNavi .tgKao{left:10px;top:8px;width:56px;height:56px}#tgNaviMsg{font-size:15px;padding-left:66px;min-height:56px;box-sizing:border-box}#tgNavi button{padding:5px 11px;font-size:13px}#tgNavi .tgVol input{width:80px}#tgHenji .gyo{flex:1 1 100%}}"
    /* 聞いている間の合図（2026-12-30 11:03 の宏史さんの指摘「絵を押して、マイクボタンを押さないと声では入力できません」：聞き取りは始まっていたが、合図が小さな灰色の文字だけだった） */
    + ".tgKiiteru{background:#d62828!important;border-color:#d62828!important;color:#fff!important;animation:tgKikiA 1.1s ease-in-out infinite}@keyframes tgKikiA{0%,100%{box-shadow:0 0 0 0 rgba(214,40,40,.55)}50%{box-shadow:0 0 0 9px rgba(214,40,40,0)}}"
    + ".tgKikuBun{color:#b42318!important;font-size:15px!important;font-weight:bold}"
    + "@media print{#tgKiku,#tgNavi{display:none!important}#tgBanso{display:none!important}.tgGlow{outline:none!important;animation:none!important}.tgArrow{display:none!important}}";
  document.head.appendChild(css);
  var bar = document.createElement("div");
  bar.id = "tgBanso"; bar.setAttribute("role", "status"); bar.setAttribute("aria-live", "polite"); bar.style.display = "none";
  bar.innerHTML = '<button type="button" id="tgBansoKao"><span class="tgKao" role="img"></span><span id="tgBansoKaoT"></span></button>'
    + '<div class="tgMid"><div id="tgBansoLine"><span class="who"></span><span id="tgBansoMsg"></span></div><div id="tgBansoSub" style="display:none"></div></div>'
    + '<div class="tgSide"><span id="tgBansoNext"></span><button type="button" id="tgBansoTsukai" aria-expanded="false" style="display:none">❓ 使い方</button><button type="button" id="tgBansoSet" aria-expanded="false" aria-controls="tgSetBox">⚙ 設定</button><button type="button" id="tgBansoVol" aria-expanded="false" aria-controls="tgVolBox">🔊 音量</button>'
    + '<div class="tgPop" id="tgSetBox" hidden><button type="button" data-bs="ask" id="tgBansoAsk"></button><button type="button" data-bs="again">もう一度読む</button><button type="button" id="tgBansoStop">読み上げを止める</button>'
    + '<button type="button" id="tgBansoVoice"></button><button type="button" id="tgBansoEnd">ナビはいらない</button></div>'
    + '<div class="tgPop" id="tgVolBox" hidden>' + volHtml() + '</div></div>';
  (document.body || document.documentElement).appendChild(bar);
  function part(id){ return bar.querySelector("#" + id); }
  var msg = part("tgBansoMsg"), nx = part("tgBansoNext"), sub = part("tgBansoSub"), vb = part("tgBansoVoice"), kao = part("tgBansoKao"), kaoT = part("tgBansoKaoT");
  function drawTantou(){ var t = TANTOU[cfg.tantou]; document.documentElement.style.setProperty("--tgKaoE", t.kao);
    bar.querySelector(".who").textContent = t.name; bar.querySelector(".tgKao").setAttribute("aria-label", t.name); }
  /* 「設定」「音量」：押すと下に開き、選ぶ・ほかを押すと閉じる */
  function hiraku(id){ [["tgBansoSet", "tgSetBox"], ["tgBansoVol", "tgVolBox"]].forEach(function(x){ var b = part(x[1]), v = x[1] === id && b.hidden; b.hidden = !v; part(x[0]).setAttribute("aria-expanded", v ? "true" : "false"); }); }
  function drawVoice(){ part("tgBansoAsk").textContent = na("{名}に聞く"); part("tgBansoAsk").style.display = cfg.onAsk ? "" : "none"; part("tgBansoStop").style.display = part("tgBansoVol").style.display = cfg.quiet ? "none" : ""; vb.textContent = on() ? "声を切る" : "声を入れる"; vb.style.display = cfg.quiet ? "none" : "";
    kao.disabled = !cfg.onAsk; kaoT.textContent = cfg.onAsk ? "押すと質問できます" : ""; kao.title = cfg.onAsk ? na("{名}に、声で質問します") : ""; }

  var SQ = null, WT = null, RP = null, W = null, T = null;   /* 順に光らせる案内・待ち時間の話・「もう一度読む」・段ごとの読み上げ・tour */
  function askb(){ return ""; }   /* 「もう一度読む」「〇〇に聞く」は「設定」の中にいつも置いてある */
  function note(t){ if(!t) sub.removeAttribute("data-note"); sub.textContent = t || ""; sub.style.display = t ? "" : "none"; }
  function text(t){ koeYame(); koeKesu(); msg.textContent = dsp(t); bar.style.display = ""; }
  /* 帯（ご挨拶の画面）が出ている間は、その高さの分だけ画面を下げる（帯で画面を隠さない）。高さが変わったら合わせ直す */
  var pad0 = null, padB = 0;
  function room(){
    var b = document.body, h = Math.max(bar.offsetHeight, navi ? navi.offsetHeight : 0), R = document.documentElement;
    if(h){
      if(pad0 === null){ pad0 = b.style.paddingTop; padB = parseFloat(getComputedStyle(b).paddingTop) || 0; }
      b.style.paddingTop = (padB + h) + "px"; R.classList.add("tgUe"); R.style.setProperty("--tgH", h + "px"); tsumami(h);
    } else if(pad0 !== null){ b.style.paddingTop = pad0; pad0 = null; R.classList.remove("tgUe"); R.style.removeProperty("--tgH"); tsumami(0); }
  }
  /* 左右の端のつまみが帯に隠れるときは、同じ側のつまみをまとめて帯の下へずらす（並びは変えない） */
  function tsumami(h){
    var zb = document.getElementById("zeusBar"); if(h && zb) h += zb.offsetHeight;   /* 2027-01-01：トライタイムの野木画面の青い帯にも隠れないように */
    var all = [].slice.call(document.querySelectorAll(".sideTabs,.gkTabs,#tgSchTab,#tgMotoTab,#tgYzTab")); all.forEach(function(e){ e.style.translate = ""; });
    if(h) [true, false].forEach(function(hidari){
      var L = all.filter(function(e){ var r = e.getBoundingClientRect(); return r.height && (r.left < window.innerWidth / 2) === hidari; });
      var d = L.length ? h + 8 - Math.min.apply(null, L.map(function(e){ return e.getBoundingClientRect().top; })) : 0;
      if(d > 0) L.forEach(function(e){ e.style.translate = "0 " + Math.round(d) + "px"; });
    });
  }
  if(window.ResizeObserver) new ResizeObserver(room).observe(bar);
  window.addEventListener("resize", room);
  function glow(el){
    room();
    [].forEach.call(document.querySelectorAll(".tgGlow"), function(x){ x.classList.remove("tgGlow"); });
    [].forEach.call(document.querySelectorAll(".tgArrow"), function(x){ x.remove(); });
    if(!el) return;
    el.classList.add("tgGlow");
    /* 説明している所の前に赤い「→」（つまみ等の固定の場所は付けない）。表の行・箇条書きの1つは、崩れないよう中の先頭に置く */
    if(el.parentNode && getComputedStyle(el).position !== "fixed" && !bar.contains(el)){   /* 帯の中のボタンは枠だけ（矢印が上の段に離れて出るため） */
      var ar = document.createElement("span"); ar.className = "tgArrow"; ar.textContent = "→"; ar.setAttribute("aria-hidden", "true");
      var inTo = el.tagName === "TR" ? el.querySelector("td,th") : (el.tagName === "LI" ? el : null);
      if(inTo) inTo.insertBefore(ar, inTo.firstChild); else el.parentNode.insertBefore(ar, el);
    }
    if(el.scrollIntoView && !bar.contains(el)) el.scrollIntoView({ behavior: "smooth", block: "center" });
  }
  /* 「❓ 使い方」（TriTsukai.js）でボタンの説明をしている間は、案内の続きを止めて待つ。閉じたら、続きから話す（2026-12-31） */
  var YS = false;
  function yasumi(v){ YS = !!v; if(!YS) ugoita(); }
  function pickEl(x){ return (typeof x === "function" ? x() : x) || null; }
  function endTour(){ if(T){ clearInterval(T.iv); if(T.kai){ T.kai = null; try{ window.TriVoice.stopListen(); }catch(_){} } naviClose(); cutTour(); T = null; } }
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
      if(YS){ setTimeout(function(){ go(i); }, 500); return; }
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
      if(YS){ setTimeout(function(){ go(k); }, 500); return; }
      var u = x.subs[k];
      msg.textContent = dsp(u.text);
      glow(pickEl(u.el));
      var p = say(u.text, { oku: true });
      if(k + 1 < x.subs.length) Promise.resolve(p).then(function(v){
        if(w.tok !== my) return;
        if(v && v.dame){ var moto = nx.innerHTML, modosu = function(i){ return function(){ if(w.tok !== my) return; note(""); nx.innerHTML = moto; go(i); }; }; tomaru(modosu(k), modosu(k + 1)); return; }
        setTimeout(function(){ go(k + 1); }, p ? 400 : Math.max(1800, Math.min(7000, u.text.length * 110))); });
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
      if(YS){ setTimeout(talk, 1000); return; }
      var t = ti < o.lines.length ? o.lines[ti++] : (o.more || "まだ作っています。止まってはいませんので、このままお待ちください。");
      text(t); nx.innerHTML = askb();
      Promise.resolve(say(t)).then(function(){ setTimeout(talk, ti <= o.lines.length ? 6000 : 20000); });
    })();
  }

  /* 開いた時からの伴走。steps＝[{ key, when, el, text, voice }]（使い方は冒頭） */
  function val(x){ return typeof x === "function" ? x() : x; }
  /* 2026-12-30 8:46 の宏史さんの指示「操作をお願いするときは必ず、操作をお願いします、まず何をしてください、と促す」。
     押す所のある段は、説明で終わらせず、お願いの言葉で結ぶ（言葉がお願いで終わっていれば足さない。ねぎらいの段は除く） */
  function musubu(s, t){ t = String(t || ""); return t && s.el && !/お疲れさまでした/.test(t) && !/ください。$/.test(t) ? t + "それでは、操作をお願いします。" : t; }
  function moji(s){ return musubu(s, val(s.text)); }
  function koe(s){ return s.voice === undefined ? moji(s) : val(s.voice); }
  /* その段でお願いしている操作の一文（無ければ ""）。待つだけの段・ねぎらいの段は ""。 */
  function irai(t){
    if(/お疲れさまでした/.test(t)) return "";
    var l = String(t).split("。").filter(function(x){ return /(押し|選ん|入れ|書い|付け|埋め|貼り付け|そろえ).*ください$/.test(x); }), x = l.pop() || "";
    return x ? x.replace(/^(それでは、|まず、|はじめに、|次に、|次は、)+/, "") + "。" : "";
  }
  /* いまの画面で最初に案内する段の声（押す所の無い、待つだけの段は除く） */
  function hitotsume(steps){
    for(var i = 0; i < steps.length; i++){ var s = steps[i], hit = false; try{ hit = !!s.when(); }catch(_){} if(hit) return s.el ? koe(s) : ""; }
    return "";
  }
  /* 画面が変わったら、いきなり「はじめに」と言わず、まず名乗り、あずさがナビをすることと、いらないときに押すボタンを伝える（2026-12-30 7:26・7:27 の宏史さんの指示） */
  function nanoru(steps){
    if(!cfg.nanori){ tourGo(steps); return; }
    endTour(); SQ = null; WT = null;
    var my = { talking: null, iv: 0 }, t0 = Date.now(), p; T = my;
    note(""); text(cfg.nanori); nx.innerHTML = ""; glow(part("tgBansoSet"));   /* いらない方のために、押す所を光らせておく */
    p = say(cfg.nanori, { oku: true }); my.talking = p; sakini(hitotsume(steps));
    Promise.resolve(p).then(function(v){ if(my.talking === p) my.talking = null; if(T !== my) return;
      if(v && v.dame){ tomaru(function(){ nanoru(steps); }, function(){ if(T === my) tourGo(steps); }); return; }
      setTimeout(function(){ if(T === my) tourGo(steps); }, Math.max(500, Math.min(5000, cfg.nanori.length * 90) - (Date.now() - t0))); });
  }
  function tour(steps, o){
    if(cfg.hello && !(o && o.hello === false)) hello(function(){ nanoru(steps); }, Object.assign({}, o, { tsugi: function(){ return cfg.nanori || hitotsume(steps); } })); else tourGo(steps);
  }
  /* ---------- 呼び名（2026-12-30・宏史さんの指示「あずさが誰を見て話しているかを感じると、より親近感を持つ」） ----------
     初めて開いたときに、使う人の呼び名を聞く。2回目からは「おはようございます、〇〇さん。」で始める。
     ・この端末の中だけに置く（中継へは送らない。声を作るときに、読みだけが声の窓口へ渡る）。
     ・使う人が分かる画面は、who に { id, name } を返す関数を渡す（人ごとに呼び名を分ける・氏名を先に出して「お呼びしてよいですか」と聞く）。
       会社の情報に書いてある担当者の名前は渡さないこと（コンサルが使うと、お客様の名前になるため）。
     ・呼びかけるのは、開いたときのご挨拶と、区切りのねぎらいだけ。ねぎらいの文には {呼} と書く（「お疲れさまでした{呼}。」→「お疲れさまでした、〇〇さん。」。呼び名が無ければ消える） */
  var NK = "tribanso_yobina";
  function whoNow(){ var w = null; try{ w = cfg.who && cfg.who(); }catch(_){} return w && w.id ? w : null; }
  function yobiAll(){ var o = null; try{ o = JSON.parse(localStorage.getItem(NK) || "null"); }catch(_){} return o && typeof o === "object" && !Array.isArray(o) ? o : {}; }
  function yobiKey(){ var w = whoNow(); return w ? "id:" + w.id : "_"; }
  function yobi(){ return yobiAll()[yobiKey()] || null; }   /* { n:呼び名, y:読み }／{ no:1 }＝呼ばない／null＝まだ聞いていない */
  function setYobi(v){ var a = yobiAll(); a[yobiKey()] = v; try{ localStorage.setItem(NK, JSON.stringify(a)); }catch(_){} }
  function clean(t){ return String(t || "").replace(/[\x00-\x1f<>{}（）()「」。、,.]/g, "").trim().slice(0, 20); }
  function sama(n){ return /(さん|さま|様|ちゃん|くん|君|せんせい|先生|社長|しゃちょう)$/.test(n) ? n : n + "さん"; }
  function kanaOnly(t){ return /^[ぁ-んァ-ヶー・\s　]+$/.test(t); }
  function dsp(t){ var v = yobi(); return na(t).replace(/\{呼\}/g, v && v.n ? "、" + sama(v.n) : ""); }
  function voc(t){ var v = yobi(); return na(t).replace(/\{呼\}/g, v && v.n ? "、" + sama(v.y || v.n) : ""); }
  function jikan(){ var h = new Date().getHours(); return h >= 3 && h < 11 ? "おはようございます" : h >= 11 && h < 18 ? "こんにちは" : "こんばんは"; }

  /* 日付と、時候のひと言（2026-12-30・宏史さんの指示）。その日の天気や気温は分からないので、季節のこととして言う。
     同じ日に開き直したら次の文にし、言い尽くしたら言わない。toi＝返事の窓がある画面だけで使う、問いかけの文 */
  var KIDX = "tribanso_jikou";
  var KISETSU = {
    1: ["寒さが一番厳しい時季です。温かくして始めましょう。", "空気が乾く時季です。温かい飲み物を、お手元にどうぞ。"],
    2: ["暦の上では春でも、寒さの残る時季です。温かくして始めましょう。", "梅の便りが届くころですね。"],
    3: ["少しずつ春めいてくる時季ですね。", "年度の終わりで、お忙しい時季ですね。順番に片付けていきましょう。"],
    4: ["新しい年度の季節ですね。気持ちも新たに始めましょう。", "花の便りが楽しみな時季ですね。"],
    5: ["新緑のきれいな季節ですね。", "過ごしやすい時季ですが、連休の疲れも出やすいころです。ゆっくり始めましょう。"],
    6: ["雨の多い時季です。足元に気をつけてお出かけください。", "あじさいの季節ですね。"],
    7: ["暑さが本格的になる時季です。水分をとりながら始めましょう。", "夏の盛りに向かう時季ですね。ご無理のないように進めましょう。"],
    8: ["暑さの厳しい時季です。こまめに水分をとってくださいね。", "夏のお疲れが出やすいころです。涼しくして始めましょう。"],
    9: ["暑さが残る時季ですが、少しずつ秋めいてきますね。", "台風の多い時季です。お出かけの前は、天気予報もご確認ください。"],
    10: ["秋の深まる季節ですね。", "朝晩の冷えてくる時季です。羽織るものがあると安心ですね。"],
    11: ["日が短くなる季節ですね。", "冬の足音が近づく時季です。温かくして始めましょう。"],
    12: ["寒さの増す時季です。温かくして始めましょう。", "年末に向けて、お忙しい時季ですね。順番に片付けていきましょう。"]
  };
  /* 返事が無いときのつなぎ（2026-12-30 7:09 の宏史さんの指示「返答がないときは、防寒対策済みでしたら助成金申請を始めたいと思います、みたいなことを言ってから画面が変わるように」）。時候の文に合わせて言う */
  /* 2026-12-30 8:46 の宏史さんの指摘「お忙しいところと言って、更に忙しいなかにと言っている。しつこい」：時候の文と同じ言葉をつなぎで繰り返さない（「お忙しい」「温かく」「涼しく」） */
  var TSUNAGI = [[/温か|涼しく|水分をとり/, "ご準備がよろしければ、"], [/お寒くないですか/, "防寒の対策がお済みでしたら、"], [/水分はとれていますか/, "水分のご用意がお済みでしたら、"], [/この一年、お疲れさま/, "今年の締めくくりに、"], [/本年も/, "今年最初のお仕事に、"],
    [/寒|冷え|冬|温か/, "温かくしていただけましたら、"], [/暑|水分|涼しく/, "涼しくしていただけましたら、"]];
  function tsunagi(bun){ for(var i = 0; i < TSUNAGI.length; i++) if(TSUNAGI[i][0].test(bun)) return TSUNAGI[i][1] + cfg.henji.hajimetai; return "ご準備がよろしければ、" + cfg.henji.hajimetai; }
  function jikou(toi){
    var d = new Date(), m = d.getMonth() + 1, n = d.getDate(), h = d.getHours(), fuyu = m === 12 || m <= 2, natsu = m >= 7 && m <= 9, l = [];
    if(m === 12 && n >= 26) l.push("年の瀬ですね。この一年、お疲れさまでした。");
    if(m === 1 && n <= 7) l.push("新しい年が始まりましたね。本年も、よろしくお願いします。");
    if(fuyu && h >= 3 && h < 11) l.push(toi ? "朝の冷え込みが厳しい季節です。お寒くないですか？" : "朝の冷え込みが厳しい季節です。温かくして始めましょう。");
    if(natsu && h >= 11 && h < 18) l.push(toi ? "日中の暑さがこたえる季節です。水分はとれていますか？" : "日中の暑さがこたえる季節です。水分をとりながら始めましょう。");
    l = l.concat(KISETSU[m]);
    var key = d.getFullYear() + "-" + m + "-" + n, o = null, i = 0;
    try{ o = JSON.parse(localStorage.getItem(KIDX) || "null"); }catch(_){}
    if(o && o.d === key) i = Number(o.i) || 0;
    try{ localStorage.setItem(KIDX, JSON.stringify({ d: key, i: i + 1 })); }catch(_){}
    return m + "月" + n + "日、" + "日月火水木金土".charAt(d.getDay()) + "曜日です。" + (l[i] || "今日も、よろしくお願いします。");
  }

  /* 返事の窓の決まり（あずさに渡す）。渡すのは、あずさの挨拶とご本人の言葉だけ。会社名や画面の中身は渡さない */
  function henjiKimari(saigo){
    var h = cfg.henji;
    return "あなたは、" + h.namae + "の入口で利用者を迎える、案内役の女性です。今は、本題の「" + h.honrai + "」に入る前の、短い挨拶のやり取りです。\n"
      + "利用者の言葉を次のどれか1つに分け、返事を書いてください。\n"
      + "・雑談：時候、体の調子がよい話、ひと言の世間話。受け止めて、やさしく短く返す。\n"
      + "・体調：体や気持ちがつらい、具合が悪い、疲れ切っているという話。まず気づかい、無理をしないよう伝える。命や体に差し迫った危険がうかがえるときは、一人で抱えず、身近な人や医療機関・専門の相談窓口にすぐ連絡するよう伝える。\n"
      + "・本題：" + h.honrai + "の話、または早く始めたいという言葉。\n"
      + "・担当外：上のどれでもない、別の仕事の頼みや調べ物。中身には答えない。行き先を次から選ぶ。合うものが無ければ「なし」。\n"
      + Object.keys(h.hoka).map(function(k){ return "　" + k + "：" + h.hoka[k][2]; }).join("\n") + "\n"
      + "返事は話し言葉で2文まで。その日の天気や気温、知らないことを決めつけない。名前・会社名は言わない。" + (saigo ? "これが最後の返事なので、問いかけで終わらない。" : "") + "\n"
      + '次のJSONだけを出力する：{"区分":"雑談|体調|本題|担当外","行き先":"' + Object.keys(h.hoka).join("|") + '|なし","返事":""}';
  }
  function henjiYomu(t){
    var m = String(t || "").match(/\{[\s\S]*\}/), o = null; try{ o = JSON.parse(m[0]); }catch(_){}
    if(!o || !/^(雑談|体調|本題|担当外)$/.test(o["区分"]) || !String(o["返事"] || "").trim()) throw new Error("返事を読み取れませんでした");
    return { k: o["区分"], s: cfg.henji.hoka[o["行き先"]] || null, t: String(o["返事"]).trim().slice(0, 160) };
  }

  /* ご挨拶。o.ask＝「必要」「不必要」を聞き、「必要」のときだけ then へ進む。
     初めて：まず自己紹介だけの画面を出し、話し終わってから、呼び名を聞く画面へ進む（2026-12-30 6:18 の宏史さんの指摘「最初は挨拶からじゃないの？」）。
     2回目から：時刻の挨拶と呼び名。音が出ていなくて聞き逃したときのために、「呼び名を変える」の先に「自己紹介をもう一度聞く」を置く。
     ask でないときは、声が終わったら（声が切・声が作れないときは、読める長さだけ待って）自分で then へ進む */
  function hello(then, o){
    endTour(); SQ = null; WT = null;
    var ask = !!(o && o.ask), wait = null, turn = 0;
    var my = { talking: null, iv: 0 }; T = my;
    bar.style.display = "none"; glow(null);
    function q(s){ return navi.querySelector(s); }
    /* トライサイト：時候の挨拶とやり取りが済んでから、「必要」「不必要」を聞く */
    function go(){ if(T !== my) return; if(my.ato){ my.ato = false; hitsuyo(); return; } endTour(); then(); }
    function hitsuyo(){
      my.men = "hitsuyo"; my.askUi = true;
      open("ご案内は、必要ですか？", "", '<button type="button" class="go" id="tgNaviGo">必要</button><button type="button" id="tgNaviNo">不必要</button>');
      on1("#tgNaviGo", go); on1("#tgNaviNo", no);
      talk(["ご案内は、必要ですか？"]);
    }
    function no(){ end(); }
    /* ご挨拶の声が出なかった時：黙って先へ進まない。絵を押すと、もう一度話す */
    function koeNashi(mou){
      my.naosu = function(){ my.naosu = null; q("#tgNaviSub").textContent = ""; mou(); };
      var b = q("#tgNaviGo"); q("#tgNaviSub").textContent = na("声が出ませんでした。{名}の絵を押すと、もう一度お話しします。") + (b ? "先へ進むときは、「" + b.textContent + "」を押してください。" : "");
    }
    /* 声を出す。音が止められている画面では、押していただいてから話す。終わったら next */
    function talk(list, next){
      var me = ++turn;
      function run(){
        if(wait && navi) q("#tgNaviSub").textContent = "";   /* 「絵を押すと…」の断りだけを消す（入れ直しのお願いは残す） */
        wait = null; my.naosu = null;
        var t0 = Date.now(), l = list.map(function(t){ return typeof t === "string" ? say(t, { tomaru: true }) : say(t.t, { oku: true, tomaru: true }); }).filter(Boolean), p = l.length ? minna(l) : null; my.talking = p;
        function junbi(){ if(my.askUi || T !== my || my.men !== "itsumo") return; if(my.tsunagi) sakini(my.tsunagi); if(my.ato) sakini("ご案内は、必要ですか？"); else if(o && o.tsugi) sakini(o.tsugi(), !!cfg.nanori); }
        if(p) setTimeout(junbi, 1500);   /* 挨拶の声を先に頼んでから、次の案内の声を作り始める */
        Promise.resolve(p).then(function(v){ if(my.talking === p) my.talking = null; if(T !== my || me !== turn) return;
          if(v && v.dame){ koeNashi(function(){ talk(list, next); }); return; }
          if(p) junbi();
          if(next && T === my && me === turn) next(Date.now() - t0); });
      }
      audioOk().then(function(ok){
        if(T !== my || me !== turn) return;
        if(ok || !on() || cfg.quiet){ run(); return; }
        wait = run;
        var b = my.askUi ? null : q("#tgNaviGo"); if(b) b.textContent = na("{名}の案内をはじめる");
        q("#tgNaviSub").textContent = na(b ? "押すと、{名}が声でお話しします。" : "{名}の絵を押すと、声でお話しします。");
      });
    }
    function open(words, mid, btns){
      naviOpen(words, mid, btns);
      q(".tgKao").addEventListener("click", function(){ if(T !== my) return; if(wait) wait(); else if(my.naosu) my.naosu(); });
    }
    function on1(id, f){ var b = q(id); if(b) b.addEventListener("click", function(){ if(T === my) f.call(b); }); }
    var NO = '<button type="button" id="tgNaviNo">案内なしで使う</button>';

    function wakeHello(){ var h = na(cfg.hello), k = nanoriBun(), i = h.indexOf(k); return i > 0 && !/ナビゲーターの\{名\}/.test(k) ? [{ t: h.slice(0, i) }, { t: k }, { t: h.slice(i + k.length) }] : [cfg.hello]; }
    /* 自己紹介だけの画面。終わったら next へ */
    function aisatsu(next){
      my.men = "aisatsu"; my.kai = null;
      my.askUi = false;
      open(na(cfg.hello), "", '<button type="button" class="go" id="tgNaviGo">次へ</button>' + NO);
      function susumu(){ if(T === my && my.men === "aisatsu"){ stop(); next(); } }
      on1("#tgNaviGo", function(){ if(wait){ this.textContent = "次へ"; wait(); return; } susumu(); }); on1("#tgNaviNo", no);
      talk(wakeHello(), function(ms){ setTimeout(susumu, Math.max(600, 5000 - ms)); });
    }
    /* いつものご挨拶（呼び名が決まった後もここへ来る。saki＝決めたばかりのとき） */
    function itsumo(saki, sunda){   /* sunda＝いま自己紹介を聞き直したばかり（名乗りを重ねない） */
      var mado = !!(cfg.henji && !saki), sugu = ask && !mado, v = yobi() || {}, w = whoNow(), tail = sugu ? "ご案内は、必要ですか？" : "";
      var t = saki ? (v.n ? sama(v.n) + "、よろしくお願いします。" : "よろしくお願いします。") + tail : jikan() + "{呼}。" + (sunda ? "" : nanoriBun()) + jikou(mado) + tail;
      var y = saki ? (v.n ? sama(v.y || v.n) + "、よろしくお願いします。" : "よろしくお願いします。") + tail : t;
      open(dsp(t), v.n && !w && !saki ? '<button type="button" class="mini" id="tgYbChigau"></button>' : "", (sugu ? '<button type="button" class="go" id="tgNaviGo">必要</button><button type="button" id="tgNaviNo">不必要</button>'
        : '<button type="button" class="go" id="tgNaviGo">すぐに始める</button>' + NO));
      if(q("#tgYbChigau")) q("#tgYbChigau").textContent = sama(v.n) + "ではない";
      q(".mid").insertAdjacentHTML("beforeend", '<button type="button" class="mini" id="tgYbKae">' + (v.n ? "呼び名を変える" : "呼び名を決める") + '</button>');
      on1("#tgYbChigau", function(){ stop(); kiku("", ""); }); on1("#tgYbKae", function(){ stop(); kiku(v.n || "", v.y || "", true); });
      on1("#tgNaviGo", function(){ if(wait && !sugu){ this.textContent = "すぐに始める"; wait(); return; } go(); }); on1("#tgNaviNo", no);
      my.askUi = sugu; my.ato = ask && !sugu;
      /* 挨拶と名乗りは端末に置いた声ですぐ話し、その間に日付と時候の声を作る（2026-12-31） */
      var koe = saki ? [y] : [{ t: jikan() + "{呼}。" }].concat(sunda ? [] : [{ t: nanoriBun() }], [t.slice((jikan() + "{呼}。" + (sunda ? "" : nanoriBun())).length)]);
      if(!saki && on() && !cfg.quiet) setTimeout(okuAisatsu, 15000);
      talk(koe, sugu ? null : function(ms){ setTimeout(function(){ if(T !== my || my.men !== "itsumo" || my.sawatta) return; if(mado) my.tsunagu(); else go(); }, mado ? Math.max(4000, 7000 - ms) : Math.max(400, (saki ? 2500 : 5000) - ms)); });
      my.men = "itsumo"; my.tsunagi = mado ? tsunagi(t) : "";
      if(mado) kaiwa(na(t).replace(/\{呼\}/g, ""));   /* AIに渡す挨拶からは、呼び名を抜く */
    }
    /* 返事の窓（cfg.henji を渡した画面だけ・2026-12-30）。最大3回で区切り、本題へ戻す。やり取りはどこにも残さない */
    function kaiwa(aisatsuBun){
      var h = cfg.henji, n = 0, busy = false, hist = [{ role: "assistant", content: aisatsuBun }], toku = {};
      my.sawatta = false;
      q(".mid").insertAdjacentHTML("beforeend", '<div id="tgHenji"><div class="mt">' + (h.chui || "") + '</div><div class="gyo"><input type="text" id="tgHjT" maxlength="200" autocomplete="off" placeholder="お返事をどうぞ（何もしなくても始まります）" aria-label="' + na("{名}への返事") + '"><button type="button" id="tgHjS">送る</button></div><button type="button" class="mini" id="tgHjM">🎤 声で答える</button></div>');
      function ima(){ return T === my && my.kai === toku && navi; }
      my.kai = toku;
      function sawaru(){ my.sawatta = true; }
      function mimi(){ try{ if(window.TriVoice && window.TriVoice.stopListen) window.TriVoice.stopListen(); }catch(_){} }
      function st(t){ if(ima()) q("#tgNaviSub").textContent = t; }
      function owari(){ if(q("#tgHenji")) q("#tgHenji").remove(); }
      function hanasu(t, next){ q("#tgNaviMsg").textContent = t; st(""); stop(); wait = null; my.naosu = null; var me = ++turn, p = say(t, { wake: true, tomaru: true }), t0 = Date.now(); my.talking = p;
        Promise.resolve(p).then(function(v){ if(!ima() || me !== turn) return; if(v && v.dame){ koeNashi(function(){ hanasu(t, next); }); return; } if(next) setTimeout(function(){ if(ima()) next(); }, Math.max(700, Math.min(6000, t.length * 110) - (Date.now() - t0))); }); }
      function tojiru(t){ owari(); hanasu(t, go); }
      /* 返事が無いとき：つなぎを一言話してから画面を変える。話している間に欄に触れたら、進まずに待つ */
      my.tsunagu = function(){ hanasu(my.tsunagi, function(){ if(!my.sawatta) go(); }); };
      function send(t, koeDe){
        t = String(t || "").trim(); if(!t || busy || !ima()) return;
        q("#tgHenji .mt").textContent = "";
        sawaru(); mimi(); busy = true; n++; var saigo = n >= 3, kai = n;
        q("#tgHjT").value = ""; q("#tgHjS").disabled = true; st(na("{名}が考えています…")); stop(); hai(null, koeDe);
        var old = q("#tgHjL"); if(old) old.remove();
        hist.push({ role: "user", content: t });
        var toki = new Promise(function(_, ng){ setTimeout(function(){ ng(new Error("時間切れ")); }, 15000); });
        Promise.race([toki, parts().then(function(){ return window.TriSecretaries.ask(cfg.tantou, hist, { fast: true, system: henjiKimari(saigo) }); }).then(henjiYomu)]).then(function(r){
          if(!ima()) return; busy = false; q("#tgHjS").disabled = false;
          hist.push({ role: "assistant", content: r.t });
          if(r.k === "本題"){ tojiru("はい。では、" + h.hajime); return; }
          var t2 = r.t, tsugi = null;
          if(r.k === "担当外"){
            t2 = r.s ? "それは私の担当外なので、" + r.s[0] + "にお願いします。" : "申し訳ありません。それは私の担当外で、お答えできません。";
            if(r.s){ var a = document.createElement("a"); a.id = "tgHjL"; a.href = r.s[1]; a.target = "_blank"; a.rel = "noopener"; a.textContent = r.s[0] + "を開く"; q(".mid").insertBefore(a, q(".mid").firstChild); }
          }
          if(saigo){
            owari();
            /* つらい話と、別の画面を案内したときは、勝手に進めず、押していただくのを待つ */
            if(r.k === "体調"){ hanasu(t2 + "申請は、ご無理のないときに始めましょう。"); return; }
            t2 += "では、そろそろ" + h.hajime;
            hanasu(t2, r.k === "担当外" ? null : go); return;
          }
          if(r.k === "雑談") tsugi = function(){ setTimeout(function(){ if(ima() && n === kai && !busy && !my.kaite && q("#tgHjT") && !q("#tgHjT").value.trim()) tojiru("では、" + h.hajime); }, 8000); };
          my.kaite = false; hanasu(t2, tsugi);
        }).catch(function(){ if(ima()) tojiru("お返事、ありがとうございます。では、そろそろ" + h.hajime); });
      }
      q("#tgHjT").addEventListener("focus", sawaru);
      q("#tgHjT").addEventListener("input", function(){ sawaru(); my.kaite = true; });
      q("#tgHjT").addEventListener("keydown", function(e){ if(e.key === "Enter" && !e.isComposing) { e.preventDefault(); send(this.value); } });
      on1("#tgHjS", function(){ var v = q("#tgHjT").value; if(!v.trim()){ st("お返事を入れてください。"); return; } send(v); });
      on1("#tgHjM", function(){
        if(busy) return; sawaru(); my.kaite = true; stop(); wait = null;
        parts().then(function(){
          if(!ima()) return;
          if(!window.TriVoice || !window.TriVoice.listen){ st("この端末は声の会話に未対応です。文字で入れてください。"); return; }
          window.TriVoice.listen({ language: "ja", endSilenceMs: 1300, listeningMessage: "聞いています…（話し終えると自動で送ります）", status: function(x){ if(x && !busy) st(x); }, onText: function(x){ if(ima()) send(x, true); },
            onEnd: function(why){ if(why === "nospeech") st("声が聞こえませんでした。もう一度押すか、文字で入れてください。"); } });
        }).catch(function(){ st("声の用意ができませんでした。文字で入れてください。"); });
      });
    }
    /* 呼び名を決めてもらう。nm・ym＝欄に先に入れておくもの。kae＝「呼び名を変える」から来たとき（デモを繰り返すときのために、自己紹介の聞き直しもここに置く） */
    function kiku(nm, ym, kae){
      my.men = "kiku"; my.kai = null;
      open("何とお呼びすればよいですか？",
        '<label>呼び名<input type="text" id="tgYbN" maxlength="20" autocomplete="off" placeholder="例：はなこ"></label><label>読み（ひらがな）<input type="text" id="tgYbY" maxlength="20" autocomplete="off" placeholder="声で呼ぶときの読み"></label>'
        + '<div class="mt">「さん」は付けなくて大丈夫です。呼び名は、この端末の中だけに残ります。</div>'
        + (kae ? '<button type="button" class="mini" id="tgYbMou">自己紹介をもう一度聞く</button>' : ""),
        '<button type="button" id="tgYbTest">聞いてみる</button><button type="button" class="go" id="tgYbOk">これでよい</button><button type="button" id="tgYbNo">名前は呼ばない</button>' + NO);
      on1("#tgYbMou", function(){ stop(); aisatsu(function(){ itsumo(false, true); }); });
      q("#tgYbN").value = nm || ""; q("#tgYbY").value = ym || "";
      function get(){
        var n = clean(q("#tgYbN").value), y = clean(q("#tgYbY").value);
        if(!n){ q("#tgNaviSub").textContent = "呼び名を入れてください。"; q("#tgYbN").focus(); return null; }
        if(!y && kanaOnly(n)) y = n;
        if(!y || !kanaOnly(y)){ q("#tgNaviSub").textContent = "読みを、ひらがなで入れてください。声で正しくお呼びするためです。"; q("#tgYbY").focus(); return null; }
        q("#tgNaviSub").textContent = ""; return { n: n, y: y };
      }
      on1("#tgYbTest", function(){ var v = get(); if(!v) return; stop(); turn++; wait = null; if(!on()){ q("#tgNaviSub").textContent = "いまは声が切になっています。"; return; } my.talking = enqueue(sama(v.y) + "。", { raw: true }); my.talking.catch(function(){}); });
      on1("#tgYbOk", function(){ var v = get(); if(!v) return; setYobi(v); stop(); itsumo(true); });
      on1("#tgYbNo", function(){ setYobi({ no: 1 }); stop(); itsumo(true); });
      on1("#tgNaviNo", no);
      talk(["何とお呼びすればよいですか？"]);
    }
    /* 使う人の氏名が分かるとき：「〇〇さん、とお呼びしてよいですか」 */
    function yoiKa(nm){
      my.men = "yoi";
      open(sama(nm) + "、とお呼びしてよいですか？", "", '<button type="button" class="go" id="tgYbHai">はい</button><button type="button" id="tgYbHoka">別の呼び名にする</button><button type="button" id="tgYbNo">名前は呼ばない</button>' + NO);
      on1("#tgYbHai", function(){ stop(); if(kanaOnly(nm)){ setYobi({ n: nm, y: nm }); itsumo(true); } else { kiku(nm, ""); q("#tgNaviSub").textContent = "読みを、ひらがなで入れてください。声で正しくお呼びするためです。"; } });
      on1("#tgYbHoka", function(){ stop(); kiku("", ""); });
      on1("#tgYbNo", function(){ setYobi({ no: 1 }); stop(); itsumo(true); });
      on1("#tgNaviNo", no);
      talk(["画面のお名前で、お呼びしてよいですか？"]);   /* 漢字の名前は読みが分からないので、声では言わない */
    }
    var w0 = whoNow(), nm0 = w0 ? clean(w0.name) : "";
    if(yobi()) itsumo(); else aisatsu(function(){ if(nm0) yoiKa(nm0); else kiku("", ""); });
  }
  function tourGo(steps){
    endTour(); SQ = null; WT = null;
    var my = { cur: null, said: {}, talking: null, iv: 0, el: null, unlock: false }; T = my;
    /* 開いただけの画面では、ブラウザが音を止めることがある。止められているときは声を作らず、画面が一度押されてから話す */
    audioOk().then(function(ok){
      if(T !== my) return;
      if(ok || !on() || cfg.quiet){ my.unlock = true; speak(); return; }
      note(na("画面のどこかを一度押すと、{名}の声が出ます。"));
      var h = function(){
        document.removeEventListener("pointerdown", h, true); document.removeEventListener("keydown", h, true);
        if(T !== my) return;
        note(""); my.unlock = true;
        setTimeout(function(){ if(T === my) speak(); }, 900);   /* 押したボタンで段が進むことがあるので、進んだ後の段を話す */
      };
      document.addEventListener("pointerdown", h, true); document.addEventListener("keydown", h, true);
    });
    function speak(again){
      var s = my.step; if(!s || !my.unlock) return;
      if(my.said[my.cur] && !again) return;
      if(!on() || cfg.quiet) return;
      my.said[my.cur] = 1;
      var p = say(koe(s), s.voice === undefined && typeof s.text === "string" ? { oku: true } : undefined); my.talking = p;
      if(p) p.then(function(){ if(my.talking === p) my.talking = null; });
    }
    function look(){
      if(T !== my || YS) return;
      var s = null;
      for(var i = 0; i < steps.length; i++){ var hit = false; try{ hit = !!steps[i].when(); }catch(_){} if(hit){ s = steps[i]; break; } }
      if(!s) return;
      var t = moji(s), el = pickEl(s.el);
      var key = val(s.key); my.step = s;
      if(my.cur !== key){
        cutTour(); my.cur = key; if(my.machi){ my.machi = null; note(""); } text(t); nx.innerHTML = askb(); glow(el); my.el = el;
        RP = function(){ speak(true); };
        speak();
        if(s.talk || /お待ちください/.test(t)) my.machi = { t0: Date.now(), last: Date.now(), n: 0, bun: t };
      }else if(my.machi){ matsu(s);
      }else{
        if(msg.textContent !== dsp(t)) msg.textContent = dsp(t);   /* 会社を切り替えたとき等 */
        if(el !== my.el || (el && !el.classList.contains("tgGlow"))){ glow(el); my.el = el; }   /* 描き直されて光が消えたとき */
      }
    }
    /* 待っていただく段（「お待ちください」の段）では黙らない（2026-12-30 10:59 の宏史さんの指摘「発掘中も黙ってますね」）。
       下の1行に、今の進み具合（s.line）と経過の秒数を出し、前の声が終わって少し間を置いてから、今していることを話す。
       s.talk は、話す文の並び、または (何番目か) を受けて次の文を返す関数（"" なら、いつもの「まだ続いています」）。段が終われば、look が次の段へ移す */
    function matsu(s){
      var w = my.machi, now = Date.now(), l = "", x = "";
      try{ l = String(s.line ? s.line() : "").replace(/\s+/g, " ").trim(); }catch(_){}
      if(l.length > 80) l = l.slice(0, 80) + "…";
      note((l ? l + "　" : "") + "（" + Math.round((now - w.t0) / 1000) + "秒）");
      if(!my.unlock || qWait > 0 || kikichu() || document.hidden || (cfg.busy && cfg.busy())){ w.last = now; return; }
      if(now - w.last < (w.hoka ? 20000 : s.shizuka || 7000)) return;   /* shizuka＝待つ段で、黙って待つ長さ（ミリ秒）。それを過ぎたら、止まっていないことを声で知らせる */
      try{ x = typeof s.talk === "function" ? s.talk(w.n) : (s.talk || [])[w.n]; }catch(_){}
      w.n++; w.hoka = !x; w.last = now;
      x = x || "まだ続いています。止まってはいませんので、このままお待ちください。";
      text(x); my.talking = say(x);
      var p = my.talking; if(p) p.then(function(){ if(my.talking === p) my.talking = null; });
    }
    my.iv = setInterval(look, 500);
    look();
  }
  /* ---------- 声かけ ----------
     2026-12-30 8:46 の宏史さんの指示「30秒くらい待って何も操作が無い場合は、何か分からないことがありますか、とか」。
     同 10:37「案内の後、無言です」・10:38「手取り足取りを徹底」：はじめは tour の段だけだったのを、帯に出る案内すべて（show・guide・seq・walk・tour）に広げた。
     声が終わってから数え、画面に触れる・文字を打つ・画面を送るたびに数え直す。同じ案内では1回だけ（しつこくしない）。
     待つだけの案内（waitTalk・「お待ちください」）・ねぎらい・質問の窓を開いている間・ほかの画面を見ている間は、声をかけない */
  var KO = { t0: Date.now(), m: "", sumi: false, note: "", moto: "" };
  function ugoita(){ KO.t0 = Date.now(); }
  function kikichu(){ return ["tgKiku", "tgAzBox"].some(function(x){ var e = document.getElementById(x); return e && e.getClientRects().length; }); }
  function koeKesu(){ if(KO.note && sub.textContent === KO.note) note(KO.moto); KO.note = KO.moto = ""; }
  ["pointerdown", "keydown", "input", "change", "wheel", "touchmove"].forEach(function(e){ document.addEventListener(e, ugoita, { capture: true, passive: true }); });
  setInterval(function(){
    var m = msg.textContent;
    if(bar.style.display === "none" || navi || YS){ KO.m = ""; ugoita(); return; }
    if(m !== KO.m){ koeKesu(); KO.m = m; KO.sumi = false; ugoita(); return; }
    if(!cfg.machi || KO.sumi) return;
    if(WT || part("tgBansoSet").classList.contains("tgGlow") || qWait > 0 || document.hidden || kikichu() || (T && T.unlock === false) || (cfg.busy && cfg.busy())){ ugoita(); return; }
    if(Date.now() - KO.t0 < cfg.machi) return;
    if(/お疲れさまでした|お待ちください/.test(m)) return;
    var i = irai(m); if(!i && !document.querySelector(".tgGlow")) return;
    KO.sumi = true;
    var t = "何か、分からないことはありますか？" + (cfg.onAsk ? "私の絵を押すと、声で質問できます。" : "") + (i ? "次の操作は、こちらです。" + i : "光っている所から、操作をお願いします。");
    KO.moto = sub.textContent; note((KO.moto ? KO.moto + "　" : "") + t); KO.note = sub.textContent;
    var p = say(t); KO.p = p; if(T) T.talking = p;
    if(p) p.then(function(){ if(KO.p === p) KO.p = null; if(T && T.talking === p) T.talking = null; });
  }, 500);
  /* 声かけの途中で次の案内に進んだら、声かけの残りは言わない（ほかの声が並んでいるときは止めない） */
  function koeYame(){ if(KO.p){ KO.p = null; if(qWait === 1) stop(); } }

  /* ナビゲーターの画面（あずさの自己紹介） */
  var navi = null;
  var naviRO = null;
  function naviClose(){ if(navi){ navi.remove(); navi = null; if(naviRO) naviRO.disconnect(); room(); } }
  function naviOpen(words, mid, btns){
    naviClose();
    navi = document.createElement("div"); navi.id = "tgNavi"; navi.setAttribute("role", "dialog"); navi.setAttribute("aria-labelledby", "tgNaviMsg");
    navi.innerHTML = '<div><span class="tgKao" role="img" aria-label="' + na("{名}") + '"></span><div class="nm">' + na("ナビゲーター　{名}") + '</div><div id="tgNaviMsg"></div><div class="mid">' + mid + '</div><div id="tgNaviSub"></div>' + volHtml() + '<span class="ft"></span><div class="kikoe">声が聞こえない時は、この端末の音量を確かめてください。</div>' + btns + '</div>';
    navi.querySelector("#tgNaviMsg").textContent = words;
    document.body.appendChild(navi); wireVol(navi);
    if(window.ResizeObserver){ naviRO = new ResizeObserver(room); naviRO.observe(navi); } room();
    try{ (navi.querySelector("#tgYbN") || navi.querySelector("button.go")).focus({ preventScroll: true }); }catch(_){}
  }
  function audioOk(){
    var ua = navigator.userActivation;
    if(ua && ua.hasBeenActive) return Promise.resolve(true);
    return new Promise(function(res){
      var AC = window.AudioContext || window.webkitAudioContext;
      if(!AC) return res(false);
      try{
        var c = new AC();
        var t0 = Date.now();
        (function miru(){ var ok = c.state === "running"; if(!ok && Date.now() - t0 < 300){ setTimeout(miru, 30); return; } try{ c.close(); }catch(_){} res(ok); })();
      }catch(_){ res(false); }
    });
  }

  /* ナビゲーターが、自分のこととナビの使い方を答えるための説明（2026-12-31 22:28 の宏史さんの指摘「ナビの説明はわからんになってしまうのは困るから直してね」）。
     前は、画面のボタンの説明しか渡していなかったため、「名前を最初に呼ぶのか」と聞かれても「私には分かりません」と答えていた。
     ナビの作りを変えたら、ここも合わせて直す（画面の文字との食い違いは test_TriBanso_jibun.py が見る） */
  function jibun(){
    return na("\n\n【あなた自身（{名}）と、この案内のこと】（聞かれたら、ここから自分のこととして「私は」と答える。ここに出てくるボタンの名前は、ほかの一覧に無くても言ってよい。ここに書いてあることを「分かりません」と言わない）\n")
      + "・名前：使っている方のお名前を、画面を開いた時のご挨拶で、最初に呼ぶ。"
      + (cfg.who ? "呼ぶのは、この端末を主に使う人として登録された職員。共用の端末では、その日に選んだ職員。使う人が替われば、その人の名前で呼ぶ。初めての時だけ、「〇〇さん、とお呼びしてよいですか」と画面で聞き、漢字の名前は、読みをひらがなで入れていただく。\n"
        : "初めての時だけ、「何とお呼びすればよいですか」と聞く。この端末で一度決めると、ナビの付いたほかの画面でも同じ名前で呼ぶ。トライタイムだけは職員ごとに分けるので、別に聞く。\n")
      + "・呼び名の残る所：この端末の中だけ。別の端末を使う時は、その端末でもう一度聞く。いま何というお名前で呼んでいるかは、あなたには渡っていないので、ご挨拶の画面で確かめていただく。\n"
      + "・呼び名を変える：画面を開いた時のご挨拶に出る「呼び名を変える」を押す。名前で呼ばれたくない時は、その先の「名前は呼ばない」を押す。\n"
      + "・声が聞こえない：まず、この端末の音量と、スピーカーが切れていないかを確かめる。次に、帯の「🔊 音量」を上げる。帯の「⚙ 設定」の中に「声を入れる」と出ていたら、声が切れているので、押すと入る。\n"
      + "・声を止める：いま話している声だけなら「⚙ 設定」の中の「読み上げを止める」。ずっと出さない時は「声を切る」。聞き直す時は「もう一度読む」。\n"
      + "・質問する：帯の左の絵を押すと、声でも文字でも聞ける。\n"
      + "・ナビをやめる：「⚙ 設定」の中の「ナビはいらない」を押す。画面の仕事は、そのまま続けられる。\n"
      + "・ナビの窓が隠れている間は、声を止めて待つ。窓を出すと、続きから話す。\n";
  }

  /* 質問の窓を、帯の中（絵の横・案内の下）に置く（2026-12-30 13:25 の宏史さんの指示「イラストの横に横長で会話記録や回答を出す」）。
     帯が出ていないときは、画面の下に出す。会話が増えても、伸びるのは会話の欄（log）の中だけ。上の「閉じる」と入力欄は縮めない。やめる関数を返す */
  function osameru(box, log){
    var ro = null, mid = bar.querySelector(".tgMid"), moto = box.parentNode;
    function oku(){
      if(!box.isConnected) return;
      var deru = bar.style.display !== "none";
      if(deru && box.parentNode !== mid) mid.appendChild(box); else if(!deru && box.parentNode === mid) (moto || document.body).appendChild(box);
      log.style.maxHeight = Math.max(64, Math.round(window.innerHeight * (deru ? 0.2 : 0.4))) + "px";
      log.scrollTop = log.scrollHeight;
    }
    if(window.MutationObserver){ ro = new MutationObserver(oku); ro.observe(bar, { attributes: true, attributeFilter: ["style"] }); }
    window.addEventListener("resize", oku); oku();
    return function(){ if(ro) ro.disconnect(); window.removeEventListener("resize", oku); };
  }

  /* 聞いている間：🎤を赤く光らせ、「聞いています」を大きく出す。聞き終わったら戻す */
  var KIKU = "🔴 聞いています。そのままお話しください（話し終えると、自動で送ります）", KIKENAI = "声が聞こえなかったので、聞き取りを止めました。話すときは、🎤を押してください。";
  function kikiHyouji(btn, line, on){ if(btn) btn.classList.toggle("tgKiiteru", !!on); if(line) line.classList.toggle("tgKikuBun", !!on); }

  /* ---------- ナビゲーターが画面を動かす（2026-12-30・宏史さんの指摘 14:56「自分でボタンを押さなければ出ないのであれば、なんのための音声装置なんですか」、14:59「その機能はすべてのナビゲータの機能に」） ----------
     sousaL を渡すと、その操作だけ。渡さなければ、どの画面でも使える「押す・見せる・書く」。
     消す・送る・申請・保存・実行などのボタンと、すでに書いてある欄の書き換えは、先に「よいですか」と聞き、「はい」と言われてから動かす。
     AI に渡すのは、画面に出ているボタン・見出し・欄の名前だけ。欄の中身は渡さない。返すもの＝{ bun:AIに教える文, ugoku:(答え) を受けて頼みを実行し、言う文を返す, hai:(言葉) を受けて、確認への返事なら言う文を返す } */
  var KIKU_MAE = /消|削除|送信|送る|送り|メール|LINE|申請|提出|確定|反映|保存|登録|上書|置き換|初期|リセット|解除|外す|支払|購入|契約|ログアウト|実行|作り直|やり直|取り込|読み込|発掘|印刷|書き出|ダウンロード|終了/;
  function kumi(sousaL, kata){
    var pend = null, moto = new Map();
    /* kata＝会社や案件の名前を AI に渡さない画面。見出し・リンクは、画面のひな形に初めからある文字のままのものだけ。ボタンも、会社・お名前・金額らしいもの、長いものは除く */
    if(kata) [].forEach.call(document.querySelectorAll("h1, h2, h3, h4, legend, summary, a[href]"), function(e){ moto.set(e, String(e.textContent || "").replace(/\s+/g, " ").trim()); });
    function yoi(e, n){ return !kata || (moto.has(e) ? moto.get(e) === String(e.textContent || "").replace(/\s+/g, " ").trim() : e.tagName === "BUTTON" && n.length <= 16) && !/会社|法人|商会|様|さん|氏|[0-9０-９]{3,}|円/.test(n); }
    function deru(e){ return !!e && e.getClientRects().length > 0 && !bar.contains(e) && !e.closest("#tgNavi,#tgKiku,#tgAzBox") && getComputedStyle(e).visibility !== "hidden"; }
    function na1(e){ return String(e.getAttribute("aria-label") || e.innerText || e.value || e.textContent || "").replace(/\s+/g, " ").trim(); }
    function atsume(sel, max){ var m = {}, L = []; [].forEach.call(document.querySelectorAll(sel), function(e){ if(L.length >= max || !deru(e)) return; var n = na1(e); if(!n || n.length > 40 || m[n] || !yoi(e, n)) return; m[n] = 1; L.push({ n: n, e: e }); }); return L; }
    function botan(){ return atsume("button:not(:disabled), a[href], [role=button], summary", 70); }
    function midashi(){ return atsume("h1, h2, h3, h4, legend", 40); }
    function ran(){
      var m = {}, L = [];
      [].forEach.call(document.querySelectorAll("input, textarea, select"), function(e){
        if(L.length >= 40 || !deru(e) || e.disabled || e.readOnly || /^(password|file|checkbox|radio|hidden|button|submit|range|color)$/.test(e.type)) return;
        var lb = e.labels && e.labels[0], n = String(e.getAttribute("aria-label") || (lb && lb.innerText) || e.placeholder || "").replace(/\s+/g, " ").trim().slice(0, 40);
        if(!n || m[n]) return; m[n] = 1; L.push({ n: n, e: e });
      }); return L;
    }
    function sagasu(L, x){ var h = L.filter(function(y){ return y.n === x; }); if(!h.length) h = L.filter(function(y){ return y.n.indexOf(x) >= 0 || (y.n.length > 1 && x.indexOf(y.n) >= 0); }); return h[0] || null; }
    function matsu(t, f){ pend = f; return t; }
    var L0 = [
      { id: "osu", t: "画面のボタンを押す・開く。中身は【ボタンの名前】の中の1つ", run: function(x){
        var y = sagasu(botan(), x); if(!y) return "「" + x + "」というボタンは、いまの画面に見当たりません。";
        if(KIKU_MAE.test(y.n) || (y.e.tagName === "A" && !/^#/.test(y.e.getAttribute("href") || ""))) return matsu("「" + y.n + "」を押します。よろしいですか？", function(){ y.e.click(); return "「" + y.n + "」を押しました。"; });
        y.e.click(); return ""; } },
      { id: "miseru", t: "その見出しの所を画面に出す。中身は【見出し】の中の1つ", run: function(x){
        var y = sagasu(midashi(), x); if(!y) return "「" + x + "」という所は、いまの画面に見当たりません。"; y.e.scrollIntoView({ block: "start", behavior: "smooth" }); return ""; } },
      { id: "kaku", t: "欄に書き込む・選ぶ。中身は「欄の名前＝書く言葉」。欄は【欄の名前】の中の1つ。利用者が言った言葉だけを書き、作って足さない", run: function(x){
        var k = x.search(/[＝=]/), y = k > 0 && sagasu(ran(), x.slice(0, k).trim()), v = k > 0 ? x.slice(k + 1).trim() : ""; if(!y || !v) return "書き込む欄が見つかりませんでした。";
        var ireru = function(){
          if(y.e.tagName === "SELECT"){ var o = [].filter.call(y.e.options, function(p){ return p.text.trim() === v; })[0] || [].filter.call(y.e.options, function(p){ return p.text.indexOf(v) >= 0; })[0]; if(!o) return "「" + y.n + "」に「" + v + "」という選び方はありません。"; y.e.value = o.value; }
          else { y.e.value = v; if(y.e.value !== v && y.e.type !== "textarea") return "「" + y.n + "」には、その形では書けませんでした。"; }
          y.e.dispatchEvent(new Event("input", { bubbles: true })); y.e.dispatchEvent(new Event("change", { bubbles: true })); y.e.scrollIntoView({ block: "center", behavior: "smooth" }); return ""; };
        if(y.e.tagName !== "SELECT" && y.e.value.trim()) return matsu("「" + y.n + "」には、もう書いてあります。書き換えてよろしいですか？", function(){ return ireru() || "「" + y.n + "」を書き換えました。"; });
        return ireru(); } }
    ];
    function lis(){ return (sousaL && sousaL()) || L0; }
    return {
      bun: function(){
        var L = lis(), hako = sousaL ? "" : "\n【ボタンの名前】" + botan().map(function(y){ return y.n; }).join("／") + "\n【見出し】" + midashi().map(function(y){ return y.n; }).join("／") + "\n【欄の名前】" + ran().map(function(y){ return y.n; }).join("／");
        return "\n\n【あなたは画面を動かせます】見せて・出して・開いて・押して・入れて、と頼まれたら、押す場所を教えるのではなく、次の操作で、あなたが画面を動かしてください。「画面を操作できません」とは言わないでください。操作するときは、短い返事の最後に <<操作の名前|中身>> を1つだけ付けます（声には出ません）。頼まれていない操作はしないでください。ここに無い操作は、できないと正直に言ってください。\n"
          + L.map(function(x){ return "・" + x.id + "：" + x.t; }).join("\n") + hako;
      },
      ugoku: function(a){
        var m = /<<\s*([a-z]+)\s*\|([^>]*)>>/.exec(a), b = a.replace(/<<[^>]*>>/g, "").trim(); if(!m) return b || a;
        var x = lis().filter(function(y){ return y.id === m[1]; })[0], e = "";
        try{ e = x ? x.run(m[2].trim()) || "" : "その操作は、この画面ではできませんでした。"; }catch(_){ e = "画面を動かせませんでした。"; }
        return e || (/^はい[。、．.！!]?$/.test(b) ? "" : b) || "はい、わかりました。画面を動かしました。";
      },
      hai: function(t){
        if(!pend) return ""; var f = pend; pend = null;
        if(/^(はい|うん|ええ|お願い|押して|どうぞ|いいです|いいよ|よいです|よろしく|OK|オッケー|オーケー|大丈夫)/i.test(t)){ try{ return f(); }catch(_){ return "画面を動かせませんでした。"; } }
        return /^(いいえ|いや|やめ|だめ|ダメ|待って|ちがう|違う|しない|結構)/.test(t) ? "分かりました。押さずにおきます。" : "";
      }
    };
  }

  /* 共通の「あずさに聞く」の窓。開く関数を返す（onAsk に渡す）。開くと、すぐ声を聞き取り始める。
     o＝{ rule:その画面での答え方の決まり, context:毎回渡す説明を返す, note:窓に出しておく断り }。
     sugu:(言葉) を受けて、すぐ画面を動かせるときは動かし、言う文を返す（AIを待たない。返さなければ AI に聞く）。
     sousa:その画面だけの操作の並びを返す関数（無ければ、どの画面でも使える「押す・見せる・書く」）[{ id, t:いつ使うか, run:(中身) を受けて動かし、うまくいかないときだけ言う文を返す }]。AIは答えの最後に <<id|中身>> と書いて頼む
     （2026-12-30 14:56 の宏史さんの指摘「自分でボタンを押さなければ予定表が出ないのであれば、なんのための音声装置なんですか」）。
     画面の中身（お名前など）は渡さない。渡すのは context が返したものと、ご本人が話した言葉だけ */
  function askBox(o){
    var ug = kumi(o.sousa, o.kata);
    var kaiwa = false;   /* 声で聞かれたら、答えを読み終えた後に続けて聞く（続けて質問するたびに🎤を押さなくてよいように） */
    function hyouji(v){ if(box) kikiHyouji(box.querySelector('[data-k="mic"]'), st, v); }
    var box = null, log, st, inp, hist = [], busy = false, gen = 0, yameru = null;
    function line(who, t){ var p = document.createElement("p"), b = document.createElement("b"); b.textContent = who; p.appendChild(b); p.appendChild(document.createTextNode(t)); log.appendChild(p); log.scrollTop = log.scrollHeight; }
    function hush(){ gen++; hyouji(false); try{ if(window.TriVoice && window.TriVoice.stopListen) window.TriVoice.stopListen(); }catch(_){} }
    function close(){ hush(); stop(); if(yameru){ yameru(); yameru = null; } if(box){ box.remove(); box = null; } }
    function send(t, koeDe){
      t = String(t || "").trim(); if(!t || busy || !box) return;
      var kotae = ug.hai(t) || (o.sugu ? o.sugu(t) : "");
      if(kotae){
        line("あなた", t); line(na("{名}"), kotae); st.textContent = ""; hist.push({ role: "user", content: t }, { role: "assistant", content: kotae }); hist = hist.slice(-20);
        var g0 = gen; Promise.resolve(say(kotae)).then(function(){ if(kaiwa && box && g0 === gen) listen(); }); return;
      }
      busy = true; line("あなた", t); st.textContent = na("{名}が考えています…"); hai(null, koeDe);
      hist.push({ role: "user", content: t });
      parts().then(function(){
        return window.TriSecretaries.ask(cfg.tantou, hist, { fast: true, extra: "\n\n【この会話の決まり】" + (o.rule || "") + (window.TriTsukai && window.TriTsukai.aru() ? window.TriTsukai.KIMARI : "") + "答えは話し言葉で、2〜4文にしてください。記号の箇条書きは使わないでください。" + ug.bun() + jibun() + "\n\n" + (o.context ? o.context() : "") + (window.TriTsukai && window.TriTsukai.aru() ? window.TriTsukai.bun(t) : "") });
      }).then(function(a){
        a = String(a || "").replace(new RegExp("^\\s*" + na("{名}") + "[：:]\\s*"), "").trim();
        a = ug.ugoku(a);
        hist.push({ role: "assistant", content: a }); hist = hist.slice(-20);
        if(box){ line(na("{名}"), a); st.textContent = ""; var g = gen; Promise.resolve(say(a, { wake: true })).then(function(){ if(kaiwa && box && g === gen) listen(); }); }
      }).catch(function(e){ hist.pop(); if(box) st.textContent = na("{名}に届きませんでした：") + (e && e.message ? e.message : e); })
      .then(function(){ busy = false; });
    }
    function listen(){
      stop(); var g = ++gen;
      parts().then(function(){
        if(g !== gen || !box) return;
        if(!window.TriVoice || !window.TriVoice.listen){ st.textContent = "この端末は声の会話に未対応です（文字で入力してください）。"; return; }
        window.TriVoice.listen({ language: window.TriSecretaries.kikitori ? window.TriSecretaries.kikitori(cfg.tantou) : "ja", endSilenceMs: 1300, noSpeechMs: 30000, listeningMessage: KIKU,
          status: function(t){ if(g === gen && t && box){ st.textContent = t; hyouji(t === KIKU); } },
          onText: function(t){ if(g !== gen) return; gen++; hyouji(false); if(box) st.textContent = ""; kaiwa = true; send(t, true); },
          onEnd: function(why){ if(g !== gen || !box) return; hyouji(false); if(why === "nospeech"){ kaiwa = false; st.textContent = KIKENAI; } } });
      }).catch(function(e){ if(box) st.textContent = String(e && e.message || e); });
    }
    return function(){
      if(!box){
        box = document.createElement("div"); box.id = "tgKiku";
        box.innerHTML = '<div class="hd"><span>' + na("{名}に聞く") + '</span><button type="button" data-k="x">閉じる</button></div><div id="tgKikuLog"></div><div id="tgKikuSt"></div>'
          + '<div class="ft"><input type="text" placeholder="文字で聞くときはここに"><button type="button" data-k="mic" title="話して聞く">🎤</button><button type="button" data-k="send">送る</button></div>';
        document.body.appendChild(box);
        log = box.querySelector("#tgKikuLog"); st = box.querySelector("#tgKikuSt"); inp = box.querySelector("input");
        line(na("{名}"), "何でもお聞きください。" + (o.note || ""));
        box.addEventListener("click", function(ev){
          var k = ev.target.getAttribute && ev.target.getAttribute("data-k");
          if(k === "x") close(); else if(k === "mic") listen(); else if(k === "send"){ kaiwa = false; hush(); var v = inp.value; inp.value = ""; send(v); }
        });
        inp.addEventListener("keydown", function(ev){ if(ev.key === "Enter" && !ev.isComposing){ kaiwa = false; hush(); var v = inp.value; inp.value = ""; send(v); } });
      }
      if(!yameru) yameru = osameru(box, log);
      listen();
    };
  }

  /* 帯を閉じる。keepVoice＝次の案内を続けて始めるとき（鳴っている声は最後まで流す） */
  function end(keepVoice){
    endTour(); SQ = null; WT = null; if(W) W.tok = null; W = null;
    if(cfg.onEnd) cfg.onEnd();
    bar.style.display = "none"; glow(null); if(!keepVoice) stop();
  }

  wireVol(bar);
  part("tgBansoStop").addEventListener("click", stop);
  part("tgBansoEnd").addEventListener("click", function(){ end(); });
  vb.addEventListener("click", function(){ var v = !on(); setVoice(v); if(v){ if(RP) RP(); else say(msg.textContent); } });
  kao.addEventListener("click", function(){ if(cfg.onAsk) cfg.onAsk(); });
  part("tgBansoSet").addEventListener("click", function(){ hiraku("tgSetBox"); }); part("tgBansoVol").addEventListener("click", function(){ hiraku("tgVolBox"); });
  part("tgSetBox").addEventListener("click", function(){ hiraku(""); });
  document.addEventListener("pointerdown", function(ev){ if(!ev.target.closest || !ev.target.closest(".tgSide")) hiraku(""); }, true);
  document.addEventListener("keydown", function(ev){ if(ev.key === "Escape") hiraku(""); });
  part("tgSetBox").addEventListener("click", osu);
  nx.addEventListener("click", osu);
  function osu(ev){
    var k = ev.target && ev.target.getAttribute ? ev.target.getAttribute("data-bs") : "";
    if((k === "tmou" || k === "ttsugi") && TOMARI){ var tm = TOMARI; TOMARI = null; note(""); (k === "tmou" ? tm.mou : tm.tsugi)(); return; }
    if(k === "wnext" && W){ stop(); W.i++; walkStep(); }
    else if(k === "again"){ stop(); if(RP) RP(); else say(msg.textContent); }
    else if(k === "ask" && cfg.onAsk) cfg.onAsk();
  }

  window.TriBanso = {
    version: "2.22",
    setup: function(o){ for(var k in (o || {})) if(k in cfg) cfg[k] = o[k]; if(!TANTOU[cfg.tantou]) cfg.tantou = "azusa"; if(cfg.stopButton) cfg.stopButton.addEventListener("click", stop); drawTantou(); drawVoice(); drawVol(); },
    /* 担当（tantou()＝"azusa" 等・na("{名}に聞く")＝名前を入れた文） */
    tantou: function(){ return cfg.tantou; }, na: na,
    /* 声 */
    voiceOn: on, setVoice: setVoice, enqueue: enqueue, say: say, hai: hai, nanori: nanoriBun, stop: stop, yomi: yomi, short: short, parts: parts,
    /* 音量（tune＝鳴らす音に今の音量を付ける・fit＝iPhoneなどのために声のデータを小さくする） */
    volume: volume, setVolume: setVolume, tune: tune, fit: fit,
    /* 呼び名（{ n, y }／{ no:1 }／null） */
    yobi: yobi,
    /* 案内 */
    show: show, guide: guide, seq: seq, walk: walk, waitTalk: waitTalk, tour: tour, hello: hello, askBox: askBox, jibun: jibun, osameru: osameru, end: end, kumi: kumi,
    glow: glow, note: note, text: text, yasumi: yasumi,
    /* 帯の中の部品（ボタンを足す・文字を書くため） */
    /* 聞いている間の合図 */
    KIKU: KIKU, KIKENAI: KIKENAI, kikiHyouji: kikiHyouji,
    /* 段の案内（tour）が出ているか */
    touring: function(){ return !!T; },
    el: { bar: bar, msg: msg, next: nx, sub: sub, end: part("tgBansoSet") }
  };
  drawTantou(); drawVoice();
})();
