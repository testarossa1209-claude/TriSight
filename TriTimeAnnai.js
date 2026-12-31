/* =====================================================================
   TriTimeAnnai.js — トライタイムの、画面ごとのつかさの案内（2026-12-31）
   宏史さんの指摘（12/31 10:09）「つかさのナビですが、最初の部分だけ説明をしてその他の部分の説明はなにもありません」。

   ・開くと、その端末に出ているタブと引き出しを全部、短い一文ずつ紹介する（ひと回り）。続けて、いま開いている画面の使い方を案内する。
   ・タブや引き出しを開くと、その画面で押す所を、声・帯の文字・光る枠で順に案内する。別の画面へ移ると、前の案内は止めて新しい画面の案内に替える。
   ・声は、同じ日に同じ画面では1回だけ。もう一度は、帯の「もう一度読む」か、つかさの絵に「この画面の使い方」と聞く。
   ・文字を書き始めた時・話している時は、案内を止めて待つ。続きは、帯の「続きを聞く」で聞ける。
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
    ["ss", "ssTab", "予定を組むときと直すときは、ここを使います。"],
    ["kp", "kpTab", "番号と氏名の対照表です。番号やふりがなで探せます。"],
    ["nm", "nmTab", "2名体制の方の一覧です。"],
    ["nv", "nvTab", "新しい利用者さんの希望に、空きがあるかを探します。"],
    ["ev", "evTab", "いまの予定に点数を付け、組み替えの案を出します。"]
  ];
  function val(x){ return typeof x === "function" ? x() : x; }
  function hitomawari(){
    var L = [{ obi: true, el: function(){ return window.TriBanso.el.end; }, t: "こちらは、" + (office() ? "" : "訪問・勤務") + "スケジュール管理システム、トライタイムです。ここからは、私、{名}がナビゲートします。ナビがいらない場合は、「ナビはいらない」を押してください。それでは、画面をひと回りご紹介します。" }];
    if(document.querySelectorAll("#deptBar button, #deptBar select").length && seen(id("deptBar"))) L.push({ el: "#deptBar", t: "いちばん上の「使う部署」です。ご自分の部署になっているか、確かめてください。" });
    var tb = [].filter.call(document.querySelectorAll("#tabs button"), seen);
    tb.forEach(function(b, i){ var k = b.getAttribute("data-tab"); if(TAB[k]) L.push({ el: function(){ return b; }, t: (i ? "" : "上に並んでいるのは、画面を切り替えるボタンです。") + "「" + b.textContent.trim() + "」は、" + val(TAB[k]) }); });
    var saki = { "左": 0, "右": 0 };
    HIKI.forEach(function(h){
      var b = id(h[1]); if(!seen(b)) return;
      var g = b.getBoundingClientRect().left < window.innerWidth / 2 ? "左" : "右", hajime = !saki[g]++;
      if(h[0] === "jm" && !(seen(id("jlTab")) && id("jlTab").getBoundingClientRect().left < window.innerWidth / 2)) h = [h[0], h[1], HIKI[0][2]];
      L.push({ el: function(){ return b; }, t: (hajime ? g + "の端は、横に開く引き出しです。" : "") + "「" + (b.getAttribute("aria-label") || b.textContent).trim() + "」は、" + val(h[2]) });
    });
    L.push({ el: null, t: "ひと回りのご紹介は以上です{呼}。どの画面も、開くと使い方をご案内します。分からないことがあったら、私の絵を押して、いつでも聞いてください。" });
    return L;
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
      ["#cardJsSoon h2", "助成金と補助金の期限が、近い順に並びます。"],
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
      ["#js_save", "正社員にする予定は、職員ごとに、入職日と正社員にする日を入れて「残す」を押します。期限が自動で出ます。"],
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
      ["#ssTitle", "「仮スケジュール表」です。予定は、ここで組んで、ここで直します。"],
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
  function saichu(){ return Date.now() - kaita < 4000 || hanashite() || mado(); }

  /* ---------- 進め方 ---------- */
  var B = null, run = null, last = null, tomeru = false, tsugi = {};
  function botan(h){ return '<button type="button" class="' + (h[2] ? "go" : "") + '" data-tta="' + h[0] + '">' + h[1] + "</button>"; }
  function yameru(){ if(run){ clearTimeout(run.tk); run = null; B.stop(); B.glow(null); } }
  /* 書き始めた・話し始めたら、声を止めて待つ。文字と光る枠は残す */
  function yasumu(){ if(!run) return; clearTimeout(run.tk); run.yasumi = true; run.ban++; run.p = null; B.stop(); B.el.next.innerHTML = botan(["tsuzuki", "続きを聞く", 1]); }
  /* i 番目から、いま見えている所を探す。途中で見えなくなった所は飛ばす（obi＝帯の中。帯は話す時に出るので飛ばさない） */
  function sagasu(L, i){ while(i < L.length && L[i].el && !L[i].obi && !seen(pick(L[i].el))) i++; return i; }
  function hanasu(r, i){ return B.say(r.L[i].t, r.k && i === 0 ? { oku: true } : undefined); }   /* 画面の最初の一文は端末に置き、次に開いた時はすぐ話す */
  /* 1つ案内する。次の文の声は、いまの文の間に作り始めておき、間を空けずに続ける */
  function susumu(){
    var r = run; if(!r) return;
    r.i = sagasu(r.L, r.i);
    if(r.i >= r.L.length){ owari(); return; }
    if(!r.p && saichu()){ r.tk = setTimeout(function(){ if(run === r) susumu(); }, 700); return; }
    var i = r.i, x = r.L[i], ban = ++r.ban, t0 = Date.now(), n = sagasu(r.L, i + 1), p = r.p && r.pi === i ? r.p : null;
    if(!p){ B.stop(); p = hanasu(r, i); }
    r.p = null; if(n < r.L.length){ r.pi = n; r.p = hanasu(r, n); }
    B.note(""); B.text(x.t); B.el.next.innerHTML = n < r.L.length ? botan(["tsugi", "次へ（" + (i + 1) + "／" + r.L.length + "）", 1]) : botan(["mata", "もう一度読む"]);
    B.glow(pick(x.el));
    Promise.resolve(p).then(function(){
      if(run !== r || r.ban !== ban) return;
      if(r.k && i === 0) sumiNi(r.k);
      /* 声が切・声が作れない時は、読める長さだけ待つ */
      r.tk = setTimeout(function(){ if(run === r && r.ban === ban){ r.i = n; susumu(); } }, Math.max(150, Math.min(7000, x.t.length * 90) - (Date.now() - t0)));
    });
  }
  function owari(){ var r = run; run = null; if(r.k){ sumiNi(r.k); delete tsugi[r.k]; } if(r.ato) r.ato(); }
  function hajimeru(k, L, i, ato){ yameru(); if(!L.length) return; run = { k: k, L: L, i: i || 0, ban: 0, p: null, pi: 0, ato: ato || null }; last = { k: k }; B.end(true); susumu(); }
  /* 今日もう聞いた画面：声は出さず、聞き直すボタンだけを帯に出す */
  function shizuka(k){
    B.end(true); B.stop(); last = { k: k };
    B.el.msg.textContent = "この画面の使い方は、今日はご案内しました。もう一度聞くときは「もう一度読む」を押します。";
    B.note(""); B.el.next.innerHTML = botan(["mata", "もう一度読む"]); B.el.bar.style.display = "";
  }
  function mouichido(){ var k = ima() || (last && last.k); if(!k) return; delete tsugi[k]; kaita = 0; B.stop(); hajimeru(k, narabi(k), 0); }
  function hiraita(k){
    var L = narabi(k); if(!L.length){ B.end(true); B.text("この画面で分からないことは、私の絵を押して聞いてください。"); B.el.next.innerHTML = ""; return; }
    if(sumi(k) && !tsugi[k]) shizuka(k); else hajimeru(k, L, Math.min(tsugi[k] || 0, L.length - 1));
  }

  /* 開いている画面が替わったかを見る。行き来の途中で話し出さないよう、替わってから少し置く */
  var mae = "", kawari = 0;
  function miru(){
    if(tomeru || !B) return;
    if(run && !run.yasumi && run.ban && (hanashite() || mado())) yasumu();
    var k = ima(); if(!k) return;
    if(k === mae){ kawari = 0; return; }
    if(!kawari){ kawari = Date.now(); if(run){ if(run.k && run.i){ if(run.i + 1 < run.L.length) tsugi[run.k] = run.i; else { sumiNi(run.k); delete tsugi[run.k]; } } yameru(); } return; }
    if(Date.now() - kawari < 500 || saichu()) return;
    mae = k; kawari = 0; hiraita(k);
  }
  document.addEventListener("click", function(e){
    var b = e.target && e.target.closest && e.target.closest("[data-tta],[data-bs=again]"); if(!b || !B || tomeru) return;
    var k = b.getAttribute("data-tta");
    if(!k){ setTimeout(mouichido, 0); return; }   /* 帯の「設定」の中の「もう一度読む」も、いまの画面の案内を最初から */
    if(k === "mata"){ mouichido(); return; }
    if(!run) return;
    B.stop(); clearTimeout(run.tk); run.ban++; run.p = null; kaita = 0;
    if(k === "tsugi") run.i++;
    run.yasumi = false; susumu();
  });

  window.TriTimeAnnai = {
    /* ご挨拶が終わったら呼ぶ：ひと回り → いま開いている画面の案内 → あとは、開いた画面ごと */
    start: function(banso){
      B = banso; mic(); try{ navigator.mediaDevices.addEventListener("devicechange", mic); }catch(_){}
      mae = ima();
      hajimeru("", hitomawari(), 0, function(){ hiraita(mae = ima()); });
      setInterval(miru, 250);
    },
    /* 「ナビはいらない」を押した時 */
    stop: function(){ tomeru = true; if(B) yameru(); },
    /* つかさに「この画面の使い方」と聞かれた時の答え（AIを待たない） */
    kotae: function(){ var k = ima(); return k ? narabi(k).map(function(x){ return x.t; }).join("") : ""; },
    /* 試験が見る所 */
    ima: ima, narabi: narabi, hitomawari: hitomawari, G: G, HIKI: HIKI
  };
})();
