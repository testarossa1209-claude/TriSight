/* =====================================================================
   TriBansoHajime.js — 声の伴走の始め方の共通部品（2026-12-30・宏史さんの指示「この仕様はトライサイトシリーズすべてに付ける」）

   TriBanso.js（帯・光る枠・声・ご挨拶）の後に読み込む。画面の側は、名前と案内の順番と使い方だけを渡す。
       TriBansoHajime({ nanori:"こちらは、（目的の分かるシステム名）、〇〇です。", saki:"それでは、□□に参りましょう。", id:"tritask", namae:…, honrai:…, hajime:…, hajimetai:…, chui:…, note:…, kimari:…, tsukaikata:"…",
                        steps:[…]（tour の段） または walk:function(){ return […]; }（ひと回り）,
                        kagi:true（認証コードの入口が無い画面）, modori:/…/（ここから来たら「戻り」とみなす画面） });

   ■ 出し方（全部の画面で同じ）
     ・その端末で、その日に初めて開いたときだけ。
     ・認証コードの入口が閉じている間と、ほかの窓が出ている間は待つ。入口の無い画面（kagi:true）は、確かめ済みの端末でだけ出す。
     ・ほかの画面から続きの作業で来たときは、ご挨拶を省き、下の帯の案内だけを出す（手を止めない）。
     ・ブラウザの「戻る」で来たとき、ほかの画面の中に埋め込まれているとき（夜の自動処理など）は、何も出さない。
   ■ 守り
     ・あずさに渡すのは、画面ごとに書いた使い方の説明だけ。画面に出ている中身（会社名・お名前・金額など）は渡さない。
     ・段の言葉にも、案件や会社の名前を入れない。
   ===================================================================== */
(function(){
  "use strict";
  var HOKA = {
    trigate: ["トライゲイト", "TriGate.html", "補助金・助成金を探す、申請する"],
    tritime: ["トライタイム", "TriTime.html", "予定、訪問、勤務のスケジュール"],
    trisight: ["トライサイト", "TriSight_v5.html", "経営や業務の問題、施策の相談"],
    trireward: ["トライリワード", "TriReward.html", "介護・障害の処遇改善加算の計算や届出"],
    trirobo: ["トライサイトロボ", "TriRobo.html", "各画面の使い方、操作の質問"],
    tritalk: ["トライトーク", "TriTalk.html", "調べ物、文章の相談、そのほか自由な相談"]
  };
  var IRIGUCHI = /\/(index\.html|TriBase\.html)?$/;   /* 表札などの入口から来たときは「初めから」 */
  function seen(el){ return !!(el && el.getClientRects().length); }
  function lg(k){ try{ return localStorage.getItem(k) || ""; }catch(_){ return ""; } }
  function moto(){ try{ var u = new URL(document.referrer); return u.origin === location.origin && u.pathname !== location.pathname ? u.pathname : ""; }catch(_){ return ""; } }
  function modotta(){ try{ return performance.getEntriesByType("navigation")[0].type === "back_forward"; }catch(_){ return false; } }

  window.TriBansoHajime = function(o){
    var B = window.TriBanso; if(!B || window.self !== window.top) return;
    var hoka = {}; Object.keys(HOKA).forEach(function(k){ if(k !== o.id) hoka[k] = HOKA[k]; });
    /* 名乗り：画面の名前 → あずさがナビをすること・いらないときに押すボタン → 最初にすること（言葉はトライゲイト・トライタイムと同じ） */
    var nanori = o.nanori + "ここからは、私、{名}がナビゲートします。ナビがいらない場合は、「ナビはいらない」を押してください。" + o.saki;
    B.setup({ voiceKey: o.id + "_banso_koe", nanori: nanori,
      henji: { namae: o.namae, honrai: o.honrai, hajime: o.hajime, hajimetai: o.hajimetai, chui: o.chui || "", hoka: hoka },
      onAsk: B.askBox({
        note: o.note || "", kata: true,
        rule: "あなたは今、「" + o.namae + "」の画面の横で、お使いの方に使い方だけを案内しています。下の【使い方】に書かれていることだけで答え、書かれていないことは推測で言わず、この画面のご案内では分からないと正直に伝えてください（下の【あなたは画面を動かせます】にある操作は、頼まれたらしてかまいません）。"
          + "押す場所を案内するときは、【使い方】にあるボタンの名前だけを「」で示してください。欄に書くよう頼まれた言葉は、操作の中に入れてかまいません。会社名・人の名前・金額を聞いても、答えの中で繰り返さないでください。" + (o.kimari || ""),
        context: function(){ return "【使い方】\n" + o.tsukaikata; }
      }) });
    var DAY = "tribanso_" + o.id + "_day", today = new Date().toDateString(), kita = moto();
    if(lg(DAY) === today || modotta() || (o.modori && o.modori.test(kita))) return;
    if(o.kagi && !["trigate", "trisight", "tritask", "tritime"].some(function(p){ return lg("trisight_open_" + p) === "1"; })) return;
    var tsuzuki = (!!kita && !IRIGUCHI.test(kita)) || /[?&](case|focus)=/.test(location.search), ok = 0;
    (function wait(){
      var shut = document.documentElement.className.indexOf("openLocked") >= 0 || [].some.call(document.querySelectorAll("#openGate,dialog[open]"), seen);
      ok = shut ? 0 : ok + 1;
      if(ok < 4){ setTimeout(wait, 500); return; }   /* 窓が続けて出ることがあるので、2秒続けて何も出ていないのを見てから */
      try{ localStorage.setItem(DAY, today); }catch(_){}
      if(o.steps) B.tour(o.steps, { hello: tsuzuki ? false : undefined });
      else if(tsuzuki) B.walk(o.walk());
      else B.hello(function(){ var st = o.walk(); st[0].subs.unshift({ el: B.el.end, text: nanori }); B.walk(st); });
    })();
  };
  window.TriBansoHajime.seen = seen;
})();
