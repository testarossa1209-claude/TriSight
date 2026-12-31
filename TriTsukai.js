/* =====================================================================
   TriTsukai.js — ナビの「❓ 使い方」：いま画面に見えているボタン全部の説明（2026-12-31）
   宏史さんの指示（12/31 10:43）「ナビゲーターがちゃんとすべてのボタンについての説明をしないとナビとはいえませんよね。
   故にすべてのシステムのナビに、そのシステム内にあるボタンの説明を、使い方引き出しやボタンでできないと、利用者は混乱しますよ。」

   TriBanso.js の後に読み込み、画面ごとの説明の表（TriTsukai_〇〇.js）が次の形で渡す。
     TriTsukai([ { n:"ボタンの名前", el:"要素の探し方", doko:"場所", t:"押すと何が起きるか・いつ使うか・押した後どうするか" }, … ]);
       el    ＝ CSS の探し方、または要素を返す関数。同じ種類が並ぶときは「CSS =~ ボタンの文字|ほかの文字」と書くと、文字で絞る
       doko  ＝ 「〇〇にあります」と続けて読める、場所の名前（一覧の見出しにもなる）
       itsu  ＝ いつもは出ていないボタンが、いつ出るか（出ていないときに名前で探された・聞かれたときだけ使う）
       b     ＝ 状態で名前が変わるときの、ほかの名前の並び
       matome＝ 同じ種類のボタンが並ぶ所を、1つの説明にまとめたもの（el は並び全体か、その1つずつ）
       kata  ＝ true なら、画面の文字と名前が違ってよいもの（絵だけのボタン・選ぶ欄など）

   ■ 決まり
     ・説明は、押したときに動く中身（関数）を読んで書く。推測で書かない。消す・外へ送る・お金に関わるものは、押すと何が起きて、戻せるかを必ず書く。
     ・一覧に出すのは、いま見えているものだけ。閉じている引き出しや、隠してある所は出さない。
     ・表に無いボタンがあると、試験 test_Tsukaikata.py が落とす（ボタンを足したら、表にも足す）。
     ・会社名・お名前・金額は、表にも、秘書に渡す中身にも入れない。
     ・「ナビはいらない」で案内を切っていても、ここだけは開けるよう、小さな「❓ 使い方」を画面の下に残す。印刷と、ほかの画面への埋め込みでは出さない。
   ===================================================================== */
(function(){
  "use strict";
  var B = window.TriBanso; if(!B || window.TriTsukai) return;
  var L = [], UE = ["#tvPop"], ima = null, prev = null, box = null, iv = 0;
  function id(x){ return document.getElementById(x); }

  /* どの画面にもあるもの */
  var OBI = "いちばん上の、ナビの帯", KIKU = "ナビの帯の中の、質問の窓";
  var KYOTSU = [
    { n: "前のページに戻る", el: "#tsBackBar button", doko: "画面のいちばん上", t: "ひとつ前に開いていた画面へ戻ります。書きかけの欄があるときは、先に保存してから戻ってください。", itsu: "ほかの画面から来たときだけ、画面のいちばん上に出ます" },
    { n: "版の一覧", el: "#tvBtn", doko: "画面の版の番号の横", t: "トライサイトシリーズの、すべての画面の版の番号を一覧で出します。見るだけで、何も変わりません。新しい版が出ているかを確かめたいときに使います。" },
    { n: "閉じる", el: "#tvClose", doko: "「版の一覧」の窓の右上", t: "版の一覧を閉じて、元の画面に戻ります。", itsu: "「版の一覧」を開くと出ます" },
    { n: "音声入力", el: ".tv-dict-btn", kata: true, doko: "画面の右下", t: "話した言葉を、文字にして欄に入れるマイクです。先に文字を入れたい欄を押してから、このマイクを押して話してください。もう一度押すと止まり、文字が入ります。違っていたら、手で直せます。" },
    { n: "話して入力", el: ".tv-fm-btn", matome: true, doko: "文字を書く欄のすぐ下", t: "話した言葉が、すぐ上の欄に文字で入ります。押して話し、もう一度押すと止まります。違っていたら、手で直してください。" },
    { n: "ナビの絵", el: "#tgBansoKao", kata: true, doko: OBI, t: "私の絵です。押すと質問の窓が開いて、すぐ聞き取りが始まります。声でも文字でも聞けます。" },
    { n: "使い方", el: "#tgBansoTsukai", doko: OBI, t: "いま画面に出ているボタンの一覧を出します。知りたいボタンを選ぶと、その場所を光らせて、使い方をお話しします。" },
    { n: "設定", el: "#tgBansoSet", doko: OBI, t: "ナビの設定を開きます。「もう一度読む」「読み上げを止める」、声の入・切、「ナビはいらない」が入っています。" },
    { n: "音量", el: "#tgBansoVol", doko: OBI, t: "ナビの声の大きさを変えるつまみを出します。変えた大きさは、この端末に残ります。" },
    { n: "に聞く", el: "#tgBansoAsk", doko: OBI + "の「設定」の中", t: "質問の窓を開きます。絵を押すのと同じです。声でも文字でも聞けます。", itsu: "ナビの帯の「設定」を押すと出ます" },
    { n: "もう一度読む", el: '#tgSetBox [data-bs="again"]', doko: OBI + "の「設定」の中", t: "いま帯に出ている案内を、初めから読み直します。", itsu: "ナビの帯の「設定」を押すと出ます" },
    { n: "読み上げを止める", el: "#tgBansoStop", doko: OBI + "の「設定」の中", t: "いま話している声を、そこで止めます。次の案内からは、また声が出ます。ずっと出さないときは「声を切る」を押してください。", itsu: "ナビの帯の「設定」を押すと出ます" },
    { n: "声を切る", b: ["声を入れる"], el: "#tgBansoVoice", doko: OBI + "の「設定」の中", t: "ナビの声を、出す・出さないに切り替えます。切っても、案内の文字は出ます。もう一度押すと戻ります。", itsu: "ナビの帯の「設定」を押すと出ます" },
    { n: "ナビはいらない", el: "#tgBansoEnd", doko: OBI + "の「設定」の中", t: "ナビの帯を閉じて、案内を終わります。画面の中身は変わりません。使い方を知りたいときは、画面の下に残る「❓ 使い方」から、いつでも開けます。", itsu: "ナビの帯の「設定」を押すと出ます" },
    { n: "声の大きさ", el: "#tgVolBox button, #tgVolBox input", kata: true, matome: true, doko: OBI + "の「音量」の中", t: "ナビの声を、小さく・大きくします。パソコン本体の音量は変わりません。", itsu: "ナビの帯の「音量」を押すと出ます" },
    { n: "次へ", el: '#tgBansoNext [data-bs="wnext"]', doko: OBI, t: "案内を、次の説明へ進めます。画面の中身は変わりません。", itsu: "順番に説明しているときに、ナビの帯に出ます" },
    { n: "閉じる", el: '#tgKiku [data-k="x"]', doko: KIKU, t: "質問の窓を閉じます。聞き取りと読み上げも止まります。やり取りは残りません。", itsu: "質問の窓を開くと出ます" },
    { n: "話して聞く", el: '#tgKiku [data-k="mic"]', kata: true, doko: KIKU, t: "声で質問するマイクです。赤く光っている間に話してください。話し終えると、自動で送ります。", itsu: "質問の窓を開くと出ます" },
    { n: "送る", el: '#tgKiku [data-k="send"]', doko: KIKU, t: "左の欄に書いた質問を送ります。答えは、窓の中に文字で出て、声でも読みます。", itsu: "質問の窓を開くと出ます" }
  ];

  /* ---------- 探す・見えているか ---------- */
  function moji(e){ return String(e.innerText || e.textContent || e.value || "").replace(/\s+/g, " ").trim(); }
  function sagasu(x){
    var el = x.el, r = [];
    try{
      if(typeof el === "function"){ r = el() || []; r = r.nodeType ? [r] : [].slice.call(r); }
      else { var k = el.split(" =~ "); r = [].slice.call(document.querySelectorAll(k[0])); if(k[1]) r = r.filter(function(e){ var t = moji(e); return k[1].split("|").some(function(w){ return t.indexOf(w) >= 0; }); }); }
    }catch(_){ r = []; }
    return r;
  }
  function tate(e){ while(e && e !== document.body){ if(getComputedStyle(e).position === "fixed") return e; e = e.parentElement; } return null; }
  function mieru1(e, oi){
    if(!e || !e.getClientRects().length) return false;
    if(e.checkVisibility && !e.checkVisibility()) return false;   /* 閉じている折りたたみの中 */
    if(getComputedStyle(e).visibility === "hidden") return false;
    if(oi && !oi.contains(e)) return false;
    var r = e.getBoundingClientRect();
    if(tate(e) && (r.right <= 1 || r.left >= window.innerWidth - 1 || r.bottom <= 1)) return false;   /* 画面の外にしまってある引き出し */
    return true;
  }
  /* 画面全体を覆っている窓。出ているときは、その中のボタンだけが押せる */
  function ooi(){
    var d = [].filter.call(document.querySelectorAll("dialog[open]"), function(e){ return e.getClientRects().length; }).pop(); if(d) return d;
    var u = UE.map(function(q){ return document.querySelector(q); }).filter(function(e){ return e && e.getClientRects().length && getComputedStyle(e).visibility !== "hidden"; }), W = window.innerWidth, H = window.innerHeight;
    [].forEach.call(document.body.children, function(e){
      if(e === B.el.bar || e === box || e.id === "tgTkB" || e.id === "tgNavi") return;
      var s = getComputedStyle(e); if(s.position !== "fixed" || s.display === "none" || s.visibility === "hidden" || s.pointerEvents === "none" || e.classList.contains("tv-dict-tip")) return;
      var r = e.getBoundingClientRect(); if(Math.min(r.right, W) - Math.max(r.left, 0) > W * .9 && Math.min(r.bottom, H) - Math.max(r.top, 0) > H * .8) u.push(e);
    });
    return u.sort(function(a, b){ return (+getComputedStyle(a).zIndex || 0) - (+getComputedStyle(b).zIndex || 0); }).pop() || null;
  }
  function zenbu(){ return L.concat(KYOTSU); }
  function mieru(){   /* いま見えているもの：[{ x:説明, e:要素 }] */
    var oi = ooi(), r = [];
    zenbu().forEach(function(x){
      var h = sagasu(x).filter(function(e){ return mieru1(e, B.el.bar.contains(e) && !(oi && oi.tagName === "DIALOG") ? null : oi); });
      if(h.length) r.push({ x: x, e: h[0], kazu: h.length });
    });
    return r;
  }

  /* ---------- 秘書に渡す中身 ---------- */
  function hira(t){ return String(t || "").normalize("NFKC").toLowerCase().replace(/[ァ-ヶ]/g, function(c){ return String.fromCharCode(c.charCodeAt(0) - 96); }).replace(/[\s、。，．・「」『』（）()?!？！…]/g, ""); }
  var ATARI = /^(です|ます|くだ|ださ|さい|ボタ|ぼた|たん|んの|のは|とき|する|した|して|には|から|どう|うや|やっ|って|たら|ると|なに|何が|こと|てく|つか|かい|使い|い方|方を|教え|えて|押す|すと|を押|どこ|にあ|ある|ある|ため|もの|この|その|画面|面の|知り|りた|たい|いで|でき|きま|ませ|せん|おし|しえ)$/;
  function futa(t){ var s = hira(t), o = {}; for(var i = 0; i + 2 <= s.length; i++){ var g = s.slice(i, i + 2); if(!ATARI.test(g)) o[g] = 1; } return Object.keys(o); }
  function ten(x, f, q){ var n = hira([x.n].concat(x.b || []).join(" ")), t = hira(x.doko + x.t), p = 0, s = hira(q); f.forEach(function(g){ if(n.indexOf(g) >= 0) p += 4; else if(t.indexOf(g) >= 0) p += 1; }); if(hira(x.n).length > 1 && s.indexOf(hira(x.n)) >= 0) p += 20; return p; }
  function namae(v){ var t = v.x.kata || v.x.matome ? "" : kirei(moji(v.e)); return t && t.length <= 40 && [v.x.n].concat(v.x.b || []).some(function(n){ return hira(t).indexOf(hira(n)) >= 0; }) ? t : v.x.n; }   /* 状態で変わる名前は、いまの画面の文字で言う。会社名などが混じるもの（まとめ）は、表の名前で言う */
  function kirei(t){ return String(t || "").replace(/[\u2190-\u21ff\u2300-\u27bf\u2b00-\u2bff\ufe0f]|[\ud83c-\ud83e][\udc00-\udfff]|[›‹»«＋▾▸]/g, "").replace(/\s+/g, " ").trim(); }
  function bun(q){
    var v = mieru(), f = futa(q), d = v.map(function(y, i){ return { y: y, i: i, p: ten(y.x, f, q) }; }).sort(function(a, b){ return b.p - a.p || a.i - b.i; }), o = [], n = 0, top = d.length ? d[0].p : 0;
    d.forEach(function(z){ var s = "・「" + namae(z.y) + "」（場所：" + z.y.x.doko + "）" + z.y.x.t + (z.y.e.disabled ? "いまは、押せない状態。" : ""); if((top ? z.p > 0 && o.length < 12 : true) && n + s.length < 3200){ o.push(s); n += s.length; } });
    var de = {}; v.forEach(function(y){ de[y.x.n + y.x.doko] = 1; });
    var nai = f.length ? zenbu().filter(function(x){ return x.itsu && !de[x.n + x.doko]; }).map(function(x){ return { x: x, p: ten(x, f, q) }; }).filter(function(z){ return z.p >= 8 && z.p >= top * .6; }).sort(function(a, b){ return b.p - a.p; }).slice(0, 4) : [];
    return "\n\n【いま見えているボタンの使い方】\n" + (o.join("\n") || "（見えているボタンはありません）")
      + "\n【いま見えているボタンの名前（全部）】" + v.map(namae).join("／").slice(0, 1600)
      + (nai.length ? "\n【いまは見えていないボタン（出し方だけを伝える）】\n" + nai.map(function(z){ return "・「" + z.x.n + "」：" + z.x.itsu + "。出た後の使い方：" + z.x.t; }).join("\n") : "");
  }
  var KIMARI = "画面のボタンや欄の使い方は、あなたが自分で最後まで答える係です。聞かれたら、下の【いま見えているボタンの使い方】を使い、どこにあるか、押すと何が起きるか、いつ使うか、押した後どうするかを、続けて話してください。取り消せないもの・外へ送るもの・お金に関わるものは、そのことも必ず伝えてください。"
    + "使い方の質問を、管理者・事務局・ほかの人・ほかの画面に聞くように言って終わらせないでください。「使い方」の引き出しやボタンを見るようにとだけ言って終わらせることもしないでください。【いま見えているボタンの名前（全部）】に無いボタンや引き出しを、あるように案内しないでください。いま見えていないものは、「いまは出ていません」と言って、出し方を伝えてください。"
    + "下の説明にも書かれていないことは、作らずに「そこは、私にもまだ分かりません」と正直に言い、いちばん近いボタンの説明を伝えてください。使い方を聞かれただけのときは、ボタンを押さないでください。";

  /* ---------- 見た目 ---------- */
  var css = document.createElement("style");
  css.textContent = "#tgTk{position:fixed;right:10px;z-index:10004;box-sizing:border-box;width:min(460px,calc(100vw - 20px));display:flex;flex-direction:column;background:#fff;color:#16213a;border:2px solid #1f5aa6;border-radius:12px;box-shadow:0 10px 30px rgba(22,33,58,.28);font:15px/1.7 'Noto Sans JP','Hiragino Sans','Yu Gothic UI',Meiryo,sans-serif;text-align:left;overflow:hidden}"
    + "#tgTk [hidden]{display:none!important}#tgTk .hd{display:flex;align-items:center;gap:8px;padding:6px 12px;background:#eef4fc;flex:0 0 auto}#tgTk .hd b{flex:1;min-width:0;font-size:16px}"
    + "#tgTk button{font:inherit;color:#16213a;background:#fff;border:1px solid #c9d1dc;border-radius:8px;padding:5px 14px;min-height:36px;margin:0;width:auto;cursor:pointer;box-shadow:none;letter-spacing:0;text-align:left}#tgTk button:hover{background:#eef4fc}"
    + "#tgTk .li{display:flex;flex-direction:column;min-height:0;flex:1 1 auto}#tgTk .ue{padding:8px 12px 4px;flex:0 0 auto}#tgTk .ue div{font-size:13px;color:#5f6b7a}#tgTk input{box-sizing:border-box;width:100%;font:inherit;font-size:16px;padding:6px 10px;border:1px solid #8fa3bd;border-radius:8px;background:#fff;color:#16213a}"
    + "#tgTk .ls{overflow:auto;padding:0 12px 12px;min-height:0}#tgTk h4{margin:10px 0 4px;font-size:13px;font-weight:bold;color:#1f5aa6;border-bottom:1px solid #d9e3f2;background:none;padding:0;text-align:left}#tgTk .ls button{display:block;width:100%;margin:0 0 4px;overflow-wrap:anywhere}#tgTk .nai{font-size:14px;color:#444;margin:4px 0}"
    + "#tgTk .se{padding:8px 14px 12px;overflow:auto}#tgTk .se .na{font-size:18px;font-weight:bold;overflow-wrap:anywhere}#tgTk .se .do{font-size:14px;color:#1f5aa6}#tgTk .se .tx{margin:4px 0 10px;font-size:16px;line-height:1.8}#tgTk .se .bt{display:flex;flex-wrap:wrap;gap:6px}#tgTk .se .bt .go{background:#1f5aa6;border-color:#1f5aa6;color:#fff;font-weight:bold}"
    + "#tgTkB{position:fixed;left:50%;bottom:10px;transform:translateX(-50%);z-index:9996;font:bold 14px/1.6 'Noto Sans JP','Hiragino Sans','Yu Gothic UI',Meiryo,sans-serif;color:#1f5aa6;background:#fff;border:2px solid #1f5aa6;border-radius:999px;padding:5px 16px;margin:0;width:auto;cursor:pointer;box-shadow:0 3px 10px rgba(22,33,58,.2)}#tgTkB[hidden]{display:none!important}"
    + ".tgTkD{float:right;font:bold 13px/1.6 inherit;color:#1f5aa6;background:#fff;border:1px solid #1f5aa6;border-radius:999px;padding:3px 12px;margin:0 0 6px 8px;cursor:pointer}"
    + "@media (max-width:640px){#tgTkB{left:auto;right:64px;transform:none}#tgTk{right:6px;width:calc(100vw - 12px)}#tgTk .se .tx{font-size:15px}}"
    + "body.presenMode #tgTkB{display:none!important}@media print{#tgTk,#tgTkB,.tgTkD{display:none!important}}";
  document.head.appendChild(css);

  var chii = document.createElement("button"); chii.type = "button"; chii.id = "tgTkB"; chii.textContent = "❓ 使い方"; chii.title = "いま画面に出ているボタンの使い方を見ます"; chii.hidden = true;
  chii.addEventListener("click", function(){ box ? tojiru() : hiraku(); });

  /* ---------- 一覧 ---------- */
  function tsukuru(){
    box = document.createElement("div"); box.id = "tgTk"; box.setAttribute("role", "dialog"); box.setAttribute("aria-label", "使い方");
    box.innerHTML = '<div class="hd"><b>❓ 使い方</b><button type="button" data-tk="x">閉じる</button></div>'
      + '<div class="li"><div class="ue"><div>いま画面に出ているボタンです。知りたいものを押してください。</div><input type="text" autocomplete="off" aria-label="ボタンを絞り込む" placeholder="名前で絞り込む（例：保存）"></div><div class="ls"></div></div>'
      + '<div class="se" hidden><div class="na"></div><div class="do"></div><div class="tx"></div><div class="bt"><button type="button" class="go" data-tk="back">一覧に戻る</button><button type="button" data-tk="again">もう一度聞く</button></div></div>';
    box.addEventListener("click", function(ev){
      var k = ev.target.closest && ev.target.closest("button"); if(!k) return; k = k.getAttribute("data-tk"); if(!k) return;
      if(k === "x") tojiru(); else if(k === "back") modoru(); else if(k === "again"){ if(ima) hanasu(ima); } else setsumei(box._l[+k]);
    });
    box.querySelector("input").addEventListener("input", kaku);
    ["pointerdown", "keydown"].forEach(function(e){ box.addEventListener(e, function(ev){ if(ev.key !== "Escape") ev.stopPropagation(); }); });
  }
  function oku(){   /* 帯の下に置く。帯が無いときは画面の上。光っている所に重なるときは、下へ移す */
    if(!box) return; var dl = box.closest("dialog"), h = !dl && B.el.bar.style.display !== "none" ? B.el.bar.offsetHeight : 0, H = window.innerHeight;
    box.style.top = (h + 6) + "px"; box.style.bottom = "auto"; box.style.maxHeight = Math.max(180, H - h - 20) + "px";
    if(!ima) return;
    box.style.maxHeight = Math.max(170, Math.round((H - h) * .55)) + "px";
    var r = ima.e.getBoundingClientRect(), b = box.getBoundingClientRect();
    if(r.width && r.left < b.right && r.right > b.left && r.top < b.bottom && r.bottom > b.top){ box.style.top = "auto"; box.style.bottom = "8px"; }
  }
  var mae = "";
  function kaku(){
    if(!box) return; var q = hira(box.querySelector("input").value), v = mieru(), ls = box.querySelector(".ls"), y = ls.scrollTop, mi = {}, naka = {}; box._l = v;
    v.forEach(function(a, i){ naka[a.x.n + a.x.doko] = 1; if(q && hira(namae(a) + (a.x.b || []).join("") + a.x.doko + a.x.t).indexOf(q) < 0) return; (mi[a.x.doko] = mi[a.x.doko] || []).push(i); });
    ls.textContent = ""; var ks = Object.keys(mi);
    ks.forEach(function(d){ var h = document.createElement("h4"); h.textContent = d; ls.appendChild(h);
      mi[d].forEach(function(i){ var b = document.createElement("button"); b.type = "button"; b.setAttribute("data-tk", i); b.textContent = namae(v[i]); ls.appendChild(b); }); });
    function nai(t){ var p = document.createElement("div"); p.className = "nai"; p.textContent = t; ls.appendChild(p); }
    if(!ks.length) nai(q ? "いま見えているボタンの中には、ありません。" : "いま見えているボタンは、ありません。");
    if(q){ var o = zenbu().filter(function(x){ return x.itsu && !naka[x.n + x.doko] && hira(x.n + (x.b || []).join("")).indexOf(q) >= 0; }).slice(0, 6);
      if(o.length){ var h2 = document.createElement("h4"); h2.textContent = "いまは出ていないボタン"; ls.appendChild(h2); o.forEach(function(x){ nai("「" + x.n + "」：" + x.itsu + "。"); }); } }
    ls.scrollTop = y; mae = v.map(function(a){ return namae(a); }).join("/");
  }
  function hiraku(d){
    if(!box) tsukuru(); var oya = d && d.nodeType ? d : document.body; if(box.parentNode !== oya) oya.appendChild(box);
    ima = null; prev = prev || document.querySelector(".tgGlow"); box.querySelector(".se").hidden = true; box.querySelector(".li").hidden = false;
    var i = box.querySelector("input"); if(!iv){ i.value = ""; }
    kaku(); oku(); shirushi(true);
    if(!iv) iv = setInterval(function(){ if(!box) return; if(!ima && mieru().map(namae).join("/") !== mae) kaku(); if(!ima) oku(); }, 1000);
  }
  function modoru(){ B.stop(); hiraku(box.parentNode === document.body ? null : box.parentNode); }
  function tojiru(){
    if(!box) return; clearInterval(iv); iv = 0; if(ima) B.stop(); ima = null; box.remove(); box = null; document.documentElement.style.scrollPaddingTop = "";
    B.glow(null); if(prev && prev.isConnected && B.el.bar.style.display !== "none") prev.classList.add("tgGlow"); prev = null; B.yasumi(false); shirushi(false);
  }
  function shirushi(v){ [id("tgBansoTsukai"), chii].forEach(function(b){ if(b) b.setAttribute("aria-expanded", v ? "true" : "false"); }); }
  function koeBun(v){ return "「" + namae(v) + "」は、" + v.x.doko + "にあります。" + v.x.t + (v.e.disabled ? "いまは、押せない状態です。" : ""); }
  function setsumei(v){
    if(!v) return; if(!v.e.isConnected || !mieru1(v.e, null)){ kaku(); return; }
    ima = v; box.querySelector(".li").hidden = true; box.querySelector(".se").hidden = false;
    box.querySelector(".na").textContent = "「" + namae(v) + "」"; box.querySelector(".do").textContent = "場所：" + v.x.doko;
    box.querySelector(".tx").textContent = v.x.t + (v.e.disabled ? "いまは、押せない状態です。" : "");
    B.yasumi(true); try{ if(window.TriVoice && window.TriVoice.stopListen) window.TriVoice.stopListen(true); }catch(_){}
    oku(); document.documentElement.style.scrollPaddingTop = (box.getBoundingClientRect().bottom + 10) + "px";
    B.glow(v.e); setTimeout(oku, 700); setTimeout(oku, 1500); hanasu(v);
  }
  function hanasu(v){ B.stop(); B.say(koeBun(v), { wake: true }); }
  document.addEventListener("keydown", function(ev){ if(ev.key === "Escape" && box) tojiru(); });
  window.addEventListener("resize", oku);

  /* 小さなボタン：帯が出ていない間だけ（ご挨拶の画面・認証コードの入口・大きい窓が出ている間は出さない） */
  function miseru(){
    if(!L.length) return;
    if(!chii.parentNode && document.body) document.body.appendChild(chii);
    var tj = document.documentElement.className.indexOf("openLocked") >= 0 || id("openGate");
    chii.hidden = !!(tj || id("tgNavi") || B.el.bar.style.display !== "none");
    if(box && !box.closest("dialog") && (tj || id("tgNavi"))) tojiru();
    [].forEach.call(document.querySelectorAll("dialog[open]"), function(d){   /* 画面の上に重なる窓の中からも開けるように */
      if(d.querySelector(".tgTkD")) return; var b = document.createElement("button"); b.type = "button"; b.className = "tgTkD"; b.textContent = "❓ 使い方"; b.addEventListener("click", function(ev){ ev.preventDefault(); if(box && box.parentNode === d) tojiru(); else { if(box) tojiru(); hiraku(d); } });
      d.insertBefore(b, d.firstChild); d.addEventListener("close", function(){ if(box && box.parentNode === d) tojiru(); });
    });
  }

  window.TriTsukai = function(list, o){
    if(window.self !== window.top) return;
    L = L.concat(list || []); if(o && o.ue) UE = UE.concat(o.ue);
    var b = id("tgBansoTsukai"); b.style.display = ""; if(!b._tk){ b._tk = 1; b.addEventListener("click", function(){ box ? tojiru() : hiraku(); }); setInterval(miseru, 500); }
    miseru();
  };
  Object.assign(window.TriTsukai, { version: "1.0", KIMARI: KIMARI, bun: bun, mieru: mieru, hyou: zenbu, sagasu: sagasu, hiraku: hiraku, tojiru: tojiru,
    aru: function(){ return L.length > 0; },
    /* 試験用：その要素を説明している行（無ければ null） */
    dare: function(e){ var h = zenbu().filter(function(x){ return sagasu(x).some(function(m){ return m === e || (x.matome && m.contains(e)) || e.contains(m) && e.tagName === "LABEL"; }); }); return h[0] || null; } });
})();
