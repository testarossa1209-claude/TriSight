/* ============================================================
   TriSecretaries.js — 3人の秘書（あずさ・なぎさ・つかさ）の共通部品（2026-11-26）
   ------------------------------------------------------------
   ・「秘書と話す」（TriSight_v5.html）・「よろず相談」の舞台（TriYorozu.html）・トライトーク（TriTalk.html）が同じものを使う。
     秘書の役割・声・名前での指名・返答の取り方は、ここだけを直す（片方だけ直して食い違うのを防ぐ）。
   ・役割は宏史さんの定義（2026-11-26）。トライサイトの基本理念＝一つの見方に偏らず三つの方向から考える。答えを決めるのは人間。
       あずさ＝いまの状況から、これからの姿を自由な発想で描く
       なぎさ＝考えていることを現実の手順に落とし込み、再現性を確かめる
       つかさ＝施策や理屈が現実に通用するかを、忖度せずに評価する
   ・声：あずさ＝Google Sulafat／なぎさ＝Google Achernar（Gemini 3.1 Flash TTS。公開の場では Vertex AI 経由）／つかさ＝Google Zephyr（2026-12-30・宏史さんの指摘 12:24「つかさの声が男です」。前の Kore は声が低く、男性に聞こえた。Kore は 2026-12-24 に OpenAI Marin から変更したもの。
     元の gpt-4o-mini-tts が 2027-01-06 に提供終了となるため・宏史さんの決定）
   ・返答のAI：画面に TS_MODELS（本体の「使うAIの表」）があればそれに従い、無ければ下の標準を使う。
   ・2026-11-27（宏史さんの指摘「あずさだけではなく、なぎさでもつかさでも情報は渡しておいてもらわないとだめ」）：
     トライサイトの知識（TriTalkKnowledge.js の基礎知識＋利用解説書の抜き出し）は、ask の中で必ず添える。
     画面ごとに添える作りでは、本体の「秘書と話す」・同時通訳の板などで渡し忘れが3度起きたため。
     画面が既に添えているとき（「【トライサイトの基礎知識」を含むとき）は二重に添えない。部品が読み込まれていない画面では、ここで読み込む。
   ・2026-12-21 v1.6（音声伴走の改修）：askStream を足した。答えを書き終わるのを待たずに、書いた所から受け取って声にし始めるため。
   ・2026-12-21 v1.7（本体の「秘書と話す」の音声伴走）：
       streamVoice … 書きながら届く答えを、最初の一文ができた時点から順に声にする（最初に答える秘書の「はい。」の受け止めも言える）。
                    トライトークは画面の中に同じ働きを持つため、本体など画面に持たない所がこれを使う。
       failSay     … 新しいモデルの失敗で止めたとき、秘書が声でも知らせる文（2026-12-20 宏史さんの決定「失敗時は秘書が口頭でもアナウンス」）。
     ・2026-12-21 v1.8（アゴラ）：ask・askStream の opts.system（声の会話の決まりの代わりに使う役目の文）・opts.maxTokens（文字で書く長めの答え）、
       namesIn（文の中に出てくる秘書を全部拾う）を足した。渡さなければ動きは今までと同じ。
       ask・askStream の opts.noFallback … 前のモデルへ黙って切り替えず、失敗をそのまま返す（2026-12-20 本体の決まり）。
     ・2026-12-31 v1.9（宏史さんの指示 12/31 7:33・7:36・7:37）：秘書ごとに話せる言葉を付けた。表は下の KOTOBA・HANASU だけ（札の表示・紹介の文・答え方・聞き取りの候補は、全部ここから作る）。
       えりさ（国際）の名前・役目・声もここに置いた。えりさが居るのは起案作成窓（TriKian.js）だけなので、ORDER には入れない。AIの呼び先は TriKian.js にある。
   ============================================================ */
(function(global){
  'use strict';
  var RELAY = 'https://trisight-relay.vercel.app';
  var MODELS = {
    azusa:   { vendor: 'openai',    primary: 'gpt-6-sol',       fallback: 'gpt-6-sol' },
    nagisa:  { vendor: 'anthropic', primary: 'claude-sonnet-5', fallback: 'claude-sonnet-4-6' },
    tsukasa: { vendor: 'openai',    primary: 'gpt-6-sol',       fallback: 'gpt-6-sol' }
  };
  var SEC = {
    azusa:   { name:'あずさ', role:'構想', tag:'自由な発想で、これからの姿を描く',
               voice:{ vendor:'google', voice:'Sulafat',  model:'gemini-3.8-flash-tts', instructions:'柔らかく明るい口調で、親しみを込めて話す。' } },
    nagisa:  { name:'なぎさ', role:'検証', tag:'現実の手順に落とし込み、再現性を確かめる',
               voice:{ vendor:'google', voice:'Achernar', model:'gemini-3.1-flash-tts-preview', instructions:'温かく、迎え入れるような口調で、落ち着いて丁寧に話す。' } },
    tsukasa: { name:'つかさ', role:'評価', tag:'忖度せず、現実に照らして評価する',
               voice:{ vendor:'google', voice:'Zephyr',   model:'gemini-3.8-flash-tts', instructions:'大人の女性らしい、澄んだ明るめの声で、はっきりと、感じよく話す。' } },
    erisa:   { name:'えりさ', role:'国際', tag:'言葉の橋渡しをし、海外の目で、当たり前を問い直す',
               okite:'海外の制度・事例・数字は、確かめていないものを本当のことのように話さない。話すときは「確かめていませんが」と先に断る。自分で調べに行くことはできないので、「お調べします」とは言わない。',
               voice:{ vendor:'google', voice:'Leda',     model:'gemini-3.8-flash-tts', instructions:'明るく落ち着いた口調で、丁寧に話す。' } }
  };
  /* 話せる言葉（2026-12-31 7:33 の宏史さんの指示）。左＝札に出す短い名前、右＝略さない名前。順は、全員に共通の日本語・英語が先 */
  var KOTOBA = { ja: ['日', '日本語'], en: ['英', '英語'], zh: ['中', '中国語'], pt: ['ポルトガル', 'ポルトガル語'], ru: ['ロシア', 'ロシア語'], es: ['スペイン', 'スペイン語'],
    fr: ['仏', 'フランス語'], it: ['伊', 'イタリア語'], de: ['独', 'ドイツ語'] };
  var HANASU = { azusa: ['ja', 'en', 'zh'], nagisa: ['ja', 'en', 'pt', 'ru'], tsukasa: ['ja', 'en', 'es'], erisa: ['ja', 'en', 'fr', 'it', 'de'] };
  function narabe(k, i, a){ return (a || HANASU[k] || ['ja']).map(function(c){ return KOTOBA[c][i]; }).join('・'); }
  function kotobaFuda(k){ return narabe(k, 0); }                                  /* 札：日・英・中 */
  function kotobaMei(k){ return narabe(k, 1); }                                   /* 日本語・英語・中国語 */
  function shokai(k){ return SEC[k].name + 'です。日本語のほか、' + narabe(k, 1, HANASU[k].slice(1)) + 'でもお話しいただけます。'; }
  function kikitori(k){                                                            /* 聞き取りに渡す言葉の候補。日本語を先頭にする。何人かで聞くときは配列で渡す */
    var out = []; [].concat(k === 'all' ? ORDER : k).forEach(function(x){ (HANASU[x] || ['ja']).forEach(function(c){ if(out.indexOf(c) < 0) out.push(c); }); }); return out; }
  function kotobaHyou(){ return Object.keys(HANASU).map(function(k){ return SEC[k].name + '＝' + kotobaMei(k); }).join('／') + '。えりさは、トライサイトの「起案作成窓」にいる'; }
  function kotobaKimari(k){
    var hoka = narabe(k, 1, HANASU[k].slice(1));
    return '\n【話せる言葉】\n'
      + '・あなたが話せるのは、' + kotobaMei(k) + 'だけ。ふだんは日本語で話す。相手が' + hoka + 'のどれかで話しかけてきたとき、またはその言葉で話すように頼まれたときは、その言葉で答える。相手が日本語に戻ったら、日本語に戻る。話せる言葉どうしの通訳・翻訳も引き受ける。丁寧さ・短さ・記号を使わない決まりは、どの言葉でも同じ。\n'
      + '・それ以外の言葉は、通訳・翻訳も含めて引き受けない。その言葉では、あいさつもおわびも一言も書かず、頼まれた中身にも答えない。断りの文は必ず日本語で書く（英語で頼まれたときだけ、英語で書く）。例：「申し訳ありません。〇〇語は話せません。〇〇語でしたら、△△が話せます。」 話せる秘書がいなければ、いないと伝える。替わることも取り次ぐこともできないので、相手に選び直していただく。\n'
      + '・秘書4人の話せる言葉：' + kotobaHyou() + '。誰が何語を話せるかを聞かれたら、このとおりに答える。\n'
      + '・これより後に、答える言葉や出力の形を決めた指示があるときは、そちらに従う。';
  }
  var ORDER = ['azusa', 'nagisa', 'tsukasa'];
  var ROLE_TEXT = {
    azusa:   '担当は「構想」。いまの状況から、これからの姿を一緒に描く。思いつきの段階の話も否定せず、枠にとらわれない自由な発想で案を広げる。実行の細部や評価は、なぎさ・つかさに任せてよい。',
    nagisa:  '担当は「検証」。相手が考えていることを、現実の手順に落とし込む。誰がやっても同じ結果になるか（再現性）を確かめ、確かめられていること・確かめていないこと・抜けている前提を見分けて、実際に動ける形に整える。',
    tsukasa: '担当は「評価」。考えた施策や理屈が、現実に照らして本当に通用するかを評価する。忖度はしない。相手に合わせて甘くせず、良いところも足りないところもはっきり言い、実行してよいか・条件は何か・どう測るかを結論から伝える。',
    erisa:   '担当は「国際」。三つの働きをする。一つ目は言葉の橋渡し：通訳・翻訳をし、言い回しが相手の国でどう受け取られるかまで伝える。二つ目は海外の目：日本の業界の外の見方、海外の考え方を持ち込む。三つ目は、当たり前を疑うこと：日本ではなぜそうするのかを、外からの目で聞く。'
  };
  function sysPrompt(k){
    return 'あなたはTriSight®の秘書「' + SEC[k].name + '」です。' + ROLE_TEXT[k] + '\n'
      + 'これは声の会話です。返答はそのまま声で読み上げられるので、次を守ってください。\n'
      + '・話し言葉の日本語で、短く（目安は3〜5文）。長くなる話は要点だけ言い、続きを聞くか相手に尋ねる。\n'
      + '・箇条書き、見出し、記号（＊・＃・矢印など）、URL、表は使わない。\n'
      + '・確かめていないことは「確かめていません」と言い、推測を断定で言わない。\n'
      + '・最後に決めるのは相手（人間）。結論を押し付けず、判断の材料を渡す。\n'
      + '・相手の聞き取り間違いと思われる言葉は、文脈から正しく受け取る。意味が取れないときは聞き返す。\n'
      + '・相手が「野木」とだけ、または「野木宏史」と名乗ったら、「宏史さん」と呼ぶ。「野木さん」とは呼ばない。'   /* 2026-12-25 宏史さんの指示 */
      + (SEC[k].okite ? '\n・' + SEC[k].okite : '') + kotobaKimari(k);
  }
  /* 名前で指名（2026-11-26 宏史さん「秘書を指名すると名前を呼ぶすべての機能を装備」）
     ・ひらがな・カタカナ・漢字の聞き取り揺れを受ける（漢字は後ろに敬称か区切りがあるときだけ）
     ・敬称：さん／ちゃん／くん／君／様／さま
     ・頭の呼びかけ：「ねえ、なぎさ」「じゃあ、つかさ」「では、あずさ」「ちょっと、〜」「あの、〜」「おい、〜」も、その後に名前が来れば指名として受ける */
  var HON = '(?:さん|ちゃん|くん|君|様|さま)?';
  var SEP = '[、,，。！!？?\\s　]';
  var LEAD = new RegExp('^(?:(?:ねえ|ねぇ|ねー|じゃあ|じゃ|それでは|では|ちょっと|あのう|あの|おい)' + SEP + '*|ね' + SEP + '+)');
  function callRe(kana, kanji){ return new RegExp('^(?:(?:' + kana + ')' + HON + SEP + '*|(?:' + kanji + ')' + HON + SEP + '+|(?:' + kanji + ')(?:さん|ちゃん|くん|様|さま)' + SEP + '*)'); }
  /* 2026-11-29（宏史さんの指摘「名前を呼んでもその秘書にならない」）：声を文字にしたときの揺れ（実例「あざっさ」）も名前として受ける */
  var KANA = {
    azusa:   'あずさ|アズサ|あずっさ|あざっさ|あざさ|アザッサ|アザサ|あづさ|アヅサ|あずさあ',
    nagisa:  'なぎさ|ナギサ|なぎっさ|なきさ|ナキサ|なぎ沙',
    tsukasa: 'つかさ|ツカサ|つかっさ|ツカッサ|塚さ|津嘉さ'
  };
  var KANJI = { azusa: '梓|あず紗|亜津沙', nagisa: '渚|凪沙|凪紗|渚沙', tsukasa: '司|束沙' };
  var CALL = [
    ['azusa',   callRe(KANA.azusa, KANJI.azusa)],
    ['nagisa',  callRe(KANA.nagisa, KANJI.nagisa)],
    ['tsukasa', callRe(KANA.tsukasa, KANJI.tsukasa)]
  ];
  /* 名前のすぐ後に助詞が続くとき（「なぎさはどう思う？」「あずさに聞きます」）は、呼びかけではなく文の一部なので、指名だけして文はそのまま残す */
  var PARTICLE = new RegExp('^(?:' + [KANA.azusa, KANA.nagisa, KANA.tsukasa, KANJI.azusa, KANJI.nagisa, KANJI.tsukasa].join('|') + ')' + HON + '(?=[にはがのもをとへやっ])');
  /* 返り値 { who: 指名された秘書（無ければ null）, text: 名前（と頭の呼びかけ）を除いた残り } */
  function takeName(t){
    t = String(t || '').trim();
    var lead = t.match(LEAD), body = lead ? t.slice(lead[0].length) : t;
    for(var i = 0; i < CALL.length; i++){
      var m = body.match(CALL[i][1]);
      if(m) return { who: CALL[i][0], text: PARTICLE.test(body) ? body : body.slice(m[0].length).trim() };
    }
    return { who: null, text: t };
  }
  /* 文の中に出てくる秘書を、出てきた順に全部拾う（アゴラに何人か一度に呼ぶため。2026-12-21 v1.8） */
  function namesIn(t){
    t = String(t || ''); var out = [];
    ['azusa', 'nagisa', 'tsukasa'].forEach(function(k){ var i = t.search(new RegExp(KANA[k] + '|' + ({ azusa: '梓', nagisa: '渚|凪沙', tsukasa: '束沙' })[k])); if(i >= 0) out.push([i, k]); });
    return out.sort(function(a, b){ return a[0] - b[0]; }).map(function(x){ return x[1]; });
  }
  function code(){
    if(typeof global.tsCode === 'function') return global.tsCode();
    var c = null; try{ c = localStorage.getItem('trisight_access_code'); }catch(e){}
    if(c && /[^\x21-\x7E]/.test(c)){ try{ localStorage.removeItem('trisight_access_code'); }catch(e){} c = null; }
    while(!c){
      c = prompt('TriSight 認証コードを入力してください（この端末での初回のみ・半角英数字）');
      if(c === null) return '';
      c = c.trim();
      if(c === '' || /[^\x21-\x7E]/.test(c)){ alert('認証コードは半角英数字で入力してください。'); c = null; continue; }
      try{ localStorage.setItem('trisight_access_code', c); }catch(e){}
    }
    return c;
  }
  function authFail(st){
    if(st !== 401) return false;
    if(typeof global.tsAuthFail === 'function') return global.tsAuthFail(st);
    try{ localStorage.removeItem('trisight_access_code'); }catch(e){}
    alert('TriSight認証コードが未入力または不一致です。ページを再読み込みして、正しいコードを入力し直してください。');
    return true;
  }
  function today(){ var d = new Date(); return '【今日の日付】' + d.getFullYear() + '年' + (d.getMonth()+1) + '月' + d.getDate() + '日\n\n'; }
  /* 会話の履歴 [{role:'user'|'assistant', content}] を渡して、指名した秘書の返答を得る
     opts.extra … その画面だけの添え書き（例：トライトークの「みんな」で3人が順に答えるときの決まり）。system の末尾に足す（2026-11-26） */
  var kLoading = null;
  function knowledgeLib(){
    if(global.TriTalkKnowledge) return Promise.resolve(global.TriTalkKnowledge);
    if(typeof document === 'undefined') return Promise.resolve(null);
    if(!kLoading) kLoading = new Promise(function(res){
      var sc = document.createElement('script'); sc.src = 'TriTalkKnowledge.js';
      sc.onload = function(){ res(global.TriTalkKnowledge || null); }; sc.onerror = function(){ res(null); };
      document.head.appendChild(sc);
    });
    return kLoading;
  }
  async function withKnowledge(extra, history){
    if(extra.indexOf('【トライサイトの基礎知識') >= 0) return extra;
    try{
      var K = await knowledgeLib(); if(!K || !K.forQuery) return extra;
      var q = ''; for(var i = history.length - 1; i >= 0; i--){ if(history[i].role === 'user'){ q = String(history[i].content || ''); break; } }
      return extra + await K.forQuery(q);
    }catch(e){ return extra; }
  }
  async function ask(k, history, opts){
    var cfg = (global.TS_MODELS && global.TS_MODELS[k]) || MODELS[k];
    var extra = await withKnowledge((opts && opts.extra) ? String(opts.extra) : '', history);   /* 3人とも、どの画面からでも知識を添える（2026-11-27） */
    var system = today() + ((opts && opts.system) || sysPrompt(k)) + (extra ? '\n' + extra : '');
    var msgs = history.slice(-20).map(function(m){ return { role: m.role, content: m.content }; });
    var tries = ((opts && opts.noFallback) ? [cfg.primary] : [cfg.primary, cfg.fallback]).filter(function(m, i, a){ return m && a.indexOf(m) === i; }), lastErr = null;   /* 2026-12-21 v1.7：noFallback＝前のモデルへ黙って切り替えない（本体の決まり） */
    for(var i = 0; i < tries.length; i++){
      var model = tries[i], r, url, body;
      if(cfg.vendor === 'anthropic'){
        url = RELAY + '/api/anthropic';
        if(msgs[0] && msgs[0].role === 'assistant') msgs.unshift({ role: 'user', content: '（会話の続きです）' });   /* 2026-12-30：クロードへは、利用者の言葉から始まる形で渡す（ナビゲーターの挨拶から始まる会話のため） */
        body = { model: model, max_tokens: (opts && opts.maxTokens) || 1200, system: system, messages: msgs };
      } else {
        url = RELAY + '/api/openai';
        body = { model: model, messages: [{ role:'system', content: system }].concat(msgs) };
        if(/^gpt-4/.test(model)) body.max_tokens = 1200; else body.max_completion_tokens = 4000;
        /* 2026-11-26：会話の画面（トライトーク）は速さを優先し、考える段階を飛ばす（gpt-6-sol は考えてから答える型で、指定が無いと中くらいに考える。
           OpenAI の説明では reasoning.effort に none を選べる）。受け付けられなかったときは、指定を外して同じAIで取り直す */
        if(opts && opts.fast && !/^gpt-4/.test(model)){ body.reasoning_effort = 'none'; body.max_completion_tokens = 1200; }
      }
      r = await fetch(url, { method:'POST', headers:{ 'Content-Type':'application/json', 'x-trisight-code': code() }, body: JSON.stringify(body) });
      if(r.status === 400 && body.reasoning_effort){ delete body.reasoning_effort; body.max_completion_tokens = 4000;
        r = await fetch(url, { method:'POST', headers:{ 'Content-Type':'application/json', 'x-trisight-code': code() }, body: JSON.stringify(body) }); }
      if(r.status === 401){ authFail(401); throw new Error('認証コードが合いません'); }
      if(r.ok){
        var j = await r.json(), t = '';
        if(cfg.vendor === 'anthropic') t = (j.content || []).map(function(c){ return c && c.text || ''; }).join('');
        else t = (j.choices && j.choices[0] && j.choices[0].message && j.choices[0].message.content) || '';
        t = String(t || '').trim();
        if(t) return t;
        lastErr = new Error('空の答えが返りました（' + model + '）');
      } else {
        var e = null; try{ e = await r.json(); }catch(_){}
        lastErr = new Error(((e && e.error && (e.error.message || e.error)) || r.status) + '（' + model + '）');
      }
    }
    throw lastErr;
  }
  /* 2026-12-21（音声伴走の改修・宏史さんの決定）：答えを書き終わるのを待たずに、書いた所から少しずつ受け取る口。
     onText(いままでに届いた全文) を届くたびに呼び、最後に全文を返す。
     中継が少しずつ返す形にまだなっていないとき（JSONで一度に返ってきたとき）は、全文を一度に onText へ渡す（従来と同じ動き）。
     モデルの選び方・知識の添え方・認証は ask と同じ。 */
  function sseLines(buf){ var out = [], i; while((i = buf.indexOf('\n')) >= 0){ out.push(buf.slice(0, i).replace(/\r$/, '')); buf = buf.slice(i + 1); } return { lines: out, rest: buf }; }
  async function askStream(k, history, opts, onText){
    var cfg = (global.TS_MODELS && global.TS_MODELS[k]) || MODELS[k];
    var extra = await withKnowledge((opts && opts.extra) ? String(opts.extra) : '', history);
    var system = today() + ((opts && opts.system) || sysPrompt(k)) + (extra ? '\n' + extra : '');
    var msgs = history.slice(-20).map(function(m){ return { role: m.role, content: m.content }; });
    var tries = ((opts && opts.noFallback) ? [cfg.primary] : [cfg.primary, cfg.fallback]).filter(function(m, i, a){ return m && a.indexOf(m) === i; }), lastErr = null;   /* 2026-12-21 v1.7：noFallback＝前のモデルへ黙って切り替えない（本体の決まり） */
    for(var i = 0; i < tries.length; i++){
      var model = tries[i], r, url, body;
      if(cfg.vendor === 'anthropic'){
        url = RELAY + '/api/anthropic';
        body = { model: model, max_tokens: (opts && opts.maxTokens) || 1200, system: system, messages: msgs, stream: true };
      } else {
        url = RELAY + '/api/openai';
        body = { model: model, messages: [{ role:'system', content: system }].concat(msgs), stream: true };
        if(/^gpt-4/.test(model)) body.max_tokens = 1200; else body.max_completion_tokens = 4000;
        if(opts && opts.fast && !/^gpt-4/.test(model)){ body.reasoning_effort = 'none'; body.max_completion_tokens = 1200; }
      }
      r = await fetch(url, { method:'POST', headers:{ 'Content-Type':'application/json', 'x-trisight-code': code() }, body: JSON.stringify(body) });
      if(r.status === 400 && body.reasoning_effort){ delete body.reasoning_effort; body.max_completion_tokens = 4000;
        r = await fetch(url, { method:'POST', headers:{ 'Content-Type':'application/json', 'x-trisight-code': code() }, body: JSON.stringify(body) }); }
      if(r.status === 401){ authFail(401); throw new Error('認証コードが合いません'); }
      if(!r.ok){
        var e = null; try{ e = await r.json(); }catch(_){}
        lastErr = new Error(((e && e.error && (e.error.message || e.error)) || r.status) + '（' + model + '）');
        continue;
      }
      var t = '', ct = String(r.headers.get('content-type') || '');
      if(ct.indexOf('text/event-stream') < 0 || !r.body || !r.body.getReader){
        /* 中継がまだ一度に返す形のとき */
        var j = await r.json();
        if(cfg.vendor === 'anthropic') t = (j.content || []).map(function(c){ return c && c.text || ''; }).join('');
        else t = (j.choices && j.choices[0] && j.choices[0].message && j.choices[0].message.content) || '';
        t = String(t || '').trim();
        if(t){ try{ onText && onText(t, true); }catch(_){} return t; }
        lastErr = new Error('空の答えが返りました（' + model + '）'); continue;
      }
      var rd = r.body.getReader(), dec = new TextDecoder(), buf = '', streamErr = '';
      while(true){
        var ch = await rd.read(); if(ch.done) break;
        var sp = sseLines(buf + dec.decode(ch.value, { stream: true })); buf = sp.rest;
        for(var n = 0; n < sp.lines.length; n++){
          var ln = sp.lines[n]; if(ln.indexOf('data:') !== 0) continue;
          var dt = ln.slice(5).trim(); if(!dt || dt === '[DONE]') continue;
          var ev = null; try{ ev = JSON.parse(dt); }catch(_){ continue; }
          var add = '';
          if(cfg.vendor === 'anthropic'){
            if(ev.type === 'content_block_delta' && ev.delta && ev.delta.type === 'text_delta') add = ev.delta.text || '';
            if(ev.type === 'error') streamErr = (ev.error && ev.error.message) || 'エラー';
          } else {
            if(ev.error) streamErr = ev.error.message || 'エラー';
            add = (ev.choices && ev.choices[0] && ev.choices[0].delta && ev.choices[0].delta.content) || '';
          }
          if(add){ t += add; try{ onText && onText(t, false); }catch(_){} }
        }
      }
      t = String(t || '').trim();
      if(t){ try{ onText && onText(t, true); }catch(_){} return t; }
      lastErr = new Error((streamErr || '空の答えが返りました') + '（' + model + '）');
    }
    throw lastErr;
  }
  /* ---- 書きながら届く答えを、順に声にする（2026-12-21 v1.7）----
     使い方：var sv = streamVoice(k, { ack: true }); askStream(..., function(t, done){ sv.feed(t, done); }); await sv.end();  止めるときは sv.stop()
     ・最初の一文は単独ですぐ声を頼み、二文目からはある程度たまってから頼む（呼ぶ回数を増やしすぎない）。声は文の順に鳴らす。
     ・ack：最初に「はい。」とだけ言う（問いの中身は復唱しない。2026-11-30の決まり「〜ということですね、の確認はしない」と相反しないため）。
       「はい。」の声は秘書ごとに一度だけ作り、画面を開いている間は使い回す。 */
  var ACK_SAY = 'はい。', ackCache = {};
  var EXTRA_SHORT = '\n\n【声の会話の答え方】最初の一文で結論を言ってください。全体は2〜3文に収め、続きは相手に聞かれたら話してください。';
  /* 声にする文の切れ目。書きかけの全文のうち、まだ話していない所（rest）を渡すと、いま話してよい長さを返す（無ければ -1）。
     2026-12-31：英語などは「。」で終わらないので、「語＋.＋空白」も切れ目にする（3.5 や Dr. では切らない） */
  function kugiri(rest, first){
    var cut = -1, m, re = /[。！？!?\n]|[^\s.\d]{3}\.(?=\s)/g;
    while((m = re.exec(rest))){ cut = m.index + m[0].length; if(first) break; }
    return cut;
  }
  function forSpeech(t){ return String(t).replace(/https?:\/\/\S+/g, '').replace(/[#＃*＊`>|]/g, '').replace(/^\s*[-・]\s*/gm, '').trim(); }
  function streamVoice(k, opts){
    var TV = global.TriVoice, v = SEC[k].voice, said = 0, first = true, dead = false, cur = null, failed = '';
    var chain = Promise.resolve(true), alive = !!(TV && TV.synth);
    /* 2026-12-30：伴走（TriBanso.js）の付いた画面では、帯の「音量」に合わせて鳴らす */
    async function playBlob(b){
      var B = global.TriBanso; if(B && B.fit) b = await B.fit(b);
      return new Promise(function(res){
        if(dead) return res(false);
        var url = URL.createObjectURL(b), a = new Audio(url); cur = a; if(B && B.tune) B.tune(a);
        a.onended = function(){ URL.revokeObjectURL(url); if(cur === a) cur = null; res(true); };
        a.onerror = function(){ URL.revokeObjectURL(url); if(cur === a) cur = null; failed = failed || '音を鳴らせませんでした'; res(false); };
        a.play().catch(function(e){ if(cur === a) cur = null; failed = failed || ((e && e.name) || '音を鳴らせませんでした'); res(false); });
      });
    }
    function say(t){
      t = forSpeech(t); if(!t || !alive || dead) return;
      var job = TV.synth(t, v); job.catch(function(){});
      chain = chain.then(async function(ok){
        if(!ok || dead) return false;
        var o; try{ o = await job; }catch(e){ failed = (e && e.message) || '声を作れませんでした'; return false; }
        return playBlob(o.blob);
      });
    }
    if(alive && opts && opts.ack){
      if(!ackCache[k]){ ackCache[k] = TV.synth(ACK_SAY, v); ackCache[k].catch(function(){ ackCache[k] = null; }); }
      var aj = ackCache[k];
      chain = chain.then(async function(){ try{ var o = await aj; if(!dead) await playBlob(o.blob); }catch(_){} failed = ''; return true; });
    }
    return {
      feed: function(full, done){
        if(!alive || dead) return;
        var rest = String(full).slice(said), cut = kugiri(rest, first);
        if(done) cut = rest.length;
        if(cut <= 0) return;
        if(!first && !done && cut < 60) return;
        say(rest.slice(0, cut)); said += cut; first = false;
      },
      end: function(){ return chain.then(function(ok){ return { spoke: !!ok && !dead && !failed, why: failed }; }); },
      stop: function(){ dead = true; if(cur){ try{ cur.pause(); }catch(_){} cur = null; } }
    };
  }
  /* 新しいモデルの失敗で止めたときに、秘書が声で知らせる文（2026-12-21 v1.7） */
  function failSay(k){
    return (SEC[k] ? SEC[k].name : '秘書') + 'です。新しいAIでの処理に失敗したため、前のAIには切り替えずに、ここで止めました。時間をおいて、もう一度お試しください。';
  }
  global.TriSecretaries = { SEC: SEC, ROLE_TEXT: ROLE_TEXT, kotobaFuda: kotobaFuda, kotobaMei: kotobaMei, shokai: shokai, kikitori: kikitori, kotobaHyou: kotobaHyou, kugiri: kugiri, sysPrompt: sysPrompt, takeName: takeName, namesIn: namesIn, LEAD: LEAD, ask: ask, askStream: askStream, streamVoice: streamVoice, failSay: failSay, EXTRA_SHORT: EXTRA_SHORT, ACK_SAY: ACK_SAY, ORDER: ORDER, version: '1.9' };
})(typeof window !== 'undefined' ? window : this);
