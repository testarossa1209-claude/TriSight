/* =====================================================================
   TriTimeAnnai.js — トライタイムの、画面ごとのつかさの案内（2026-12-31）
   宏史さんの指摘（12/31 10:09）「つかさのナビですが、最初の部分だけ説明をしてその他の部分の説明はなにもありません」。

   ・開くと、その端末に出ているタブと引き出しを全部、短い一文ずつ紹介する（ひと回り）。続けて、いま開いている画面の使い方を案内する。
   ・タブや引き出しを開くと、その画面で押す所を、声・帯の文字・光る枠で順に案内する。別の画面へ移ると、前の案内は止めて新しい画面の案内に替える。
   ・声は、同じ日に同じ画面では1回だけ。もう一度は、帯の「もう一度読む」か、つかさの絵に「この画面の使い方」と聞く。
   ・文字を書き始めた時・話している時は、案内を止めて待つ。続きは、帯の「続きを聞く」で聞ける。
   ・帯の「使い方」を押すと、いまの画面のボタンの一覧と説明が出る。押すと、その場所が光り、声で説明する（表は下の HYO）。
   ・見えていない所（職員の端末に出さない所・閉じている所）は案内しない。

   ■ 案内の文の決まり
     ・ボタンの名前は、画面の文字と一字も違えない（試験 test_TriTime_annai.py が、「」の中の名前が画面にあるかを確かめる）。
     ・無い操作は書かない。利用者さんのお名前・記録は読まない（文に書いてあるもののほかは読まない）。
     ・経営企画事務職で出る所には「訪問」と書かない。
     ・部署で呼び方の変わる言葉（看護師／ヘルパーなど）は使わず、「職員」「利用者さん」と書く。
   ===================================================================== */
(function(){
  "use strict";
  if(window.TriTimeAnnai) return;
  var MITA = "tritime_annai_mita";
  function id(x){ return document.getElementById(x); }
  function seen(e){ return !!(e && e.getClientRects().length); }
  function pick(x){ var e = null; try{ e = typeof x === "function" ? x() : x && document.querySelector(x); }catch(_){} return e || null; }
  function office(){ return !!(window.ttOffice && window.ttOffice()); }
  /* 2026-12-31（宏史さんの指摘 11:59）：経営企画事務職で「私の予定」を使う端末。自分の予定を直す所は仮スケジュール表ではない */
  function watashiNo(){ try{ return office() && localStorage.getItem("tritime_zreg") === "1"; }catch(e){ return false; } }
  function moji(q){ var e = document.querySelector(q); return e ? e.textContent.trim() : ""; }
  function card(q){ return function(){ var e = document.querySelector(q), c = e && e.closest(".card"); return c && c.querySelector("h2") || null; }; }   /* 枠の見出し */

  /* マイクがあるか。無い端末では「声で」と勧めず、文字で書く方を案内する */
  var MIC = true;
  function mic(){
    try{ navigator.mediaDevices.enumerateDevices().then(function(l){ MIC = l.some(function(d){ return d.kind === "audioinput"; }); }).catch(function(){}); if(!navigator.mediaDevices) MIC = false; }catch(_){ MIC = false; }
  }
  function koe(aru, nai){ return function(){ return MIC ? aru : nai; }; }

  /* ---------- ひと回り（その端末に出ているものだけ） ---------- */
  var TAB = {
    nogi: "職員の評価や出勤のようすを見る画面です。",
    mysch: "ご自分の予定と、助成金の期限、連絡板だけを並べた画面です。",
    plan: function(){ return office() ? "ご自分の予定や、連絡板を見る画面です。" : "毎日いちばん使う画面です。1日の予定と地図、連絡板を見ます。"; },
    pt: "利用者さんの住所や希望の曜日を入れる画面です。",
    intake: "キャンセルの連絡を受けたら、ここに入れます。",
    course: "利用者さんごとの経過を残し、見返す画面です。",
    report: "計画書と報告書の下書きを作ります。",
    admin: "キャンセルの状況や、出勤と実績を月ごとに見ます。",
    slip: "カイポケの伝票を読み込み、予定や記録と突き合わせます。",
    model: "目標の売上に届く組み方と、稼働率を見ます。",
    mihon: "目標の売上から、1週間の組み方の見本を作ります。",
    req: "ご要望と、間違いの修正のお願いを送ります。",
    josei: "助成金の診断と、申請の予定を管理します。",
    setup: "職員や休み、この端末の設定を入れる画面です。"
  };
  var HIKI = [   /* [body に付く印, つまみ, ひと回りの文] */
    ["jl", "jlTab", "いま開いている画面の項目が並びます。押すと、その項目へ飛びます。"],
    ["mn", "mnTab", "この画面の使い方を調べられます。分からない言葉を打って探せます。"],
    ["os", "osTab", function(){ return document.body.classList.contains("ngMode") ? "連絡板の知らせを見て、出す所です。" : "利用者さんへ、今日の予定を携帯のメッセージで知らせます。"; }],
    ["rq", "rqTab", "ご要望と、間違いの修正のお願いを送れます。"],
    ["pl", "plTab", "その週の予定を、日ごとに並べて見ます。"],
    ["jm", "jmTab", "左の「目次」と同じものです。"],
    ["ss", "ssTab", function(){ return watashiNo() ? "部署の職員の予定を組む表です。ご自分の予定は、ここではなく「私の予定」で入れて、直します。" : "訪問の予定を組むときと直すときは、ここを使います。"; }],
    ["kp", "kpTab", "番号と氏名の対照表です。番号やふりがなで探せます。"],
    ["nm", "nmTab", "2名体制の方の一覧です。"],
    ["nv", "nvTab", "新しい利用者さんの希望に、空きがあるかを探します。"],
    ["ev", "evTab", "いまの予定に点数を付け、組み替えの案を出します。"],
    ["kc", "kcTab", "会社として済ませることや、給与の日、助成金の期限、行事をまとめた所です。"],
    ["ko", "koTab", "買った物と支払い、届く日、領収書のことを残す所です。"]
  ];
  function val(x){ return typeof x === "function" ? x() : x; }
  /* 言語（TriTimeKotoba.js・2027-01-02）。案内の段に en があり、英語が選ばれている時だけ、英語で出して英語で読む */
  var K = window.TriTimeKotoba || null, E = K ? K.BUN : {};
  /* 出すのは、野木画面を登録した端末だけ（2027-01-02 8:48 の宏史さんの指示「実際に職員の端末には翻訳機能はいりません」） */
  function kotobaOk(){ try{ return !!K && localStorage.getItem("tritime_zreg") === "1"; }catch(e){ return false; } }
  function eigo(){ return kotobaOk() && K.ima() === "en"; }
  function tabEn(k, na){ return K ? K.shokai(K.TAB[k], na, office()) : ""; }
  function hikiEn(k, na){ return K ? K.shokai(K.HIKI[k], na, k === "os" ? document.body.classList.contains("ngMode") : k === "ss" && watashiNo()) : ""; }
  function dasu(t, en){   /* 帯の文字：英語の時は、上に英語・下にもとの日本語 */
    var e = eigo(); B.el.bar.classList.toggle("ttkEn", e && !!en);
    B.text(e && en ? en : t);
    if(e) { if(en){ B.note("x"); B.el.sub.textContent = moto(t); } else B.note("この説明の英語は、まだ準備中です。"); } else B.note("");
  }
  function moto(t){ var v = B.na(t); return v.replace(/\{呼\}/g, ""); }
  function hitomawari(){
    var L = [{ obi: true, el: function(){ return window.TriBanso.el.end; }, t: "こちらは、" + (office() ? "" : "訪問・勤務") + "スケジュール管理システム、トライタイムです。ここからは、私、{名}がナビゲートします。ナビがいらない場合は、「ナビはいらない」を押してください。それでは、画面をひと回りご紹介します。", en: (office() ? E.hajimeOffice : E.hajimeVisit) + E.iranai + E.mawari }];
    if(document.querySelectorAll("#deptBar button, #deptBar select").length && seen(id("deptBar"))) L.push({ el: "#deptBar", t: "いちばん上の「使う部署」です。ご自分の部署になっているか、確かめてください。", en: E.busho });
    var tb = [].filter.call(document.querySelectorAll("#tabs button"), seen);
    tb.forEach(function(b, i){ var k = b.getAttribute("data-tab"); if(TAB[k]) L.push({ el: function(){ return b; }, t: (i ? "" : "上に並んでいるのは、画面を切り替えるボタンです。") + "「" + b.textContent.trim() + "」は、" + val(TAB[k]), en: (i ? "" : E.tabs) + tabEn(k, b.textContent.trim()) }); });
    var saki = { "左": 0, "右": 0 };
    HIKI.forEach(function(h){
      var b = id(h[1]); if(!seen(b)) return;
      var g = b.getBoundingClientRect().left < window.innerWidth / 2 ? "左" : "右", hajime = !saki[g]++;
      if(h[0] === "jm" && !(seen(id("jlTab")) && id("jlTab").getBoundingClientRect().left < window.innerWidth / 2)) h = [h[0], h[1], HIKI[0][2]];
      L.push({ el: function(){ return b; }, t: (hajime ? g + "の端は、横に開く引き出しです。" : "") + "「" + (b.getAttribute("aria-label") || b.textContent).trim() + "」は、" + val(h[2]), en: (hajime ? (g === "左" ? E.hidari : E.migi) : "") + hikiEn(h[0], (b.getAttribute("aria-label") || b.textContent).trim()) });
    });
    L.push({ el: null, t: "ひと回りのご紹介は以上です{呼}。どの画面も、開くと使い方をご案内します。分からないことがあったら、私の絵を押して、いつでも聞いてください。", en: E.owari });
    return L;
  }

  /* ---------- 初心者ナビ（2026-12-31・宏史さんの決定。使った日が30回目になるまで。数え方は TriTime.html の ttShoshin） ----------
     帯に、毎日使う3つのボタンをいつも出しておく。予定の画面では全部の説明をせず、今日の訪問 → 記録 → キャンセルだけを案内する。
     6回目からは、ほかの画面を1回に1つずつ紹介する。手が止まったら、いつもの半分（15秒）で声をかける */
  var SHO = null;   /* 帯のボタンの並び */
  function shoshin(){ return window.ttShoshin ? window.ttShoshin() : null; }
  function kirokuA(){ var c = id("cardNr"), a = c && c.querySelector('a[href^="TriCare_NursingRecord"]'); return a && getComputedStyle(c).display !== "none" ? a : null; }
  function shoObi(s){
    B.setup({ machi: s ? 15000 : 30000 });
    if(SHO){ SHO.remove(); SHO = null; } if(!s) return;
    SHO = document.createElement("div"); SHO.id = "ttaSho"; SHO.style.cssText = "display:flex;flex-wrap:wrap;gap:8px;margin-top:6px";
    SHO.innerHTML = '<button type="button" class="go" data-tts="kyou">今日の訪問</button>' + (kirokuA() ? '<button type="button" class="go" data-tts="kiroku">記録を書く</button>' : "") + '<button type="button" data-tts="cancel">キャンセルになった</button>';
    B.el.sub.parentNode.appendChild(SHO);
  }
  function shoB(k){ return function(){ return SHO && SHO.querySelector('[data-tts="' + k + '"]'); }; }
  function shoMawari(s){
    var L = [{ obi: true, el: function(){ return s.n === 1 ? B.el.end : null; }, t: s.n === 1
      ? "こちらは、訪問・勤務スケジュール管理システム、トライタイムです。ここからは、私、{名}がナビゲートします。ナビがいらない場合は、「ナビはいらない」を押してください。はじめのうちは、毎日使う所だけを、一つずつご案内します。"
      : "今日で、" + s.n + "回目です。今日も、一つずつご案内します。" }];
    L.push({ el: "#td_week", t: "今日の訪問は、この表で見ます。色の付いた列が、今日です。札に、時刻と利用者さんが出ています。" });
    L.push({ el: "#td_map", t: "地図には、今日の訪問先が番号で出ています。番号の順に回ります。" });
    if(kirokuA()) L.push({ obi: true, el: shoB("kiroku"), t: "訪問が終わったら、「記録を書く」を押してください。看護記録の画面が開きます。" });
    L.push({ obi: true, el: shoB("cancel"), t: "キャンセルの連絡を受けたら、「キャンセルになった」を押してください。" });
    if(s.n > 5){
      var x = [].filter.call(document.querySelectorAll("#tabs button"), function(b){ var k = b.getAttribute("data-tab"); return seen(b) && TAB[k] && k !== "plan" && k !== "intake"; }).map(function(b){ return [b, val(TAB[b.getAttribute("data-tab")])]; })
        .concat(HIKI.filter(function(h){ return h[0] !== "jm" && seen(id(h[1])); }).map(function(h){ return [id(h[1]), val(h[2])]; }));
      if(x.length){ var y = x[(s.n - 6) % x.length]; L.push({ el: function(){ return y[0]; }, t: "今日は、もう一つ覚えましょう。「" + (y[0].getAttribute("aria-label") || y[0].textContent).trim() + "」は、" + y[1] }); }
    }
    L.push({ el: "#ttClose", t: "使い終わったら、いちばん上の「トライタイムを閉じる」を押してください。" });
    L.push({ obi: true, el: function(){ return id("tgBansoKao"); }, t: "分からないときは、私の絵を押して、何でも聞いてください。" });
    return L;
  }
  /* 予定の画面で待っている時の一言（声は、手が止まった時だけ） */
  function shoMachi(){ B.end(true); B.stop(); last = { k: "plan" }; B.text(kirokuA() ? "今日の訪問を見て、お出かけください。訪問が終わったら、「記録を書く」を押してください。" : "今日の訪問を見て、お出かけください。分からないときは、私の絵を押してください。");
    B.note(""); B.el.next.innerHTML = botan(["mata", "もう一度聞く"]); }
  /* 30回目に聞く */
  var KIKU30 = "まだ、不安なところはありますか？「あります」か「大丈夫です」の、どちらかを押してください。";
  function shoKiku(){
    var t = KIKU30;
    yameru(); B.end(true); B.stop(); B.text(t); B.note(""); if(SHO) SHO.style.display = "none"; B.el.next.innerHTML = botan(["fuan", "あります", 1]) + botan(["daijobu", "大丈夫です", 1]); B.say(t);
  }
  function shoKotae(k){
    window.ttShoshinKotae(k === "daijobu" ? "ok" : "mada"); B.stop();
    if(k === "daijobu"){ shoObi(null); hajimeru("", [{ el: null, t: "ありがとうございます。今日から、いつもの案内に替わります。分からないことがあったら、私の絵を押して、いつでも聞いてください。" }], 0, function(){ mae = ima(); if(mae && !sumi(mae)) hiraita(mae); }); return; }
    shoObi(shoshin()); B.text("分かりました。これまでどおり、一つずつご案内します。不安なところを、聞かせてください。"); B.el.next.innerHTML = botan(["mata", "もう一度聞く"]); id("tgBansoKao").click();
  }
  /* 案内を始める。使う人が替わった時（共用の端末）も、ここから始め直す */
  var DARE = "";
  function dare(){ var m = window.ttMe && window.ttMe(); return m ? m.id : ""; }
  function kidou(){
    var s = shoshin(); DARE = dare(); mae = ima(); shoObi(s);
    if(!s){ var L = hitomawari(); if(sumi(tourKey(null))){ hiraita(mae); return; } tourSuru(null, L, dokomade(tourKey(null), L.length), function(){ hiraita(mae = ima()); }); return; }
    if(s.kiku){ shoKiku(); return; }
    if(sumi("_sho" + DARE)){ hiraita(mae); return; }
    var M = shoMawari(s); tourSuru(s, M, dokomade(tourKey(s), M.length), function(){ hiraita(mae = ima()); });
  }

  /* ---------- 画面ごとの案内。[光らせる所, 文]。見えていない所は飛ばす ---------- */
  var G = {
    watashi: [
      ["#my_box h2", "「私の予定」です。ご自分の予定を見て、入れて、直す所です。"],
      ["#my_box .myKiri", "見え方は、「1日」「1週間」「1か月」から選びます。1週間の表で日を押すと、その日の予定が開きます。"],
      ["#my_pick", function(){ return "日を替えるときは、「" + moji("#my_prev") + "」「" + moji("#my_next") + "」を押すか、日付を選びます。「今日」を押すと、今日に戻ります。"; }],
      ["#my_t1", "予定を入れるときは、日を選んでから、始まりと終わりの時刻を選びます。日付を書く必要はありません。"],
      ["#my_text", "次に用件を書いて、右の「入れる」を押します。ほかの予定と重なるときは、入れる前にお知らせします。"],
      ["#my_mic", koe("声で入れるときは「🎤 話して入れる」を押して、時刻と用件を話してください。", "「🎤 話して入れる」は、マイクのある端末で使えます。この端末ではマイクが見つからないので、用件の欄に文字で書いてください。")],
      ["#my_list", "入れた予定の右に、「内容を書く」「直す」「消す」が出ます。「内容を書く」を押すと、議題や持ち物、決まったことを残せます。「消す」は、押すと確かめの窓が出ます。"],
      ["#td_new > summary", "やることを入れるときは「やること（todo）を入れる」を開き、書いて「やることを入れる」を押します。終わったら、予定の下の「やること」で「済み」に印を付けます。"],
      ["#np_ruleBox > summary", "公休や毎日の出勤の時間は、下の「毎週の決まり」で曜日ごとに決め、「この決まりで保存する」を押すと、全部の週に入ります。"],
      ["#np_ruleOpen", "公休や毎日の出勤の時間を替えるときは、「毎週の決まりを変える」を押して直し、「この決まりで保存する」を押します。"]
    ],
    plan: [
      ["#jy_text", koe("「自分の予定」です。「明日10時 会議」のように、日と時刻と用件を書いて「入れる」を押すと、予定に入ります。", "「自分の予定」です。「明日10時 会議」のように、日と時刻と用件を文字で書いて「入れる」を押すと、予定に入ります。")],
      ["#my_open", "営業や面談、会議など、ご自分の予定は「私の予定を開く」を押して見ます。予定を入れるのも、そこからです。"],
      [function(){ var e = id("tdy_date"); return office() && seen(id("my_open")) ? null : e; }, "「1日の予定と地図」です。まず、見たい日付を選びます。"],
      [function(){ var e = id("td_staff"); return office() && seen(id("my_open")) ? null : e; }, "次に職員を選ぶと、その方の1日の予定が出ます。"],
      [function(){ return office() ? null : id("td_week"); }, "地図の下は、1週間の本スケジュール表です。札の丸い番号が、地図の番号です。"],
      [function(){ return office() ? null : id("td_geo"); }, "住所を入れたのに地図に出ない方がいるときは、「住所から位置を取る」を押します。"],
      ["#cardSummary h2", "「各部署のようす」です。部署ごとの今週の件数が並びます。中身を見るときは、上の「使う部署」で部署を選びます。"],
      ["#cardJsSoon h2", "助成金と補助金の期限が、近い順に並びます。トライゲイトで掘った制度の期限は、トライゲイトから届いたものです。キャリアアップ助成金は、入職日と正社員にする日から計算しています。そのほかの制度は、「助成金」の画面に手で入れた日付です。"],
      ["#monStaff", "「モニタリングの予定」です。担当を選ぶと、次に行う月が出ます。"],
      ["#nbNew > summary", "連絡板に出すときは「新しく出す」を開き、宛先と件名、本文を書いて「出す」を押します。"]
    ],
    pt: [
      ["#pt_no", "利用者さんを登録する画面です。まず、契約書番号を入れます。前に登録した方は、番号を入れて「呼び出す」を押すと、内容が欄に出ます。"],
      ["#pt_name", "新しい方は、氏名とふりがなを入れます。"],
      ["#pt_area", "次に、地区を町名で入れます。予定は、町名の近い方どうしで寄せて組みます。"],
      ["#pt_addr", "住所は番地まで入れてください。地図と予定の振り分けに使います。"],
      ["#ptsWish > summary", "「予定の希望」には、曜日と時刻、体制を入れます。時刻の希望が無い方は「何時でも可」に印を付けます。"],
      ["#pt_avBtn", "「空いている曜日と時間帯を見る」を押すと、入れる曜日が分かります。"],
      ["#pt_add", "入れ終わったら「この内容で登録する」を押します。これで登録できます。"],
      ["#kpi_file", "カイポケの一覧がある時は、「カイポケの一覧からまとめて登録」でファイルを選ぶと、まとめて入ります。"]
    ],
    intake: [
      ["#micBtn", koe("キャンセルの連絡を受けたら、「🎤 話して入力」を押して内容を話してください。AIが欄に下書きします。", "キャンセルの連絡を受けたら、下の欄に文字で書いて入れてください。「🎤 話して入力」は、マイクのある端末で使えます。")],
      ["#c_no", "手で入れるときは、契約書番号と、キャンセルされた日、時刻を選びます。"],
      ["#c_words", "ご本人が言った理由を、言葉のまま書きます。"],
      ["#c_cat", "理由の分類を選びます。体調によるものか、それ以外か、事業所の都合かです。"],
      ["#c_recv", "連絡を受けた日時を確かめます。前日の締め切りを過ぎていると、キャンセル料のご案内をお願いする赤い枠が出ます。必ず、その場でご案内してください。"],
      ["#c_save", "欄を確かめたら、「この内容で記録する」を押します。空いた時間の案も出ます。"]
    ],
    course: [
      ["#k_no", "利用者さんごとの経過を残す画面です。まず、契約書番号で利用者さんを選びます。"],
      ["#vmCard > summary", koe("移動のあいだに話して残すときは「音声メモを残す」を開き、話してから「音声メモとして残す」を押します。運転中は使わないでください。", "「音声メモを残す」は、文字で書いても残せます。書いてから「音声メモとして残す」を押します。運転中は使わないでください。")],
      ["#vmSort > summary", "残した音声メモは、「音声メモを要約して振り分ける」を開くと、AIが下書きに分けます。"],
      ["#dPromise > summary", "今日やったことと次回の約束は、ここを開いて書き、「記録する」を押します。"],
      ["#dDoctor > summary", "主治医に聞いたことは、「主治医への確認を残す」を開いて書きます。"],
      ["#dContract > summary", "入院や退院、契約の終了は、「入院・退院・契約終了を残す」を開いて入れます。"],
      [card("#courseLine"), "残した記録は、下の「経過の記録」に、日付の順に並びます。"]
    ],
    report: [
      ["#pl_no", "上は計画書、下は報告書の下書きです。計画書は、まず契約書番号を選びます。"],
      ["#pl_goal", "目標と、問題点、解決策、評価を書きます。行が足りないときは「行を足す」を押します。"],
      ["#pl_save", "書けたら「下書きを保存する」を押します。「全体を写す」で、ほかの書類に貼り付けられます。"],
      ["#rp_month", "報告書は、月と契約書番号を選ぶと、行った日が自動で入ります。"],
      ["#rp_cx", "「キャンセルの状況を特記すべき事項に入れる」を押すと、その月のキャンセルが入ります。"],
      ["#rp_save", "病状の経過などを書いたら、「下書きを保存する」を押します。"]
    ],
    admin: [
      ["#ad_month", "管理者の方の画面です。まず、見たい月を選びます。下の表が全部、その月に替わります。"],
      [card("#adHidden"), "ここには、記録もキャンセルも無い日が出ます。報告もれのキャンセルが無いか、確かめてください。"],
      ["#cardAttend h2", "「出勤と実績（月）」で、職員ごとの出勤と実績を見ます。"],
      ["#adHardSend", "困難事例の方の一覧は、「連絡板で看護部へ出す」を押すと、連絡板に載ります。"],
      [card("#adReview"), "見直しの時期が来た記録は、ここに出ます。"]
    ],
    slip: [
      ["#slp_file", "カイポケの伝票を読み込む画面です。まず、カイポケで出した伝票のファイルを選びます。"],
      ["#slp_file", "ファイルを選ぶと、下に中身が並びます。列の対応を確かめて、「この月の伝票として保管する」を押します。"],
      ["#slp_month", "下で月を選ぶと、予定と看護記録と伝票の三つを突き合わせます。そろっていないものは赤で出ます。"]
    ],
    model: [
      ["#md_month", "目標の売上に届く組み方を見る画面です。まず、計算する月と、目標の売上を入れます。"],
      ["#md_save", "職員ごとの件数と出る曜日を決めて、「この条件で計算する」を押します。"],
      [card("#md_judge"), "「目標の売上に届くか」に、答えが出ます。"],
      ["#pg_calc", "この月の施策を書いて「施策を保存する」を押します。「集計する」で、実績の売上と達成率が出ます。"],
      [card("#md_rate"), "「稼働率（職員ごと）」で、いまの予定と実績が何割かを見ます。"],
      ["#ev_print", "面談で使う評価シートは、職員を選んで「この職員の分を印刷する」を押します。"],
      ["#sr_save", "月の数字を残すときは「この月の数字を保存する」、資料にするときは「資料を印刷する」を押します。"]
    ],
    mihon: [
      ["#tab-mihon [data-mh]", "目標の売上から、1週間の組み方の見本を作る画面です。まず、「300万円コース」などのボタンで目標を選びます。"],
      ["#mh_n", "1人1日の件数や、利用者の人数を変えて試せます。"],
      ["#mh_make", "「この条件で表を作る」を押すと、下に表が出ます。"],
      ["#mi_to", "その下では、期限の月を選ぶと、いまの状態から届くまでの月ごとの目標が出ます。"],
      ["#gr_make", "利用者を増やしたときの見込みは、人数を入れて「見込みを出す」を押します。"]
    ],
    req: [
      ["#fx_cat", "間違いを見つけたら、まず、どこの間違いかを選びます。"],
      ["#fx_wrong", "何が違うかと、正しい内容を書きます。"],
      ["#fx_send", "書けたら「事務局へ送る」を押します。直すのは事務局です。"],
      ["#rq_words", "使いにくい所やご要望は、下に言葉のまま書きます。"],
      ["#rq_save", "「残す」を押すと、ご要望が残ります。"]
    ],
    josei: [
      ["#jc_new", "助成金の画面です。会社を入れるときは「新しいクライアントを入れる」を押します。前に入れた会社は、左の「クライアント」で選びます。"],
      ["#jc_c_save", "会社の情報を入れて、「会社の情報を残す」を押します。"],
      ["#jc_e_save", "次に、職員の情報を一人ずつ入れて、「職員を残す」を押します。"],
      ["#jc_print", "「診断の結果」に、見込みのある制度と、いつ何をすればよいかが出ます。先方に渡すときは「提案書を印刷する」を押します。"],
      ["#js_save", "職員名簿に正社員にする予定日を入れた方は、下の一覧に自動で出ます。名簿にいない方は、入職日と正社員にする日を入れて「残す」を押します。"],
      ["#jt_save", "トライゲイトで掘った制度は、自動で日程が入ります。準備の日数を変えたら「日数を残す」を押します。"],
      ["#je_save", "そのほかの制度は、名前と締切を手で入れて「残す」を押します。"]
    ],
    setup: [
      ["#st_pull", "名簿と設定の画面です。職員は「トライシートから読み込む」を押すと、名簿から入ります。"],
      ["#st_add", "手で入れるときは、呼び名と職種、所属部門を入れて「追加する」を押します。直すときは、一覧の「直す」を押します。"],
      ["#lv_add", "その日だけの休みは、「休みの届け」で職員と日を選び、「休みを入れる」を押します。"],
      ["#av_save", "非常勤の方の翌月の予定は、出られる日に印を付けて「この内容で申告する」を押します。"],
      ["#wr_save", "「勤務の決まり」で、1日の目標件数と出勤の時刻を決め、「保存する」を押します。"],
      ["#wk_add", "毎週決まっている予定は、「週間予定」で曜日と時刻、担当を選び、「追加する」を押します。"],
      ["#dv_me", "「この端末と共有」では、この端末を主に使う人を選び、「記録を共有する」に印を付けて「保存する」を押します。"],
      ["#ky_set", "合言葉は事務局が決めます。事務局で入れてもらい、「この端末に入れる」を押します。合言葉は、声やチャットで伝えないでください。"],
      ["#bk_out", "記録の控えを取るときは、「記録を書き出す」を押します。"]
    ],
    nogi: [
      ["#tab-nogi [data-ngv]", function(){ return "上のボタンで、見たい中身を選びます。" + [].filter.call(document.querySelectorAll("#tab-nogi [data-ngv]"), seen).map(function(b){ return "「" + b.textContent.trim() + "」"; }).join("") + "があります。"; }]
    ],
    /* 引き出し */
    ss: [
      ["#ssTitle", function(){ return (watashiNo() ? "「仮スケジュール表」です。部署の職員の予定を組んで、直す表です。" : "「仮スケジュール表」です。訪問の予定は、ここで組んで、ここで直します。") + (watashiNo() ? "ご自分の予定は、「私の予定」で入れて、直します。" : ""); }],
      ["#ssd_remake", "「予定を組み直す」を押すと、AIが地区と出勤の日を見て組み直します。"],
      [function(){ return office() ? null : id("ssGrid"); }, "手で直すときは、今日以降の札を押さえたまま、別の人や別の日の升へ動かします。"],
      ["#ssd_commit", "よければ「この内容で予定を確定する」を押します。押すまでは、ほかの端末の予定は変わりません。"],
      ["#ssd_reset", "やめるときは「変えた所を取り消す（いまの予定に戻す）」を押します。"],
      ["#ssDeptSel", "見る部門を選ぶと、その部門の職員の予定が出ます。動かすときは、上の「使う部署」で、その部門に替えてください。"]
    ],
    kp: [
      ["#kpFind", "番号と氏名の対照表です。番号、氏名、ふりがな、地区のどれかを打つと、その人に絞れます。"],
      ["#kpEnd", "契約が終わった方も見るときは、「契約終了の人も出す」に印を付けます。"],
      ["#kpPrint", "紙で見るときは「対照表を印刷する」を押します。"]
    ],
    nm: [["#nmFind", "2名体制の方の一覧です。番号や氏名、職員名の一部を打つと絞れます。"]],
    nv: [
      ["#nv_addr", "新しい利用者さんの空きを探す引き出しです。まず、住所を番地まで入れます。"],
      ["#nv_days", "希望の曜日に印を付け、下の時刻か時間帯を選びます。"],
      ["#nvRun", "「空きを探す」を押すと、空きがあるかと、代わりの曜日と時刻が出ます。"],
      ["#nvFromPt", "利用者登録に入れてある時は、「利用者登録で入れている内容で探す」を押すだけです。"]
    ],
    ev: [["#evPanel h2", "いまの予定に点数を付けて、直すとよくなる所を出します。計算が終わるまで、少しお待ちください。"],
      ["#evPanel h2", "組み替えの案が出たら、よいものに印を付けて「選んだ提案を下書きに入れる」を押すと、仮スケジュール表に入ります。"]],
    ko: [
      ["#koPanel h2", "「購入の記録」です。いつ、何を買って、何で払って、いつ届くかを残します。"],
      ["#koSugi h3", "ここには、届く予定の日を過ぎて、まだ届いていない物が出ます。お店の連絡先も並びます。届いたら「届いた」を押します。"],
      ["#ko_mic", koe("「🎤 話して入れる」を押して、「12月20日に毛がにを2杯、楽天カード、30日に届く」のように続けて話すと、欄に分かれます。分からない所は、言わなくてかまいません。", "この端末ではマイクが見つからないので、上の枠に文を書いて「書いた文を欄に分ける」を押してください。")],
      ["#ko_file", "領収書や注文の画面の写真、PDFも読み込めます。送る前に確かめが出て、押すまでは送りません。"],
      ["#ko_save", "欄を確かめて、よければこのボタンを押します。押すまでは残りません。違う所は「金額は1万5千円」のように話すと、そこだけ替わります。"],
      ["#ko_shibo", "まだ届いていない物、支払いを確かめていない物、領収書がまだの物だけを、ここで選んで見られます。"],
      ["#ko_goukei > summary", "月ごと、支払いごと、区分ごとの合計は、ここを開くと出ます。"]
    ],
    kc: [
      ["#kcPanel .kcLeg", "「会社予定」です。ご自分の予定とは分けて、会社として済ませることだけをまとめています。丸の色で、急ぎ具合が分かります。赤は、重要で期限があるものです。"],
      ["#kcSugi h3", "ここには、期限を過ぎて、まだ済んでいない赤のものが残ります。済んだら「済にする」を押してください。"],
      ["#kcCal", "月の表です。日を押すと、その日の会社予定だけが下に並びます。"],
      ["#kcListT", "近い順の一覧です。丸の色を替えたり、「済にする」を押したりできます。済にすると、ご自分の予定の表から丸が消えます。"],
      ["#kc_new > summary", "行事や支払いなどを足すときは「会社予定を入れる」を開きます。毎月と毎年のくり返しも選べます。"],
      ["#kc_mBox > summary", "給与日と締め日、送金手続きの日は、「給与日・締め日・送金手続きの日を決める（毎月）」で1回決めると、毎月自動で出ます。"]
    ],
    jm: [["#jmBody", "いま開いている画面の項目です。見たい項目を押すと、そこへ飛びます。"]],
    jl: [["#jlBody", "いま開いている画面の項目です。見たい項目を押すと、そこへ飛びます。"]],
    os: [
      ["#osPanel #nbNew > summary", "連絡板です。知らせを出すときは「新しく出す」を開き、宛先と件名、本文を書いて「出す」を押します。"],
      ["#osPanel #nb_mine", "自分あての知らせだけを見るときは、「自分あてのものだけ表示」に印を付けます。"],
      ["#osDate", "利用者さんへのお知らせです。まず日付を選びます。「今日」「明日」を押しても選べます。"],
      ["#osBody", "「送る」を押すと、携帯のメッセージが、宛先と文の入った形で開きます。携帯の番号が入っている方だけに送れます。"],
      ["#osTplSave", "知らせる文を直したときは「この文で保存する」を押します。"]
    ],
    mn: [
      ["#mnFind", "使い方の引き出しです。分からない言葉を打つと、当たる所だけが出ます。"],
      ["#mnBody", "章の名前を押すと、その章が開きます。仕事の順番に並んでいます。"]
    ],
    pl: [
      ["#planWeek", "その週の予定を日ごとに並べた引き出しです。週は「前の週」「今週」「次の週」で替えます。"],
      ["#planStaff", "担当を選ぶと、その方の分だけになります。"],
      ["#planBody", "キャンセルの入った所は、「空いた時間の案」を開くと、代わりの案が出ます。"]
    ]
  };
  G.rq = G.req;

  /* いま開いている画面の名前（引き出しが先） */
  function ima(){
    var c = document.body.classList;
    for(var i = 0; i < HIKI.length; i++) if(c.contains(HIKI[i][0] + "Open")) return HIKI[i][0];
    var b = document.querySelector("#tabs button.on"), k = b && b.getAttribute("data-tab");
    if((k === "plan" || k === "mysch") && seen(id("my_box"))) return "watashi";
    return k && G[k] ? k : "";
  }
  /* いま見えている所だけの、案内の並び */
  function narabi(k){ return (G[k] || []).filter(function(x){ return seen(pick(x[0])); }).map(function(x){ return { el: x[0], t: val(x[1]) }; }); }

  /* ---------- 1日1回の控え（この端末の中だけ） ---------- */
  function hikae(){ var o = null; try{ o = JSON.parse(localStorage.getItem(MITA) || "null"); }catch(_){} var d = new Date().toDateString(); return o && o.d === d && o.k ? o : { d: d, k: {} }; }
  function sumi(k){ return !!hikae().k[k]; }
  function sumiNi(k){ var o = hikae(); o.k[k] = 1; try{ localStorage.setItem(MITA, JSON.stringify(o)); }catch(_){} }

  /* ---------- 書いている・話している最中か ---------- */
  var kaita = 0;
  document.addEventListener("input", function(e){ var t = e.target; if(t && t.matches && t.matches("input:not([type=range]):not([type=checkbox]):not([type=radio]), textarea") && !t.closest("#tgBanso,#tgNavi")){ kaita = Date.now(); if(run && !run.yasumi) yasumu(); } }, true);
  /* マイクのボタンを押したら、つかさの声を録らないよう、すぐ止める */
  document.addEventListener("click", function(e){ var b = e.target && e.target.closest && e.target.closest("button"); if(b && !b.closest("#tgBanso,#tgNavi") && (/🎤|声で残す/.test(b.textContent) || /\btv-\w+-btn\b/.test(b.className) || b.id === "micBtn")){ kaita = Date.now() + 4000; if(run && !run.yasumi) yasumu(); } }, true);
  function mado(){ return [].some.call(document.querySelectorAll("#tgKiku,#ttLogin,#zeusGate,#shPick,#stStart,#chgPop,.ttWait"), seen); }
  function hanashite(){ var V = window.TriVoice; try{ if(V && V.isRecording && V.isRecording()) return true; }catch(_){} return !!document.querySelector(".tv-dict-btn.listening,.tv-cmd-btn.listening,.tv-fm-btn.listening,.tgKiiteru,#micBtn.listening,button.listening"); }
  function saichu(){ return document.hidden || Date.now() - kaita < 4000 || hanashite() || mado(); }

  /* ---------- 進め方 ---------- */
  var B = null, run = null, last = null, tomeru = false, tsugi = {};
  function botan(h){ return '<button type="button" class="' + (h[2] ? "go" : "") + '" data-tta="' + h[0] + '">' + h[1] + "</button>"; }
  /* 一時停止と、続きから（2027-01-02 8:51 の宏史さんの指摘「一度消して、その用事が終わったあと、また、最初からスタートは時間の無駄です」）。
     はじめのひと続きの案内は、どこまで進んだかをこの端末に残し、閉じて開き直しても続きから話す。最後まで聞いた日は、開き直しても繰り返さない */
  var TOME = null, TOCHUU = "tritime_annai_tochuu";
  function tomeBtn(v){
    if(!TOME){ var m = id("tgBansoTsukai"); if(!v || !m) return; TOME = document.createElement("button"); TOME.type = "button"; TOME.id = "ttaTome"; TOME.textContent = "⏸ 一時停止"; TOME.title = "案内を止めます。「続きを聞く」で、止めた所から話します"; m.parentNode.insertBefore(TOME, m); TOME.addEventListener("click", yasumu); }
    TOME.style.display = v ? "" : "none";
  }
  function tourKey(s){ return (s ? "_sho" : "_mawari") + dare(); }
  function dokomade(k, n){ try{ var o = JSON.parse(localStorage.getItem(TOCHUU) || "null"); return o && o.d === new Date().toDateString() && o.k === k && o.n === n ? o.i : 0; }catch(_){ return 0; } }
  function okuDoko(r){ if(r.tour) try{ localStorage.setItem(TOCHUU, JSON.stringify({ d: new Date().toDateString(), k: r.tour, n: r.L.length, i: r.i })); }catch(_){} }
  function tourSuru(s, L, i, ato){ var k = tourKey(s); hajimeru("", L, i, function(){ sumiNi(k); ato(); }); if(run) { run.tour = k; okuDoko(run); } }
  function yameru(){ tomeBtn(false); if(run){ clearTimeout(run.tk); run = null; B.stop(); B.glow(null); } }
  /* 書き始めた・話し始めたら、声を止めて待つ。文字と光る枠は残す */
  function yasumu(){ if(!run) return; clearTimeout(run.tk); run.yasumi = true; tomeBtn(false); run.ban++; run.p = null; B.stop(); B.el.next.innerHTML = botan(["tsuzuki", "続きを聞く", 1]); }
  /* i 番目から、いま見えている所を探す。途中で見えなくなった所は飛ばす（obi＝帯の中。帯は話す時に出るので飛ばさない） */
  function sagasu(L, i){ while(i < L.length && L[i].el && !L[i].obi && !seen(pick(L[i].el))) i++; return i; }
  function hanasu(r, i){ if(eigo() && r.L[i].en) return B.say(K.koe(r.L[i].en), { oku: true, tomaru: true, hayasa: 0.8 });   /* 英語は、ゆっくり読む */
    return B.say(r.L[i].t, r.k && i === 0 ? { oku: true, tomaru: true } : { tomaru: true }); }   /* 画面の最初の一文は端末に置き、次に開いた時はすぐ話す */
  /* 1つ案内する。次の文の声は、いまの文の間に作り始めておき、間を空けずに続ける */
  function susumu(){
    var r = run; if(!r) return;
    r.i = sagasu(r.L, r.i);
    if(r.i >= r.L.length){ owari(); return; }
    if(!r.p && saichu()){ r.tk = setTimeout(function(){ if(run === r) susumu(); }, 700); return; }
    var i = r.i, x = r.L[i], ban = ++r.ban, t0 = Date.now(), n = sagasu(r.L, i + 1), p = r.p && r.pi === i ? r.p : null;
    if(!p){ B.stop(); p = hanasu(r, i); }
    r.p = null; if(n < r.L.length){ r.pi = n; r.p = hanasu(r, n); }
    okuDoko(r); tomeBtn(true); dasu(x.t, x.en); B.el.next.innerHTML = n < r.L.length ? botan(["tsugi", "次へ（" + (i + 1) + "／" + r.L.length + "）", 1]) : botan(["mata", "もう一度読む"]);
    B.glow(pick(x.el));
    Promise.resolve(p).then(function(v){
      if(run !== r || r.ban !== ban) return;
      if(v && v.dame){ tomaru(r, v.dame); return; }
      if(r.k && i === 0) sumiNi(r.k);
      /* 声が切・声が作れない時は、読める長さだけ待つ */
      r.tk = setTimeout(function(){ if(run === r && r.ban === ban){ r.i = n; susumu(); } }, Math.max(150, Math.min(eigo() && x.en ? 12000 : 7000, x.t.length * 90) - (Date.now() - t0)));
    });
  }
  /* やり直しても声が出なかった時：黙って次の説明へ進まず、この説明で止まって、押すのを待つ（2026-12-31 13:11 の宏史さんの指摘「説明はするのですが飛ばす説明があったり」） */
  function tomaru(r, dame){
    r.p = null; tomeBtn(false);
    B.note(dame === "oto" ? "この端末で、声を鳴らせませんでした。「もう一度聞く」を押すか、上の文を読んで「次へ」を押してください。" : "この説明の声を、作れませんでした。「もう一度聞く」を押すか、上の文を読んで「次へ」を押してください。");
    B.el.next.innerHTML = botan(["tsuzuki", "もう一度聞く"]) + botan(["tsugi", "次へ（" + (r.i + 1) + "／" + r.L.length + "）", 1]);
  }
  function owari(){ var r = run; run = null; tomeBtn(false); if(r.k){ sumiNi(r.k); delete tsugi[r.k]; } if(r.ato) r.ato(); }
  function hajimeru(k, L, i, ato){ yameru(); if(!L.length) return; run = { k: k, L: L, i: i || 0, ban: 0, p: null, pi: 0, ato: ato || null }; last = { k: k }; B.end(true); susumu(); }
  /* 言語を替えた時：ひと続きの案内の途中なら、いまの文からその言語で言い直す。途中でなければ、英語を選んだ時だけ、ひと続きの案内を始めから話す */
  function kotobaKae(){
    if(!B || tomeru) return;
    if(run && !run.k){ B.stop(); clearTimeout(run.tk); run.ban++; run.p = null; run.yasumi = false; kaita = 0; susumu(); return; }
    if(eigo()){ kaita = 0; if(run) yameru(); tourSuru(null, hitomawari(), 0, function(){ hiraita(mae = ima()); }); return; }
    B.el.bar.classList.remove("ttkEn");
    if(run){ B.stop(); clearTimeout(run.tk); run.ban++; run.p = null; kaita = 0; susumu(); return; }
    B.note("");
  }
  /* 今日もう聞いた画面：声は出さず、聞き直すボタンだけを帯に出す */
  function shizuka(k){
    B.end(true); B.stop(); last = { k: k };
    B.el.msg.textContent = "この画面の使い方は、今日はご案内しました。もう一度聞くときは「もう一度読む」を押します。";
    B.note(""); B.el.next.innerHTML = botan(["mata", "もう一度読む"]); B.el.bar.style.display = "";
  }
  function mouichido(){ var k = ima() || (last && last.k), s = k === "plan" ? shoshin() : null; if(!k) return; if(s){ hajimeru("", shoMawari(s), 0, shoMachi); return; } delete tsugi[k]; kaita = 0; B.stop(); hajimeru(k, narabi(k), 0); }
  function hiraita(k){
    if(SHO) SHO.style.display = "flex";
    if(k === "plan" && SHO){ shoMachi(); return; }
    var L = narabi(k); if(!L.length){ B.end(true); B.text("この画面で分からないことは、私の絵を押して聞いてください。"); B.el.next.innerHTML = ""; return; }
    if(sumi(k) && !tsugi[k]) shizuka(k); else hajimeru(k, L, Math.min(tsugi[k] || 0, L.length - 1));
  }

  /* 開いている画面が替わったかを見る。行き来の途中で話し出さないよう、替わってから少し置く */
  var mae = "", kawari = 0, kazu = 0;
  function miru(){
    if(tomeru || !B) return;
    if(run && !run.yasumi && run.ban && (hanashite() || mado())) yasumu();
    if(++kazu % 8 === 0 && DARE !== dare() && !saichu()){ kidou(); return; }
    var k = ima(); if(!k) return;
    if(k === mae){ kawari = 0; return; }
    if(!kawari){ kawari = Date.now(); if(run){ if(run.k && run.i){ if(run.i + 1 < run.L.length) tsugi[run.k] = run.i; else { sumiNi(run.k); delete tsugi[run.k]; } } yameru(); } return; }
    if(Date.now() - kawari < 500 || saichu()) return;
    mae = k; kawari = 0; hiraita(k);
  }
  document.addEventListener("click", function(e){
    var s = e.target && e.target.closest && e.target.closest("[data-tts]"); if(!s || !B || tomeru) return;
    var k = s.getAttribute("data-tts"), a = kirokuA(), d = id("tdy_date"), t = document.querySelector('#tabs button[data-tab="' + (k === "cancel" ? "intake" : "plan") + '"]'); B.stop();
    if(k === "kiroku"){ if(a) a.click(); return; }
    if(run){ if(!run.k) sumiNi("_sho" + DARE); yameru(); }
    [].forEach.call(document.querySelectorAll(".ssTab"), function(x){ if(HIKI.some(function(h){ return h[1] === x.id && document.body.classList.contains(h[0] + "Open"); })) x.click(); });
    if(t) t.click(); if(k !== "kyou") return;
    var n = new Date(), y = n.getFullYear() + "-" + ("0" + (n.getMonth() + 1)).slice(-2) + "-" + ("0" + n.getDate()).slice(-2);
    if(d && d.value !== y){ d.value = y; d.dispatchEvent(new Event("change", { bubbles: true })); }
    if(mae === "plan") shoMachi();
    if(d) d.scrollIntoView({ block: "center" }); B.glow(id("td_week"));
  });
  document.addEventListener("click", function(e){
    var b = e.target && e.target.closest && e.target.closest("[data-tta],[data-bs=again]"); if(!b || !B || tomeru) return;
    var k = b.getAttribute("data-tta");
    if(!k){ setTimeout(mouichido, 0); return; }   /* 帯の「設定」の中の「もう一度読む」も、いまの画面の案内を最初から */
    if(k === "mata"){ mouichido(); return; }
    if(k === "ichiran"){ hirakuTsu(); return; }
    if(k === "fuan" || k === "daijobu"){ shoKotae(k); return; }
    if(!run) return;
    B.stop(); clearTimeout(run.tk); run.ban++; run.p = null; kaita = 0;
    if(k === "tsugi") run.i++;
    run.yasumi = false; susumu();
  });

  /* ---------- ボタンの説明の表（2026-12-31・宏史さんの指摘 10:43「ナビゲーターがちゃんとすべてのボタンについての説明をしないとナビとはいえません」） ----------
     [探し方, 働き, 名前（画面の文字と違う呼び方をする時・同じ種類が並ぶ時だけ）]。上から順に見て、最初に当たった行がそのボタンの説明になる。
     足りないボタンがあると、試験 test_TriTime_annai.py と test_TriTime_tsukai_mado.py が落ちる。ボタンを足したら、ここにも足す */
  var HYO = [
    /* どの画面にもある物 */
    ['#tabs [data-tab=nogi]', "代表だけの画面を開きます。部署のようすや、職員の評価を見る時に使います。"],
    ['#tabs [data-tab=mysch]', "ご自分の予定、助成金の期限、連絡板だけを並べて出します。引き出しは、会社予定と購入の記録だけが出ます。"],
    ['#tabs [data-tab=plan]', function(){ return office() ? "ご自分の予定と、連絡板の画面を開きます。予定を見る時、入れる時に押します。" : "1日の予定と地図、連絡板の画面を開きます。毎日いちばん使います。"; }],
    ['#tabs [data-tab=pt]', "利用者さんの登録の画面を開きます。新しい方を入れる時と、住所や希望を直す時に使います。"],
    ['#tabs [data-tab=intake]', "キャンセルの受付の画面を開きます。連絡を受けたら押して、内容を入れます。"],
    ['#tabs [data-tab=course]', "利用者さんごとの経過の画面を開きます。約束や確認したことを残す時、前の経過を見る時に使います。"],
    ['#tabs [data-tab=report]', "計画書と報告書の下書きの画面を開きます。"],
    ['#tabs [data-tab=admin]', "管理者の画面を開きます。キャンセルの状況や、出勤と実績を月ごとに見る時に使います。"],
    ['#tabs [data-tab=slip]', "カイポケの伝票の画面を開きます。伝票を読み込み、予定と記録に突き合わせます。"],
    ['#tabs [data-tab=model]', "売上と稼働率の画面を開きます。目標に届くかを見る時に使います。"],
    ['#tabs [data-tab=mihon]', "目標の売上から、1週間の組み方の見本を作る画面を開きます。"],
    ['#tabs [data-tab=josei]', "助成金の画面を開きます。会社ごとの診断と、申請の期限の管理に使います。開いたら、まずクライアントを選びます。"],
    ['#tabs [data-tab=setup]', "名簿と設定の画面を開きます。職員や休み、この端末の設定を入れる時に使います。"],
    ['#deptBar [data-dept]', "使う部署を切り替えます。押すと、名簿も予定も記録も、その部署のものに替わります。", "使う部署のボタン"],
    ['#ttClose', "トライタイムを終わる時に押します。記録をほかの端末へ送ってから、予定やお名前を隠して、おしまいの画面に替わります。書きかけがある時は、先にお知らせします。"],
    ['#verReload', "いちばん新しい版に入れ替えます。押すと確かめの窓が出ます。書きかけは、先に保存してください。"],
    ['#verNoticeGo', "新しい版が出た時のボタンです。押すと、いちばん新しい版に入れ替わります。書きかけは、先に保存してください。"],
    ['#tvBtn', "ほかのシステムも含めた、版の番号の一覧を出します。"],
    ['.tv-dict-btn', "右下の赤いマイクです。先に入れたい欄を押し、このボタンを押して話し、もう一度押すと、話した言葉が欄に入ります。マイクのある端末で使えます。", "赤いマイク"],
    ['.tv-cmd-btn', "話した言葉で画面を動かすマイクです。押して話すと、頼んだことをします。", "声で動かすマイク"],
    ['.tv-fm-btn', "すぐ上の欄に、声で入れるボタンです。押して話し、もう一度押すと、欄に文字が入ります。", "🎤 話して入力"],
    ['#zeusClose', "野木画面を閉じて、ふつうの画面に戻ります。"],
    ['#zeusEntry', "野木画面を開きます。開ける端末だけに出ます。"],
    ['.ssClose', "開いている引き出しを閉じます。書いた内容は、保存したものだけが残ります。", "×（閉じる）"],
    ['[data-shgo]', "合言葉の欄まで画面を動かします。合言葉が入っていない端末に出ます。"],
    ['[onclick^=tsGoBack]', "前に見ていた画面へ戻ります。"],
    ['#shPickBtn, #shChange', "この端末を使う人を替えます。押して、お名前を選びます。"],
    ['#stBarOffice, #stGoOffice, #lgOffice', "事務所から仕事を始める日に押します。今日の予定が開きます。"],
    ['#stBarDirect, #stGoDirect, #lgDirect', "利用者さんのお宅へ直接行く日に押します。今日の予定が開きます。"],
    ['#alBoard', "連絡板を開きます。"], ['#alGap', "キャンセルで空いた時間の、使い方の案を見ます。"], ['#alOk, #chgDone', "知らせを確かめた印を付けて閉じます。"],
    ['#avGo', "翌月に出られる日を入れる画面を開きます。"],
    /* 引き出しのつまみ */
    ['#ssTab', "仮スケジュール表を横に開きます。職員の訪問の予定を組む時と直す時に使います。営業や会議など、ご自分の予定を直す所ではありません。"],
    ['#kpTab', "番号と氏名の対照表を横に開きます。番号から、どなたかを調べる時に使います。"],
    ['#nmTab', "2名体制の方の一覧を横に開きます。"],
    ['#nvTab', "空き案内を横に開きます。新しい方の希望の曜日と時刻に、空きがあるかを探します。"],
    ['#evTab', "いまの予定の評価と、組み替えの案を横に開きます。"],
    ['#jmTab, #jlTab', "いま開いている画面の項目を並べて出します。項目を押すと、そこへ飛びます。"],
    ['#mnTab', "使い方の説明を横に開きます。分からない言葉を打って探せます。"],
    ['#osTab', function(){ return document.body.classList.contains("ngMode") ? "連絡板を横に開きます。知らせを読む時と、出す時に使います。" : "利用者さんへ予定を知らせる引き出しを開きます。"; }],
    ['#rqTab', "ご要望と、間違いの修正のお願いを送る引き出しを開きます。"],
    ['#plTab', "その週の予定を日ごとに並べて、横に開きます。"],
    /* 私の予定 */
    ['#my_open', "ご自分の予定の画面を開きます。営業や面談、会議などの予定を見る時、入れる時に押します。"],
    ['[data-mymode=hi]', "選んだ日の予定だけを出します。"],
    ['[data-mymode=shuu]', "選んだ日から7日分を並べて出します。日を押すと、その日の予定が開きます。"],
    ['[data-mymode=tsuki]', "1か月のカレンダーを出します。"],
    ['#my_prev', "ひとつ前へ動かします。1日の時は前の日、1週間の時は前の週が出ます。"],
    ['#my_next', "ひとつ先へ動かします。1日の時は次の日、1週間の時は次の週が出ます。"],
    ['#my_today', "今日の予定に戻ります。"],
    ['#my_go', "書いた予定を、選んだ日に入れます。先に、始まりと終わりの時刻を選び、用件を書きます。"],
    ['#my_mic', "予定を声で入れます。押して、時刻と用件を話すと、予定に入ります。マイクのある端末で使えます。"],
    ['#my_msg button', "いま入れた予定についてのボタンです。取り消す、直す、重なったまま入れる、などを選べます。", "入れた直後に出るボタン"],
    ['#my_list [data-mynk]', "その予定の内容を開きます。議題や持ち物、決まったことを書き、欄の外を押すと残ります。", "内容を書く・内容を見る"],
    ['#my_list [data-myed]', "その予定を直します。下の欄に中身が出るので、直して保存します。"],
    ['#my_list [data-mydel]', "その予定を消します。押すと確かめの窓が出て、OKを押すと消えます。"],
    ['#my_list summary', "その日のやることを開きます。終わったら「済み」に印を付けます。", "やること"],
    ['#np_onlyBtn', "会社予定と購入の記録のほかの引き出しを隠して、予定表だけの表示に替えます。もう一度押すと、元の表示に戻ります。"],
    ['#kt_box > summary', "決意を一言残して、続けた日数を見る所を開きます。"],
    ['#kt_save', "書いた決意を、今日の日付で残します。"], ['#kt_mic', "決意を声で入れます。話した言葉が欄に入ったら、「決意を残す」を押します。"],
    ['#td_new > summary', "やることを入れる欄を開きます。日と、かかる時間、業務を選べます。"],
    ['#td_save', "書いたやることを入れます。日を空けておくと、日の決まっていない札の置き場に入ります。"],
    ['#np_new > summary', "予定の札を作る欄を開きます。行き先や移動の時間まで入れたい時に使います。"],
    ['#np_save', "入れた内容で札を作り、カレンダーに出します。日を空けておくと、下の置き場に入ります。"],
    ['#td_cancel, #np_cancel, #st_cancel', "直すのをやめて、欄を空に戻します。元の内容は変わりません。"],
    ['#td_del, #np_del', "いま直しているものを消します。押すと確かめの窓が出ます。"],
    ['#np_route', "行き先までの道をGoogleマップで開きます。先に、行き先の住所と出発地を入れます。"],
    ['#np_oSave', "経路を見る時に使う、出発地の住所を保存します。"],
    ['#np_ruleOpen', "公休や毎日の出勤の時間を、曜日ごとに決める欄を開きます。"],
    ['#np_ruleSave', "決めた公休と出勤の時間を保存します。カレンダーの全部の日に出ます。"],
    ['#np_prev', "カレンダーを前の月にします。"], ['#np_this', "カレンダーを今月に戻します。"], ['#np_next', "カレンダーを次の月にします。"],
    ['#np_shMail', "いま出ている月の予定を書いたメールを開きます。宛先を入れて、ご自分で送ります。"],
    ['#np_shLine', "いま出ている月の予定を、LINEで送る画面を開きます。送る相手は、LINEで選びます。"],
    ['#np_shPrint', "いま出ている月の予定を、印刷用の画面で開きます。PDFにもできます。"],
    ['#np_shIcs', "いま出ている月の予定を、iPhoneのカレンダーに入れるファイルにします。iPhoneでは、そのまま開きます。"],
    ['#np_sub', "予定がiPhoneのカレンダーへ自動で届くようにする、登録の欄を開きます。最初の1回だけです。"],
    ['#np_subAgain', "別のiPhoneで登録する時だけ使います。読み取るための二次元コードを出します。"],
    ['#np_subLink', "このiPhoneのカレンダーに、予定が自動で届くように登録します。"],
    ['#np_subRot', "登録のアドレスを作り直します。古いアドレスでは届かなくなるので、漏れたかもしれない時だけ使います。"],
    ['#cardNgPlan [data-npedit]', "その札を直します。上の欄に中身が出ます。"], ['#cardNgPlan [data-npskip]', "その日だけ、毎週の決まりを外します。"], ['#cardNgPlan [data-npunskip]', "外した毎週の決まりを、その日に戻します。"],
    ['#cardNgPlan summary', "札とカレンダーの説明や、細かい欄を開きます。もう一度押すと閉じます。"],
    /* 予定 */
    ['#jy_prev', "前の日の予定を出します。"], ['#jy_next', "次の日の予定を出します。"], ['#jy_today', "今日の予定に戻ります。"],
    ['#jy_go', "書いた予定を入れます。日と時刻と用件を、続けて書いてから押します。"],
    ['#cardJy [data-jydel]', "その予定を消します。"], ['#jy_agora', "アゴラの知らせを、このiPhoneで受け取る登録をします。押すと、通知の許可を聞かれます。"], ['#jy_set', "この端末の設定の欄を出します。もう一度押すと閉じます。"],
    ['#td_geo', "住所を入れた方の、地図の位置を調べます。地図に出ない方がいる時に押します。"],
    ['#td_next', "予定のある次の日を出します。"], ['[data-tdhalf]', "地図の道順を、午前と午後で切り替えます。", "午前の行程・午後の行程"],
    ['#td_dayBox > summary', "その日の回る順と、気を付けることの一覧を開きます。"],
    ['#js_open', "担当の変更などを、部門の管理者へ伝える窓を開きます。内容を書いて「上申する」を押すと、管理者の連絡板に届きます。"],
    ['[id^=ptr_]', "表の週の予定に、無理や遠回りが無いかを確かめます。指摘を押すと、その札が光ります。"],
    ['#td_join summary', "2名体制の日の、合流のしかたの案を開きます。移動の少ない案に印が付きます。"],
    ['#td_week button, #cardToday button', "1日の予定の中のボタンです。押すと、その項目の中身が出ます。", "1日の予定の中のボタン"],
    ['#pw_open', "週間予定の作り方を選ぶ窓を開きます。"],
    ['#nbNew > summary', "連絡板に知らせを出す欄を開きます。宛先と件名、本文を書きます。"], ['#nb_send', "書いた知らせを、選んだ宛先の連絡板に出します。相手の端末に知らせが出ます。"],
    ['[data-nbread]', "読んだ印を付けます。出した人に、読んだことが分かります。"], ['[data-nbdel]', "出した知らせを取り下げます。押すと確かめの窓が出て、相手の連絡板からも消えます。"],
    ['#nb_pn a, .pnBox a, a[href^="sms:"]', "相手の携帯のメッセージを開きます。宛先と文は入っているので、確かめて送ります。", "携帯で知らせるボタン"],
    ['a[href^="mailto:"]', "メールの画面を開きます。宛先と文は入っているので、確かめて送ります。", "メールで知らせるボタン"],
    ['a[href^="tel:"]', "押すと電話をかけます。", "電話番号"],
    ['[data-jsst]', "その工程を済みにします。押すと、済みにしてよいかの確かめが出ます。"],
    ['[data-jsmail]', "下書きを、メールの画面で開きます。確かめてから、ご自分で送ります。"], ['[data-jscopy]', "下書きの文を写します。ほかの画面に貼り付けられます。"], ['[data-jssent]', "送った印を付けます。同じ下書きは、次から出ません。"], ['[data-jsreset]', "直した文を、あずさが書いた元の文に戻します。"], ['#jsAz summary', "会社ごとの宛先と、ご担当者名を入れる所を開きます。"],
    ['#cardBoard button, #cardBoard summary', "連絡板の中のボタンです。その知らせの中身を開くか、片付けます。", "連絡板の中のボタン"],
    /* 利用者登録 */
    ['#pt_load', "契約書番号で、登録してある内容を欄に出します。直す時は、先にこれを押します。"],
    ['#pt_avBtn', "空いている曜日と時間帯を出します。希望を聞く前に見ておくと、ご案内しやすくなります。"],
    ['#rd_go', "選んだ書類をAIが読み、欄に下書きします。色の付いた欄を確かめてから登録します。"], ['#tc_go', "トライケアのアセスメントの内容を、欄に入れます。"],
    ['#pr_save', "聞いた要望を記録します。担当を決める時に、この記録を見ます。"],
    ['#pt_add', "欄の内容で登録します。直した時も、これを押して保存します。"], ['#pt_clear', "欄を全部空にします。登録してある内容は消えません。"], ['#pt_top', "登録の欄のいちばん上へ戻ります。"],
    ['#cardPt summary', "この項目の欄を開いたり、閉じたりします。書類の種類ごとに分かれています。"],
    ['#kpi_go', "並んだ方を、まとめて登録します。"], ['#kpi_clear', "読み込んだ一覧を消します。登録はされません。"],
    ['#cardNr a', "トライケアを開いて、看護記録を書きます。"], ['#nr_pick', "看護記録の控えのファイルを選んで、取り込みます。"],
    ['#pt_roster', "番号と氏名の対照表を、印刷用の画面で開きます。"],
    ['[data-ptview]', "その方の登録の内容を、下に出します。"], ['[data-ptedit], [data-ptedit2]', "その方の内容を、上の欄に出します。直したら「この内容で登録する」を押します。"], ['[data-ptdel]', "その方を一覧から外します。押すと確かめの窓が出ます。"], ['#ptViewClose', "出している内容を閉じます。"],
    ['#ptView a', "その方の看護記録を、トライケアで書きます。"], ['#ptView summary, #cardKpi summary', "続きの内容を開きます。"],
    /* キャンセル受付 */
    ['#micBtn', "キャンセルの内容を声で入れます。押して話し、もう一度押すと、AIが欄に下書きします。色の付いた欄を確かめてください。"],
    ['#c_rawWrap > summary', "聞き取った言葉を、そのまま見ます。下書きが違う時に開きます。"],
    ['[data-feesaid]', "キャンセル料のご案内が済んだら押します。「ご案内がまだ」の印が消えます。"],
    ['#c_save', "この内容で、キャンセルを記録します。押すと、担当への知らせと空いた時間の案が出ます。"], ['#c_clear', "書いた内容を消して、欄を空にします。"],
    ['#af_go', "選んだ後の手続きを、まとめて済ませます。"], ['#af_skip', "後の手続きを、あとで行います。"],
    ['#intakeList [data-del]', "その受付の記録を取り消します。押すと確かめの窓が出ます。"],
    /* 利用者経過 */
    ['#dContract > summary', "入院や退院、契約の終了を入れる欄を開きます。"], ['#ct_save', "入院や退院、契約の終了を記録します。予定表への出し入れも、これで変わります。"],
    ['#vmCard > summary', "その日のようすを、声か文字で残す欄を開きます。運転中は使わないでください。"], ['#vm_save', "書いた内容を音声メモとして残します。あとで、要約して記録に写せます。"],
    ['#vmSort > summary', "残した音声メモの一覧を開きます。"], ['[data-vmgo]', "その音声メモをAIが要約して、下の欄に下書きします。確かめて「記録する」を押します。"], ['[data-vmdel]', "その音声メモを消します。押すと確かめの窓が出ます。"],
    ['#dPromise > summary', "今日やったことと、次回の約束を書く欄を開きます。"], ['#p_save', "今日やったことと、次回の約束を記録します。"],
    ['#dDoctor > summary', "主治医に確かめたことを書く欄を開きます。"], ['#d_save', "主治医に確かめたことを記録します。"],
    ['#dRefusal > summary', "ご本人から、担当についての申し出があった時の欄を開きます。"], ['#r_save', "ご本人の申し出を記録します。担当の候補を出す時の条件になります。"],
    ['[data-rev]', "申し出が今も同じだと確かめた印を付けます。次の見直しの日が先に延びます。"], ['[data-wd]', "申し出を取り下げた扱いにします。記録は残ります。"],
    ['[data-planopen]', "担当の付き方をよくするための取り組みを書く欄を開きます。"], ['[data-plansave]', "書いた取り組みを残します。"],
    /* 計画書・報告書 */
    ['#pl_addRow', "問題点と解決策の行を1つ足します。"], ['#pl_save', "計画書の下書きを保存します。次に開いた時、続きから書けます。"], ['#pl_copy', "計画書の全体を写します。ほかの書類に貼り付けられます。"],
    ['#rp_cx', "その月のキャンセルの状況を、特記すべき事項の欄に入れます。"], ['#rp_save', "報告書の下書きを保存します。"], ['#rp_copy', "報告書の全体を写します。ほかの書類に貼り付けられます。"],
    /* 管理者の窓・伝票 */
    ['#adHardSend', "困難事例の方の一覧を、連絡板に出します。前に出した月は、確かめの窓が出ます。"], ['[data-hid]', "その日の分を、キャンセルとして受け付ける画面を開きます。"],
    ['#cmp_save', "この月の比較を記録します。"], ['#cmpMgrBody summary, #tab-nogi summary', "続きの中身を開きます。もう一度押すと閉じます。"],
    ['#slp_go', "読み込んだ伝票を、この月の分として保管します。先に、列の対応を確かめます。"], ['[data-slpm]', "その月の突き合わせを下に出します。", "月の名前のボタン"], ['[data-slpdel]', "その月の伝票の記録を消します。押すと確かめの窓が出ます。"], ['#slp_match summary', "合わなかった行の一覧を開きます。"],
    /* モデルコース */
    ['#md_save', "入れた条件を保存して、売上と届き具合を計算し直します。"], ['#md_reset', "条件を初めの値に戻します。押すと確かめの窓が出ます。"],
    ['#pg_save', "この月の施策の文を保存します。"], ['#pg_calc', "その月の実績を数えて、売上と達成率を出します。"], ['[data-mdpick]', "その職員の、その曜日の組み方を下に出します。", "表の中の件数のボタン"],
    ['#ev_print', "選んだ職員の評価シートを、印刷用の画面で開きます。"], ['#ev_all', "全員分の評価シートを、まとめて印刷用の画面で開きます。"],
    ['#sr_save', "この月の数字を保存して、下の一覧に並べます。"], ['#sr_print', "保存した月の推移を、1枚の資料にして印刷用の画面で開きます。"], ['#sr_send', "この数字を数値解析ロボへ渡します。職員の名前を伏せるかは、下の印で選びます。"], ['#sr_out', "数字をファイルに書き出します。別の端末の数値解析ロボで読み込む時に使います。"], ['[data-srdel]', "その月の保存した数字を外します。押すと確かめの窓が出ます。"],
    ['#tab-model summary', "料金の表と、もとになった資料を開きます。"], ['#tab-model a', "料金のもとになった、国の資料を開きます。", "料金の出所の資料"],
    /* 見本 */
    ['[data-mh]', "目標の売上を選びます。押すと、その金額に届く1週間の見本が下に出ます。", "300万円から600万円のコース"],
    ['#mh_make', "入れた条件で、1週間の見本の表を作ります。"], ['#mh_print', "見本の表を、印刷用の画面で開きます。"], ['#mh_use', "この見本の組み方で、いまの利用者さんを当てはめます。仮スケジュール表が開き、確定するまで予定は変わりません。"],
    ['#gr_make', "利用者さんを増やした時の、月ごとの売上の見込みを出します。"], ['#tab-mihon summary', "目安になる、成長の段階の説明を開きます。"],
    /* ご要望 */
    ['#fx_send', "間違いの修正のお願いを送ります。何が違うかと、正しい内容を書いてから押します。"], ['#rq_save', "書いたご要望を残します。"], ['#rq_copy', "まだ取り込んでいないご要望を、まとめて写します。"], ['[data-rqdel]', "そのご要望の記録を取り消します。押すと確かめの窓が出ます。"],
    ['#fxList button', "その修正のお願いを片付けます。", "お願いの一覧のボタン"],
    /* 助成金 */
    ['#jc_new', "新しい会社を入れるために、欄を空にします。続けて、会社の情報を入れます。"], ['#jc_coBox > summary', "会社の情報の欄を開いたり、閉じたりします。"], ['#jc_c_save', "会社の情報を保存します。保存すると、職員を入れられるようになり、診断の結果が出ます。"],
    ['#jc_c_del', "いま選んでいる会社と、その職員の情報を全部消します。押すと確かめの窓が出ます。"], ['#jc_eBox > summary', "職員の情報の欄を開いたり、閉じたりします。"], ['#jc_e_save', "職員の情報を1人分保存します。診断の結果に、いつ何をすればよいかが出ます。"], ['#jc_e_clear', "職員の欄を空にして、入れ直します。"],
    ['[data-jced]', "その職員の内容を欄に出して直します。"], ['[data-jcdel]', "その職員の情報を消します。"],
    ['#jc_print', "診断の結果を、先方に渡す提案書にして、印刷用の画面で開きます。"],
    ['#js_cfgSave', "給与の締め日と支給日を保存します。申請できる期間の計算に使います。"], ['#js_save', "正社員にする予定を1人分保存します。計画の期限と、申請できる期間が自動で出ます。"], ['#js_clear', "正社員にする予定の欄を空にして、入れ直します。"],
    ['#js_meiGo', "基本情報シートの職員名簿を、別の画面で開きます。入職日、正社員にする予定日、給与の締め日と支給日は、そこで1回だけ入れます。"], ['#js_roGo', "基本情報シートの職員名簿を、別の画面で開きます。名簿の日付を直すと、この予定も変わります。"],
    ['[data-jsmei=ro]', "その日付を、名簿の方にそろえます。名簿は変わりません。", "名簿の日付にするボタン"], ['[data-jsmei=tt]', "トライタイムの日付を、職員名簿に入れます。名簿の日付が、この日付に置き換わります。", "トライタイムの日付にするボタン"], ['#js_utsusu', "上に並んでいる日付を、職員名簿へ写します。名簿の空の欄にだけ入り、名簿にもう入っている日付は変えません。"],
    ['[data-jsed]', "その方の予定を欄に出して直します。"], ['[data-jsdel]', "その方の予定を消します。押すと確かめの窓が出ます。"],
    ['#jt_save', "書類をそろえる日などの日数を保存します。トライゲイトの制度の日程が、この日数で計算し直されます。"],
    ['#je_save', "手で入れた制度の予定を保存します。期限の一覧に並びます。"], ['#je_clear', "そのほかの制度の欄を空にして、入れ直します。"], ['[data-jeed]', "その制度の予定を欄に出して直します。"], ['[data-jedel]', "その制度の予定を消します。"],
    ['#tab-josei summary', "この項目の欄を開いたり、閉じたりします。"],
    /* 名簿・設定 */
    ['#zk_check', "打った言葉が、今のゼウスキーと合っているかを確かめます。何も変わりません。"], ['#zk_change', "ゼウスキーを新しい言葉に変えます。前の言葉では開けなくなるので、新しい言葉を控えてから押します。"], ['[data-zdrm]', "その端末を、野木画面を開ける端末から外します。"],
    ['#st_pull', "トライシートの職員名簿を読み込みます。名簿を直した後に押します。"], ['#cardStaff a.btn', "職員名簿の元になっている、トライシートを開きます。"], ['#st_add', "入れた内容で、職員を名簿に足します。直している時は、直した内容で保存します。"],
    ['[data-stedit]', "その職員の内容を、上の欄に出して直します。"], ['[data-stdel]', "その職員を名簿から外します。押すと確かめの窓が出ます。前の記録は残ります。"], ['#st_allBtn', "全部の部署の職員を出します。もう一度押すと、いまの部署だけに戻ります。"],
    ['#lv_add', "選んだ職員の休みを入れます。予定表のその日が、休みになります。"], ['[data-lvdel]', "その休みの届けを外します。押すと確かめの窓が出ます。"],
    ['[data-avd]', "出られる日に印を付けます。もう一度押すと外れます。", "カレンダーの日"], ['#av_fill', "いつもの曜日に、まとめて印を付けます。違う日だけ直すと早く入ります。"], ['#av_clear', "付けた印を全部外します。"], ['#av_save', "印を付けた日で、翌月の予定を申告します。"],
    ['#cardAvail summary', "メールの返信の文から読み込む欄を開きます。"], ['#av_parse', "貼り付けた返信の文を読み、丸の付いた日に印を入れます。"], ['[data-avask], #av_askAll', "まだ申告していない方へ、お願いの連絡をします。"],
    ['#wr_save', "勤務の決まりを保存します。予定の計算に使われます。"], ['#pa_offSave', "事業所の地区と住所を保存します。"], ['#pa_add', "取引先を足します。空いた時間に寄れる先として、案に出ます。"], ['[data-padel]', "その取引先を外します。"],
    ['#wk_add', "毎週の予定を1件足します。"], ['[data-wkdel]', "その毎週の予定を外します。押すと確かめの窓が出ます。"], ['#im_read', "貼り付けた表を読み取ります。中身を確かめてから取り込みます。"], ['#im_go', "読み取った内容を、週間予定に取り込みます。"],
    ['#lab_make, #lab_toStaff, #lab_toLab', "この端末を、練習用と本番用で切り替えます。押すと確かめの窓が出ます。"],
    ['#dv_save', "この端末を使う人と、共有の設定を保存します。"], ['#dv_now', "記録を、いますぐほかの端末と合わせます。ふだんは自動なので、急ぐ時だけ押します。"],
    ['#ky_set', "記録を開くための合言葉を、この端末に入れます。入れると、ほかの端末の記録が読めるようになります。"], ['#mk_set', "管理者の合言葉を、この端末に入れます。入れると、売上と評価の画面が出ます。"], ['#mk_clear', "管理者の合言葉を外します。この端末では、売上と評価の画面が出なくなります。"],
    ['#s_save', "キャンセル料の締切などの決まりを保存します。"], ['#bk_out', "この端末の記録を、1つのファイルに書き出します。控えを取る時に使います。"],
    ['#fd_pick', "記録の控えを置くフォルダを選びます。選ぶと、記録が自動でそこにも残ります。"], ['#fd_now', "いまの記録を、選んだフォルダに書き込みます。"], ['#fd_load', "フォルダの記録を、この端末に読み込みます。押すと確かめの窓が出ます。"],
    ['#tab-setup summary', "細かい欄や一覧を開きます。もう一度押すと閉じます。"],
    /* 野木画面 */
    ['#ng_ver', "全部のシステムの、いまの版の番号を表で出します。「閉じる」で元に戻ります。"], ['[data-ngv=summary]', "部門のその月のようすを、数字で出します。"], ['[data-ngv=people]', "職員の一覧を出します。お名前を押すと、その方の内容が開きます。"], ['[data-ngv=attend]', "職員ごとの、その月の出勤のようすを出します。"], ['[data-ngv=cmp]', "管理者が組んだ予定と、AIが組んだ予定を並べて比べます。"], ['[data-ngv=rules]', "予定を確かめる時の、許せる範囲の決まりを出します。ここで直せます。"], ['[data-ngv=seval]', "管理者ではない職員の評価を付ける画面を出します。"], ['[data-ngv=meval]', "管理者の評価を付ける画面を出します。"], ['[data-ngv=cand]', "幹部候補を見る画面を出します。"],
    ['[data-ngp]', "その職員の、入職日や資格などの内容を開きます。もう一度押すと閉じます。", "職員のお名前のボタン"], ['#ng_save', "その職員の入職日や資格、経歴を保存します。"],
    ['.rl_del', "その決まりの行を外します。「保存する」を押すまでは、元のままです。"], ['#rl_add', "決まりの行を1つ足します。"], ['#rl_save', "直した決まりを保存します。全部の端末に伝わります。"], ['#rl_reset', "決まりを最初の内容に戻します。押すと確かめの窓が出ます。"],
    ['#ce_save', "付けた評価を保存します。先に、職員と評価の期間を選びます。"], ['#ce_print', "選んだ職員の会社評価を、印刷用の画面で開きます。"], ['#ce_listPrint', "評価の一覧を、印刷用の画面で開きます。"], ['#cc_addItem', "評価の項目を1つ足します。"], ['#cc_addCls', "評価のクラスを1つ足します。"], ['#cc_save', "評価の項目とクラスの線を保存します。"], ['[data-ccdel], [data-cldel]', "その行を外します。「基準を保存する」を押すまでは、元のままです。"],
    /* 引き出しの中 */
    ['#ssPrev, #planPrev', "前の週を出します。"], ['#ssThis', "今日から7日分に戻します。"], ['#planThis', "今週に戻します。"], ['#ssNext, #planNext', "次の週を出します。"], ['#ssEvBtn', "この仮スケジュール表の評価を開きます。"],
    ['#ssd_remake', "AIが予定を組み直します。確定するまで、ほかの端末の予定は変わりません。"], ['#ssd_commit', "表の内容で予定を確定します。押すと確かめの窓が出て、担当の画面の予定も変わります。"], ['#ssd_reset', "変えた所を全部取り消して、いまの予定に戻します。"],
    ['#sb_go', "選んだ日の分を、まとめて別の担当と同行に付け替えます。確定するまで、予定は変わりません。"], ['#sb_undo', "選んだ日の付け替えを取り消します。"], ['[data-sbask]', "待機の方へ、お願いの連絡をします。"],
    ['#au_make', "いまの条件で、組み方を出します。件数の上限を変えた時に押します。"], ['#au_apply', "出した組み方を、表に入れます。"], ['#au_undo', "入れる前の表に戻します。"],
    ['#ssAi > summary', "組み直した結果と、細かい設定を開きます。"], ['#au_caps > summary', "1日の件数の上限などを変える欄を開きます。ふだんは開かなくてかまいません。"], ['#ssPanel summary', "まとめて付け替える欄や、結果の細かい中身を開きます。"],
    ['#kpPrint', "対照表を、印刷用の画面で開きます。"], ['[data-kpsave]', "表で直した希望の曜日や時刻を、まとめて保存します。"], ['[data-kpd]', "見る部署を切り替えます。", "部署の名前のボタン"],
    ['#nvRun', "入れた曜日と時刻に空きがあるかを探します。埋まっていれば、代わりの案が出ます。"], ['#nvFromPt', "利用者登録の画面に入れてある内容で、空きを探します。"], ['#nvOut button', "その案の続きを出します。", "空きの案のボタン"],
    ['#evApply', "印を付けた組み替えの案を、仮スケジュール表に入れます。"], ['#evBackSs', "予定の評価を閉じて、仮スケジュール表に戻ります。"], ['#evAiBtn', "AIがはじめから組んだ場合の、移動の距離を出します。参考のためで、予定は変わりません。"], ['#evPanel summary', "続きの中身を開きます。もう一度押すと閉じます。"],
    /* 会社予定（野木画面だけ） */
    ['#kcTab', "会社として済ませることや、給与の日、助成金の期限、行事をまとめた「会社予定」を、右に開きます。ご自分の予定とは分かれています。"],
    ['[data-kcdot]', "その日の会社予定です。丸の色が急ぎ具合、数字が件数です。押すと、題名が小さな窓に出ます。", "会社予定の色の丸"],
    ['#kcPopGo', "右の会社予定を開いて、その日の分を出します。色を替えたり、済にしたりできます。"], ['#kcPopNo', "何も変えずに、窓を閉じます。"],
    ['#kcPrev', "会社予定の、前の月を出します。"], ['#kcThis', "会社予定を、今月に戻します。"], ['#kcNext', "会社予定の、次の月を出します。"],
    ['[data-kcday]', "その日の会社予定だけを、下に並べます。もう一度押すと、近い順に戻ります。", "会社予定の月の表の日"], ['#kcAll', "日で絞るのをやめて、今日から90日分を近い順に並べます。"],
    ['[data-kcdone]', "その会社予定を済にします。ご自分の予定の表から丸が消えます。もう一度押すと、元に戻せます。助成金の工程は、済にする基準を確かめてから付きます。", "済にする・済を外す"],
    ['[data-kcedit]', "手で入れた会社予定の内容を、下の欄に出して直します。", "会社予定の「直す」"], ['[data-kcdel]', "手で入れた会社予定を消します。くり返しのものは、全部の回が消えます。押すと確かめの窓が出ます。消すと戻せません。", "会社予定の「消す」"],
    ['[data-kcgo]', "助成金の画面の、その期限の元になっている一覧へ移ります。日付は、そこで直します。直すと、会社予定も変わります。"],
    ['#kc_new > summary', "行事、支払い、届出などの会社予定を、手で入れる欄を開きます。"], ['#kc_save', "入れた内容を会社予定に残します。題名と日が要ります。"], ['#kc_cancel', "直すのをやめて、欄を空にします。元の予定は変わりません。"],
    ['#kc_mBox > summary', "給与の締め日、送金手続きの日、給与日を、会社ごとに決める欄を開きます。"], ['[data-kcro]', "基本情報シートにある締め日と給与日を、その会社の欄に入れます。「この日で毎月出す」を押すまでは、残りません。", "名簿の給与の日を入れるボタン"], ['#kc_mSave', "選んだ日を、毎月の会社予定に出します。「決めていない」にしたものは、出なくなります。"],
    /* 購入の記録（野木画面だけ） */
    ['#koTab', "買った物と支払い、届く日、領収書のことを残す「購入の記録」を、右に開きます。"],
    ['[data-kohako]', "その日に届く予定の荷物です。数字は件数です。押すと、品名が小さな窓に出ます。届いた印を付けると消えます。", "届く荷物の📦"],
    ['#koPopGo', "右の購入の記録を開きます。"], ['#koPopNo', "何も変えずに、窓を閉じます。"], ['[data-kogot], [data-kopgot]', "今日届いた印を付けます。予定表の📦が消えます。もう一度押すと、印を外せます。", "届いた・届いた印を外す"],
    ['#ko_mic', "買った物のことを話して入れます。話した言葉は、欄に分けて見せます。押すだけでは残りません。欄が出ている間に話すと、言った欄だけが替わります。"],
    ['#ko_wake', "上の枠に書いた文を、日付や金額などの欄に分けます。まだ残りません。"], ['#ko_te', "空の欄を出して、1つずつ自分で書きます。"],
    ['#ko_file, .koFile', "領収書か、注文の画面の写真・PDFを1つ選びます。選んだだけでは、どこにも送りません。", "領収書・注文の画面を読み込む"],
    ['#ko_okuru', "選んだ書類を、読み取りのために外部のAIへ送ります。元の書類は残しません。読み取った内容も、確かめて押すまでは入りません。"], ['#ko_yameru', "書類を送らずにやめます。"],
    ['#ko_ireru', "印を付けた項目だけを、欄に入れます。まだ残りません。"], ['#ko_iran', "読み取った内容を使わずに閉じます。"],
    ['#ko_save', "欄の内容を、購入の記録に残します。カードの番号のような並びがあると、止まります。"], ['#ko_cancel', "欄を閉じます。残していない内容は消えます。前からある記録は変わりません。"],
    ['#ko_csv', "いま選んでいる期間と絞り込みの記録を、表計算で開けるCSVファイルにして、この端末に保存します。"],
    ['#ko_goukei > summary', "選んでいる分の合計を、月ごと、支払いごと、区分ごとに出します。"], ['#ko_harai > summary', "支払い方法の選び先に、名前を足す欄を開きます。"], ['#ko_haraiB', "書いた名前を、支払いの選び先に足します。カードの番号は入れられません。"],
    ['[data-kobill]', "カードの請求を確かめた印を、今日の日付で付けます。もう一度押すと外せます。", "請求を確かめた・請求の印を外す"],
    ['[data-koed]', "その記録を上の欄に出して直します。話して直すこともできます。", "購入の記録の「直す」"], ['[data-kodel]', "その記録を消します。押すと確かめの窓が出ます。消すと戻せません。", "購入の記録の「消す」"],
    ['#ko_hyou a, #koSugi a', "お店の電話、メール、サイトを開きます。", "お店の連絡先"],
    ['.jmGo[data-i]', "その項目の所まで、画面を動かします。", "目次の項目"], ['.jmSide[data-side]', "その引き出しを開きます。"],
    ['#osToday', "今日の方を並べます。"], ['#osTomorrow', "明日の方を並べます。"], ['[data-ossend]', "その方の携帯のメッセージを開きます。文を確かめて、ご自分で送ります。"], ['#osTplSave', "直した知らせの文を保存します。次から、この文で開きます。"],
    ['#mnBody [data-mnch], #mnBody summary', "使い方の、その章を開きます。", "使い方の章"],
    ['[data-gap]', "キャンセルで空いた時間の、使い方の案を出します。もう一度押すと閉じます。"], ['[data-move]', "ご本人の了承を得た後に押します。予定がその時刻に前倒しになります。"], ['[data-consent]', "了承を得た印を付けます。"], ['[data-unmove]', "前倒しを取り消して、元の時刻と担当に戻します。"], ['[data-decline]', "その案を断ります。押すと、断った理由を書く欄が出ます。"], ['[data-decsave]', "断った理由を残します。"],
    /* 開いた小さな窓 */
    ['#mv_once', "その日だけ動かします。"], ['#mv_week', "毎週の予定を変えます。"], ['#mv_with, #mv_with2', "同行する職員を付けるか、替えます。"], ['#js_ok', "書いた内容を、管理者の連絡板へ届けます。"],
    ['#mv_no, #mv_close, #js_no', "何も変えずに、窓を閉じます。"],
    /* 「予定表の作り方を選ぶ」と手で組む表（pw_・hb_）は、2026-11-08 の決め（完全手組みはいらない）から、どの画面にも出ていない。出ていないボタンは案内しないので、説明も置かない */
    /* 選ぶまで先へ進めない窓（2026-12-31-04） */
    ['#ogGo', "認証コードを確かめて、トライタイムを開きます。先に、上の欄に認証コードを入れます。この端末で一度開けば、次からは聞かれません。"],
    ['#tsPortalGo', "認証コードを確かめて、トライサイトの入口の画面へ進みます。先に、上の欄に認証コードを入れます。"],
    ['#tsPortalNo', "何もせずに窓を閉じて、いまの画面に戻ります。"],
    ['#stLater, #lgLater', "始めた記録を付けずに、このまま開きます。今日はこの窓は出ません。後から始める時は、画面の上に出る帯のボタンを押します。"],
    ['#lgOpen', "上の欄に出ている人の画面で、トライタイムを開きます。"],
    ['#shPick .who', "今日この端末を使う方の名前です。ご自分の名前を押すと、ご自分の予定だけが出ます。選んだ名前は、今日だけ使われます。", "名前のボタン"],
    ['#shPickClose', "名前を選ばずに、窓を閉じます。「戻る（名簿・設定へ）」と出ている時は、続けて「名簿・設定」の画面が開きます。"],
    ['#zgSkip', "野木画面を開かずに、ふつうの画面へ戻ります。迷った時は、こちらを押してください。"],
    ['#zgGo', "鍵を確かめて、野木画面を開きます。開けるのは、鍵を持っている方だけです。"],
    ['#labLockGo', "合言葉を確かめて、実験機の画面を開きます。先に、上の欄に合言葉を入れます。"],
    ['#kaishuBtn', "トライサイトシリーズの改修画面へ移ります。"],
    ['#pc_load', "ほかの方が先に直した内容を、欄に呼び出します。この端末で入れて、まだ登録していない内容は消えます。戻せないので、要る所は先に控えてください。", "ほかの方の内容を呼び出す"],
    ['#pc_mine', "この端末で入れた内容で登録します。ほかの方が先に直した内容は、上書きされて残りません。違う欄を表で確かめてから押してください。", "この端末の内容で直す"]
  ];
  /* いま使っている端末で、画面を開けば見えるボタンか（ほかのタブの中も、そのタブが出ていれば数える。閉じている所の中は数えない） */
  var BTN = "button, a.btn, a[href], summary, [role=button]";
  /* 画面をふさいで、選ぶまで先へ進めない窓。開いている間は、その窓のボタンだけを「いま見えている」と数える（2026-12-31-04） */
  var TOJI = "#openGate, #tsPortal, #ttLogin, #zeusGate, #labLock, #shPick, #stStart, #chgPop", MADO = TOJI + ", .ssMv";
  function akiMado(){   /* 重なっている時は、いちばん手前の窓 */
    var z = function(e){ return +getComputedStyle(e).zIndex || 0; };
    return [].filter.call(document.querySelectorAll(MADO), seen).sort(function(a, b){ return z(a) - z(b); }).pop() || null;
  }
  function hoka(e){ return !!e.closest("#tgBanso, #tgNavi, #tgKiku, .ttaMado, #iriguchiNote, .leaflet-container, .leaflet-control"); }
  function akeba(e, soto){
    for(var x = e; x && x !== soto && x !== document.body; x = x.parentElement){
      if(getComputedStyle(x).display === "none") return false;
      var d = x.parentElement; if(d && d.tagName === "DETAILS" && !d.open && x.tagName !== "SUMMARY") return false;
    }
    return true;
  }
  function hako(e){ return e.closest(".ssPanel") || e.closest("section.tab"); }
  function aru(e){   /* 1＝いま見えている、2＝その画面を開けば見える、0＝この端末には出ていない */
    if(hoka(e)) return 0;
    var w = akiMado(); if(w && w.contains(e)) return seen(e) ? 1 : 0;
    return w ? Math.min(2, aruNaka(e) * 2) : aruNaka(e);
  }
  function aruNaka(e){
    var h = hako(e); if(!h) return seen(e) ? 1 : 0;
    var hiki = h.classList.contains("ssPanel"), k = h.id.replace(/Panel$|^tab-/g, "");
    if(hiki ? document.body.classList.contains(k + "Open") : h.classList.contains("on")) return seen(e) ? 1 : 0;
    var t = hiki ? id(k + "Tab") : document.querySelector('#tabs button[data-tab="' + k + '"]');
    return t && (seen(t) || hiki && document.body.classList.contains("ssOpen")) && akeba(e, h) ? 2 : 0;
  }
  function na(e){ return (e.getAttribute("aria-label") || e.textContent).replace(/\s+/g, " ").trim(); }
  var MADONA = { openGate: "トライタイム", tsPortal: "トライサイトの入口へ進む", ttLogin: "トライタイム", zeusGate: "野木画面", stStart: "トライタイム" };   /* h2 の見出しが無い窓の名前（画面の文字） */
  /* どこにあるか。画面の見出しから作る */
  function basho(e){
    var w = e.closest(MADO); if(w){ var mh = w.querySelector("h2"), mn = MADONA[w.id] || mh && mh.textContent.trim(); return "いま開いている" + (mn ? "「" + mn + "」の" : "") + "窓"; }
    if(e.closest("#tabs")) return "画面の上の、切り替えのボタンの並び";
    if(e.closest("#deptBar")) return "画面のいちばん上";
    if(e.closest(".sideTabs")) return "画面の" + (e.getBoundingClientRect().left < window.innerWidth / 2 ? "左" : "右") + "の端";
    if(/\btv-(dict|cmd)-btn\b/.test(e.className)) return "画面の右下";
    var h = hako(e), c = e.closest(".myBox") || e.closest(".card"), m = c && c.querySelector("h2"), l = [];
    if(h && h.classList.contains("ssPanel")) l.push("「" + h.getAttribute("aria-label") + "」の引き出し");
    else if(h){ var t = document.querySelector('#tabs button[data-tab="' + h.id.replace("tab-", "") + '"]'); if(t) l.push("「" + t.textContent.trim() + "」の画面"); }
    if(m && m.firstChild) l.push("「" + (m.firstChild.nodeType === 3 ? m.firstChild.textContent : m.textContent).replace(/（[^）]*）/g, "").replace(/\s+/g, " ").trim() + "」の所");
    return l.join("の、") || "画面の上のほう";
  }
  function setsumei(e){ for(var i = 0; i < HYO.length; i++){ try{ if(e.matches(HYO[i][0])) return HYO[i]; }catch(_){} } return null; }
  /* ボタンの一覧。mise＝1 いま見えている物だけ／2 ほかの画面を開けば見える物だけ。同じ種類が並ぶ物は1つにまとめる。並び＝[{ n:名前, el:要素の探し方, doko:場所, t:説明 }] */
  function ichiran(mise){
    var mita = {}, L = [];
    [].forEach.call(document.querySelectorAll(BTN), function(e){
      if(aru(e) !== mise) return;
      var s = setsumei(e), n = s && s[2] || na(e); if(!n) return;
      var d = basho(e), key = d + "|" + n; if(mita[key]) return; mita[key] = 1;
      L.push({ n: n, el: function(){ return e.isConnected ? e : s ? [].filter.call(document.querySelectorAll(s[0]), function(x){ return aru(x) === 1; })[0] : null; }, doko: d, t: s ? val(s[1]) : "" });
    });
    return L;
  }
  function gyou(L){ var d = ""; return L.map(function(x){ var h = x.doko !== d ? "■" + x.doko + "\n" : ""; d = x.doko; return h + "「" + x.n + "」：" + (x.t || "説明がまだありません。"); }).join("\n"); }
  /* つかさに渡す文：この端末に出ているボタンだけ */
  function watasu(){ return "【いま見えているボタン】\n" + gyou(ichiran(1)) + "\n\n【ほかの画面を開くと使えるボタン】\n" + gyou(ichiran(2)); }
  /* 「助成金のボタンは何？」のように、1つのボタンを聞かれたら、AIを待たずに答えて光らせる */
  function hitotsu(t){
    if(/以外|全部|すべて|全て|ほか|他の/.test(t)) return "";
    var L = ichiran(1).concat(ichiran(2)).filter(function(x){ var i = t.indexOf(x.n); return x.n.length > 1 && x.t && i >= 0 && /^[」』]?(の)?(ボタン|タブ|つまみ|引き出し|って|とは|は何|はなに|を押)/.test(t.slice(i + x.n.length)); }).sort(function(a, b){ return b.n.length - a.n.length; })[0];
    if(!L) return ""; var e = L.el(); if(seen(e)) B.glow(e);
    return "「" + L.n + "」は、" + L.doko + "にあります。" + L.t;
  }

  /* ---------- 帯の「使い方」：いまの画面のボタンの一覧。押すと、その場所が光り、つかさが声で説明する ---------- */
  var TSU = null, NARABI = [];
  function tsukurikata(){
    if(id("ttaTsukai")) return;
    var st = document.createElement("style");
    st.textContent = "#ttaBox{position:absolute;right:0;top:calc(100% + 8px);z-index:3;box-sizing:border-box;width:min(620px,calc(100vw - 32px));max-height:min(62vh,560px);overflow:auto;background:#fff;border:1px solid #1f5aa6;border-radius:12px;box-shadow:0 12px 30px rgba(22,33,58,.28);padding:10px 12px;text-align:left}#ttaBox[hidden]{display:none}"
      + "#ttaBox b.hd{display:block;font-size:15px}#ttaBox .ds{margin:10px 0 2px;font-size:13px;font-weight:bold;color:#1f5aa6}#tgBanso #ttaBox button{display:block;width:100%;text-align:left;border:0;border-top:1px solid #e6ebf1;border-radius:0;padding:9px 6px;font-size:14px;line-height:1.55}#tgBanso #ttaBox button:hover{background:#eef4fc}#ttaBox button b{display:block;font-size:15px}";
    document.head.appendChild(st);
    var b = document.createElement("button"); b.type = "button"; b.id = "ttaTsukai"; b.textContent = "❓ 使い方"; b.setAttribute("aria-expanded", "false");
    B.el.end.parentNode.insertBefore(b, B.el.end);
    TSU = document.createElement("div"); TSU.id = "ttaBox"; TSU.hidden = true; TSU.setAttribute("role", "group"); TSU.setAttribute("aria-label", "いまの画面のボタンの使い方"); B.el.end.parentNode.appendChild(TSU);
    b.addEventListener("click", function(){ if(TSU.hidden) hirakuTsu(); else shimeru(); });
    TSU.addEventListener("click", function(ev){ var x = ev.target.closest("[data-ttn]"); if(x) oshieru(NARABI[+x.getAttribute("data-ttn")]); });
    document.addEventListener("pointerdown", function(ev){ if(TSU.hidden || ev.target.closest && ev.target.closest("#ttaBox,#ttaTsukai")) return; shimeru(); }, true);
    document.addEventListener("keydown", function(ev){ if(ev.key === "Escape") shimeru(); });
  }
  function shimeru(){ if(TSU && !TSU.hidden){ TSU.hidden = true; id("ttaTsukai").setAttribute("aria-expanded", "false"); } }
  function hirakuTsu(){
    if(run && !run.yasumi) yasumu();
    NARABI = ichiran(1); TSU.textContent = "";
    var h = document.createElement("b"); h.className = "hd"; h.textContent = "いまの画面のボタンの使い方（押すと、その場所が光り、声で説明します）"; TSU.appendChild(h);
    var d = "";
    NARABI.forEach(function(x, i){
      if(x.doko !== d){ d = x.doko; var q = document.createElement("div"); q.className = "ds"; q.textContent = d; TSU.appendChild(q); }
      var b = document.createElement("button"), n = document.createElement("b"); b.type = "button"; b.setAttribute("data-ttn", i); n.textContent = x.n; b.appendChild(n); b.appendChild(document.createTextNode(x.t || "説明がまだありません。")); TSU.appendChild(b);
    });
    TSU.hidden = false; TSU.scrollTop = 0; id("ttaTsukai").setAttribute("aria-expanded", "true");
  }
  function oshieru(x){
    if(!x) return; shimeru(); if(run && run.k && run.i) tsugi[run.k] = run.i; yameru(); B.stop();
    var t = "「" + x.n + "」は、" + x.doko + "にあります。" + (x.t || "説明がまだありません。");
    B.note(""); B.text(t); B.el.next.innerHTML = botan(["ichiran", "使い方の一覧に戻る", 1]); B.glow(x.el()); B.say(t);
  }

  /* ---------- 進めない窓の中の「使い方」（2026-12-31-04） ----------
     入口や鍵の窓が出ている間は、帯の「使い方」が無いか、窓の下に隠れて押せない。窓の中に「❓ 使い方」を足し、押すと、その窓のボタンの説明を文字で出して、声でも読む。
     帯より下に出る .ssMv の窓は、帯の「使い方」がそのまま押せるので足さない */
  function madoTsukai(w){
    if(!w.ttaMiru){ w.ttaMiru = new MutationObserver(function(){ madoTsukai(w); }); w.ttaMiru.observe(w, { childList: true }); }   /* 中身が書き直された窓にも付け直す */
    if(w.querySelector(".ttaMado")) return;
    var c = w.firstElementChild; if(!c) return;
    var d = document.createElement("div"), b = document.createElement("button"), o = document.createElement("div");
    d.className = "ttaMado"; d.style.cssText = "margin-top:12px;text-align:left";
    b.type = "button"; b.textContent = "❓ 使い方"; b.setAttribute("aria-expanded", "false");
    b.style.cssText = "font:inherit;font-size:14px;padding:6px 14px;border:1px solid #1f5aa6;border-radius:999px;background:#fff;color:#1f5aa6;cursor:pointer";
    o.hidden = true; o.style.cssText = "margin-top:8px;max-height:34vh;overflow:auto;font-size:14px;line-height:1.7;color:#16213a";
    d.appendChild(b); d.appendChild(o); c.appendChild(d);
    b.addEventListener("click", function(){
      var T = window.TriBanso; if(T) T.stop();
      o.hidden = !o.hidden; b.setAttribute("aria-expanded", String(!o.hidden)); if(o.hidden) return;
      var L = ichiran(1); o.textContent = "";
      L.forEach(function(x){ var p = document.createElement("p"), n = document.createElement("b"); p.style.margin = "0 0 8px"; n.textContent = "「" + x.n + "」"; p.appendChild(n); p.appendChild(document.createElement("br")); p.appendChild(document.createTextNode(x.t)); o.appendChild(p); });
      if(T) try{ T.say(L.map(function(x){ return "「" + x.n + "」は、" + x.t; }).join(""), { wake: true }); }catch(_){}
    });
    /* 窓を閉じる・進むボタンを押したら、説明の声も止める */
    w.addEventListener("click", function(ev){ if(!o.hidden && ev.target.closest("button") && !d.contains(ev.target) && window.TriBanso) window.TriBanso.stop(); }, true);
  }
  function madoMiru(){ [].forEach.call(document.querySelectorAll(TOJI), madoTsukai); }
  madoMiru(); new MutationObserver(madoMiru).observe(document.body, { childList: true });

  window.TriTimeAnnai = {
    /* ご挨拶が終わったら呼ぶ：ひと回り → いま開いている画面の案内 → あとは、開いた画面ごと */
    start: function(banso){
      B = banso; mic(); tsukurikata(); try{ navigator.mediaDevices.addEventListener("devicechange", mic); }catch(_){}
      if(kotobaOk()) K.tsukeru(B, kotobaKae);
      kidou();
      setInterval(miru, 250);
    },
    /* 画面の側から、その場で1つお願いする時（キャンセル料のご案内など）。いまの案内は止める */
    shirase: function(t, q){ if(!B || tomeru) return; if(run && run.k) sumiNi(run.k); yameru(); B.stop(); B.end(true); B.text(t); B.note(""); B.el.next.innerHTML = botan(["mata", "この画面の使い方"]); B.glow(pick(q)); B.say(t); },
    /* ご挨拶の次に話す、初めの一文 */
    hajime: function(){ B = B || window.TriBanso; var s = shoshin(); if(eigo()) return ""; if(s && s.kiku) return KIKU30; var k = tourKey(s), L; if(sumi(k)) return ""; L = s ? shoMawari(s) : hitomawari(); return L[dokomade(k, L.length)].t; },
    /* 「ナビはいらない」を押した時 */
    stop: function(){ tomeru = true; if(SHO){ SHO.remove(); SHO = null; } shimeru(); if(B) yameru(); },
    /* つかさに「この画面の使い方」と聞かれた時の答え（AIを待たない） */
    kotae: function(){ var k = ima(); return k ? narabi(k).map(function(x){ return x.t; }).join("") : ""; },
    /* 1つのボタンを聞かれた時の答え（"" なら AI に聞く）と、つかさに渡すボタンの説明 */
    hitotsu: hitotsu, watasu: watasu,
    /* ボタンの説明の表：いまの画面の分（ほかの部品がつなぐ所）。[{ n:名前, el:要素の探し方, doko:場所, t:説明 }] */
    botanHyo: function(){ return ichiran(1); }, ichiran: ichiran, HYO: HYO,
    /* 試験が見る所 */
    ima: ima, narabi: narabi, hitomawari: hitomawari, shoMawari: shoMawari, G: G, HIKI: HIKI
  };
})();
