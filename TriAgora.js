/* ============================================================
   TriAgora.js — アゴラ（起案者とAIの会議の場）の共通部品（2026-12-21）
   ------------------------------------------------------------
   宏史さんの決定（2026-12-20・21）：
   ・入口は「秘書と話す」の中。「アゴラで話そ」「アゴラに来て」と声をかけると、指定したAIが来る（みんな・複数・途中から加わるのも同じ）。
   ・会議は2種類とも「アゴラ」：①起案者も入る会議 ②AIだけが裏でする会議（起案者が頼んだときだけ始める）。
   ・記録に残らない協議はしない。一言ごとに記録へ書き、書けなかったら会議を止める。
   ・まとめは必ず「総意・根拠・割れた点」の3つ。
   ・第三者委員会（H&Nパトリオット）は会議の外の席。協議には加わらず、まとめが出た後に調べ、意見は起案者へ直接返す。
     秘書には渡さないので、秘書が消したり薄めたりはできない。まとめを書いた秘書とは別の秘書のAIの設定で動かす。
   ・オブザーバーは聞くだけで、最後に見落とし・偏りを一言言う。
   ・AIだけの会議の報告は、画面を開いたとき（裏から戻ったとき・離席から戻って触ったときを含む）に出す。
     画面の知らせ「アゴラ会議の報告があります」と、英語の声 "Agora Meeting. Report Ready."。
   ・2026-12-21 v1.1：報告はラップトップを開いたときだけ受ける。別の端末でした会議の報告も、中継（task 'agora'）を通してラップトップへ届く。
     ラップトップが報告を出すとき、登録したiPhoneも英語で知らせる（iPhone側の登録は TriTimeVoice.html）。
     中継を使えるのは宏史さんの登録端末だけ。ほかの利用者・中継につながらないときは、会議をした端末でそのまま報告する。
   ・2026-12-21 v1.2（宏史さんの指示「答えの欄が小さく、どんどんスクロールしないと見えず、読むのに戻らないとならない」）：
     AIの答え・まとめ・第三者委員会の意見が出たら、一番下ではなく「その答えの頭」が見える位置に送る。書きながら届く間も、頭を画面から押し出さない。
     会議の吹き出しは横幅いっぱい近くまで広げ、文字を一回り大きくする（パネルと入力欄の大きさは、組み込む画面の側で決める）。
   ・2026-12-21 v1.2（宏史さんの指示「回答を返すときは、それぞれ回答を返すAIの声で、その解答をなぞって音声で答えて」）：
     起案者も入る会議では、声の会話中でなくても、答えた秘書がその秘書の声で答えの文を読み上げる（書きながら届く答えを最初の一文から声にする）。
     何人か続けて答えるときは、前の秘書が話し終わってから次の秘書が話す（声を重ねない）。止める・会話を終えると、その会議の続きの声も止まる。
     まとめ（総意・根拠・割れた点）は、まとめを書いた秘書の声で読む。第三者委員会の意見は声にしない（文字だけ）。AIだけの会議は裏で進むので声にしない。
     声にできなかったときは文字だけで返し、その旨を会議ごとに一度だけ出す。
   ・2026-12-22 v1.3（会議の途中で話題を変えても、最初の問いで選んだ資料のままだったため）：
     秘書に渡す資料を、会議の議題だけでなく、問いのたびに選び直す。いまの問いを主にして、一つ前の問いと議題も混ぜる（続きの問いで前の資料を失わないため）。
     まとめ・AIだけの会議では、直近の発言を主にして議題を混ぜる。会議の記録に残す資料の名前は、会議を通して足していく。
   ・2026-12-22 v1.4（宏史さんの決定「その決定を利用する、却下する、再考させる等の判断が出来るのは私（ゼウス）のみ」）：
     会議の結論は「上申」。まとめと第三者委員会の意見の下で、起案者が「利用する・却下する・再考させる」を決めるまでは「上申中（まだ使えません）」。
     「利用する」は、覚えている端末でも毎回ゼウスキーを打つ。確かめるのは中継（lib/agoraZeus.js）で、この部品は打った文字を渡すだけ。残さない・記録に書かない。端末が覚えている鍵は読まない。
     鍵の欄をパスワード欄にしないのは、ブラウザが鍵を保存して、次から自動で入れてしまうのを防ぐため（見た目は伏せ字にする）。
     判断は、まとめと第三者委員会の意見のハッシュ（何回目のまとめかも含む）に結び付く。中身が1字でも変われば、また話が続いてまとめ直せば上申中に戻る。理由の一言はこの端末の記録にだけ残す（中継へは送らない）。
     使う側は TriAgora.usable(会議のID) で確かめる。決まっていないまとめを選んで写すと、頭に「上申中」の断りが付く。
     中継を使えない利用者（宏史さんの登録端末でない）には、この欄を出さない（これまでどおり）。
   ・2026-12-22 v1.5（宏史さんの指示）：AIだけの会議の進め方を改め、起案者も入る会議に「昇華させる」を足した。進め方の中身は中継にある。
     この部品は、済んだ分の一覧を付けて中継に「次」を頼み、返ってきた札と文を記録して出すだけ。1回の頼みでAIは1回だけ動く。
     途中で切れたら、済んだ分の続きから進む。呼んだ回数と上限は中継の答えに従い、報告に書く。
     中継がこの口をまだ持っていないときは、前の進め方で話し合い、その旨を記録に残す（v1.4 までに始めた会議の続きも前の進め方で終える）。
   ・2026-12-23 v1.6（宏史さんの指示「途中の関所は必要ですよ」）：
     ① 話し合いが議題から外れたと中継が答えたら、そこで会議を止めて知らせる（止まった会議は「利用する」を選べない）。
        起案者が外れていないと見たときは「外れていないので続けさせる」で続きから進む。
     ② 進んでいる会議を「会議を止める」で止められる。いま書いている1人が終わった所で止まり、続きから始められる。
     ③ AIだけの会議は、始めたらその場で途中を見せる。1つ済むごとに足していく（読んでいる所は動かさない）。
        報告の知らせが、広げた会議の画面の後ろに隠れていたので、前に出す。
   ・2026-12-23 v1.7（宏史さんの指摘「アゴラ提案なのか、パトリオットの単独の提案なのか、よくわからん」）：
     報告の見出しで「アゴラの答え」と「H&Nパトリオットの指摘（会議の外からの単独の意見）」を分ける。
   ・2026-12-25 v1.10（12/23 の宏史さんの指摘「なぜ、宏史はないのですか？」「起案者であると同時に協議者でもありますよ」・議題の変え方が分からない件。12/23 に作った直しを v1.9.1 に合わせて入れ直した）：
     ① 席の一番左に、使う人の席を置く。着いていれば本人も入る会議、外していればAIだけの会議。送った議題は席に応じて始まる（「AIだけで話し合う」のボタンはやめた。声かけの「AIだけで」はこれまでどおり）。
        名前は、宏史さんの登録端末（中継の task 'agora' を使える端末）では「宏史」、ほかの利用者・確かめられないときは「あなた」。
        AIだけの会議にはAIが2人以上要るので、席を外したときに足りなければ、その場で席に着けて見せる。
     ② 「新しい議題」：いまの会議を記録に残し、席を引き継いで空の会議にする。裏のAIだけの会議は続ける。
     ③ 中身の無い会議は記録に残さない。前からある空の記録は消さず、一覧に出さないだけにする。
     ④ 記録に起案者の印 by を持たせる（'me'＝使う人。無ければ 'me' とみなす）。席とは別のもの。AIが起案した会議では、そのAIの名前（'azusa' など）が入る。
     ⑤ 空の会議では、何をすればよいかを画面の中央に2行で出す。
   決めごと：
   ・記録はこの端末の localStorage（1会議1件＝'trisight_agora_r_' + id）。消す仕組みは持たない（いっぱいになったら会議を始めずに知らせる）。
   ・記録が端末に残るため、マル秘の学習フォルダの資料はアゴラでは使わない（渡す側の画面で外す）。
   ・AIだけの会議は、この画面を開いている間に進む。途中で閉じたら、次に開いたときに続きから進める。
   ・前のモデルへ黙って切り替えない（失敗したら止めて、報告で知らせる）。
   ・2026-12-24 v1.8.1（宏史さんの指摘「報告が何度もテロップで出る」「でかすぎて作業画面にかぶる」「アゴラを開いたときに、確認するべき議題一覧の引き出しを付けて」）：
     画面に出していた大きな知らせ（テロップ）をやめた。代わりに、アゴラの上の段に引き出し「確認する議題」を付け、
     読んでいない報告と、読んだが「利用する・却下する・再考させる」を決めていない報告（判断待ち）を並べる。時間のあるときに自分で開く。
     引き出しの外では、「秘書と話す」のすぐ上に小さな札「アゴラ　未読○・判断待ち○」だけを出す。押すと引き出しが開く。無ければ何も出ない。
     英語の声とiPhoneの知らせは、1つの報告につき1回だけ（記録の said・rang）。
   ・2026-12-24 v1.9.1：書き出しが同じ長い議題もまとめる。引き出しに「全部、読んだことにする」を足した。
   ・2026-12-24 v1.9（宏史さんの決定「アゴラは、施策立案のために使う情報を練り上げる場。使うかどうかはトライサイトが決め、最後に起案者へ再提案する」）：
     ① 「起案の材料にする」を足した。話した中身を、本体の「ベース資料」へ入れる（渡し方は組み込む画面の O.material）。まとめが無い、気軽な話の途中でも押せる。
     ② 「上申・ゼウスの判断（利用する・却下する・再考させる）」の欄は出さない（zOff＝true）。決めるのは本体と起案者の役目のため。前に付けた判断の記録と中継の仕組みは消していない。
   ・2026-12-24 v1.8.2：同じ議題で何度も会議をしたときは、引き出しと札には一番新しい1件だけを出す。
   ============================================================ */
(function(global){
  'use strict';
  var T = global.TriSecretaries, SEC = T.SEC, ORDER = T.ORDER, PRE = 'trisight_agora_r_', MAXLOG = 14000;
  var O = null, live = null, sv = null, waitTopic = false, seq = 0, meName = 'あなた', running = {}, stopping = {}, obs = '';
  var $ = function(id){ return document.getElementById(id); };
  function el(tag, cls, txt){ var d = document.createElement(tag); if(cls) d.className = cls; if(txt != null) d.textContent = txt; return d; }
  function btn(txt, fn){ var b = el('button', 'ag-btn', txt); b.type = 'button'; b.addEventListener('click', fn); return b; }
  function nm(k){ return k === 'dan' ? '昇華させた案' : k === 'third' ? '第三者委員会' : k === 'me' ? '起案者' : (SEC[k] ? SEC[k].name : k); }
  function names(a){ return a.map(nm).join('・'); }
  function when(t){ var d = new Date(t); return (d.getMonth() + 1) + '月' + d.getDate() + '日 ' + d.getHours() + ':' + ('0' + d.getMinutes()).slice(-2); }

  /* ---- 記録 ---- */
  /* 中身があるか。議題も話も無い会議は、記録に残さず一覧にも出さない */
  var BEFORE = '（アゴラに来る前に話していたこと）';
  function full(r){ return r.mode === 'back' || !!(r.topic || r.sum || r.dan || (r.past || []).length) || (r.log || []).some(function(m){ return m.k !== 'note' && String(m.t).indexOf(BEFORE) !== 0; }); }
  function byName(r){ return !r.by || r.by === 'me' ? meName : nm(r.by); }
  function save(r){
    if(!full(r)) return;
    try{ localStorage.setItem(PRE + r.id, JSON.stringify(r)); left(); }
    catch(e){ throw new Error('記録を残せませんでした（この端末の保存場所がいっぱいです）。記録に残らない会議はしない決まりなので、止めました'); }
  }
  function load(id){ try{ return JSON.parse(localStorage.getItem(PRE + id)); }catch(_){ return null; } }
  function all(){
    var out = []; for(var i = 0; i < localStorage.length; i++){ var k = localStorage.key(i); if(k && k.indexOf(PRE) === 0){ var r = load(k.slice(PRE.length)); if(r && r.id) out.push(r); } }
    return out.sort(function(a, b){ return b.at - a.at; });
  }
  function make(mode, who, topic){ return { id: Date.now().toString(36) + '_' + (++seq) + Math.random().toString(36).slice(2, 6), at: Date.now(), mode: mode, who: who.slice(), obs: '', topic: topic || '', log: [], src: [], sum: '', third: '', state: mode === 'back' ? 'run' : 'live', seen: mode !== 'back', err: '', by: 'me' }; }

  /* ---- 声かけの読み取り ---- */
  var A = '(?:アゴラ|あごら|アゴーラ|あごーら|[Aa]gora)', ALL = /みんな|皆(?!様|さん方)|全員|[3３三]人/;
  var RX = {
    a: new RegExp(A),
    rec: /(報告|記録)(を|は|が|、|。|$|見|読|あ)/, close: /(出(る|ます|よう)|閉じ|終わ(り|ろ|る)|終了|解散)/,
    come: /来て|きて|来い|集ま|あつま|集合|入って|呼んで|話そ|はなそ|話し合お|話しあお|話をし|話しましょ|始めよ|開こ|やろ/,
    back: /(話し合|話しあ|はなしあ)って|協議して|議論して|検討して|相談して|会議(を)?して/,
    only: /AIだけ|ＡＩだけ|秘書だけ|(あなた|君|きみ|お前|おまえ)(たち|達|ら)だけ|[2２二3３三]人だけ|裏で|バックで/,
    sum: /^(では|じゃあ|そろそろ|ここで|一度|いったん)?[、\s]*(まとめて|まとめを(出して|お願い)|総意を)/
  };
  /* 呼びかけと決まり文句を除いて、議題と言えるものが残っているか */
  function rest(t){
    return String(t).replace(new RegExp(A + '(?:会議)?[でにへを]?', 'g'), '')
      .replace(/(あずさ|アズサ|なぎさ|ナギサ|つかさ|ツカサ|梓|渚|みんな|皆|全員|[2２二3３三]人)(さん|ちゃん)?(だけ)?[、とでにがはも]*/g, '')
      .replace(/AIだけで?|ＡＩだけで?|秘書だけで?|(あなた|君|きみ|お前|おまえ)(たち|達|ら)だけで?|裏で|バックで/g, '')
      .replace(/(話し合|話しあ|はなしあ)って|(協議|議論|検討|相談|会議を?)して|(来て|きて|来い|集まって|集合|入って|呼んで|話そう?|はなそう?|話し合おう?|話しましょう?|始めよう?|開こう?|やろう?)/g, '')
      .replace(/おいて|もらって|ください|下さい|くれ|よろしく|お願い(します)?|ちょっと|ねえ|では|じゃあ|について|のこと|この件|これ/g, '').replace(/[\s　、。,.！!？?よねー]/g, '');
  }
  function parse(text, inside){
    var a = RX.a.test(text), who = ALL.test(text) ? ORDER.slice() : T.namesIn(text);
    if(!a && !inside) return null;
    if(a && RX.rec.test(text) && !RX.back.test(text)) return { act: 'records' };
    if(inside && /オブザーバー/.test(text) && who.length) return { act: 'obs', who: who };
    if((a || inside) && RX.only.test(text) && (RX.back.test(text) || RX.come.test(text))) return { act: 'back', who: who, topic: rest(text).length >= 3 ? text : '' };
    if(a && RX.come.test(text)) return { act: 'join', who: who, topic: rest(text).length >= 4 ? text : '' };
    if(a && RX.back.test(text)) return { act: 'back', who: who, topic: rest(text).length >= 3 ? text : '' };
    if(inside && a && RX.close.test(text)) return { act: 'close' };
    if(inside && RX.sum.test(text)) return { act: 'sum' };
    if(inside && !a && who.length && /(も|を)?(来て|きて|入って|呼んで)([。、！!]|ください|くれ|$)/.test(text)) return { act: 'join', who: who, topic: '' };
    return null;
  }

  /* ---- 画面 ---- */
  var CSS = '#agBar{display:none;background:#f0e7cd;border-bottom:1px solid #c9a84c;padding:7px 10px;font-size:13px;color:#0f1d3a;line-height:1.7}'
    + '.ag-on #agBar{display:block}.ag-on #tkSec{display:none}.ag-on #tkLog{display:none}#agLog{display:none;position:relative;flex:1;overflow-y:auto;padding:14px 16px;background:#fbf8ef;font-size:16px;line-height:1.8}#agLog .tk-msg{max-width:96%}.ag-on #agLog{display:block}'
    + '.ag-btn{font:inherit;font-size:13px;padding:4px 10px;margin:3px 6px 0 0;border:1px solid #c9a84c;border-radius:7px;background:#fff;color:#0f1d3a;cursor:pointer}'
    + '.ag-kt{font-size:12px;font-weight:400;margin-left:5px}.ag-seat{font:inherit;font-size:13px;padding:3px 9px;margin:0 4px 0 0;border-radius:999px;border:1px dashed #8a93a6;background:transparent;color:#5b6680;cursor:pointer}.ag-seat.on{border:1px solid #0f1d3a;background:#0f1d3a;color:#f5f0e8;font-weight:700}.ag-seat.ob{border:1px solid #8a6d1f;background:#fff;color:#8a6d1f}'
    + '.ag-box{background:#fff;border:1px solid #c9a84c;border-radius:10px;padding:10px 12px;margin:0 0 12px;white-space:pre-wrap;word-break:break-word}.ag-box>b{display:block;color:#8a6d1f;font-size:13px;margin-bottom:4px}.ag-dan{background:#f4f1e6;border:1px dashed #8a6d1f;border-radius:10px;padding:8px 12px;margin:0 0 12px}.ag-dan summary{cursor:pointer;color:#8a6d1f;font-size:14px}.ag-dan .ag-box{margin:10px 0 0}.ag-third{border:2px solid #993c1d}.ag-third>b{color:#993c1d}'
    + '.ag-zeus{background:#f4f6fb;border:2px solid #0f1d3a;border-radius:10px;padding:10px 12px;margin:0 0 12px}.ag-zeus>b{display:block;font-size:16px;color:#0f1d3a}.ag-zeus.ok{background:#eef8f0;border-color:#1a7f37}.ag-zeus.ok>b{color:#1a7f37}.ag-zeus.ng{border-color:#993c1d}.ag-zeus.ng>b{color:#993c1d}.ag-zeus small{display:block;font-size:13px;color:#5b6680;white-space:pre-wrap}.ag-zeus input{font:inherit;font-size:15px;width:100%;box-sizing:border-box;padding:7px 9px;margin:6px 0 2px;border:1px solid #afb8c1;border-radius:7px;background:#fff;color:#1f2328}.ag-zeus .zKey{-webkit-text-security:disc}.ag-zeus .ag-btn{font-size:15px;padding:7px 16px}.ag-zeus .warn{color:#b42318;font-size:14px}'
    + '.ag-by{font-size:11px;margin-left:5px;padding:0 5px;border-radius:5px;border:1px solid #c9a84c;background:#fff;color:#8a6d1f;font-weight:400}.ag-guide{text-align:center;color:#0f1d3a;margin:9vh auto 0;max-width:760px;font-size:17px;line-height:2.1}'
    + '.ag-item{display:block;width:100%;text-align:left;font:inherit;font-size:14px;background:#fff;color:#1f2328;border:1px solid #e1dccb;border-radius:9px;padding:8px 10px;margin:0 0 8px;cursor:pointer}.ag-item small{display:block;color:#5b6680;font-size:12px}'
    + '#agDraw{display:none;position:absolute;right:0;top:0;bottom:0;z-index:5;width:min(400px,92%);box-sizing:border-box;overflow-y:auto;background:#fff;color:#1f2328;border-left:2px solid #c9a84c;box-shadow:-12px 0 30px rgba(0,0,0,.25);padding:14px 16px;font-size:14px;line-height:1.6}#agDraw.open{display:block}#agDraw h4{margin:0 0 8px;font-size:16px;color:#0f1d3a}#agDraw .ag-tag{display:inline-block;border-radius:999px;padding:0 9px;margin-right:6px;font-size:12px;font-weight:700;background:#0f1d3a;color:#fff}#agDraw .ag-tag.z{background:#fff;color:#8a5a00;border:1px solid #c9a84c}'
    + '#agLeft{position:fixed;left:20px;bottom:74px;z-index:99997;border:1px solid #c9a84c;border-radius:999px;background:#fff;color:#0f1d3a;font:inherit;font-size:13px;font-weight:700;padding:5px 14px;cursor:pointer}'
    + '@media print{#agDraw,#agLeft{display:none}}';
  function box(title, text, cls){ var d = el('div', 'ag-box ' + (cls || '')); d.appendChild(el('b', '', title)); d.appendChild(document.createTextNode(text)); return d; }
  function sumBox(title, text){ return box(title, text, 'ag-sum'); }
  function put(node){ var L = $('agLog'); L.appendChild(node); L.scrollTop = L.scrollHeight; return node; }
  /* v1.2：答えの頭を見える位置に置く（一番下へは送らない）。読み始めから読めて、戻らなくて済む */
  function head(node){ var L = $('agLog'); L.appendChild(node); L.scrollTop = Math.max(0, node.offsetTop - 10); return node; }
  function bubble(k, text){ var d = el('div', 'tk-msg ' + (k === 'me' ? 'tk-me' : 'tk-ai')); if(k !== 'me') d.appendChild(el('b', '', nm(k) + (SEC[k] ? '（' + SEC[k].role + '）' : ''))); d.appendChild(document.createTextNode(text)); return d; }
  function note(t){ return put(el('div', 'tk-note', t)); }
  function setOn(on){ O.panel.classList.toggle('ag-on', on); $('agEnter').style.display = on ? 'none' : ''; O.title.textContent = on ? 'アゴラ' : '秘書と話す'; }
  function bar(){
    var B = $('agBar'); B.textContent = '';
    if(live){
      var s = el('div'); s.appendChild(document.createTextNode('席：'));
      var mb = el('button', 'ag-seat' + (live.away ? '' : ' on')); mb.type = 'button'; mb.id = 'agMe'; mb.appendChild(el('span', 'ag-me', meName)); if(!live.by || live.by === 'me') mb.appendChild(el('span', 'ag-by', '起案'));
      mb.title = '押すたびに「席に着く（一緒に話す）→席を外す（AIだけで話し合う）」と替わります'; mb.addEventListener('click', mySeat); s.appendChild(mb);
      ORDER.forEach(function(k){
        var on = live.who.indexOf(k) >= 0, ob = live.obs === k, b = el('button', 'ag-seat' + (on ? ' on' : ob ? ' ob' : ''), nm(k) + (ob ? '（聞くだけ）' : '')); b.type = 'button';
        b.appendChild(el('span', 'ag-kt', T.kotobaFuda(k)));   /* 2026-12-31：話せる言葉 */
        b.title = '話せる言葉：' + T.kotobaMei(k) + '。押すたびに「席に着く→オブザーバー（聞くだけ）→席を外す」と替わります';
        if(live.by === k) b.appendChild(el('span', 'ag-by', '起案')); b.addEventListener('click', function(){ seat(k); }); s.appendChild(b);
      });
      B.appendChild(s);
      if(O.material) B.appendChild(matBtn(live));
      B.appendChild(btn('まとめる', function(){ O.run(function(){ return summarize(); }); }));
      B.appendChild(btn('昇華させる', function(){ O.run(function(){ return rise(); }); }));
    }
    var rn = Object.keys(running).filter(function(k){ return k.indexOf('dan_') === 0; }).map(function(k){ return k.slice(4); }), id = rn.filter(viewing)[0] || (live && rn.indexOf(live.id) >= 0 ? live.id : rn.length === 1 ? rn[0] : '');
    if(rn.length){ var sb = btn(id && stopping[id] ? '止めています…' : '会議を止める', function(){
      if(!id){ showList(); O.status('止めたい会議を開いてから、もう一度「会議を止める」を押してください。'); return; }
      if(!running['dan_' + id]) return; stopping[id] = 1; bar(); O.status('いま書いている1人が終わったら止めます。'); }); sb.id = 'agStop'; sb.disabled = !!(id && stopping[id]); B.appendChild(sb); }
    var td = btn('', function(){ var d = $('agDraw'); drawer(!(d && d.classList.contains('open'))); }); td.id = 'agTodo'; td.textContent = todoText(); B.appendChild(td);
    B.appendChild(btn('新しい議題', newTopic));
    B.appendChild(btn('報告と記録', showList));
    B.appendChild(btn(live && !$('agLog').getAttribute('data-view') ? 'アゴラを出る' : '戻る', function(){ if($('agLog').getAttribute('data-view') && live) showLive(); else close(); }));
  }
  function seat(k){
    if(O.busy()) return;
    var i = live.who.indexOf(k);
    if(i >= 0){ if(live.who.length <= least()){ O.status(few()); return; } live.who.splice(i, 1); live.obs = k; }
    else if(live.obs === k) live.obs = '';
    else live.who.push(k);
    try{ save(live); }catch(e){ O.status(e.message); } bar();
  }
  function least(){ return live.away ? 2 : 1; }
  function few(){ return live.away ? 'AIだけの会議には、AIが2人以上要ります。' : '席には1人以上のAIが要ります。'; }
  /* v1.10：使う人の席 */
  function mySeat(){
    if(O.busy()) return;
    live.away = !live.away; var add = [];
    if(live.away && live.who.length < 2){ add = ORDER.filter(function(k){ return live.who.indexOf(k) < 0 && k !== live.obs; }); live.who = live.who.concat(add); }
    try{ save(live); }catch(e){ O.status(e.message); return; } bar();
    O.status(!live.away ? '席に着きました。送った議題を、一緒に話し合います。'
      : '席を外しました。送った議題を、' + names(ORDER.filter(function(k){ return live.who.indexOf(k) >= 0; })) + 'だけで話し合い、終わったら報告します。' + (add.length ? 'AIだけの会議には2人以上要るので、' + names(add) + 'も席に着けました。' : ''));
  }
  function setMe(){ var n = recv ? '宏史' : 'あなた'; if(n === meName) return; meName = n; Array.prototype.forEach.call(O.panel.querySelectorAll('.ag-me'), function(x){ x.textContent = n; }); }
  /* 空の会議の案内（2行）。はじめての人が、説明なしで始められるように */
  function guide(){
    var g = $('agGuide'); if(g) g.remove(); if(!live || full(live) || $('agLog').getAttribute('data-view')) return;
    g = el('div', 'ag-guide'); g.id = 'agGuide'; g.appendChild(el('div', '', '考えたいことを、下の欄にふだんの言葉で書いて「送る」を押してください。'));
    var d = el('div'); d.appendChild(document.createTextNode('上の席の「')); d.appendChild(el('span', 'ag-me', meName)); d.appendChild(document.createTextNode('」が濃い色なら一緒に話します。押して外すと、AIだけで話し合って報告します。')); g.appendChild(d);
    $('agLog').appendChild(g);
  }
  /* v1.10：議題を変える。いまの会議は記録に残っている（中身が無ければ残さない） */
  function newTopic(){
    if(O.busy()){
      var up = Object.keys(running).some(function(k){ var r = k.indexOf('dan_') === 0 && (live && k === 'dan_' + live.id ? live : load(k.slice(4))); return r && r.mode !== 'back'; });
      O.status(up ? '「昇華させる」が動いています。先に「会議を止める」を押し、止まってから「新しい議題」を押してください。' : '秘書が答えている途中です。終わってから「新しい議題」を押してください。'); return;
    }
    hush(); waitTopic = false;
    var v = $('agLog').getAttribute('data-view') || '', p = live || (v.indexOf('rec:') === 0 && load(v.slice(4))) || { who: [O.cur()], obs: '' };
    var n = make('live', p.who, ''); n.obs = p.obs || ''; if(live && live.away) n.away = true; live = n;
    showLive(); O.status('新しい議題をどうぞ。前の会議は「報告と記録」から読めます。');
  }
  function view(v){ var L = $('agLog'); L.textContent = ''; if(v) L.setAttribute('data-view', v); else L.removeAttribute('data-view'); setOn(true); }
  function showLive(){ view(''); live.log.forEach(function(m){ L1(m); }); if(live.dan) put(danBox(live.dan)); if(live.sum) put(sumBox(sumTitle(live), live.sum)); if(off(live)) put(goOnBtn(live)); if(live.third) put(box(thirdTitle(live), live.third, 'ag-third')); zeus(live); guide(); bar(); }
  function L1(m){ if(m.k === 'dan') return note('ここで「昇華させる」を行いました。'); if(m.k === 'note') return note(m.t); if(m.r === 'obs') return put(box('オブザーバー ' + nm(m.k), m.t)); return put(bubble(m.k, m.t)); }
  var ST = { run: '話し合いの途中', done: '報告あり', fail: '途中で止まりました', stop: '起案者が止めました', off: '議題から外れたため止めました', live: '起案者も入った会議' };
  function showList(){
    view('list'); var rs = all().filter(full); note(rs.length ? '新しい順です。押すと中身を全部読めます。' : 'まだ記録はありません。');
    if(recv){
      if(recv.me) note('報告は、この端末を開いたときに出ます。');
      else { if(recv.name) note('報告は「' + recv.name + '」を開いたときに出ます。'); $('agLog').appendChild(btn('報告はこの端末で受ける', async function(){ try{ var j = await relay('recv'); recv = { me: true, name: j.name || '' }; pulledAt = 0; await pull(); showList(); O.status('これからは、この端末を開いたときに報告します。'); }catch(e){ O.status('決められませんでした：' + e.message); } })); }
    }
    rs.forEach(function(r){ var b = el('button', 'ag-item', (r.seen ? '' : '● ') + (r.topic || '（議題なし）').slice(0, 60)); b.type = 'button';
      b.appendChild(el('small', '', when(r.at) + '／' + (r.mode === 'back' ? 'AIだけの会議' : '起案者も入る会議') + '／' + names(r.who) + '／' + (r.mode === 'back' ? ST[r.state] : off(r) ? ST.off : r.dan && !r.dan.fin ? '「昇華させる」の途中' : r.sum ? 'まとめあり' : 'まとめなし') + (r.sum && r.third && !zOff ? '／' + (r.zeus ? ZN[r.zeus.v] : '上申中') : '')));
      b.addEventListener('click', function(){ showRec(r.id); }); $('agLog').appendChild(b); });
    $('agLog').scrollTop = 0; bar();
  }
  function showRec(id){
    var r = load(id); if(!r) return; view('rec:' + id);
    var L = $('agLog');
    L.appendChild(box('議題', (r.topic || '（議題なし）') + '\n' + when(r.at) + '　起案：' + byName(r) + '　席：' + (r.mode === 'back' ? '' : meName + '・') + names(r.who) + (r.obs ? '　オブザーバー：' + nm(r.obs) : '')));
    if(r.state === 'fail'){ var f = box('途中で止まりました', r.err); f.appendChild(el('br')); f.appendChild(btn('続きから再開する', function(){ again(id); })); L.appendChild(f); }
    if(r.state === 'stop') L.appendChild(btn('続きから再開する', function(){ again(id); }));
    /* 進んでいる最中：ここまでの話→いまどこか→済んだ中身。1つ済むごとに一番下へ足していく */
    if(r.state === 'run'){
      r.log.forEach(function(m){ L1(m); });
      var w = el('div', 'tk-note', 'まだ話し合っています。1つ済むごとに、下に出ます。'); w.id = 'agNow'; L.appendChild(w); if(r.dan && r.dan.steps.length) L.appendChild(danBox(r.dan, true));
      L.scrollTop = 0; lastTop = 0; bar(); report(); return;
    }
    if(r.mode !== 'back' && r.dan && !r.dan.fin) L.appendChild(btn('「昇華させる」の続きから進める', function(){ O.run(async function(){ var q = live && live.id === id ? live : load(id); try{ await danRun(q, function(x){ O.status(danSay(x)); }); O.status(''); }finally{ showRec(id); } }); }));
    if(r.sum) L.appendChild(sumBox(r.dan ? sumTitle(r) : 'まとめ（総意・根拠・割れた点）', r.sum));
    if(off(r)) L.appendChild(goOnBtn(r));
    if(r.third) L.appendChild(box(thirdTitle(r), r.third, 'ag-third'));
    zeus(r); if(r.dan) L.appendChild(danBox(r.dan));
    if(r.src.length) L.appendChild(box('配った資料', r.src.join('\n')));
    L.appendChild(el('div', 'tk-note', '話し合いの全文'));
    r.log.forEach(function(m){ L1(m); });
    (r.past || []).forEach(function(p, i){ L.appendChild(box((i + 1) + '回目のまとめ（この後も話が続きました）' + (p.zeus ? '　ゼウスの判断：' + ZN[p.zeus.v] + (p.zeus.note ? '（' + p.zeus.note + '）' : '') : ''), p.sum || '（まとめの前に止まっています）')); if(p.third) L.appendChild(box((i + 1) + '回目の第三者委員会の意見', p.third, 'ag-third')); if(p.dan) L.appendChild(danBox(p.dan)); });
    if(r.state !== 'run'){ if(!r.seen){ r.seen = true; save(r); } seenOld(r); }
    L.scrollTop = 0; bar(); report();
  }
  /* ---- v1.6 途中の関所・止める・途中を見せる ---- */
  var lastTop = 0;
  function viewing(id){ return $('agLog').getAttribute('data-view') === 'rec:' + id; }
  function off(r){ return !!(r.dan && r.dan.stop); }
  /* v1.7：誰の言葉かを見出しで分ける。指摘をアゴラへ戻して直した会議では、起案者への宿題ではないと分かるようにする */
  function thirdTitle(r){ return r.dan && /\nパトリオットの指摘への答え/.test(r.sum) ? 'H&Nパトリオットの指摘（会議の外からの単独の意見。アゴラはこれに答えて、上の案を直しました）' : '第三者委員会（H&Nパトリオット）から起案者へ'; }
  function sumTitle(r){ return (off(r) ? '途中の関所で止めました' : /^答え\n/.test(r.sum) ? 'アゴラの答え' : 'まとめ') + times(r.dan); }
  function again(id){ var q = load(id); q.state = 'run'; q.err = ''; q.seen = false; q.rang = false; q.said = false; save(q); run(id); O.status('続きから話し合っています。終わったら報告します。'); showRec(id); }
  /* 起案者が「外れていない」と見たとき。その会議では、以後この関所で止めない */
  function goOnBtn(r){
    return btn('外れていないので続けさせる', function(){
      var id = r.id, q = live && live.id === id ? live : load(id); if(O.busy() || !off(q)) return;
      delete q.dan.stop; q.dan.pass = true; q.dan.fin = false; q.sum = ''; q.third = ''; q.log.push({ k: 'note', t: '起案者が「外れていない」と見て、続けさせました。', at: Date.now() }); save(q);
      if(q.mode === 'back'){ again(id); return; }
      if(live === q){ O.run(function(){ return rise(); }); return; }
      O.run(async function(){ try{ await danRun(q, function(x){ O.status(danSay(x)); }); O.status(''); }finally{ showRec(id); } });
    });
  }
  function now(r, t){ var n = $('agNow'); if(n && viewing(r.id)) n.textContent = t; }
  function step(r, st){
    if(!viewing(r.id) || !$('agNow')) return;
    var L = $('agLog'), b = L.querySelector('.ag-dan'), same = Math.abs(L.scrollTop - lastTop) < 5, x;
    if(!b){ b = danBox(r.dan, true); L.appendChild(b); x = b.lastChild; } else { x = stepBox(st); b.appendChild(x); b.firstChild.textContent = danHead(r.dan); }
    /* 頭が見えていれば動かさない。見えないときも、自分で送って読んでいる最中なら動かさない */
    var top = x.offsetTop; if(same && b.open && top > L.scrollTop + L.clientHeight - 60) L.scrollTop = Math.max(0, top - 10); if(same) lastTop = L.scrollTop;
  }
  function over(r){
    var n = $('agNow'); if(!n || !viewing(r.id)) return; O.status('');
    n.textContent = r.state === 'stop' ? '止めました。' : r.state === 'off' ? '議題から外れたため、途中の関所で止まりました。' : r.state === 'fail' ? '途中で止まりました。' : '話し合いが終わりました。';
    n.appendChild(btn(r.state === 'stop' ? 'ここまでの記録を見る' : '報告を読む', function(){ showRec(r.id); }));
  }

  /* ---- v1.4 ゼウスの判断 ---- */
  var ZN = { use: '利用する', reject: '却下', redo: '再考' }, zOff = true;   /* zOff：ゼウスの判断の欄を出さない（2026-12-24 v1.9 から常に出さない。前は、中継を使えない利用者だけ） */
  function dropZeus(){ Array.prototype.forEach.call($('agLog').querySelectorAll('.ag-zeus'), function(x){ x.remove(); }); }
  async function zHash(r){ var b = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(r.id + '\n' + (r.past || []).length + '\n' + r.sum + '\n' + r.third)); return Array.prototype.map.call(new Uint8Array(b), function(x){ return ('0' + x.toString(16)).slice(-2); }).join(''); }
  /* 使う側の関所：いまのまとめについて「利用する」と決まっているときだけ ok。中継に確かめられないときは通さない */
  async function usable(id){
    var r = load(id); if(!r || !r.sum || !r.third) return { ok: false, why: 'まとめがまだありません' };
    try{ var j = await relay('zeus_get', { id: r.id, hash: await zHash(r) }); return { ok: j.usable === true, z: j.z || null, why: j.usable === true ? '' : '起案者（ゼウス）が「利用する」と決めていません' }; }
    catch(e){ return { ok: false, off: e.status === 403, why: '起案者（ゼウス）の判断を中継で確かめられませんでした：' + e.message }; }
  }
  /* 起案の材料にする（v1.9）。渡すのは、まとめがあればまとめと第三者の指摘、無ければ話の中身。AIの意見は事実ではないと頭に断る */
  function matText(r){
    var t = '【アゴラで話したこと（参考情報）】\n会議の印：' + r.id + '\n議題：' + (r.topic || '（議題なし）') + '\n話した日：' + when(r.at) + '　居た人：' + (r.mode === 'back' ? '' : '起案者・') + names(r.who)
      + '\n※AIとの話し合いの中身です。当事者から聞き取った事実ではありません。事実として使う前に、確かめてください。\n\n';
    var me = r.log.filter(function(m){ return m.k === 'me'; }).map(function(m){ return '・' + m.t; }).join('\n');
    if(r.sum){ if(me) t += '〔起案者が話したこと〕\n' + me + '\n\n'; t += '〔AIのまとめ〕\n' + r.sum + (r.third ? '\n\n〔会議の外からの指摘〕\n' + r.third : ''); }
    else t += '〔話の中身〕\n' + transcript(r);
    return t.slice(0, 12000) + '\n【アゴラで話したこと ここまで】';
  }
  function toMat(r){
    var q = live && live.id === r.id ? live : load(r.id) || r; if(!O.material) return;
    if(!q.log.some(function(m){ return SEC[m.k]; })){ O.status('材料にする話がまだありません。'); return; }
    O.material(q.id, matText(q)); q.used = Date.now(); save(q);
  }
  function matBtn(r){ return btn('起案の材料にする', function(){ toMat(r); }); }
  function matBox(r){
    if(!r.sum || off(r) || !O.material) return;
    var d = el('div', 'ag-box ag-mat'); d.appendChild(el('b', '', '起案の材料にする')); d.appendChild(el('div', '', (r.used ? when(r.used) + ' に材料にしました。もう一度押すと、今の中身に入れ替わります。' : '押すと、この中身が本体の「ベース資料」に入ります。使うかどうかは、本体の3人が判断します。'))); d.appendChild(matBtn(r)); $('agLog').appendChild(d);
  }
  function zeus(r){
    matBox(r);
    if(!r.sum || !r.third || zOff) return;
    var L = $('agLog'), d = el('div', 'ag-zeus'); L.appendChild(d);
    var sums = L.querySelectorAll('.ag-sum'), mark = sums[sums.length - 1], shown = r.sum + '\n' + r.third;
    d.appendChild(el('b', '', '上申中（まだ使えません）')); d.appendChild(el('small', '', 'ゼウスの判断を確かめています…'));
    draw();
    async function draw(msg){
      var u = await usable(r.id); if(!d.isConnected) return;
      if(u.off){ zOff = true; d.remove(); return; }
      var q = load(r.id) || r; d.textContent = '';
      if(q.sum + '\n' + q.third !== shown){ d.appendChild(el('b', '', '上申中（まだ使えません）')); d.appendChild(el('small', '', 'この画面を出した後に、まとめが変わりました。「報告と記録」から開き直してください。')); return; }
      var z = u.z, cur = z && (await zHash(q)) === z.hash ? z : null, unk = !u.ok && !('z' in u);
      d.className = 'ag-zeus' + (u.ok ? ' ok' : cur ? ' ng' : ''); if(mark) mark.setAttribute('data-z', u.ok ? 'ok' : '');
      d.appendChild(el('b', '', u.ok ? '利用できます（ゼウスが「利用する」と決めました）' : cur ? (cur.v === 'redo' ? '再考中（使えません）' : '却下（使えません）') : '上申中（まだ使えません）'));
      if(unk) d.appendChild(el('small', '', u.why + '。確かめられるまで使えません。'));
      if(cur) d.appendChild(el('small', '', when(cur.at) + '　' + cur.dev + (q.zeus && q.zeus.at === cur.at && q.zeus.note ? '\n一言：' + q.zeus.note : '')));
      else if(z) d.appendChild(el('small', '', '前の判断（' + ZN[z.v] + '・' + when(z.at) + '）のあとでまとめが変わったため、上申中に戻りました。'));
      if(cur && cur.v === 'redo') d.appendChild(btn('この理由で、もう一度話し合わせる', function(){ redo(q); }));
      var n = el('input'); n.type = 'text'; n.maxLength = 400; n.className = 'zNote'; n.placeholder = '一言（却下・再考は理由を書いてください。利用は無くてもかまいません）'; d.appendChild(n);
      var row = el('div'), key = el('div'), out = el('div', 'warn', msg || ''); d.appendChild(row); d.appendChild(key); d.appendChild(out);
      row.appendChild(btn('利用する', function(){
        if(key.firstChild) return; out.textContent = '';
        var k = el('input'); k.type = 'text'; k.autocomplete = 'off'; k.spellcheck = false; k.className = 'zKey'; k.placeholder = 'ゼウスキー（毎回入れます。この端末には残りません）';
        k.setAttribute('aria-label', 'ゼウスキー'); key.appendChild(k); key.appendChild(btn('決める', go)); key.appendChild(btn('やめる', function(){ k.value = ''; key.textContent = ''; })); key.scrollIntoView({ block: 'nearest' }); k.focus();
        k.addEventListener('keydown', function(e){ if(e.key === 'Enter' && !e.isComposing){ e.preventDefault(); go(); } });
        function go(){ var p = k.value; k.value = ''; if(!p){ out.textContent = 'ゼウスキーを入れてください。'; return; } key.textContent = ''; send('use', p); }
      }));
      row.appendChild(btn('却下する', function(){ need('reject'); })); row.appendChild(btn('再考させる', function(){ need('redo'); }));
      function need(v){ if(!n.value.trim()){ out.textContent = '理由を一言書いてから押してください。'; n.focus(); return; } key.textContent = ''; send(v); }
      async function send(v, phrase){
        var note = n.value.trim(); Array.prototype.forEach.call(d.querySelectorAll('button'), function(b){ b.disabled = true; }); out.textContent = '';
        try{
          var p = { id: r.id, hash: await zHash(q), v: v }; if(phrase) p.phrase = phrase; phrase = '';
          var j = await relay('zeus_put', p); p.phrase = '';
          var w = live && live.id === r.id ? live : load(r.id); w.zeus = { v: v, note: note, at: j.z.at }; w.zlog = (w.zlog || []).concat([w.zeus]).slice(-50); save(w); O.status('');
          draw();
        }catch(e){ draw('決められませんでした：' + e.message).then(function(){ var x = d.querySelector('.zNote'); if(x) x.value = note; }); }
      }
    }
  }
  /* 再考：理由を添えて同じ秘書に戻す。会議中ならその場で続け、記録からなら裏の会議として始める */
  function redo(r){
    if(O.busy()) return;
    var why = (r.zeus && r.zeus.note) || '', ask = '【再考の指示】起案者がこのまとめを再考に戻しました。理由：' + (why || '（この端末には理由の控えがありません）') + '。前のまとめのどこを直すべきかを挙げ、直した案を出してください。';
    if(live && live.id === r.id){ O.run(function(){ return discuss(ask, live.who); }); return; }
    O.run(async function(){
      var n = make('back', r.who.length > 1 ? r.who : ORDER.slice(), r.topic + '　' + ask); n.obs = n.who.indexOf(r.obs) < 0 ? (r.obs || '') : ''; n.from = r.id;
      n.log = r.log.filter(function(m){ return m.k !== 'note' && m.k !== 'dan' && m.r !== 'obs'; }).map(function(m){ return { k: m.k, t: m.t, at: m.at }; })
        .concat([{ k: 'me', t: '（前の会議のまとめ）' + r.sum + '\n（第三者委員会の意見）' + r.third, at: Date.now() }]);
      save(n); run(n.id); showRec(n.id); O.status(names(n.who) + 'が、再考を始めました。終わったら報告します。この画面は閉じずにおいてください。');
    });
  }
  /* 写す：決まっていないまとめを選んで写したら、頭に断りを付ける */
  function onCopy(e){
    if(zOff || !e.clipboardData) return; var s = getSelection(); if(!s || s.isCollapsed) return;
    var hit = Array.prototype.some.call($('agLog').querySelectorAll('.ag-sum'), function(b){ return b.getAttribute('data-z') !== 'ok' && s.containsNode(b, true); });
    if(!hit) return;
    e.clipboardData.setData('text/plain', '【上申中・まだ使えません（起案者の判断前のまとめです）】\n' + s.toString()); e.preventDefault(); O.status('このまとめはまだ使えないため、写した文の頭に「上申中」の断りを付けました。');
  }
  function close(){ hush(); live = null; waitTopic = false; setOn(false); $('agLog').removeAttribute('data-view'); O.status(''); }

  /* ---- AIへの頼み方 ---- */
  function transcript(r){ var t = r.log.filter(function(m){ return m.k !== 'note'; }).map(function(m){ return nm(m.k) + (m.r === 1 ? '（最初の意見）' : m.r === 'obs' ? '（オブザーバー）' : '') + '：' + m.t; }).join('\n\n'); return t.length > MAXLOG ? '（古い発言は長さの都合で省略）\n' + t.slice(-MAXLOG) : t; }
  function textSys(k, job){ return 'あなたはTriSight®の秘書「' + SEC[k].name + '」です。' + T.ROLE_TEXT[k] + '\nここはAIの会議の場「アゴラ」です。' + job + '\n・日本語の普通の文で書く。飾りの記号（＊・＃）や表は使わない。\n・確かめていないことは「確かめていない」と書き、推測を断定しない。数字や決まりを挙げるときは、どの資料の話かを添える。\n・ほかの参加者に合わせて意見を丸めない。賛成と反対は理由を添えてはっきり書く。\n・最後に決めるのは起案者（人間）。'; }
  function askT(k, job, body, extra, max){ return T.ask(k, [{ role: 'user', content: body }], { system: textSys(k, job), extra: extra, noFallback: true, maxTokens: max || 2000 }); }
  var SUMJOB = '話し合いを起案者への報告にまとめる役です。必ず「総意」「根拠」「割れた点」の3つの見出しをこの順に、それぞれ行の頭に単独で書き、その下に中身を書いてください。意見が割れた所を総意に混ぜて消さないこと。割れた点が無ければ「割れた点はありませんでした」と書く。オブザーバーの指摘があれば割れた点の末尾に書く。話し合いに出ていないことを足さない。';
  function sumOk(t){ return ['総意', '根拠', '割れた点'].every(function(h){ return new RegExp('^[\\s　■【「・]*' + h, 'm').test(t); }); }
  async function makeSum(r, ex){
    var k = r.who.indexOf('nagisa') >= 0 ? 'nagisa' : r.who[0], b = '【議題】' + r.topic + '\n\n【話し合いの全文】\n' + transcript(r);
    var t = await askT(k, SUMJOB, b, ex); if(!sumOk(t)) t = await askT(k, SUMJOB, b + '\n\n（見出し「総意」「根拠」「割れた点」が3つそろっていない答えは受け取れません。）', ex);
    if(!sumOk(t)) throw new Error('まとめが「総意・根拠・割れた点」の3つにそろいませんでした');
    r.sumBy = k; return t;
  }
  /* 第三者委員会：役目の文は秘書のものを一切使わない。返ってきた文は、秘書を通さずそのまま記録へ入れる */
  async function makeThird(r, ex){
    var cfg = global.TS_MODELS || {}, by = r.sumBy || 'nagisa', o = ORDER.filter(function(k){ return k !== by; });
    var k = o.filter(function(x){ return cfg[x] && cfg[by] && cfg[x].vendor !== cfg[by].vendor; })[0] || (by === 'nagisa' ? 'tsukasa' : 'nagisa')   /* 標準の構成では、なぎさ＝Claude・ほかの2人＝OpenAI。まとめと別の会社のAIになる方を選ぶ */;
    var sys = 'あなたは第三者委員会「H&Nパトリオット」です。会議の参加者ではなく、当事者の誰の味方でもありません。会議のまとめを外から調べ、起案者（人間）に直接意見を返します。\n'
      + '調べること：総意は話し合いの中身から本当に出てくるか／根拠は確かめられた事実か、推測か／消された反対意見や、混ぜられた割れた点は無いか／参加者が誰も触れていない見落としは何か／総意を正面から否定するとしたら、一番強い理由は何か。\n'
      + '書き方：最初の一行で結論（このまま進めてよい／条件付きでよい／このままでは進めない方がよい のどれか）。続けて理由を大事な順に3つまで、どの発言のどこを指すかを添えて書く。問題が無い所を無理に責めない。確かめていないことは確かめていないと書く。日本語の普通の文で、飾りの記号や表は使わない。';
    return T.ask(k, [{ role: 'user', content: '【議題】' + r.topic + '\n\n【会議のまとめ】\n' + r.sum + '\n\n【話し合いの全文】\n' + transcript(r) }], { system: sys, extra: ex, noFallback: true, maxTokens: 2000 });
  }
  async function observe(r, ex){ return askT(r.obs, 'あなたは聞くだけの席（オブザーバー）です。話し合いには加わらず、見落としか偏りを1つだけ、2文以内で指摘してください。', '【議題】' + r.topic + '\n\n【話し合いの全文】\n' + transcript(r), ex); }
  /* v1.3：資料は問いのたびに選び直す。q＝いまの問い（無ければ直近の発言）。一つ前の問いと議題を、混ぜる分として渡す */
  function recent(r){ return r.log.filter(function(m){ return m.k !== 'note'; }).slice(-3).map(function(m){ return m.t; }).join('\n').slice(-900); }
  async function material(r, q){
    var ex = '', main = q || recent(r) || r.topic, mine = r.log.filter(function(m){ return m.k === 'me'; }).map(function(m){ return m.t; });
    var mix = (q ? [mine[mine.length - 2]] : []).concat([r.topic]).filter(function(x, i, a){ return x && main.indexOf(x) < 0 && a.indexOf(x) === i; });
    try{ ex = await O.knowledge(main, mix); }catch(_){}
    var m = ex.match(/【(?:学習フォルダの資料「[^」]*」|トライゲイト[^】]*)】/g) || []; m = (r.src || []).concat(m); r.src = m.filter(function(x, i){ return m.indexOf(x) === i; }).slice(-60);
    return ex.indexOf('【トライサイトの基礎知識') >= 0 ? ex : ex + '\n'; }

  /* ---- ① 起案者も入る会議 ---- */
  var muted = false, warned = null;   /* v1.2：止めた会議の続きは声にしない／声にできなかった旨は会議ごとに一度だけ出す */
  function hush(){ muted = true; if(sv){ try{ sv.stop(); }catch(_){} sv = null; } }
  function canVoice(){ return !muted && !!(T.streamVoice && global.TriVoice && TriVoice.synth); }
  async function voiceDone(vc, me){ if(!vc) return; var r = null; try{ r = await vc.end(); }catch(_){} if(r && !r.spoke && r.why && !muted && warned !== me){ warned = me; O.status('声にできませんでした（文字で返しています）：' + r.why); } }
  async function join(who, first){
    var isNew = !live;
    if(isNew){ live = make('live', [], ''); view(''); if(!recv) pull(); }   /* 席の名前（宏史／あなた）を決めるため、まだなら中継に聞く */
    else if($('agLog').getAttribute('data-view')) showLive();
    var add = who.filter(function(k){ return live.who.indexOf(k) < 0; });
    add.forEach(function(k){ live.who.push(k); if(live.obs === k) live.obs = ''; });
    if(add.length){ var t = names(add) + 'がアゴラに来ました。'; live.log.push({ k: 'note', t: t, at: Date.now() }); save(live); note(t); }
    guide(); bar();
    if(first) return discuss(first, live.who);
    if(add.length && O.talking() && global.TriVoice) for(var i = 0; i < add.length && O.talking(); i++){ try{ await TriVoice.speak(i ? nm(add[i]) + 'です。' : 'はい、' + nm(add[i]) + 'です。', SEC[add[i]].voice); }catch(_){} }
    O.status('アゴラです。議題をどうぞ。');
  }
  async function discuss(text, who){
    if($('agLog').getAttribute('data-view')) showLive();
    if(!live.topic) live.topic = text.slice(0, 200);
    if(live.sum || live.third || live.dan) live.log.push({ k: 'note', t: 'ここまでのまとめの後も、話が続きました。', at: Date.now() });
    shelve(live);
    dropZeus();
    live.log.push({ k: 'me', t: text, at: Date.now() }); save(live); guide(); put(bubble('me', text));
    muted = false;
    var me = live, ex = await material(live, text), order = ORDER.filter(function(k){ return who.indexOf(k) >= 0; });
    for(var i = 0; i < order.length; i++){
      if(live !== me) return;   /* 途中でアゴラを出た */
      var k = order[i], voice = canVoice(), bd = null; O.status(nm(k) + 'が考えています…');
      sv = voice ? T.streamVoice(k, { ack: i === 0 }) : null; var mine = sv;
      var rule = '\n\n【アゴラの答え方】ここは会議の場。席にいるのは起案者と' + names(me.who) + '。先に出た発言と同じことは繰り返さず、自分の担当の目で足すか、違うと思えば理由を言って反対する。全体は2〜4文。';
      var a = await T.askStream(k, [{ role: 'user', content: '【ここまでの会議】\n' + transcript(me) + '\n\n' + nm(k) + 'の番です。最後の起案者の発言に答えてください。自分の名前は付けないこと。' }], { extra: ex + rule + (O.talking() ? T.EXTRA_SHORT : ''), noFallback: true }, function(t, done){
        if(live !== me) return;
        if(!bd){ bd = head(bubble(k, t)); O.status(voice ? nm(k) + 'が話しています…' : ''); } else bd.lastChild.nodeValue = t;
        if(mine && sv === mine) mine.feed(t, done);
      });
      me.log.push({ k: k, t: a, at: Date.now() }); save(me);
      if(mine) await voiceDone(mine, me);   /* 話し終わってから次の秘書へ（声を重ねない） */
      if(sv === mine) sv = null;
    }
    O.status('');
  }
  /* 前のまとめ（と、その途中の中身・判断）を「前のまとめ」へ移す。消さない */
  function shelve(r){ if(r.sum || (r.dan && r.dan.steps.length)) r.past = (r.past || []).concat([{ sum: r.sum, third: r.third, zeus: r.zeus, dan: r.dan, at: Date.now() }]); r.sum = ''; r.third = ''; delete r.zeus; delete r.dan; }

  /* ---- v1.5 「昇華させる」（中身は中継。ここは順に頼んで記録するだけ） ---- */
  function danSay(x){ return (x.k === 'third' ? '第三者委員会' : nm(x.k)) + '：' + x.n + '（' + x.at + '／' + x.of + '）'; }
  function times(d){ return d ? '（AIを呼んだ回数 ' + d.calls + '回・上限' + d.max + '回）' : ''; }
  function danHead(d){ return '途中の中身を見る（' + d.steps.length + '件）'; }
  function stepBox(x){ return box(x.n + '　' + nm(x.k), x.t, x.k === 'third' ? 'ag-third' : ''); }
  function danBox(d, open){
    var b = el('details', 'ag-dan'); b.open = !!open; b.appendChild(el('summary', '', danHead(d)));
    d.steps.forEach(function(x){ b.appendChild(stepBox(x)); }); return b;
  }
  /* 会議 r の続きを最後まで進める。on(次の札) は始める前、got(済んだ1つ) は済むたびに呼ぶ。stop() が真なら、そこで止める（続きから進められる） */
  async function danRun(r, on, got, stop){
    if(running['dan_' + r.id]) throw new Error('この会議は、もう進めている最中です'); running['dan_' + r.id] = 1; delete stopping[r.id];
    try{
      bar();
      var cfg = global.TS_MODELS || {}, m = {}; ORDER.forEach(function(k){ if(cfg[k]) m[k] = { vendor: cfg[k].vendor, model: cfg[k].primary }; });
      var before = r.log.filter(function(x){ return !x.r && x.k !== 'note'; }), base = { who: r.who, obs: r.obs, topic: r.topic, models: m, before: before.length ? transcript({ log: before }) : '' };
      var send = function(p){ var q = {}; [base, p].forEach(function(o){ for(var k in o) q[k] = o[k]; }); if(r.dan && r.dan.pass) q.pass = true; q.done = ((r.dan && r.dan.steps) || []).map(function(x){ return { s: x.s, t: x.t }; }); return relay('dan', q); };
      var j; try{ j = await send({ peek: true }); if(!j.max){ var ne = new Error('中継の答えの形が違います'); ne.status = 400; throw ne; } }catch(e){ if(!r.dan && (e.status === 400 || e.status === 403)) e.old = true; throw e; }
      if(!r.dan){ r.dan = { steps: [], calls: 0, max: j.max, fin: false }; save(r); }
      var nx = j.next, again = false;
      while(nx){
        if(stopping[r.id] || (stop && stop())) return false;
        if(on) on(nx);
        var last = r.dan.steps[r.dan.steps.length - 1], ex = await material(r, last ? last.t.slice(0, 900) : '');
        r.dan.calls++; save(r);   /* 頼む前に数える（失敗した回も数に入れる） */
        j = await send({ ex: ex, again: again, calls: r.dan.calls - 1 });
        again = !!j.again; nx = j.next; if(again) continue;
        var st = { s: j.step.s, k: j.step.k, n: j.step.n, t: j.step.t, at: Date.now() }; r.dan.steps.push(st);
        if(j.sum){ r.sum = j.sum; r.sumBy = j.by; r.dan.plan = j.plan; } if(j.third) r.third = j.third;
        if(!nx){ r.dan.fin = true; if(j.stop){ r.dan.stop = j.stop; r.log.push({ k: 'note', t: '話が議題から外れたため、途中の関所で止まりました。', at: Date.now() }); } else r.log.push({ k: 'dan', t: r.dan.plan || '', at: Date.now() }); }
        save(r); if(got) got(st);
      }
      return true;
    }finally{ delete running['dan_' + r.id]; delete stopping[r.id]; bar(); }
  }
  async function rise(){
    if(!live || !live.log.some(function(m){ return m.k === 'me' || SEC[m.k]; })){ O.status('昇華させる話がまだありません。議題を話してから押してください。'); return; }
    if($('agLog').getAttribute('data-view')) showLive();
    var me = live, vis = function(){ return live === me && !$('agLog').getAttribute('data-view'); }; if(!me.topic) me.topic = me.log.filter(function(m){ return m.k === 'me'; })[0].t.slice(0, 200);
    if(me.sum || (me.dan && me.dan.fin)){ shelve(me); save(me); } dropZeus(); muted = false;
    if(me.dan) note('途中まで進んでいるので、続きから始めます。');
    var ok;
    try{ ok = await danRun(me, function(x){ if(live === me) O.status(danSay(x)); }, function(x){ if(vis() && x.k !== 'third') head(box(x.n + '　' + nm(x.k), x.t)); }, function(){ return live !== me; }); }
    catch(e){ if(e.old) throw new Error('「昇華させる」は、中継がまだ新しくないため使えません。「まとめる」はこれまでどおり使えます'); if(me.dan) e.message += '。もう一度「昇華させる」を押すと、済んだ所の続きから進みます'; throw e; }
    if(!ok || !vis()){ if(live === me) O.status(ok ? '' : '止めました。もう一度「昇華させる」を押すと、続きから進みます。'); return; }
    showLive(); var bs = $('agLog').querySelectorAll('.ag-sum'), b = bs[bs.length - 1]; $('agLog').scrollTop = Math.max(0, b.offsetTop - 10); O.status('');
    if(canVoice() && me.dan.plan && !off(me)){ var rd = T.streamVoice(me.sumBy || 'azusa', {}); sv = rd; rd.feed(me.dan.plan, true); await voiceDone(rd, me); if(sv === rd) sv = null; }
  }
  async function summarize(){
    if(!live || !live.log.some(function(m){ return SEC[m.k]; })){ O.status('まとめる話し合いがまだありません。'); return; }
    if($('agLog').getAttribute('data-view')) showLive();
    var me = live, ex = await material(me);
    if(me.obs){ O.status('オブザーバーの' + nm(me.obs) + 'が指摘を書いています…'); var o = await observe(me, ex); me.log.push({ k: me.obs, r: 'obs', t: o, at: Date.now() }); save(me); if(live === me) head(box('オブザーバー ' + nm(me.obs), o)); }
    muted = false;
    O.status('まとめています…'); dropZeus(); if(me.dan) shelve(me); me.sum = await makeSum(me, ex); me.third = ''; delete me.zeus; save(me); if(live === me) head(sumBox('まとめ', me.sum));
    /* v1.2：まとめは、まとめを書いた秘書の声で読む。第三者委員会を調べている間に読み、意見が出たら文字だけで出す（声にしない） */
    var rd = null; if(live === me && canVoice()){ rd = T.streamVoice(me.sumBy || 'nagisa', {}); sv = rd; rd.feed(me.sum, true); }
    O.status('第三者委員会が、まとめを調べています…'); me.third = await makeThird(me, ex); save(me);
    if(live === me){ var tb = box('第三者委員会（H&Nパトリオット）から起案者へ', me.third, 'ag-third'); if(rd) $('agLog').appendChild(tb); else head(tb); zeus(me); }
    O.status('');
    if(rd){ await voiceDone(rd, me); if(sv === rd) sv = null; }
  }

  /* ---- ② AIだけの会議 ---- */
  async function startBack(who, topic, carry){
    who = ORDER.filter(function(k){ return who.indexOf(k) >= 0; }); if(who.length < 2) who = ORDER.slice();
    if(!topic){ waitTopic = who; O.status('何について話し合いますか。議題を言うか、下の欄に書いてください。'); if(O.talking() && global.TriVoice){ try{ await TriVoice.speak('何について話し合いますか。', SEC.nagisa.voice); }catch(_){} } return; }
    waitTopic = false;
    var r = make('back', who, topic); if(live && live.obs && who.indexOf(live.obs) < 0) r.obs = live.obs;
    if(carry && live) r.log = live.log.filter(function(m){ return m.k !== 'note'; });
    save(r); run(r.id);
    /* v1.6：会議中の話が無ければ、その場で途中を見せる。話の途中なら、画面は替えずに入口だけ出す */
    var t = names(who) + 'が話し合いを始めました。'; if(live && live.log.some(function(m){ return m.k !== 'note'; })) note(t).appendChild(btn('途中を見る', function(){ showRec(r.id); })); else showRec(r.id);
    O.status(t + '終わったら報告します。この画面は閉じずにおいてください。');
    if(O.talking() && global.TriVoice){ try{ await TriVoice.speak('わかりました。話し合って、あとで報告します。', SEC[who[0]].voice); }catch(_){} }
  }
  function run(id){
    if(running[id]) return; running[id] = 1;
    var go = function(){ return work(id).then(function(){ delete running[id]; }, function(){ delete running[id]; }); };
    /* 同じ画面を2つ開いていても、1つの会議を二重に進めない */
    if(global.navigator && navigator.locks) navigator.locks.request(PRE + id, { ifAvailable: true }, function(l){ if(!l){ delete running[id]; return; } return go(); }); else go();
  }
  async function work(id){
    var r = load(id); if(!r || r.state !== 'run') return;
    try{
      if(r.dan || !r.log.some(function(m){ return m.r === 1; })){
        try{ var ok = await danRun(r, function(x){ now(r, 'いま：' + danSay(x)); }, function(st){ step(r, st); }); r.state = !ok ? 'stop' : off(r) ? 'off' : 'done'; r.end = Date.now(); if(!ok){ r.seen = true; r.log.push({ k: 'note', t: '起案者が会議を止めました。', at: r.end }); } save(r); }
        catch(e){ if(!e.old) throw e; r.log.push({ k: 'note', t: '中継の新しい進め方を使えなかったため、前の進め方で話し合いました。', at: Date.now() }); save(r); }
      }
      if(r.state === 'run') await workOld(r);
    }catch(e){ r.state = 'fail'; r.err = String((e && e.message) || e) + '。前のAIへの自動の切り替えはしていません。'; r.end = Date.now(); try{ save(r); }catch(_){ O.status(r.err); } }
    over(r); if(r.state === 'stop'){ O.status('会議を止めました。「報告と記録」から、続きから再開できます。'); return; }
    /* 報告を受ける端末（ラップトップ）が別に決まっていれば、そちらへ渡す。渡せなければ、この端末で報告する（報告を失わない） */
    try{ var to = await relay('put', { rec: r }); if(to && to.to === 'other'){ r.sent = to.name || 'ラップトップ'; r.seen = true; save(r); O.status('アゴラの会議が終わりました。報告は「' + r.sent + '」を開いたときに出ます。'); return; } }catch(_){}
    /* いま画面を触っている最中なら知らせる。離れているときは、次に開いた・触ったときに知らせる */
    if(document.visibilityState === 'visible' && Date.now() - lastTouch < 60000) report(true);
  }
  /* v1.4 までの進め方（中継が新しくないとき・前に始めた会議の続き） */
  async function workOld(r){
      var ex = await material(r); save(r);
      var has = function(k, n){ return r.log.some(function(m){ return m.k === k && m.r === n; }); }, top = '【議題】' + r.topic, before = r.log.filter(function(m){ return !m.r; });
      if(before.length) top += '\n\n【起案者も入った会議のここまで】\n' + transcript({ log: before });
      /* 最初の意見は、ほかの人の意見を見ずに書く（引きずられないため） */
      var res = await Promise.allSettled(r.who.filter(function(k){ return !has(k, 1); }).map(async function(k){ var t = await askT(k, '最初の意見を、ほかの人の意見を見る前に書いてください。400字以内。', top, ex); r.log.push({ k: k, r: 1, t: t, at: Date.now() }); save(r); }));
      var ng = res.filter(function(x){ return x.status === 'rejected'; })[0]; if(ng) throw ng.reason;
      for(var i = 0; i < r.who.length; i++){ var k = r.who[i]; if(has(k, 2)) continue;
        ex = await material(r);
        var t = await askT(k, '全員の意見を読んだうえで、賛成する所・反対する所を相手の名前と理由を挙げて書き、自分の意見を直すならどう直すかを書いてください。400字以内。', top + '\n\n【ここまでの話し合い】\n' + transcript(r), ex); r.log.push({ k: k, r: 2, t: t, at: Date.now() }); save(r); }
      if(r.obs && !has(r.obs, 'obs')){ var o = await observe(r, ex); r.log.push({ k: r.obs, r: 'obs', t: o, at: Date.now() }); save(r); }
      ex = await material(r);
      if(!r.sum){ r.sum = await makeSum(r, ex); save(r); }
      if(!r.third){ r.third = await makeThird(r, ex); }
      r.state = 'done'; r.end = Date.now(); save(r);
  }

  /* ---- 中継を通した受け渡し ---- */
  var recv = null, pulledAt = 0;   /* recv：中継の答え { me: この端末が受けるか, name: 受ける端末の名前 }。null＝使えない（ほかの利用者・つながらない） */
  function relay(op, p){ var q = { op: op }; for(var k in (p || {})) q[k] = p[k]; return O.relay ? O.relay(q) : Promise.reject(new Error('中継なし')); }
  async function pull(){
    if(Date.now() - pulledAt < 30000) return; pulledAt = Date.now();
    try{
      for(var n = 0; n < 10; n++){
        var j = await relay('list'); recv = { me: !!j.me, name: j.name || '' }; setMe();
        var got = (j.recs || []).filter(function(r){ return r && /^[a-z0-9_]{3,40}$/.test(r.id || '') && Array.isArray(r.log) && Array.isArray(r.who); }); if(!got.length) return;
        got.forEach(function(r){ if(load(r.id)) return; r.src = r.src || []; r.seen = false; r.rang = false; r.said = false; save(r); });   /* 端末に残してから、受け取ったと答える（途中で切れても失わない） */
        await relay('ack', { ids: got.map(function(r){ return r.id; }) });
      }
    }catch(_){}
  }

  /* ---- 報告 ---- */
  var lastTouch = 0, mute = null;
  /* 記録に印を付ける（said＝英語の声は済んだ、rang＝iPhoneの知らせは済んだ） */
  function mark(rs, k){ rs.forEach(function(x){ var r = load(x.id); if(!r || r[k]) return; r[k] = true; try{ save(r); }catch(_){} }); }
  function waiting(){ return all().filter(function(r){ return r.mode === 'back' && !r.seen && (r.state === 'done' || r.state === 'fail' || r.state === 'off'); }); }
  /* やり残しの札：読んでいない報告と、読んだが「利用する・却下する・再考させる」を決めていない報告の数。どちらも無ければ出さない */
  var leftT = 0;
  function left(){ if(!O || leftT) return; leftT = setTimeout(function(){ leftT = 0; try{ drawLeft(); }catch(_){} }, 50); }
  /* 同じ議題で何度も会議をしたときは、一番新しい報告だけを出す（宏史さんの指摘 2026-12-24「3つは同じ議題。一つでいい」）。
     終わった会議があればその中の一番新しいもの、無ければ止まったものの一番新しいもの。古い回は「報告と記録」に残る。
     v1.9.1（宏史さんの写し 2026-12-24：長い議題で、書き出しは同じで後ろだけ違うものが3回と2回、別々に並んでいた）：次のどれかなら同じとみなす。
       ①文が同じ（「アゴラで話し合って」などの頼む言葉は除く） ②書き出しの30字が同じ
       似ているだけでは、まとめない（「A社の件」と「B社の件」のような別の議題を隠さないため）
     */
  function tkey(r){
    var t = String(r.topic || '').normalize('NFKC').replace(/[^0-9A-Za-z\u3040-\u30ff\u3400-\u9fff]/g, '');
    return t.replace(/(について|に関して|を)?(アゴラで|AIだけで|みんなで|3人で)*(話し合|協議|検討|議論|相談)[\u3040-\u30ff]*(おいて|ください|ほしい|欲しい|して|って)?$/, '') || t || r.id;
  }
  function same(a, b){ return a === b || (a.length >= 30 && b.length >= 30 && a.slice(0, 30) === b.slice(0, 30)); }
  function ended(){ return all().filter(function(r){ return r.mode === 'back' && !r.sent && (r.state === 'done' || r.state === 'fail' || r.state === 'off'); }); }
  /* 新しい順に見て、組の一番新しい回と同じ議題なら、その組に入れる */
  function groups(){
    var gs = []; ended().forEach(function(r){ var k = tkey(r), g = gs.filter(function(x){ return same(x.k, k); })[0]; if(g) g.rs.push(r); else gs.push({ k: k, rs: [r] }); });
    gs.forEach(function(g){ g.top = g.rs.filter(function(x){ return x.state === 'done'; })[0] || g.rs[0]; }); return gs;
  }
  function todo(){
    var out = { n: [], z: [], more: {} };
    groups().forEach(function(g){
      var r = g.top; out.more[r.id] = g.rs.filter(function(x){ return x !== r; });
      if(!r.seen) out.n.push(r); else if(!zOff && r.state === 'done' && r.sum && r.third && !r.zeus) out.z.push(r);
    });
    return out;
  }
  function seen1(x){ if(x.seen) return; x.seen = true; try{ save(x); }catch(_){} }
  /* その組の一番新しい回を読んだら、同じ議題のほかの回の「●」も外す（中身は消さない） */
  function seenOld(r){ if(r.mode !== 'back') return; groups().forEach(function(g){ if(g.top.id === r.id) g.rs.forEach(function(x){ if(x.id !== r.id) seen1(x); }); }); }
  function todoText(){ var t = todo(), c = t.n.length + t.z.length; return '確認する議題' + (c ? '（' + c + '）' : ''); }
  function drawLeft(){
    var t = todo(), n = t.n.length, z = t.z.length, b = $('agLeft'), k = $('agTodo'); if(k) k.textContent = todoText();
    if($('agDraw') && $('agDraw').classList.contains('open')) drawer(true);
    if(!n && !z){ if(b) b.remove(); return; }
    if(!b){ b = btn('', function(){ O.open(); if(!O.panel.classList.contains('ag-on')) showList(); drawer(true); }); b.id = 'agLeft'; b.title = '押すと「確認する議題」の引き出しが開きます'; document.body.appendChild(b); }
    b.textContent = 'アゴラ　' + [n ? '未読' + n : '', z ? '判断待ち' + z : ''].filter(Boolean).join('・');
  }
  /* 引き出し「確認する議題」 */
  function drawer(on){
    var d = $('agDraw'); if(!d){ if(!on) return; d = el('div'); d.id = 'agDraw'; O.panel.appendChild(d); }
    d.classList.toggle('open', !!on); if(!on) return;
    var t = todo(); d.textContent = ''; d.appendChild(el('h4', '', '確認する議題')); d.appendChild(btn('引き出しを閉じる', function(){ drawer(false); }));
    if(t.n.length > 1) d.appendChild(btn('全部、読んだことにする', function(){ if(!confirm('未読の' + t.n.length + '件を、読んだことにします。中身は「報告と記録」に残ります。よろしいですか？')) return; ended().forEach(seen1); drawer(true); left(); if($('agLog').getAttribute('data-view') === 'list') showList(); }));
    if(!t.n.length && !t.z.length) d.appendChild(el('p', '', '確認するものはありません。'));
    [[t.n, '未読', ''], [t.z, '判断待ち', ' z']].forEach(function(g){ g[0].forEach(function(r){
      var b = el('button', 'ag-item'); b.type = 'button'; b.appendChild(el('span', 'ag-tag' + g[2], g[1])); b.appendChild(document.createTextNode((r.topic || '（議題なし）').slice(0, 60)));
      b.appendChild(el('small', '', when(r.at) + (r.state === 'done' ? '' : '／' + ST[r.state]) + (function(m){ return m.length ? '／同じ議題のほかの' + m.length + '回は「報告と記録」にあります' : ''; })(t.more[r.id] || []))); b.addEventListener('click', function(){ drawer(false); showRec(r.id); }); d.appendChild(b); }); });
  }
  function report(open){
    left(); if(!open || document.documentElement.className.indexOf('openLocked') >= 0) return;   /* 認証コードを入れる前は知らせない */
    var w = waiting(); if(!w.length) return;
    if(w.some(function(r){ return !r.said; })) english(w);   /* 声が実際に出たときに said を付ける（音を止められていて言えなかった分は、次に言う） */
    if(recv && recv.me && w.some(function(r){ return !r.rang; })){ mark(w, 'rang'); relay('ring').catch(function(){}); }
  }
  function english(w){
    if(!global.TriVoice || !TriVoice.speak || O.talking()) return;
    var v = SEC.azusa.voice, say = function(){ mark(w, 'said'); return Promise.resolve(TriVoice.speak('Agora Meeting. Report Ready.', { vendor: v.vendor, voice: v.voice, model: v.model, instructions: 'Speak in English, slowly and clearly, with a short pause between the two sentences.' })); };
    /* 開いた直後は、画面を一度触るまでブラウザが音を止めることがある。そのときは最初に触ったところで言う */
    if(navigator.userActivation && !navigator.userActivation.hasBeenActive){ mute = say; return; }
    say().catch(function(){});
  }
  async function opened(){ await pull(); if(document.visibilityState === 'visible') report(true); }
  function touch(){
    var away = Date.now() - lastTouch > 60000, first = lastTouch === 0; lastTouch = Date.now();
    if(mute && navigator.userActivation && navigator.userActivation.hasBeenActive){ var m = mute; mute = null; if(!O.talking()) m().catch(function(){}); }
    if(away && !first) opened();
  }

  /* ---- 画面からの口 ---- */
  function mount(o){
    O = o; var st = el('style'); st.textContent = CSS; document.head.appendChild(st);
    var b = el('div'); b.id = 'agBar'; o.log.parentNode.insertBefore(b, o.log); var L = el('div'); L.id = 'agLog'; o.log.parentNode.insertBefore(L, o.log);
    L.addEventListener('copy', onCopy);
    var e = btn('アゴラ', function(){ if(o.busy()) return; o.run(function(){ return join([o.cur()]); }); }); e.id = 'agEnter'; o.enterAt.insertBefore(e, o.enterAt.firstChild);
    all().forEach(function(r){ if(r.state === 'run') run(r.id); });
    ['pointerdown', 'keydown', 'mousemove'].forEach(function(n){ document.addEventListener(n, touch, { passive: true, capture: true }); });
    document.addEventListener('visibilitychange', function(){ if(document.visibilityState === 'visible') opened(); });
    var n = 0, iv = setInterval(function(){ if(document.documentElement.className.indexOf('openLocked') < 0){ clearInterval(iv); if(document.visibilityState === 'visible') opened(); } else if(++n > 1800) clearInterval(iv); }, 1000);
  }
  /* v1.10：席を外しているときに送った議題は、AIだけの会議にする。話の途中で外したときは、最初の議題のまま、ここまでの話ごと渡す */
  async function sendAway(text){
    if(($('agLog').getAttribute('data-view') || '')){ if(!O.talking()) $('tkText').value = text; O.status('記録を見ているところです。次の議題にするときは「新しい議題」を押してから送ってください。'); return; }
    var t = live.topic ? live.topic + '　（席を外すときの指示）' + text : text;
    await startBack(live.who, t, true);
  }
  /* 話した・書いた言葉を受ける。アゴラの話なら true（「秘書と話す」はそのまま続けない） */
  async function route(text, recent){
    var c = parse(text, !!live);
    if(waitTopic && !(c && (c.act === 'close' || c.act === 'records'))){ await startBack(waitTopic, text); return true; }
    if(c){
      if(c.act === 'records'){ O.open(); var w = todo().n; if(w.length === 1) showRec(w[0].id); else showList(); }
      else if(c.act === 'close') close();
      else if(c.act === 'sum') await summarize();
      else if(c.act === 'obs'){ var k = c.who[0]; if(live.who.indexOf(k) >= 0 && live.who.length <= least()) O.status(few()); else { live.who = live.who.filter(function(x){ return x !== k; }); live.obs = k; save(live); bar(); O.status(nm(k) + 'は聞くだけの席に着きました。'); } }
      else if(c.act === 'back') await startBack(c.who.length ? c.who : (live && live.who.length > 1 ? live.who : ORDER), c.topic, !!live);
      else {
        var isNew = !live;
        await join(c.who.length ? c.who : (live ? live.who : [O.cur()]), '');
        if(isNew && recent && recent.length){ live.log.push({ k: 'me', t: BEFORE + recent.slice(-3).join('／'), at: Date.now() }); save(live); }
        if(c.topic) await (live.away ? sendAway(text) : discuss(text, live.who));
      }
      return true;
    }
    if(!live){ if($('agLog').getAttribute('data-view')) close(); return false; }   /* 途中や記録を見ているだけのときに話しかけたら、「秘書と話す」へ戻って答える（会議は裏で続く） */
    if(live.away){ await sendAway(text); return true; }
    /* 頭で名前を呼んだら、その人だけが答える（席にいなければ加わる）。呼ばなければ席の全員が順に答える */
    var tn = T.takeName(text);
    if(tn.who){ if(live.who.indexOf(tn.who) < 0) await join([tn.who], ''); if(tn.text) await discuss(text, [tn.who]); }
    else await discuss(text, live.who);
    return true;
  }
  global.TriAgora = { mount: mount, route: route, parse: parse, active: function(){ return !!live; }, hush: hush, all: all, load: load, usable: usable, version: '1.10' };
})(typeof window !== 'undefined' ? window : this);
