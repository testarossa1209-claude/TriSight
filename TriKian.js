/* =====================================================================
   TriKian.js — 起案の伴走（2026-12-30・トライサイト専用）

   宏史さんの指摘（2026-12-30）：
   「目的と立ち位置は、慎重にかつ正確に入力しないとならない基礎情報。簡単に『目的を入れてください』だけではとても不親切」
   「一つ一つの入力画面で、正確な目的をトライサイト側がもらえるような誘導をしないとならない。それがナビゲーション」

   ■ 何をするか
     ・目的・立ち位置・インプットの欄ごとに、あずさが1問ずつ例を添えて聞き、文に仕上げて、起案者に確かめる。
     ・実行の前に、3つの欄の食い違いと足りない所を見せる。実行は止めない。
   ■ 守り
     ・立ち位置は「立ち位置は？」と聞かない（2026-05-05の決定）。間柄・見聞きした事実・動かせることを聞く。
     ・起案者が言っていないことを足さない。言っていない数字が文に入ったら、画面に出して確かめてもらう。
     ・「まだ分からない」と言われたら、あずさが目安を添えた選択肢を出し、起案者に選んでもらう。それでも決まらないことだけを、文に残す（2026-12-30 13:43 の宏史さんの指摘）。
     ・確かめてもらうまで、欄には入れない。AIの返事が届かないときは、黙って別のAIに切り替えず、そのことを伝える。
   ■ 声と帯は TriBanso.js をそのまま使う（共通の部品は直していない）。
   使い方：TriKian.setup({ siryo:function(){ return 起案基礎情報の文; } }) のあと、TriKian.dan() が返す段を TriBanso.tour に入れる。
   ===================================================================== */
(function(){
  "use strict";
  var B = window.TriBanso; if(!B || window.TriKian) return;
  var SAIDAI = 5;            /* 1つの欄で聞くのは、最初の質問を入れて5問まで（「まだ分からない」の後の聞き直しは、2回まで数えない） */
  var MACHI = 60000;         /* 返事を待つ長さ */
  var cfg = { siryo: null };
  function id(x){ return document.getElementById(x); }
  function v(k){ return id(k).value.trim(); }

  var RAN = {
    purpose: { na: "目的", midashi: "達成したい目的",
      saisho: { q: "いま、いちばん困っていること、または、こうなってほしいと思うことを、ひと言で教えてください。", rei: ["職員がすぐに辞めてしまう", "新しい利用者さんが増えない"] },
      kimari: "仕上げるのは「達成したい目的」の文です。目的とは、何がどうなれば終わりかという、決着のつく地点です。起案者のやること（提案する・改善する・取り組む）は目的ではありません。\n"
        + "必ずはっきりさせること：(1)どこの、何の問題か (2)いまの数や状態 (3)どうなれば終わりか（数か、見て分かる状態） (4)いつまでか。\n"
        + "聞かないこと：自社かお客様か、起案者の役目、原因、誰がどう確かめるか（次の欄や、施策を考えるときに扱う）。これらは「分からないこと」にも入れない。\n"
        + "文の形：1文目に「いつまでに、どこの、何が、どうなっている」と、終わりの姿を書く。2文目に、いまの数や状態を書く。" },
    situation: { na: "立ち位置", midashi: "起案者の立ち位置",
      saisho: { q: "この問題が起きている会社や部署と、あなたは、どういう間柄ですか。", rei: ["そこの社長です", "そこの管理者です", "相談を受けている外部のコンサルタントです"] },
      yobi: [ { q: "この問題について、ご自分の目で見たこと、直接聞いたことを教えてください。", rei: ["辞めた職員から、直接理由を聞いた", "会議で管理者から報告を受けた"] },
              { q: "この問題について、あなたが自分で決められること、動かせることは何ですか。", rei: ["勤務の組み方は変えられる", "お金のことは社長の了解がいる"] } ],
      kimari: "仕上げるのは、起案者がこの問題に対してどこにいるかを書いた文です。起案者とは、いまあなたと話している本人です。\n"
        + "必ずはっきりさせること：(1)問題の起きている会社・部署との間柄と役目 (2)この問題の原因や様子について、起案者が知っている事実と、それを自分で見たのか、誰かから聞いたのか (3)自分で決められることと、その限り（お金・人）。\n"
        + "目的の欄にある数や期限を、確かめ直さない。目的の欄で決まっていないことを、ここの「分からないこと」に入れない。「決められないこと」だけを聞く質問はしない。\n"
        + "質問に「立ち位置」という言葉を使わない。能力や性格の評価を書かない。\n"
        + "文の形：「私は」で始め、間柄と役目、知っている事実（見た・聞いたの別）、決められることと限り、の順に短く書く。" },
    input: { na: "インプット", midashi: "起案者インプット",
      saisho: { q: "この問題について、何を考えてほしいですか。すでに試したことや、避けたいことがあれば、一緒に教えてください。", rei: ["辞めない職場にする施策がほしい。給料を上げるのは難しい", "面談は試したが、効き目が無かった"] },
      kimari: "仕上げるのは「起案者インプット」、つまり、このあと施策を考えるAIへの頼みの文です。\n"
        + "必ずはっきりさせること：(1)何を考えてほしいか（施策・手順・比較・報告書など） (2)すでに試したことの中身（誰に、何をしたか）と、その結果 (3)使えるお金・人・時期の限り、避けたいこと。\n"
        + "目的と立ち位置の欄に書いてあることは繰り返さず、聞き直さない。施策の中身を、あなたが先に提案しない。\n"
        + "いちばん先に見ること：起案者の頼みが、目的の欄と別の問題になっていないか、立ち位置の欄に書いた限りを超えていないか。ずれていたら、ほかのことより先に、そのことを聞く。選択肢には、「目的のとおり、〜を考えてほしい」と「目的のほうを、〜に変える」のように、どちらに合わせるかを出す。\n"
        + "起案者が、目的のほうを変えると答えたときは、\"目的を直す\" を true にする。" }
  };
  var KATACHI = "\n聞き方の決まり：\n"
    + "・一度に聞くのは1つだけ。専門の言葉を避けた、短い話し言葉で1文か2文。すでに分かっていること、一度聞いたことは聞かない。\n"
    + "・選んで答えられること（期限、目標の数、限り、どちらかなど）は、これまでの話に合った選択肢を2つか3つ、具体的に出す。選択肢は、そのまま答えになる短い文にする。事実を聞くとき（いまの数、起きたことなど）は、選択肢を空にして、答え方の例を2つか3つ出す。\n"
    + "・起案者が「分からない」と言ったら、そこであきらめず、流さない。選択肢を出していなかったときは、同じことを、選べる形に変えて聞く。選択肢を出していたときは、これまでの話から無理のない答えをあなたが1つ選び、理由を短く添えて「仮に〜として進めませんか」と勧める。その選択肢は「仮に〜として進める」と「決めずに進める」の2つにする。世間の相場や統計は言わない。\n"
    + "・「仮に〜」が選ばれたら、仮に決めた言葉のすぐ後ろにだけ「（仮）」と付けて書く（期限だけが仮なら、期限の後ろ。文の終わりには付けない）。「決めずに進める」が選ばれたときと、最後まで決まらなかったときは、必ず「分からないこと」に入れる。黙って落とさない。\n"
    + "・答えが質問とずれていたら、その答えを受け止めてから、次を聞く。\n"
    + "文の決まり：起案者が言ったことと、選んだことだけで書く。言っていない事実・数字・固有名を作らない。例は文に入れない。「来年の9月」のような言い方は、今日の日付をもとに年月へ直す。そのまま欄に入れられる、短く自然な文にする。同じ言葉を重ねない。空欄の印（〔　〕や〇〇）は使わない。\n"
    + "「必ずはっきりさせること」がそろったら、すぐ仕上げる。\n"
    + '次のJSONだけを出力：{"質問":"（もう聞くことが無ければ空）","選択肢":["…"],"例":["…"],"文案":"…","分からないこと":["（必ずはっきりさせることのうち、決まらなかったもの。短い言葉で）"],"目的を直す":false,"仕上がり":true か false}';

  /* ---------- 見た目 ---------- */
  var css = document.createElement("style");
  css.textContent = ".tkn{background:#fff;color:#16213a;border:2px solid #1f5aa6;border-radius:12px;padding:14px 16px;margin:8px 0 10px;font-size:15px;line-height:1.8;text-align:left}"
    + ".tkn .q{font-size:17px;font-weight:bold}.tkn .q b{color:#1f5aa6;margin-right:8px}.tkn .rei{font-size:14px;color:#4a5566;margin:2px 0 8px}"
    + ".tkn textarea{display:block;width:100%;box-sizing:border-box;min-height:62px;font:inherit;font-size:16px;line-height:1.7;padding:9px 11px;border:1px solid #8a97a8;border-radius:8px;background:#fff;color:#16213a}.tkn textarea.bun{min-height:130px}"
    + ".tkn .era{display:flex;flex-direction:column;align-items:flex-start;gap:8px;margin:6px 0 12px}.tkn .era button{font-size:16px;text-align:left;border-radius:10px;padding:9px 16px}.tkn .gyo{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}.tkn button,.tknB{font:inherit;font-size:14px;border:1px solid #1f5aa6;background:#fff;color:#1f5aa6;border-radius:999px;padding:7px 18px;cursor:pointer}"
    + ".tkn button.go{background:#1f5aa6;color:#fff;font-weight:bold}.tkn button:disabled{opacity:.45;cursor:default}.tkn .st{min-height:1.7em;font-size:14px;color:#4a5566;margin-top:4px}"
    + ".tkn .ki{background:#fff6e0;border-left:4px solid #f0a020;padding:6px 12px;margin:8px 0;font-size:14px}.tkn h4{margin:12px 0 2px;font-size:15px;color:#1f5aa6}.tkn li{margin:4px 0}.tkn ul{margin:0;padding-left:1.3em}.tkn li button{font-size:13px;padding:2px 12px;margin-left:8px}"
    + ".tknB{margin:2px 8px 8px 0}@media print{.tkn,.tknB{display:none!important}}";
  document.head.appendChild(css);
  function el(tag, cls, t){ var e = document.createElement(tag); if(cls) e.className = cls; if(t) e.textContent = t; return e; }
  function btn(t, f, cls){ var b = el("button", cls, t); b.type = "button"; b.addEventListener("click", f); return b; }

  /* ---------- 声 ---------- */
  var kiki = 0, kiiteru = false, kangae = false, koeDe = false;
  function hush(){ kiki++; kiiteru = false; if(S) B.kikiHyouji(S.mic, S.st, false); try{ if(window.TriVoice && window.TriVoice.stopListen) window.TriVoice.stopListen(true); }catch(_){} }
  /* 話す。終わったら、声で答えている方には続けて聞き取りを始める（押し直さなくてよいように） */
  function hanasu(t){
    var my = S, g = kiki, p = B.say(t);
    if(p && my && my.inp) p.then(function(){ if(koeDe && S === my && g === kiki && !kangae && !my.koeE) listen(); });
  }
  /* 窓の中身が変わったとき。ナビの帯が出ている間は、帯の段（dan）が声を出す番になったときに話す（声が重ならないように） */
  function kawatta(){ B.stop(); if(!B.touring()) hanasu(koeBun()); }
  function listen(){
    if(!S || !S.inp || kangae) return;
    B.stop(); hush(); var g = kiki, my = S; koeDe = true;
    B.parts().then(function(){
      if(g !== kiki || S !== my) return;
      if(!window.TriVoice || !window.TriVoice.listen){ my.st.textContent = "この端末は声の聞き取りに未対応です。文字で書いてください。"; return; }
      kiiteru = true;
      window.TriVoice.listen({ language: "ja", endSilenceMs: 1800, noSpeechMs: 30000, listeningMessage: B.KIKU,
        status: function(t){ if(g === kiki && S === my && t){ my.st.textContent = t; B.kikiHyouji(my.mic, my.st, t === B.KIKU); } },
        onText: function(t){ if(g !== kiki || S !== my) return; hush(); my.st.textContent = ""; my.okuru(t); },
        onEnd: function(why){ if(g !== kiki || S !== my) return; kiiteru = false; B.kikiHyouji(my.mic, my.st, false); if(why === "nospeech"){ koeDe = false; my.st.textContent = B.KIKENAI; } } });
    }).catch(function(){ if(S === my) my.st.textContent = "声の用意ができませんでした。文字で書いてください。"; });
  }

  /* ---------- あずさに頼む ---------- */
  function yomu(t){ var m = String(t || "").match(/\{[\s\S]*\}/), o = null; try{ o = JSON.parse(m[0]); }catch(_){} if(!o || typeof o !== "object") throw new Error("返事の形を読み取れませんでした"); return o; }
  function moji(x){ return typeof x === "string" ? x.trim() : ""; }
  function narabi(x, n){ return (Array.isArray(x) ? x : []).map(moji).filter(Boolean).slice(0, n); }
  function tanomu(system, hist, kata, hayaku){
    function ikkai(){
      var tk, toki = new Promise(function(_, ng){ tk = setTimeout(function(){ ng(new Error("時間がかかりすぎています")); }, MACHI); });
      var p = B.parts().then(function(){ return window.TriSecretaries.ask("azusa", hist, { system: system, maxTokens: 2000, noFallback: true, fast: !!hayaku }); });
      return Promise.race([p, toki]).then(function(t){ clearTimeout(tk); return t; }, function(e){ clearTimeout(tk); throw e; });
    }
    function kakunin(t){ var o = yomu(t); if(!kata(o)) throw new Error("返事の形を読み取れませんでした"); return o; }
    /* 返事の形が崩れていたときだけ、同じあずさにもう一度頼む */
    return ikkai().then(function(t){ try{ return kakunin(t); }catch(_){ return ikkai().then(kakunin); } });
  }
  function zairyo(k){
    var s = ""; try{ s = cfg.siryo ? String(cfg.siryo() || "") : ""; }catch(_){}
    return Object.keys(RAN).filter(function(x){ return x !== k && v(x); }).map(function(x){ return "【" + RAN[x].midashi + "（起案者が確かめた文）】\n" + v(x); }).join("\n\n") + (s ? "\n\n【起案基礎情報（起案者が入力済み）】\n" + s.slice(0, 12000) : "");
  }
  /* 起案者が言っていない数字を拾う（全角・半角、漢数字は人・年などが続くときだけ、そろえて比べる） */
  function suji(t){
    t = String(t || "").replace(/[０-９]/g, function(c){ return String.fromCharCode(c.charCodeAt(0) - 65248); }).replace(/(\d),(?=\d{3})/g, "$1")
      .replace(/ひとり/g, "1人").replace(/ふたり/g, "2人")
      .replace(/[一二三四五六七八九十]+(?=[人名件回年月日か割倍つ円万千百社店歳時週点])/g, function(k){
        var K = "一二三四五六七八九", i = k.indexOf("十"); if(i < 0) return k.split("").map(function(c){ return K.indexOf(c) + 1; }).join("");
        return String((i ? K.indexOf(k.charAt(i - 1)) + 1 : 1) * 10 + (k.length > i + 1 ? K.indexOf(k.charAt(i + 1)) + 1 : 0)); });
    return t.match(/\d+(?:\.\d+)?/g) || [];
  }
  function tashita(bun, moto){ var m = suji(moto); return suji(bun).filter(function(x, i, a){ return m.indexOf(x) < 0 && a.indexOf(x) === i; }); }

  /* ---------- 欄ごとのやり取り ---------- */
  var S = null, jibun = {}, ban = 0;      /* S＝いま開いている窓。jibun＝「自分で書く」を選んだ欄 */
  function key(){ return S ? "kian" + S.no + "_" + S.dan : ""; }
  function tojiru(){ hush(); kangae = false; if(S){ B.stop(); S.box.remove(); S = null; } }
  function mado(k){
    tojiru(); koeDe = false;
    var box = el("div", "tkn"), my = { no: ++ban, dan: 0, k: k, box: box };
    box.id = "tkn"; S = my;
    var ta = id(k === "kakunin" ? "btn" : k); ta.parentNode.insertBefore(box, ta);
    return my;
  }
  /* 欄を開く。saki＝先に決めた最初の質問（食い違いを直すとき） */
  function hajimeru(k, saki){
    var my = mado(k), R = RAN[k], ima = v(k);
    jibun[k] = false; my.hist = []; my.moto = [];
    /* 書いてある文があるときは、それを土台にして、足りない所から聞く */
    if(ima){ my.moto.push(ima); my.hist.push({ role: "user", content: "いま欄に書いてある文です。これを土台にしてください。\n" + ima }); }
    my.kaisu = 0;
    if(ima && !saki){ kangae = true; toi({ q: "いま書いてある文を読んで、足りない所を見ています。", rei: [] }); kangaeru(my); return; }
    if(saki){ my.kaisu = SAIDAI - 2; my.kai = 1; }   /* 一か所の直しは、聞くのを2問までにする */
    toi(saki || R.saisho);
  }
  function toi(x){
    var my = S; my.dan++; my.kaisu++; my.toi = x; my.box.textContent = ""; my.bun = null; my.koe = my.koeE = "";
    var q = el("div", "q"); q.appendChild(el("b", "", "あずさ")); q.appendChild(document.createTextNode(x.q)); my.box.appendChild(q);
    if(x.era && x.era.length){
      my.box.appendChild(el("div", "rei", "近いものを押してください。違うときは、下の枠に書いてください。"));
      var e = el("div", "era"); x.era.forEach(function(t){ e.appendChild(btn(t, function(){ hush(); my.okuru(t); })); }); my.box.appendChild(e);
    }else if(x.rei && x.rei.length) my.box.appendChild(el("div", "rei", "答え方の例：" + x.rei.map(function(r){ return "「" + r + "」"; }).join("　")));
    my.inp = el("textarea"); my.inp.id = "tknA"; my.inp.setAttribute("aria-label", x.q); my.box.appendChild(my.inp);
    my.st = el("div", "st"); my.st.setAttribute("role", "status");
    var g = el("div", "gyo");
    my.okuruB = btn("答える", function(){ koeDe = false; hush(); my.okuru(my.inp.value); }, "go");
    my.mic = btn("🎤 声で答える", listen);
    my.wakaran = btn("まだ分からない", function(){ hush(); my.okuru("まだ分かりません。"); });
    g.appendChild(my.okuruB); g.appendChild(my.mic);
    if(my.kaisu > 1 || my.kai) g.appendChild(my.wakaran);
    g.appendChild(btn("自分で書く", function(){ var k = my.k; jibun[k] = true; tojiru(); id(k).focus(); }));
    my.box.appendChild(g); my.box.appendChild(my.st);
    my.inp.addEventListener("keydown", function(e){ if(e.key === "Enter" && !e.shiftKey && !e.isComposing && e.keyCode !== 229){ e.preventDefault(); my.kaita = true; koeDe = false; hush(); my.okuru(my.inp.value); } });
    my.okuru = function(t){
      t = String(t || "").trim(); if(!t){ my.st.textContent = "答えを書いてください。"; return; }
      if(kangae || S !== my) return;
      my.inp.value = t;
      if(t.length <= 16 && /(分か|わか)(ら(ない|ん|ず)|りません)/.test(t)){ if(!my.okutta) my.wa = (my.wa || 0) + 1; my.kari = !!(x.era && x.era.length); }   /* 声や文字で「分からない」と答えたときも同じ */
      if(!my.okutta){ my.hist.push({ role: "assistant", content: "質問：" + x.q }, { role: "user", content: t }); my.moto.push(t); my.okutta = t; }
      else { my.hist[my.hist.length - 1].content = t; my.moto[my.moto.length - 1] = t; }   /* 届かなかった後の送り直し。直した答えに置き換える */
      kangaeru(my);
    };
    my.okutta = null;
    if(kangae) return;
    kawatta();
    if(my.kaita && !koeDe) try{ my.inp.focus({ preventScroll: true }); }catch(_){}   /* 文字で答えている方は、続けて打てるように */
  }
  function koeBun(){
    if(!S) return "";
    if(S.koeE || S.koe) return S.koeE || S.koe;
    var x = S.toi; return x.q + (x.era && x.era.length ? x.era.map(function(t, i){ return (i + 1) + "つ目、" + t; }).join("。") + "。近いものを押すか、お答えください。" : x.rei && x.rei.length ? "例えば、" + x.rei.join("、または、") + "、などです。" : "");
  }
  function kinshi(my, on){ [].forEach.call(my.box.querySelectorAll("button,textarea"), function(b){ if(b.textContent !== "自分で書く") b.disabled = on; }); }
  function kangaeru(my){
    B.stop(); hush(); kangae = true; my.koeE = ""; kinshi(my, true); my.st.textContent = "あずさが考えています…";
    var R = RAN[my.k], saigo = my.kaisu - Math.min(my.wa || 0, 2) >= SAIDAI, zai = zairyo(my.k);
    var sys = "あなたはトライサイトのナビゲーター、あずさです。起案者に1問ずつ聞いて、文を一緒に仕上げます。\n" + R.kimari + KATACHI
      + (my.kari ? "\n起案者は、選択肢を見ても「分からない」と答えました。今回は必ず、仮の答えを1つ勧める質問をして、選択肢は「仮に〜として進める」「決めずに進める」の2つにする。同じ質問や、数を減らしただけの選択肢は出さない。" : "")
      + (saigo ? "\nこれが最後です。質問は空にして、いま分かっていることだけで文案を仕上げる。" : "") + (my.naosu ? "\n起案者が、できた文案の直しを頼んでいます。頼まれた所だけを直し、質問は空にして仕上げる。" : "") + (zai ? "\n\n以下は、すでに分かっていることです。\n" + zai : "");
    tanomu(sys, my.hist, function(o){ return moji(o["質問"]) || moji(o["文案"]) || o["目的を直す"] === true; }, true).then(function(o){
      if(S !== my) return; kangae = false; my.kari = false;
      if(my.k === "input" && o["目的を直す"] === true){ mokutekiE(my.moto.join("\n")); return; }
      var q = moji(o["質問"]), bun = moji(o["文案"]), n = narabi(o["分からないこと"], 5);
      if((q && !saigo && !my.naosu && o["仕上がり"] !== true) || !bun){
        if(!q) throw new Error("返事の形を読み取れませんでした");
        var x = { q: q, rei: narabi(o["例"], 3), era: narabi(o["選択肢"], 3) };
        if(my.k === "situation" && /立ち位置/.test(q)) x = R.yobi[Math.min(my.kaisu, R.yobi.length) - 1];   /* 直接は聞かない */
        toi(x); return;
      }
      kakuninBun(my, bun, n, zai);
    }).catch(function(e){ todokanai(my, e, function(){ kangaeru(my); }); });
  }
  /* インプットの話の中で、目的のほうを変えると決まったとき：目的の欄に戻り、いまの話を土台に直す。終わると、ナビがインプットの欄へ戻す */
  function mokutekiE(hanashi){
    var my = mado("purpose"); jibun.purpose = false; my.moto = [hanashi];
    my.hist = [{ role: "user", content: "目的を変えます。前の目的は、もう使いません。変えたい話だけで書いてください。変えたい話は、次のとおりです。\n" + hanashi }];
    kangae = true; my.kaisu = 0; toi({ q: "分かりました。目的から直します。", rei: [] }); kangaeru(my);
  }
  function todokanai(my, e, mou){
    if(S !== my) return; kangae = false; kinshi(my, false);
    my.st.textContent = "あずさの返事が届きませんでした（" + (e && e.message ? e.message : e) + "）。";
    var b = btn("もう一度頼む", function(){ this.remove(); mou(); }); b.style.marginLeft = "8px"; my.st.appendChild(b);
    my.dan++; my.koeE = "あずさの返事を作れませんでした。「もう一度頼む」を押してください。"; kawatta();
  }
  /* できた文を見せて、確かめてもらう。押すまで欄には入れない */
  function kakuninBun(my, bun, n, zai){
    if(n.length) bun = bun.replace(/\s*まだ分からないこと：[^\n]*$/, "") + "\nまだ分からないこと：" + n.join("、") + "。";
    my.dan++; my.bun = bun; my.box.textContent = ""; my.inp = null; my.naosu = false; my.hist.push({ role: "assistant", content: "文案：" + bun });
    var t = tashita(bun, my.moto.join("\n") + "\n" + zai), R = RAN[my.k];
    var q = el("div", "q"); q.appendChild(el("b", "", "あずさ")); q.appendChild(document.createTextNode("こう書きました。合っていますか。")); my.box.appendChild(q);
    var ta = el("textarea", "bun"); ta.id = "tknBun"; ta.value = bun; ta.setAttribute("aria-label", R.midashi + "の文案"); my.box.appendChild(ta);
    my.box.appendChild(el("div", "rei", "この枠の中で、そのまま書き直せます。"));
    if(t.length) my.box.appendChild(el("div", "ki", "お答えの中に無かった数字です。合っているか、確かめてください：" + t.join("、")));
    my.st = el("div", "st"); my.st.setAttribute("role", "status");
    var g = el("div", "gyo");
    my.yoi = btn("これでよい", function(){
      var b = ta.value.trim(); if(!b){ my.st.textContent = "文が空です。"; return; }
      var k = my.k, e = id(k); tojiru(); e.value = b; e.dispatchEvent(new Event("input", { bubbles: true })); e.dispatchEvent(new Event("change", { bubbles: true }));
      if(!B.touring()) e.scrollIntoView({ behavior: "smooth", block: "center" });
    }, "go");
    g.appendChild(my.yoi);
    g.appendChild(btn("違う所がある", function(){
      var b = ta.value.trim(); if(b && b !== my.bun){ my.moto.push(b); my.hist.push({ role: "user", content: "文案を、自分でこう書き直しました。\n" + b }); }
      my.naosu = true; toi({ q: "どこが違いますか。正しくは、どうですか。", rei: [] });
    }));
    g.appendChild(btn("自分で書く", function(){ var k = my.k; jibun[k] = true; if(!v(k)) id(k).value = ta.value; tojiru(); id(k).focus(); }));
    my.box.appendChild(g); my.box.appendChild(my.st);
    /* 仕上がった文は、周りに聞かれて困ることがあるので、声では読まない */
    my.koe = "文ができました。" + (t.length ? "お答えの中に無かった数字が入っています。合っているか、確かめてください。" : n.length ? "分からないことは、分からないと書いておきました。" : "") + "合っていれば、「これでよい」を押してください。";
    kawatta();
  }

  /* ---------- 実行の前の確かめ ---------- */
  var sumi = "", susumu = false;       /* sumi＝確かめた時の3つの欄。susumu＝「このまま進む」を押した */
  function ato(){ return ["purpose", "situation", "input"].map(v).join("\u0001"); }
  function kakunin(){
    var my = mado("kakunin"), aru = Object.keys(RAN).filter(function(k){ return !v(k); }), koko = ato();
    if(aru.length){ my.box.appendChild(el("div", "q", "先に、「" + aru.map(function(k){ return RAN[k].midashi; }).join("」「") + "」の欄を書いてください。")); my.box.appendChild(btn("閉じる", tojiru)); return; }
    my.box.appendChild(el("div", "q", "3つの欄を確かめています"));
    my.st = el("div", "st"); my.st.setAttribute("role", "status"); my.box.appendChild(my.st);
    var g0 = el("div", "gyo"); g0.appendChild(btn("確かめずに進む", susumeru)); my.box.appendChild(g0);
    var sys = "あなたはトライサイトのナビゲーター、あずさです。施策を考えるAIに渡す前に、起案者が書いた「目的」「立ち位置」「インプット」を突き合わせます。\n"
      + "食い違い：欄どうしで、相手・部署・数・時期・求めていることが合っていない所。目的に、決着の地点ではなく起案者のやることが書いてある場合も含む。\n"
      + "足りない所：それが無いと、施策が一般論や的外れになる情報。誰の問題か、いま何が起きているか、何がどうなれば終わりか、起案者が動かせること、のうち書かれていないもの。\n"
      + "決まり：書いてあることだけで判断し、想像で補わない。ささいな言い回しは挙げない。大事な順に、それぞれ3つまで。無ければ空の配列にする。良し悪しの評価や注意ではなく、どこがどう合っていないかの事実を、短い話し言葉で書く。「まだ分からない」と書いてあることは、足りない所に入れず、分からないまま進む所に入れる。ただし、ほかの欄に答えが書いてあるものは、どちらにも入れない。\n"
      + "質問は、そこを直すために起案者に聞く短い1文。「立ち位置」という言葉を使わない。\n"
      + '次のJSONだけを出力：{"食い違い":[{"欄":"目的|立ち位置|インプット","内容":"…","質問":"…"}],"足りない所":[{"欄":"目的|立ち位置|インプット","内容":"…","質問":"…"}],"分からないまま進む所":["…"]}';
    var z = zairyo("x"), r = (id("referenceInput") || {}).value || "";
    (function tanomi(){
      kangae = true; my.dan++; my.machi = true; my.koeE = ""; my.koe = "3つの欄を確かめています。"; my.st.textContent = "あずさが、食い違いと足りない所を見ています…"; kawatta();
      tanomu(sys, [{ role: "user", content: z + (r.trim() ? "\n\n【ベース資料】\n" + r.slice(0, 12000) : "") }], function(o){ return Array.isArray(o["食い違い"]) && Array.isArray(o["足りない所"]); })
        .then(function(o){ if(S !== my) return; kangae = false; my.machi = false; sumi = koko; kekka(my, o); })
        .catch(function(e){ if(S === my){ my.machi = false; todokanai(my, e, tanomi); } });
    })();
  }
  function susumeru(){ sumi = ato(); susumu = true; tojiru(); if(!B.touring()) id("btn").scrollIntoView({ behavior: "smooth", block: "center" }); }
  function kekka(my, o){
    var a = o["食い違い"].filter(function(x){ return x && moji(x["内容"]); }).slice(0, 3), b = o["足りない所"].filter(function(x){ return x && moji(x["内容"]); }).slice(0, 3), c = narabi(o["分からないまま進む所"], 5);
    my.dan++; my.box.textContent = "";
    my.box.appendChild(el("div", "q", a.length || b.length ? "実行の前に、ご覧ください" : "食い違いと足りない所は、見つかりませんでした"));
    function retsu(t, l){
      if(!l.length) return; my.box.appendChild(el("h4", "", t)); var u = el("ul"); my.box.appendChild(u);
      l.forEach(function(x){
        if(typeof x === "string"){ u.appendChild(el("li", "", x)); return; }
        var k = Object.keys(RAN).filter(function(y){ return String(x["欄"] || "").indexOf(RAN[y].na) >= 0; })[0] || "purpose", li = el("li", "", x["内容"]), q = moji(x["質問"]);
        if(!q || /立ち位置/.test(q)) q = "この点は、正しくはどうですか。" + x["内容"];
        li.appendChild(btn("「" + RAN[k].midashi + "」を直す", function(){ hajimeru(k, { q: q, rei: [] }); id("tkn").scrollIntoView({ behavior: "smooth", block: "center" }); })); u.appendChild(li);
      });
    }
    retsu("食い違っている所", a); retsu("足りない所", b); retsu("まだ分からないまま進む所", c);
    my.st = el("div", "st"); var g = el("div", "gyo"); my.yoi = btn("このまま進む", susumeru, "go"); g.appendChild(my.yoi); my.box.appendChild(g); my.box.appendChild(my.st);
    my.koe = (a.length ? "食い違っている所が、" + a.length + "つあります。" : "") + (b.length ? "足りない所が、" + b.length + "つあります。" : "")
      + (a.length || b.length ? "直すときは、それぞれの横のボタンを押してください。直さずに進むときは、「このまま進む」を押してください。" : "3つの欄は、合っています。「このまま進む」を押してください。");
    kawatta();
  }

  /* ---------- ナビの段（TriBanso.tour に入れる） ---------- */
  function owatta(k){ return v(k) && document.activeElement !== id(k); }
  /* mado＝窓が開いている間の段（いちばん先に置く）。jido＝欄が空なら窓を開き、そろったら確かめる段（最後の「実行」の前に置く） */
  function dan(){
    var mado = [
      { key: key, when: function(){ return !!S && !!S.machi; }, talk: ["目的と、あなたとの間柄と、頼みたいことが、合っているかを見ています。"],
        text: "実行の前に、3つの欄に食い違いや足りない所が無いかを確かめています。このままお待ちください。" },
      { key: key, when: function(){ return !!S; }, el: function(){ return S.koeE ? S.st.querySelector("button") : S.inp || S.yoi || null; },
        voice: function(){ hanasu(koeBun()); return ""; },   /* 声はここで出す。話し終わりを知って、続けて聞き取るため */
        text: function(){ return S.koeE || S.koe || (kangae ? "あずさが考えています。このままお待ちください。" : "") || S.toi.q + (S.toi.era && S.toi.era.length ? "近いものを押すか、光っている枠に、答えを書いてください。" : "光っている枠に、答えを書いてください。"); } }
    ], jido = [];
    Object.keys(RAN).forEach(function(k){
      jido.push({ key: "jibun_" + k, el: function(){ return id(k); },
        when: function(){ if(S || owatta(k)) return false; if(!v(k)) susumu = false; if(!jibun[k] && !v(k)){ hajimeru(k); return false; } return true; },
        text: { purpose: "「達成したい目的」の欄です。誰の、何が、いつまでに、どうなれば終わりかを書いてください。", situation: "「起案者の立ち位置」の欄です。相手との間柄、ご自分で見聞きした事実、ご自分で動かせることを書いてください。",
          input: "「起案者インプット」の欄です。何を考えてほしいか、すでに試したこと、避けたいことを書いてください。" }[k] + "分からない所は、「まだ分からない」と書いておけば大丈夫です。書き終えたら、欄の外を一度押してください。" });
    });
    jido.push({ key: "kakunin", text: "3つの欄がそろいました。", when: function(){ if(!S && !susumu && sumi !== ato()) kakunin(); return !!S; } });
    return { mado: mado, jido: jido };
  }

  /* 欄ごとのボタン（ナビが要らない方も、いつでも使える） */
  Object.keys(RAN).forEach(function(k){ var e = id(k), b = btn("あずさと一緒に書く", function(){ hajimeru(k); }, "tknB"); b.setAttribute("data-kian", k); e.parentNode.insertBefore(b, e); });
  (function(){ var e = id("btn"), b = btn("実行の前に、3つの欄を確かめる", kakunin, "tknB"); b.setAttribute("data-kian", "kakunin"); e.parentNode.insertBefore(b, e); })();

  window.TriKian = { version: "1.1", setup: function(o){ for(var k in (o || {})) if(k in cfg) cfg[k] = o[k]; }, dan: dan, hajimeru: hajimeru, kakunin: kakunin, tojiru: tojiru, tashita: tashita,
    busy: function(){ return kiiteru || (kangae && !(S && S.machi)); }, hush: hush, hiraite: function(){ return !!S; } };
})();
