/* =====================================================================
   TriTimeKotoba.js — トライタイムの案内（つかさ）の「言語」ボタンと、英語の文（2027-01-02）
   宏史さんの指示（1/2 8:34〜8:38）「このつかさの説明に英訳ボタンをつけられますか？」「イングリッシュを出すのではなく『言語』のボタンで」。
   ・帯の「🌐 言語」を押すと、言語と話す秘書が並ぶ。選ぶと、上に選んだ言語の文、下にもとの日本語が出て、上の文を声で読む。
   ・誰が何語を話すかは TriSecretaries.js の HANASU と同じ（食い違いは test_TriTime_kotoba.py が見る）。
   ・訳は、その場でAIに作らせず、ここに書いてある文を使う（待たない・毎回同じ）。まだ訳の無い言語は「準備中」。
   ・日本語の文を直したら、ここの英語も直す。タブ・引き出しを足して英語を書き忘れると、試験が落ちる。
   ・英語の文の中のボタンの名前は「画面の文字」（英語）と書く。声では英語の方だけを読む。
   ===================================================================== */
(function(){
  "use strict";
  if(window.TriTimeKotoba) return;
  var KEY = "tritime_kotoba", lang = "ja";
  /* [印, 言語の名前, 日本語での名前, 話す秘書, 使えるか] */
  var HYO = [
    ["ja", "日本語", "", "つかさ", 1], ["en", "English", "英語", "つかさ", 1], ["es", "Español", "スペイン語", "つかさ", 0], ["zh", "中文", "中国語", "あずさ", 0],
    ["pt", "Português", "ポルトガル語", "なぎさ", 0], ["ru", "Русский", "ロシア語", "なぎさ", 0],
    ["fr", "Français", "フランス語", "えりさ", 0], ["it", "Italiano", "イタリア語", "えりさ", 0], ["de", "Deutsch", "ドイツ語", "えりさ", 0]
  ];
  try{ lang = localStorage.getItem(KEY) || "ja"; }catch(_){}
  if(!HYO.some(function(h){ return h[0] === lang && h[4]; })) lang = "ja";

  /* タブ：[英語の名前, 説明]。office＝経営企画事務職の時の説明 */
  var TAB = {
    nogi: ["Executive screen", "You can see staff reviews and attendance here."],
    mysch: ["My schedule", "It shows only your own schedule, subsidy deadlines, and the message board."],
    plan: ["Schedule", "You will use this screen every day. It shows the day's visits, the map, and the message board.", "It shows your own schedule and the message board."],
    pt: ["Client registration", "You enter each client's address and preferred days here."],
    intake: ["Cancellations", "When you get a cancellation call, enter it here."],
    course: ["Client history", "You keep notes on each client here, and look back at them."],
    report: ["Plans and reports", "It makes drafts of care plans and reports."],
    admin: ["Manager's window", "You can check cancellations, attendance, and results by month."],
    slip: ["Slips", "It reads the Kaipoke slips and checks them against the schedule and records."],
    model: ["Model course", "It shows a schedule that reaches the sales goal, and how busy the team is."],
    mihon: ["Sample model course", "It makes a sample week from your sales goal."],
    req: ["Requests", "You can send requests, and ask us to fix mistakes."],
    josei: ["Subsidies", "You can check which subsidies fit, and manage the application dates."],
    setup: ["Staff list and settings", "You set up staff, days off, and this device here."]
  };
  var HIKI = {
    jl: ["Contents", "It lists the items on this screen. Press one to jump to it."],
    mn: ["How to use", "You can look up how to use this screen. You can also type a word to search."],
    os: ["Notices", "It sends today's visit time to clients by text message.", "You can read and post notices on the message board."],
    rq: ["Requests", "You can send requests, and ask us to fix mistakes."],
    pl: ["This week's visits", "It shows this week's schedule, day by day."],
    jm: ["Contents", "It is the same as the Contents drawer on the left."],
    ss: ["Draft schedule", "Use it to plan visits, or to change them.", "It is for planning the staff's visits. For your own schedule, use My schedule instead."],
    kp: ["Name and number list", "It matches client numbers and names. You can search by either one."],
    nm: ["Two-person visits", "It lists the clients who need two staff members."],
    nv: ["Open times", "It looks for an open time that fits a new client."],
    ev: ["Schedule check", "It scores the current schedule and suggests changes."],
    kc: ["Company calendar", "It shows company tasks, paydays, subsidy deadlines, and events."],
    ko: ["Shopping record", "It keeps what you bought, how you paid, the delivery date, and the receipt."]
  };
  var BUN = {
    hajimeVisit: "Welcome to TriTime, the schedule system for visits and work. I'm Tsukasa, and I'll be your guide.",
    hajimeOffice: "Welcome to TriTime, the schedule system. I'm Tsukasa, and I'll be your guide.",
    iranai: " If you don't need a guide, open 「設定」(Settings) and press 「ナビはいらない」(No guide).",
    mawari: " Now, let's look around the screen.",
    mainichi: " At first, I'll show you only the parts you use every day, one by one.",
    kai: function(n){ return "This is day " + n + ". Let's go step by step again today."; },
    busho: "At the top is 「使う部署」(Your department). Please check that it shows your own department.",
    tabs: "The buttons along the top change the screen. ",
    hidari: "On the left edge, there are drawers that slide open. ", migi: "On the right edge, there are drawers that slide open. ",
    owari: "That's the end of the tour. When you open a screen, I'll show you how to use it. If you have a question, press my picture and ask me anytime.",
    hyou: "You can see today's visits in this table. The colored column is today. Each card shows the time and the client.",
    chizu: "The map shows today's visits with numbers. Please visit them in number order.",
    kiroku: "After each visit, press 「記録を書く」(Write a record). The nursing record screen will open.",
    cancel: "When you get a cancellation call, press 「キャンセルになった」(Cancelled).",
    mouhitotsu: "Let's learn one more thing today. ",
    tojiru: "When you finish, press 「トライタイムを閉じる」(Close TriTime) at the very top.",
    kiku: "If you're not sure, press my picture and ask me anything.",
    matsuKiroku: "Check today's visits, and have a safe trip. After each visit, press 「記録を書く」(Write a record).",
    matsu: "Check today's visits, and have a safe trip. If you're not sure, press my picture."
  };
  /* 「画面の文字」(英語) is/… の一文。na＝画面に出ている名前 */
  function shokai(x, na, b){ return x ? "「" + na + "」(" + x[0] + "): " + (b && x[2] ? x[2] : x[1]) : ""; }
  /* 声にする文：画面の文字（日本語）は読まず、英語の名前だけを読む */
  function koe(t){ return String(t).replace(/「[^」]*」\(([^)]*)\)/g, "$1").replace(/:\s/g, ". "); }

  /* ---------- 帯のボタンと窓 ---------- */
  var b = null, w = null, kawatta = null;
  function aku(v){ if(!w) return; w.hidden = !v; b.setAttribute("aria-expanded", v ? "true" : "false"); }
  function egaku(){
    if(!b) return;
    var h = HYO.filter(function(x){ return x[0] === lang; })[0];
    b.textContent = "🌐 言語" + (lang === "ja" ? "" : "：" + h[1]);
    w.innerHTML = HYO.map(function(x){ return '<button type="button" data-ttk="' + x[0] + '"' + (x[4] ? "" : " disabled") + ' aria-pressed="' + (x[0] === lang) + '"><span>' + (x[0] === lang ? "✓ " : "") + x[1] + (x[2] ? "（" + x[2] + "）" : "") + "</span><small>" + (x[4] ? x[3] + "が話します" : x[3] + "・準備中") + "</small></button>"; }).join("");
  }
  function tsukeru(B, f){
    kawatta = f; if(b) return;
    var s = document.createElement("style");
    s.textContent = "#tgBanso #ttkBox button{display:flex;justify-content:space-between;gap:16px;align-items:center;width:100%;min-height:40px;text-align:left;border:0;border-radius:8px;padding:7px 12px;font-size:15px;white-space:nowrap}#tgBanso #ttkBox button:not(:disabled):hover{background:#eef4fc}#tgBanso #ttkBox button[aria-pressed=true]{background:#eef4fc;font-weight:bold}#tgBanso #ttkBox button:disabled{color:#7a8594;cursor:default}#ttkBox small{font-size:12.5px;color:#5f6b7a;font-weight:normal}#ttkBox{max-height:min(62vh,440px);overflow:auto}#tgBanso.ttkEn #tgBansoSub{font-size:14.5px;color:#3c4858}";
    document.head.appendChild(s);
    b = document.createElement("button"); b.type = "button"; b.id = "ttkBtn"; b.title = "案内の言語を選びます"; b.setAttribute("aria-controls", "ttkBox");
    w = document.createElement("div"); w.className = "tgPop"; w.id = "ttkBox"; w.hidden = true;
    var set = document.getElementById("tgBansoSet"); set.parentNode.insertBefore(b, set); set.parentNode.appendChild(w);
    egaku(); aku(false);
    b.addEventListener("click", function(){ aku(w.hidden); });
    w.addEventListener("click", function(e){ var x = e.target.closest("[data-ttk]"); if(!x || x.disabled) return; aku(false); var k = x.getAttribute("data-ttk"); if(k === lang) return; lang = k; try{ localStorage.setItem(KEY, k); }catch(_){} egaku(); if(kawatta) kawatta(k); });
    document.addEventListener("click", function(e){ if(!w.hidden && !(e.target.closest && e.target.closest("#ttkBtn,#ttkBox"))) aku(false); }, true);
  }
  window.TriTimeKotoba = { ima: function(){ return lang; }, tsukeru: tsukeru, koe: koe, shokai: shokai, TAB: TAB, HIKI: HIKI, BUN: BUN, HYO: HYO };
})();
