/* =====================================================================
   TriGateSugu.js — 「申請書をすぐ出す」と「返還防止」（2026-12-30・宏史さんの決定）

   大半の方は「面倒なく取れるなら使いたい」。いつもの画面のボタンを見せず、1画面ずつ、次に押す所だけを出す近道。
     ① 会社を選ぶ → ② 制度を選ぶ → ③ 返還防止（なぎさの説明と3つの質問） → ④ 1枚で確かめて印刷
   ・制度を探す・様式を取り寄せる・計画と金額を考える・書き込む・印刷する、は、いつもの画面と同じ処理（window.tgDig）を使う。
   ・返還防止：中身を知らないまま出した申請は、電話や訪問の調査で答えられず、不支給や返還につながる。
     止めるのではなく、申請する方が答えられるようになって出せる形にする。
       - 何のためのお金か・何に使うか・取った後に何をするかを、要領と制度の情報に書かれた中身だけで説明する
       - 3つの質問に自分の言葉で答えてもらい、申請書と食い違う所だけを、正しい中身と一緒に知らせる（進むのは止めない）
       - 予定がまだ無いときは断らず、準備の案内に回す。前に出した制度と費用が重なりそうなら知らせる
       - 「電話調査の備え」を1枚、申請書と一緒に印刷する。なぎさが調査員役になって、いつでも電話の練習ができる
       - 会社ごとに、出した制度と「電話に答えられる／まだ」の印を出す
   ・答え・印・日時は、その制度のカード（tritask_inbox）の tg_sugu に残す。
   ・声には、会社の名前と個人の名前を出さない。
   ===================================================================== */
(function(){
  "use strict";
  var B = window.TriBanso, q = new URLSearchParams(location.search);
  if(!B || q.get("talkdig") || q.get("talkwarm") || q.get("night")) return;
  var TOI = ["このお金を、何のために使いますか。", "いつ、何を買いますか。買い物でないときは、いつ、何をしますか。", "お金を受け取った後、何を報告しますか。"];
  var S = {}, root = null, body = null, gen = 0;

  function esc(x){ return String(x == null ? "" : x).replace(/[&<>"]/g, function(c){ return { "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;" }[c]; }); }
  function br(x){ return esc(x).replace(/\n/g, "<br>"); }
  function id(x){ return document.getElementById(x); }
  function cut(x, n){ x = String(x == null ? "" : x).trim(); return x.length > n ? x.slice(0, n) + "…" : x; }
  function yen(n){ return (n == null || n === "" || isNaN(Number(n))) ? "" : Number(n).toLocaleString("ja-JP") + "円"; }
  function day(iso){ var d = new Date(iso); return isNaN(d) ? "" : d.getFullYear() + "年" + (d.getMonth() + 1) + "月" + d.getDate() + "日 " + d.getHours() + ":" + String(d.getMinutes()).padStart(2, "0"); }
  function arr(x){ return Array.isArray(x) ? x.filter(Boolean) : []; }
  function co(){ return (window.tsCompanyName && window.tsCompanyName()) || ""; }

  /* 申請書に書く担当者（調査の電話は、この人あてに来る・2026-12-30の宏史さんの指摘）。会社に一人、この人が答えられればよい */
  function tanto(){ try{ var c = JSON.parse(localStorage.getItem("trisight_dig_company") || "null"); return String((c && c["会社"] && c["会社"]["連絡先_担当者名"]) || "").trim(); }catch(_){ return ""; } }

  /* ---------- カード（制度ごとの記録） ---------- */
  function inbox(){ try{ var l = JSON.parse(localStorage.getItem("tritask_inbox") || "[]"); return Array.isArray(l) ? l : []; }catch(_){ return []; } }
  function mine(){
    var c = co(), code = ""; try{ code = localStorage.getItem("trisight_access_code") || ""; }catch(_){}
    return inbox().filter(function(x){ return x && x.tg_sugu && x.tg_sugu.kaisha === c && (!x.auth_code || x.auth_code === code); });
  }
  function keep(cardId, patch){
    var l = inbox(), i = l.findIndex(function(x){ return x && x.id === cardId; }); if(i < 0) return null;
    var now = Object.assign({}, l[i].tg_sugu || {}, patch, { koushin: new Date().toISOString() });
    l[i] = Object.assign({}, l[i], { tg_sugu: now });
    try{ localStorage.setItem("tritask_inbox", JSON.stringify(l)); }catch(_){ throw new Error("この端末に記録できませんでした（保存できる量を超えています）。"); }
    return now;
  }

  /* ---------- なぎさに考えてもらう（なぎさに聞く、と同じ口。答えはデータで受け取る） ---------- */
  var KIMARI = "あなたは補助金・助成金の申請に付き添う" + B.na("{名}") + "です。渡された【制度】に書かれている中身だけで答えてください。書かれていないことは推測で書かず、「記載が見当たりません」としてください。"
    + "金額・期限・要件を作らないでください。相手は専門の言葉を知りません。短い、やさしい言葉で書いてください。会社の名前と個人の名前は書かないでください。出力はJSONだけにし、前置きやコードブロックは付けないでください。";
  async function think(sys, text){
    await B.parts();
    if(!window.TriSecretaries || !window.TriSecretaries.ask) throw new Error("秘書の部品を読み込めませんでした。");
    return window.tgDig.json(await window.TriSecretaries.ask(B.tantou(), [{ role: "user", content: text }], { system: KIMARI + sys, maxTokens: 4000 }));
  }
  function seido(){ return "【制度】\n" + S.source + (S.yoryo ? "\n公募要領（抜粋）：" + S.yoryo.slice(0, 9000) : ""); }

  /* ---------- 画面 ---------- */
  var css = document.createElement("style");
  css.textContent = "#tgSugu{display:none;position:fixed;inset:0;z-index:9990;overflow:auto;background:#f3f6f4;color:#16213a;font-family:inherit;font-size:17px;line-height:1.8}"
    + "#tgSugu .in{max-width:760px;margin:0 auto;padding:16px 16px 240px;box-sizing:border-box}"
    + "#tgSugu .top{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:10px}#tgSugu .top b{font-size:20px;color:#1f7a4a}#tgSugu .top button{margin-left:auto}"
    + "#tgSugu .dan{display:flex;gap:6px;margin:0 0 14px;padding:0;list-style:none;font-size:13.5px}#tgSugu .dan li{flex:1;text-align:center;padding:5px 2px;border-radius:8px;background:#dfe7e2;color:#4c5a52}#tgSugu .dan li.on{background:#1f7a4a;color:#fff;font-weight:700}"
    + "#tgSugu h2{font-size:23px;line-height:1.5;margin:6px 0 8px;color:#16213a}#tgSugu p{margin:6px 0 10px}#tgSugu .mt{font-size:14px;color:#55606d}"
    + "#tgSugu .box{background:#fff;border:1px solid #d5ddd8;border-radius:12px;padding:12px 16px;margin:10px 0}#tgSugu .ki{border-color:#e0a030;background:#fff8e8}#tgSugu .box dt{font-weight:700;color:#1f7a4a;margin-top:6px}#tgSugu .box dd{margin:0 0 6px}"
    + "#tgSugu button{font:inherit;cursor:pointer;border-radius:12px;border:1px solid #b9c4bd;background:#fff;color:#16213a;padding:8px 18px}"
    + "#tgSugu button.go{background:#1f7a4a;border-color:#1f7a4a;color:#fff;font-weight:700;font-size:19px;padding:13px 26px}#tgSugu button:disabled{opacity:.45;cursor:not-allowed}"
    + "#tgSugu button.pick{display:block;width:100%;text-align:left;margin:8px 0;padding:13px 16px;font-size:18px;font-weight:700}#tgSugu button.pick span{display:block;font-size:14px;font-weight:400;color:#55606d}#tgSugu button.pick:hover{border-color:#1f7a4a;background:#f0f8f3}"
    + "#tgSugu textarea.kotae{width:100%;box-sizing:border-box;font:inherit;font-size:18px;padding:10px 12px;border:2px solid #b9c4bd;border-radius:12px;min-height:110px;background:#fff;color:#16213a}#tgSugu .ng{color:#b0203a;font-weight:700}#tgSugu .btns{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:12px 0}"
    + "#tgSugu table.hy{width:100%;border-collapse:collapse;font-size:15.5px}#tgSugu table.hy th,#tgSugu table.hy td{border:1px solid #cfd8d2;padding:7px 9px;text-align:left;vertical-align:top}#tgSugu table.hy th{background:#eef4f0;width:8.5em}"
    + "#tgSugu .shirushi{display:inline-block;border-radius:999px;padding:1px 12px;font-size:14px;font-weight:700}#tgSugu .shirushi.ok{background:#dff3e6;color:#17633b}#tgSugu .shirushi.mada{background:#fde9d2;color:#8a4300}"
    + "#tgSugu label.kaku{display:flex;gap:10px;align-items:flex-start;font-size:18px;font-weight:700;cursor:pointer}#tgSugu label.kaku input{width:24px;height:24px;flex:none;margin-top:4px}#tgSugu button.rbtn{color:#fff}#tgSugu .bd>.tgArrow{display:none}#tgSugu .tsAppReprint,#tgSugu .tsAppWebPrint{display:none}"
    + "@media screen{body.tgSuguOn{overflow:hidden}body.tgSuguOn>#tgSugu{display:block}body.tgSuguOn>*:not(#tgSugu):not(#tgBanso):not(#tgNavi):not(#tgAzBox):not(#tgTanki):not(#openGate){display:none!important}}"
    + "@media (max-width:560px){body.tgSuguOn #tgBansoMsg{display:block;max-height:5.2em;overflow:auto}#tgSugu .dan{font-size:12px}#tgSugu h2{font-size:20px}#tgSugu table.hy th{width:6.5em}}@media print{#tgSugu{display:none!important}}"
    + "#tgAppPrintArea .tgden table{font-size:14px}#tgAppPrintArea .tgden td{height:2em}#tgAppPrintArea .tgden th{width:9.5em;background:#f2f2f2;color:#000}#tgAppPrintArea .tgden p{font-size:14px;font-weight:700}";
  document.head.appendChild(css);

  function build(){
    root = document.createElement("div"); root.id = "tgSugu";
    root.innerHTML = '<div class="in"><div class="top"><b>申請書をすぐ出す</b><button type="button" data-g="close">いつもの画面に戻る</button></div><ol class="dan"><li>① 会社</li><li>② 制度</li><li>③ 返還防止</li><li>④ 確かめて印刷</li></ol><div class="bd"></div></div>';
    document.body.appendChild(root); body = root.querySelector(".bd");
    root.addEventListener("click", function(ev){ var b = ev.target.closest && ev.target.closest("button[data-g]"); if(b) act(b.getAttribute("data-g"), b); });
  }
  /* なぎさの言葉を出して光らせる。光った所が帯に隠れないよう、下に帯の分の余白を取り、帯の上に見える所まで送る */
  function guide(t, el){
    B.guide(t, el);
    var g = gen, h = B.el.bar.offsetHeight;
    root.querySelector(".in").style.paddingBottom = (h + 90) + "px";
    if(el) setTimeout(function(){
      if(g !== gen || !el.isConnected) return;
      var me = el.tagName === "TEXTAREA" ? body.querySelector(".btns") : el;   /* 書く欄のときは、その下のボタンまで見えるように */
      var over = me.getBoundingClientRect().bottom - (B.el.bar.getBoundingClientRect().top - 40);
      if(over > 0) root.scrollTop += over;
    }, 600);
  }
  /* 1画面を出す。say＝なぎさの言葉（会社名を入れない）、el＝光らせる所 */
  function show(dan, html, say, el){
    gen++;
    [].forEach.call(root.querySelectorAll(".dan li"), function(li, i){ li.className = i + 1 === dan ? "on" : ""; });
    body.innerHTML = html; root.scrollTop = 0;
    if(say) guide(say, el ? body.querySelector(el) : null);
    return gen;
  }
  function matsu(dan, title, lines){
    var g = show(dan, "<h2>" + esc(title) + '</h2><p class="mt tgsMachi">このままお待ちください。</p>');
    B.waitTalk({ line: function(){ return title; }, lines: lines, done: function(){ return g !== gen; } });
    return g;
  }
  function dame(dan, msg, back){
    show(dan, '<h2>うまく進めませんでした</h2><p class="ng">' + esc(msg) + '</p><div class="btns"><button type="button" class="go" data-g="' + back + '">もう一度やってみる</button></div>', "うまく進めませんでした。光っているボタンを押すと、もう一度やってみます。", "button.go");
  }
  function open(){
    if(!root) build();
    window.__tgSuguOn = true; S = {};
    document.body.classList.add("tgSuguOn");
    kaisha();
  }
  function close(){
    gen++; hush(); B.end();
    window.__tgSuguOn = false; document.body.classList.remove("tgSuguOn"); body.innerHTML = "";
    if(window.tgTourAgain) window.tgTourAgain();
  }

  /* ---------- ① 会社 ---------- */
  /* 会社が2社以上あるときは、名前を並べない（コンサルが新しいお客様の前で開くと、ほかのお客様の名前が見えてしまうため）。
     名前の一部を2文字以上入れると、合う会社だけを出す。1社だけのとき（自社で使う方）は、そのまま出す */
  function kaisha(all){
    var ops = [].filter.call(id("digCompanySel").options, function(o){ return o.value; });
    if(ops.length > 1 && all !== true){
      show(1, "<h2>どの会社の申請ですか</h2>"
        + '<p>会社の名前の一部を、2文字以上入れてください。</p><input type="text" id="tgsCo" autocomplete="off" aria-label="会社の名前" style="width:100%;box-sizing:border-box;font:inherit;font-size:18px;padding:12px 14px;border:1px solid #afb8c1;border-radius:10px"><div id="tgsCoHit" style="margin-top:10px"></div>'
        + '<div class="btns"><button type="button" data-g="sheet">基本情報シートから会社を読み込む</button><button type="button" data-g="coall">登録した会社をすべて見る</button></div><p class="ng tgsMsg"></p>',
        "光っている欄に、申請書を出す会社の名前を入れてください。一部だけで構いません。", "#tgsCo");
      var nz = function(t){ return String(t || "").normalize("NFKC").replace(/\s/g, "").toLowerCase(); }, inp = id("tgsCo"), hit = id("tgsCoHit");
      inp.addEventListener("input", function(){
        var w = nz(inp.value), kabu = /^(株式|式会|会社|株式会|式会社|株式会社|合同|同会|合同会|合同会社|有限|限会|有限会|有限会社)$/.test(w);
        var h = w.length < 2 || kabu ? [] : ops.map(function(o, i){ return { t: o.text, i: i }; }).filter(function(x){ return nz(x.t).indexOf(w) >= 0; });
        hit.innerHTML = h.map(function(x){ return '<button type="button" class="pick" data-g="co" data-i="' + x.i + '">' + esc(x.t) + "</button>"; }).join("")
          || (w.length < 2 ? "" : '<p class="mt">' + (kabu ? "「株式会社」などの前後の、会社ごとの名前を入れてください。" : "合う会社がありません。初めての会社は、基本情報シートに登録してから読み込んでください。") + "</p>");
      });
      return;
    }
    show(1, "<h2>どの会社の申請ですか</h2>"
      + (ops.length ? ops.map(function(o, i){ return '<button type="button" class="pick" data-g="co" data-i="' + i + '">' + esc(o.text) + "</button>"; }).join("")
        : '<p>まだ会社が登録されていません。基本情報シートに登録した会社を読み込みます。</p>')
      + '<div class="btns"><button type="button"' + (ops.length ? "" : ' class="go"') + ' data-g="sheet">基本情報シートから会社を読み込む</button></div><p class="ng tgsMsg"></p>',
      ops.length ? "申請書を出す会社を選んで、押してください。" : "光っている、基本情報シートから会社を読み込む、を押してください。", ops.length ? "button.pick" : "button.go");
  }
  function pickCo(i){
    var sel = id("digCompanySel"), ops = [].filter.call(sel.options, function(o){ return o.value; }), o = ops[i]; if(!o) return;
    sel.value = o.value; sel.dispatchEvent(new Event("change"));
    if(!co()){ body.querySelector(".tgsMsg").textContent = "この会社の情報を読み込めませんでした。基本情報シートから読み込み直してください。"; return; }
    seidoMe();
  }
  function sheet(){
    id("digFromSheet").click();
    var n = [].filter.call(id("digCompanySel").options, function(o){ return o.value; }).length, t = id("digCompanyStatus").textContent;
    if(!n){ body.querySelector(".tgsMsg").textContent = t; return; }
    kaisha();
  }
  /* 出した制度の一覧。「電話に答えられる／まだ」が本人に見えるようにする */
  function dashita(){
    var l = mine(); if(!l.length) return "";
    var mada = l.filter(function(c){ return !(c.tg_sugu.denwa && c.tg_sugu.denwa.ok) && c.tg_sugu.dashita; }).length;
    return '<div class="box" id="tgsDashita"><b>これまでに出した制度</b>' + (mada ? '<div class="mt">「電話に、まだ」の制度が' + mada + "件あります。調査の電話は、いつ来るか分かりません。先に練習しておくと安心です。</div>" : "")
      + l.map(function(c){
        var g = c.tg_sugu, ok = g.denwa && g.denwa.ok;
        return '<div style="border-top:1px solid #e3e9e5;padding:8px 0;margin-top:8px"><b>' + esc(g.seido) + "</b><br>"
          + (g.dashita ? '<span class="shirushi ' + (ok ? "ok" : "mada") + '">' + (ok ? "電話に答えられる" : "電話に、まだ") + '</span> <span class="mt">印刷した日：' + esc(day(g.dashita)) + "</span>"
              + '<div class="btns" style="margin:6px 0 0"><button type="button" data-g="renshu" data-id="' + esc(c.id) + '">電話の練習をする</button><button type="button" data-g="sonae" data-id="' + esc(c.id) + '">電話調査の備えを印刷する</button></div>'
            : '<span class="shirushi mada">' + (g.yotei === "まだ" ? "準備中" : "途中") + "</span>") + "</div>";
      }).join("") + "</div>";
  }

  /* ---------- ② 制度 ---------- */
  function seidoMe(){
    var rows = window.tgDig.rows(), n = S.motto ? rows.length : 8;
    if(!rows.length){
      show(2, '<h2>取れる制度を探します</h2><p>会社の事業と地域に合う制度を、国・都道府県・市区町村から探します。</p><div class="btns"><button type="button" class="go" data-g="dig">取れる制度を探す</button></div><p class="ng tgsMsg">' + esc(S.digMsg || "") + "</p>" + dashita(),
        S.digMsg ? "合う制度が出ませんでした。画面の赤い字を確かめて、もう一度探せます。" : "この会社に合う制度を探します。光っている、取れる制度を探す、を押してください。", "button.go");
      return;
    }
    var bangai = {}; mine().forEach(function(c){ if(c.tg_sugu.dashita) bangai[c.src_id] = 1; });
    show(2, "<h2>どの制度を申請しますか</h2><p>会社の事業と地域に合う制度だけを出しています。</p>"
      + (window.__tsJgDown ? '<p class="ng">Jグランツにつながらなかったため、Jグランツの制度は、この中に入っていません。</p>' : "")
      + rows.slice(0, n).map(function(r, i){
        return '<button type="button" class="pick" data-g="sd" data-id="' + esc(r.id) + '">' + (i + 1) + "．" + esc(r.title || r.name || "") + (bangai[r.id] ? '<span style="color:#8a4300">前に申請書を出した制度です</span>' : "")
          + "<span>上限額：" + (window.tgDig.amount(r) || "記載なし") + "</span><span>受付の終わり：" + (window.tgDig.end(r) || "記載なし") + "</span></button>"; }).join("")
      + '<div class="btns">' + (rows.length > n ? '<button type="button" data-g="motto">ほかの制度も見る（あと' + (rows.length - n) + "件）</button>" : "") + '<button type="button" data-g="dig">もう一度探し直す</button></div>' + dashita(),
      (window.__tsJgDown ? "Jグランツにつながらなかったため、Jグランツの制度は入っていません。" : "") + "合う制度が" + rows.length + "件あります。申請したい制度を選んで、押してください。", "button.pick");
  }
  function digStart(){
    var b = id("digBtn"), st = id("digStatus"); S.digMsg = "";
    var g = matsu(2, "取れる制度を探しています", ["国と自治体に、取れる制度を探しに行っています。少し長くかかります。このままお待ちください。", "会社の事業と地域に合うものだけを選んでいます。"]);
    var p = body.querySelector(".tgsMachi"), start = false, t0 = Date.now();
    (function look(){
      if(g !== gen) return;
      if(!start){ if(!b.disabled){ start = true; b.click(); } else if(Date.now() - t0 > 60000){ S.digMsg = "保管庫の読み込みが終わりませんでした。画面を開き直してください。"; seidoMe(); return; } setTimeout(look, 500); return; }
      p.textContent = st.textContent || "";
      if(b.disabled){ setTimeout(look, 700); return; }
      S.motto = false; if(!window.tgDig.rows().length) S.digMsg = cut(st.textContent, 200) || "合う制度が見つかりませんでした。";
      seidoMe();
    })();
  }

  /* ---------- ③ 返還防止 ---------- */
  async function pickSeido(rid){
    var g = matsu(3, "制度の中身を読んでいます", ["この制度が、何のためのお金かを読んでいます。", "取った後に何をするのかも確かめています。"]);
    /* 前に準備の途中まで進めた制度なら、前の答えから続ける */
    var mae = mine().filter(function(c){ return c.src_id === rid; })[0];
    S.rid = rid; S.ans = mae ? arr(mae.tg_sugu.kotae) : []; S.kiku = null; S.app = null; S.cardId = "";
    try{
      S.d = await window.tgDig.detail(rid); if(g !== gen) return;
      S.title = String(S.d.title || S.d.name || ""); S.source = window.tgDig.source(S.d, S.title);
      S.yoryo = await window.tgDig.yoryo(S.d).catch(function(){ return ""; }); if(g !== gen) return;
      S.setsu = await think('次の形で書いてください。どれも60字以内の1文にします。{"目的":"何のためのお金か","使い道":"何に使えるか","取った後":"お金を受け取った後に、何を報告し、何を守るか"}', seido());
    }catch(err){ if(g === gen) dame(3, String(err && err.message || err), "yomu"); return; }
    if(g !== gen) return;
    setsumei();
  }
  function setsumei(){
    var s = S.setsu;
    show(3, '<h2>返還防止：この制度は、どんなお金ですか</h2><p class="mt">' + esc(S.title) + "</p>"
      + '<div class="box"><dl style="margin:0"><dt>何のためのお金か</dt><dd>' + esc(s["目的"]) + "</dd><dt>何に使えるか</dt><dd>" + esc(s["使い道"]) + "</dd><dt>受け取った後にすること</dt><dd>" + esc(s["取った後"]) + "</dd></dl></div>"
      + '<p class="mt">' + (S.yoryo ? "公募要領と掲載元の情報に書かれている中身です。" : "公募要領を取り寄せられなかったため、掲載元の情報だけでまとめました。") + "</p>"
      + '<p>申請の後、申請書に書いた担当者の方あてに、確かめの電話が来ることがあります。中身を知らずに出すと、答えられずに不支給になることがあります。次の3つの質問には、担当者の方' + (tanto() ? "（" + esc(tanto()) + "さん）" : "") + 'が、ご自分の言葉で答えてください。</p>'
      + '<div class="btns"><button type="button" class="go" data-g="toi">質問に答える</button><button type="button" data-g="seido">ほかの制度にする</button></div>',
      "この制度の説明をします。" + s["目的"] + "。使えるのは、" + s["使い道"] + "。受け取った後は、" + s["取った後"] + "。分かったら、光っている、質問に答える、を押してください。", "button.go");
  }
  function hush(){ try{ if(window.TriVoice && window.TriVoice.stopListen) window.TriVoice.stopListen(); }catch(_){} }
  /* 質問を1つずつ聞く。list＝質問、done＝全部答えた後 */
  function toi(dan, list, midashi, i, ans, done){
    show(dan, "<h2>" + esc(midashi) + "（" + (i + 1) + "／" + list.length + '）</h2><div class="box" style="font-size:20px;font-weight:700">' + esc(list[i]) + "</div>"
      + '<textarea class="kotae" aria-label="答え" placeholder="ご自分の言葉で、短くて構いません">' + esc(ans[i] || "") + '</textarea><div class="mt tgsSt"></div>'
      + '<div class="btns"><button type="button" class="go" data-g="next">次へ</button><button type="button" data-g="mic">🎤 声で答える</button><button type="button" data-g="wakaran">分からない</button></div>', list[i], "textarea.kotae");
    S.kiku = { list: list, i: i, ans: ans, done: done, dan: dan, midashi: midashi };
  }
  function kotaeta(t){
    var k = S.kiku; if(!k) return;
    hush();
    t = String(t || "").trim();
    if(!t){ body.querySelector(".tgsSt").innerHTML = '<span class="ng">答えを書くか、「🎤 声で答える」か「分からない」を押してください。</span>'; return; }
    k.ans[k.i] = t;
    if(k.i + 1 < k.list.length) toi(k.dan, k.list, k.midashi, k.i + 1, k.ans, k.done); else { S.kiku = null; k.done(k.ans); }
  }
  function mic(){
    var g = gen, st = body.querySelector(".tgsSt"), ta = body.querySelector("textarea.kotae");
    B.stop();
    B.parts().then(function(){
      if(!window.TriVoice || !window.TriVoice.listen){ st.textContent = "この端末は声に対応していません。文字で書いてください。"; return; }
      window.TriVoice.listen({ language: "ja", endSilenceMs: 1800, listeningMessage: "聞いています…（話し終えると文字になります）",
        status: function(t){ if(g === gen && t) st.textContent = t; },
        onText: function(t){ if(g !== gen) return; ta.value = (ta.value.trim() ? ta.value.trim() + "\n" : "") + t; st.textContent = "文字になりました。よければ「次へ」を押してください。"; },
        onEnd: function(why){ if(g === gen && why === "nospeech") st.textContent = "声が聞こえませんでした。もう一度「🎤 声で答える」を押してください。"; } });
    }).catch(function(e){ if(g === gen) st.textContent = String(e && e.message || e); });
  }
  function ansText(){ return "【申請する方の答え】\n" + TOI.map(function(t, i){ return "問" + (i + 1) + "：" + t + "\n答え：" + (S.ans[i] || ""); }).join("\n"); }
  var CHK = '"食い違い":[{"問":1,"どこ":"食い違う所を短く","正しい中身":"正しい中身","出所":"要領か制度の情報か申請書か"}]';
  var CHKR = "食い違いには、答えが書かれている中身とはっきり違う所、または「分からない」と答えた所だけを挙げ、正しい中身を添えてください。言い方の違い・言葉足らずは挙げないでください。無ければ空の並びにします。";
  async function shiraberu(ans){
    S.ans = ans;
    var g = matsu(3, "答えを確かめています", ["ありがとうございます。答えが制度の中身と合っているかを確かめています。"]), r = null, err = "";
    try{
      var t = await window.tgDig.take(S.rid, S.d); if(g !== gen) return;
      if(!t){ seidoMe(); return; }
      S.cardId = t.cardId;
      S.card = keep(S.cardId, { kaisha: co(), seido: S.title, setsumei: S.setsu, toi: TOI, kotae: ans, kotae_at: new Date().toISOString() });
    }catch(e){ if(g === gen) dame(3, String(e && e.message || e), "toi"); return; }
    var mae = mine().filter(function(c){ return c.id !== S.cardId && c.tg_sugu.dashita; }).slice(-10);
    try{
      r = await think(CHKR + "予定は、問2の答えから、買う・する予定が決まっていれば「ある」、これから・未定なら「まだ」、読み取れなければ「不明」とします。準備は、予定が「まだ」のときだけ、申請までに今からすることを順に3つ以内で書きます（見積書を取るなど）。"
        + "重なりは、【前に出した制度】のうち、同じ物・同じ費用に使うと読めるものだけを挙げます。併用してよいかどうかは、書かれていることだけで述べ、書かれていなければ「事務局に確かめてください」とします。"
        + '形：{' + CHK + ',"予定":"ある|まだ|不明","準備":["…"],"重なり":[{"制度":"前に出した制度の名前","わけ":"重なる費用と、要領に書かれていること"}]}',
        seido() + "\n\n" + ansText() + "\n\n【前に出した制度】\n" + (mae.map(function(c){ return "・" + c.tg_sugu.seido + "（使い道：" + cut(arr(c.tg_sugu.kotae).slice(0, 2).join("／"), 160) + "）"; }).join("\n") || "無し")
        + (mae.length && S.yoryo && window.tsPickCombo ? "\n\n【要領の、ほかの補助との関係の記述】\n" + window.tsPickCombo(S.yoryo).slice(0, 5000) : ""));
    }catch(e){ err = String(e && e.message || e); }
    if(g !== gen) return;
    r = r || {};
    S.card = keep(S.cardId, { tashikame: arr(r["食い違い"]), yotei: String(r["予定"] || "不明"), junbi: arr(r["準備"]).map(String), kasanari: arr(r["重なり"]) });
    kekka(err);
  }
  function chigaiHtml(l){
    return l.length ? '<div class="box ki"><b>ここだけ、覚え直してください</b>' + l.map(function(x){
      return '<div style="margin-top:8px"><b>' + esc(TOI[Number(x["問"]) - 1] || "") + "</b><br>" + esc(x["どこ"]) + '<br>正しくは：<b>' + esc(x["正しい中身"]) + '</b><span class="mt">（' + esc(x["出所"] || "") + "）</span></div>"; }).join("") + "</div>" : "";
  }
  function kekka(err){
    var c = S.card, l = arr(c.tashikame), k = arr(c.kasanari), mada = c.yotei === "まだ";
    var h = "<h2>" + (mada ? "先に、準備から始めましょう" : l.length ? "あと少しです" : "このまま進めます") + "</h2>"
      + (err ? '<p class="ng">答えの確かめができませんでした（' + esc(err) + "）。答えは記録したので、先へ進めます。</p>" : "")
      + (!err && !l.length ? '<div class="box">3つの答えに、制度の中身と食い違う所はありませんでした。</div>' : "") + chigaiHtml(l)
      + (k.length ? '<div class="box ki"><b>前に出した制度と、費用が重なるかもしれません</b>' + k.map(function(x){ return '<div style="margin-top:6px"><b>' + esc(x["制度"]) + "</b><br>" + esc(x["わけ"]) + "</div>"; }).join("") + '<p class="mt">同じ費用で両方を受け取ると、返すことになる場合があります。</p></div>' : "")
      + (mada ? '<div class="box"><b>申請までに、今からすること</b><ol style="margin:4px 0 0 1.4em;padding:0">' + (arr(c.junbi).length ? c.junbi : ["買う物・することを決める", "見積書を取る"]).map(function(x){ return "<li>" + esc(x) + "</li>"; }).join("") + '</ol><p class="mt">ここまでの答えは記録しました。準備ができたら、同じ会社と制度を選べば、続きができます。</p></div>' : "")
      + '<div class="btns">' + (mada ? '<button type="button" class="go" data-g="close">準備をしてから出す</button><button type="button" data-g="app">申請書を先に作る</button>' : '<button type="button" class="go" data-g="app">申請書を作る</button>')
      + '<button type="button" data-g="toi">答え直す</button></div>';
    show(3, h, mada ? "まだ予定が決まっていないようですので、先に準備から始めましょう。今からすることを、画面に出しました。"
      : (l.length ? "覚え直していただきたい所が" + l.length + "つあります。黄色い枠を読んでください。" : "答えは、制度の中身と合っています。") + (k.length ? "前に出した制度と、費用が重なるかもしれません。確かめてください。" : "") + "よければ、光っている、申請書を作る、を押してください。", "button.go");
  }

  /* ---------- ④ 申請書を作って、1枚で確かめて印刷 ---------- */
  async function app(){
    var g = show(4, '<h2>申請書を作っています</h2><p class="mt">' + esc(S.title) + '</p><div class="box tsAppBox"></div>', null);
    var box = body.querySelector(".tsAppBox"), kao = false;
    B.waitTalk({ line: function(){ var s = box.querySelector(".tsAppStat"); return cut((s && s.textContent) || "申請様式を探しています", 80); }, lines: ["申請の様式を取り寄せて、計画と金額の候補を考えています。このままお待ちください。"], done: function(){ return g !== gen || kao; } });
    box.__sugu = function(o){ if(g === gen){ S.app = o; return kakunin(); } };
    var iv = setInterval(function(){
      if(g !== gen){ clearInterval(iv); return; }
      var b = box.querySelector(".tsAppGo");
      if(b && !kao){ kao = true; body.querySelector("h2").textContent = "計画と金額を選んでください"; guide("計画と金額の候補が出ました。最初から印が付いているのが、合いそうな候補です。中身を確かめて、違うものは外してください。よければ、光っている緑のボタンを押してください。", b);
        b.addEventListener("click", function(){ clearInterval(iv); B.waitTalk({ line: function(){ return cut((box.querySelector(".tsAppStat") || {}).textContent || "申請書を作っています", 80); }, lines: ["選んだ内容を、申請書の言葉にまとめています。"], done: function(){ return g !== gen || !b.disabled; } }); setTimeout(function wait(){ if(g !== gen) return; if(b.disabled){ setTimeout(wait, 700); return; } kao = false; if(!S.app) guide("うまく作れませんでした。赤い字を確かめて、もう一度押してください。", b); }, 700); }); }
      else if(!b && !kao && box.querySelector(".tsAppWebGo")){ kao = true; guide("様式を取り寄せられませんでした。手元の様式を入れるか、画面の案内のとおりに進めてください。", box.querySelector(".tsAppWebGo")); }
    }, 600);
    try{ await window.tgDig.app(box, S.d, S.rid, String(S.d.front_subsidy_detail_page_url || ""), S.title);
      if(g === gen && !box.querySelector(".tsAppGo") && !box.querySelector(".tsAppWebGo")){
        kao = true; body.insertAdjacentHTML("beforeend", '<div class="btns"><button type="button" class="go" data-g="app">もう一度作ってみる</button><button type="button" data-g="seido">ほかの制度にする</button></div>');
        guide("申請書の用意が止まりました。画面の字を確かめて、光っているボタンを押すと、もう一度やってみます。", body.querySelector('.btns .go'));
      } }
    catch(err){ clearInterval(iv); if(g === gen) dame(4, String(err && err.message || err), "app"); }
  }
  async function kakunin(){
    var o = S.app, a = o.amount || {}, resHtml = body.querySelector(".tsAppRes"), err = "", r = null;
    var g = matsu(4, "申請書と答えを見比べています", ["申請書ができました。先ほどの答えと食い違う所が無いかを、見比べています。"]);
    var naka = { keikaku: arr(o.plan), sougaku: a.total == null ? "" : yen(a.total), shinsei: a.request == null ? "" : yen(a.request), web: !!o.web };
    try{
      r = await think(CHKR + "聞かれそうなことは、調査の電話で聞かれそうな問いを4つ書き、中身には申請書か制度に書かれている答えだけを40字以内で書きます。"
        + '形：{' + CHK + ',"聞かれそうなこと":[{"問":"","中身":""}]}', seido() + "\n\n" + ansText() + "\n\n【申請書の中身】\n計画：" + (naka.keikaku.join("／") || "無し") + "\n事業費の総額：" + (naka.sougaku || "未記入") + "\n申請額：" + (naka.shinsei || "未記入"));
    }catch(e){ err = String(e && e.message || e); }
    if(g !== gen) return;
    r = r || {};
    S.card = keep(S.cardId, { shinseisho: naka, tashikame2: arr(r["食い違い"]), kikareru: arr(r["聞かれそうなこと"]).filter(function(x){ return x["問"]; }).slice(0, 4) });
    S.resEl = resHtml;
    var ny = naoshi(S.card), nao = function(i){ return ny[i] ? "<br><b>正しくは：" + esc(ny[i]) + "</b>" : ""; };
    var l = arr(S.card.tashikame2), tr = function(k, v){ return "<tr><th>" + k + "</th><td>" + v + "</td></tr>"; };
    show(4, "<h2>この1枚で、最後に確かめてください</h2>" + (err ? '<p class="ng">答えとの見比べができませんでした（' + esc(err) + "）。下の中身を、ご自分で確かめてください。</p>" : "") + chigaiHtml(l)
      + '<table class="hy" id="tgsHyo">' + tr("制度", esc(S.title)) + tr("使い道", naka.keikaku.map(esc).join("<br>") || "未記入") + tr("事業費の総額", esc(naka.sougaku) || "ご本人が様式に書きます") + tr("申請する額", esc(naka.shinsei) || "ご本人が様式に書きます")
      + tr("時期と買う物", br(S.ans[1]) + nao(2)) + tr("取った後の報告", br(S.ans[2]) + nao(3)) + tr("ご本人が書く所", esc(arr(o.human).join("、")) || "申請日と押印") + "</table>"
      + '<div class="box"><label class="kaku"><input type="checkbox" id="tgsKaku">中身を確かめました。この内容で、私が申請します。</label></div>'
      + '<div class="btns"><button type="button" class="go" data-g="print" disabled>' + (o.web ? "一覧と電話調査の備えを印刷する" : "申請書と電話調査の備えを印刷する") + '</button><button type="button" data-g="app">計画と金額を直す</button></div>' + (o.web ? '<div class="box tgsRes"></div>' : ""),
      (l.length ? "申請書と、先ほどの答えに、違う所があります。黄色い枠を読んでください。" : "申請書の中身を1枚にまとめました。") + "金額と使い道を確かめて、よければ印を付けてください。", "label.kaku");
    if(o.web && resHtml) body.querySelector(".tgsRes").appendChild(resHtml);
    id("tgsKaku").addEventListener("change", function(){ var b = body.querySelector('[data-g="print"]'); b.disabled = !this.checked; if(this.checked) guide("ありがとうございます。光っている緑のボタンを押すと、印刷の画面が開きます。", b); });
  }
  /* 食い違った答えの、正しい中身（問の番号ごと） */
  function naoshi(g){ var o = {}; arr(g.tashikame).concat(arr(g.tashikame2)).forEach(function(x){ o[Number(x["問"])] = x["正しい中身"]; }); return o; }
  /* 申請書に書いた担当者の手元に置く1枚。長い答えは切り、下に書き足せる余白を残す */
  function sonaeHtml(g){
    var s = g.setsumei || {}, a = g.shinseisho || {}, k = arr(g.kotae), th = function(t, v){ return "<tr><th>" + t + "</th><td>" + v + "</td></tr>"; };
    var ny = naoshi(g);
    return '<div class="tgapp-page tgapp-doc tgden"><h4>電話調査の備え（申請書に書いた担当者の控え）</h4><div class="tgapp-sub">制度：' + esc(cut(g.seido, 80)) + "　／　作った日：" + esc(day(g.dashita || new Date().toISOString())) + "</div><table>"
      + th("何のためのお金か", esc(cut(s["目的"], 80))) + th("使い道", esc(cut(arr(a.keikaku).join("／"), 140)) || esc(cut(k[0], 100))) + th("金額", "事業費の総額 " + (esc(a.sougaku) || "＿＿＿＿＿＿円") + "　／　申請額 " + (esc(a.shinsei) || "＿＿＿＿＿＿円")) + th("時期と買う物", esc(cut(ny[2] || k[1], 100)))
      + th("取った後の報告", esc(cut(s["取った後"], 80))) + th("申請書に書いた担当者", esc(g.tanto || "")) + "</table>"
      + '<table><tr><th style="width:46%">聞かれそうなこと</th><th style="width:auto">答え</th></tr>'
      + arr(g.toi).map(function(t, i){ return "<tr><td>" + esc(t) + "</td><td>" + esc(cut(ny[i + 1] || k[i], 90)) + "</td></tr>"; }).join("")   /* 食い違った答えは載せない（控えを見ながら、そのまま答えてしまうため）。正しい中身だけを載せる */
      + arr(g.kikareru).map(function(x){ return "<tr><td>" + esc(cut(x["問"], 60)) + "</td><td>" + esc(cut(x["中身"], 60)) + "</td></tr>"; }).join("") + "</table>"
      + '<p>分からないことを聞かれたら、その場で作らず「確かめて折り返します」と答えてください。</p></div>';
  }
  async function print(){
    var now = new Date().toISOString();
    S.card = keep(S.cardId, { kakunin_at: now, dashita: now, tanto: tanto() });
    try{ window.tgDig.go(S.cardId); }catch(_){}
    var html = (S.app.html || "") + sonaeHtml(S.card), web = S.app.web, res = S.resEl;
    show(4, "<h2>できました。あとは出すだけです</h2><div class=\"box\"><ol style=\"margin:0 0 0 1.4em;padding:0\">" + (web ? "<li>一覧を見ながら、事務局の申請システムに打ち込みます。</li><li>添付する書類をそろえて、送ります。</li>" : "<li>申請書の「ご本人がご記入ください」の所と、申請日を書きます。</li><li>押印して、窓口へ出します。</li>")
      + "<li>「電話調査の備え」を、申請書に書いた担当者の方のお手元に置きます。調査の電話は、その方あてに来ます。</li></ol></div>"
      + '<div class="btns"><button type="button" class="go" data-g="renshu" data-id="' + esc(S.cardId) + '">電話の練習をする</button><button type="button" data-g="again">もう一度印刷する</button><button type="button" data-g="seido">ほかの制度も申請する</button></div><div class="box tgsRes"></div>',
      "申請書と、電話調査の備えができました。出す前に、一度、電話の練習をしておくと安心です。光っているボタンを押してください。", "button.go");
    if(res) body.querySelector(".tgsRes").appendChild(res);
    S.html = html;
    await window.tgDig.print(html);
  }

  /* ---------- 電話の練習（なぎさが調査員役） ---------- */
  function renshu(cardId){
    var c = inbox().filter(function(x){ return x && x.id === cardId; })[0], g = c && c.tg_sugu; if(!g) return;
    var l = [{ t: "今回の申請は、何のためのものですか。", n: "目的：" + ((g.setsumei || {})["目的"] || "") + "／計画：" + arr((g.shinseisho || {}).keikaku).join("、") },
      { t: "いくらの申請で、何を、いつ買いますか。", n: "申請額：" + ((g.shinseisho || {}).shinsei || "未記入") + "／総額：" + ((g.shinseisho || {}).sougaku || "未記入") + "／時期と買う物：" + (arr(g.kotae)[1] || "") }];
    var k = arr(g.kikareru).filter(function(x){ return x["中身"] && !/見当たりません/.test(x["中身"]); }), x = k.length ? k[Math.floor(Math.random() * k.length)] : { "問": "お金を受け取った後、何を報告しますか。", "中身": (g.setsumei || {})["取った後"] };
    l.push({ t: x["問"], n: x["中身"] });
    show(4, '<h2>電話の練習</h2><p class="mt">' + esc(g.seido) + '</p><p>申請書に書いた担当者の方が答えてください。' + B.na("{名}") + 'が調査員の役をして、3つ聞きます。「電話調査の備え」を見ながら答えて構いません。</p><div class="btns"><button type="button" class="go" data-g="denwa">電話に出る</button><button type="button" data-g="seido">やめる</button></div>',
      "電話の練習です。申請書に書いた担当者の方が答えてください。私が調査員の役をして、3つ聞きます。備えの紙を見ながらで構いません。用意ができたら、電話に出る、を押してください。", "button.go");
    S.denwa = { id: cardId, l: l, seido: g.seido };
  }
  async function saiten(ans){
    var D = S.denwa, g = matsu(4, "答えを確かめています", ["お疲れさまでした。答えを、申請書の中身と見比べています。"]), r;
    try{
      r = await think('調査の電話の練習の答え合わせをします。【正しい中身】とはっきり違うとき、答えになっていないときだけ「まだ」にします。言葉足らずは「できた」です。形：{"結果":[{"判定":"できた|まだ","ひとこと":"まだのときだけ、どう答えればよいかを50字以内で"}]}（問の順に3つ）',
        D.l.map(function(x, i){ return "問" + (i + 1) + "：" + x.t + "\n【正しい中身】" + x.n + "\n答え：" + ans[i]; }).join("\n\n"));
    }catch(e){ if(g === gen) dame(4, String(e && e.message || e), "saiten"); S.denwa.ans = ans; return; }
    if(g !== gen) return;
    var k = arr(r["結果"]), ok = k.length >= 3 && k.slice(0, 3).every(function(x){ return x["判定"] === "できた"; });
    keep(D.id, { denwa: { ok: ok, at: new Date().toISOString(), toi: D.l.map(function(x){ return x.t; }), kotae: ans, kekka: k.slice(0, 3) } });
    show(4, "<h2>" + (ok ? "電話に答えられます" : "もう一度、練習しましょう") + "</h2>" + D.l.map(function(x, i){
      var y = k[i] || {}, o = y["判定"] === "できた";
      return '<div class="box' + (o ? "" : " ki") + '"><b>' + esc(x.t) + '</b> <span class="shirushi ' + (o ? "ok" : "mada") + '">' + (o ? "できた" : "まだ") + "</span><br>あなたの答え：" + br(ans[i]) + (o ? "" : "<br>" + esc(y["ひとこと"]) + "<br>申請書では：<b>" + esc(x.n) + "</b>") + "</div>"; }).join("")
      + '<div class="btns"><button type="button" class="go" data-g="' + (ok ? "seido" : "renshu") + '" data-id="' + esc(D.id) + '">' + (ok ? "一覧に戻る" : "もう一度練習する") + "</button>" + (ok ? "" : '<button type="button" data-g="seido">あとで練習する</button>') + "</div>",
      ok ? "3つとも答えられました。電話に答えられる、の印を付けました。" : "惜しいです。黄色い枠を読んで、もう一度練習しましょう。", "button.go");
  }

  function act(k, b){
    var i = b.getAttribute("data-id") || "";
    if(k === "close") close();
    else if(k === "co") pickCo(Number(b.getAttribute("data-i")));
    else if(k === "sheet") sheet();
    else if(k === "coall") kaisha(true);
    else if(k === "dig") digStart();
    else if(k === "motto"){ S.motto = true; seidoMe(); }
    else if(k === "seido"){ hush(); if(co()) seidoMe(); else kaisha(); }
    else if(k === "sd") pickSeido(i);
    else if(k === "yomu") pickSeido(S.rid);
    else if(k === "toi") toi(3, TOI, "返還防止：ご自分の言葉で", 0, S.ans, shiraberu);
    else if(k === "next") kotaeta(body.querySelector("textarea.kotae").value);
    else if(k === "wakaran") kotaeta("分からない");
    else if(k === "mic") mic();
    else if(k === "app"){ S.app = null; app(); }
    else if(k === "print") print();
    else if(k === "again") window.tgDig.print(S.html);
    else if(k === "renshu") renshu(i);
    else if(k === "denwa") toi(4, S.denwa.l.map(function(x){ return x.t; }), "調査員からの電話", 0, [], saiten);
    else if(k === "saiten") saiten(S.denwa.ans);
    else if(k === "sonae"){ var c = inbox().filter(function(x){ return x && x.id === i; })[0]; if(c) window.tgDig.print(sonaeHtml(c.tg_sugu)); }
  }
  var bt = id("tgSuguBtn"); if(bt) bt.addEventListener("click", open);
  window.tgSugu = { open: open, close: close };
})();
