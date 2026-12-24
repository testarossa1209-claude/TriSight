/* ============================================================
   TriAIPick.js — トライサイト本体のAIの組み合わせ（2026-09-29／2026-10-01 改2）
   ------------------------------------------------------------
   ・3人のカードの上に役割の看板（理論AI・検証AI・評価AI）を出し、名前の下に、使っているAIを表示する。
   ・標準版は、通常の構成（理論＝OpenAI標準・検証＝Claude標準・評価＝OpenAI標準）で固定。
   ・プロバージョンは、契約のときにお客様と決めたAIの組み合わせで出荷する（2026-09-29・宏史さんの決定）。
     2026-10-01 改1：選択窓オプションを付けたコード（組み合わせの記録に win: true）だけ、3人の下に選択窓を出し、
     お客様が使い勝手や能力に合わせて変えられる。選んだ内容はその端末にコードごとに残す。「契約時組合せに戻す」で戻る。
     オプションの無いプロのコードは、今までどおり画面では変えられない。
   ・流れの図（2026-10-01 改2・標準版も含むすべてのコード）：見出し「出口を解決するプロセス構造」を付け、枠を明確に、
     矢印を見えるように、6つを1行に並べる（宏史さんの指示）。
   ・プロのコードでは表紙をプロの形にする（2026-10-01 確定）：表題の横に「Pro」、
     開始ボタンの下に「プロ：契約時組合せに戻す（オプション付きのみ）・自動発掘・トライゲイト」。組み合わせは当社のリレー（api/gemini の plan）が認証コードごとに答える。
     契約の組み合わせが登録されていないプロのコードは、通常の構成を各社の最上位モデルにしたもの（2026-09-26の決定）。
   ・2026-12-24（宏史さんの決定）：販売は標準（基本構成）を基準にする。もっと高度な組み合わせは、お客様から依頼をもらって当社で設定する。
     ①3人のカードの下に「AIの組み合わせの変更を依頼する」を出す（依頼だけでは変わらない）。
     ②選択窓は当社の管理PCだけ。お客様には付けない（中継の plan が、管理PCにだけ win を返す）。
     ③組み合わせの登録が無いプロのコードは、最上位ではなく標準で動かす。
   ・組み合わせは、本体の「使うAIの表」（TS_MODELS）へそのまま入れる。呼び出しは、その会社の口へ自動で振り分ける。
   ・本体（TriSight_v5.html）とAI連携オプション（TriSight_v5_auto.html）の両方が、このファイルを読み込む。
   ・選択肢の名前は、各社の公式のモデル一覧で確かめたもの（確認日 CHECKED）。定期更新はここだけを書き換える。
   ============================================================ */
(function(){
  'use strict';
  var RELAY = 'https://trisight-relay.vercel.app/api/';
  var CHECKED = '2026-09-29';
  var ROLES = ['azusa', 'nagisa', 'tsukasa'];
  var SIGN = { azusa: '理論AI', nagisa: '検証AI', tsukasa: '評価AI' };
  var CHOICES = [
    { id: 'openai-std', vendor: 'openai',    maker: 'OpenAI', grade: '標準',   primary: 'gpt-6-sol',              fallback: 'gpt-6-sol' },
    { id: 'openai-top', vendor: 'openai',    maker: 'OpenAI', grade: '最上位', primary: 'gpt-6-astra',            fallback: 'gpt-6-sol' },
    { id: 'claude-std', vendor: 'anthropic', maker: 'Claude', grade: '標準',   primary: 'claude-sonnet-5',        fallback: 'claude-sonnet-4-6' },
    { id: 'claude-top', vendor: 'anthropic', maker: 'Claude', grade: '最上位', primary: 'claude-fable-5-1',       fallback: 'claude-opus-5-5' },
    { id: 'gemini-std', vendor: 'google',    maker: 'Gemini', grade: '標準',   primary: 'gemini-3.5-flash',       fallback: 'gemini-3.1-flash-lite' },
    { id: 'gemini-top', vendor: 'google',    maker: 'Gemini', grade: '最上位', primary: 'gemini-3.1-pro-preview', fallback: 'gemini-3.5-flash' }
  ];
  var STD = { azusa: 'openai-std', nagisa: 'claude-std', tsukasa: 'openai-std' };
  var isPro = false, contracted = null, optWin = false;
  function ownKey(){ return 'trisight_pro_picks:' + code(); }
  function valid(p){ return p && ROLES.every(function(r){ return !!byId(p[r]); }); }
  function loadOwn(){ try{ var j = JSON.parse(localStorage.getItem(ownKey()) || 'null'); return valid(j) ? j : null; }catch(_){ return null; } }
  function saveOwn(p){ try{ if(p) localStorage.setItem(ownKey(), JSON.stringify(p)); else localStorage.removeItem(ownKey()); }catch(_){} }

  function byId(id){ for(var i = 0; i < CHOICES.length; i++){ if(CHOICES[i].id === id) return CHOICES[i]; } return null; }
  function code(){ try{ return localStorage.getItem('trisight_access_code') || ''; }catch(_){ return ''; } }
  function label(c){ return c.maker + '（' + c.grade + '）' + c.primary; }

  /* 選んだ内容を「使うAIの表」へ入れる */
  function apply(picks){
    if(typeof TS_MODELS === 'undefined') return;
    ROLES.forEach(function(r){
      var c = byId(picks[r]) || byId(STD[r]);
      TS_MODELS[r] = { vendor: c.vendor, primary: c.primary, fallback: c.fallback };
    });
    TS_MODELS.checked = CHECKED;
    try{ if(typeof tsModelLine === 'function') tsModelLine(); }catch(_){}
  }
  function current(){ if(!isPro) return STD; var base = contracted || STD; return optWin ? (loadOwn() || base) : base; }

  /* ---- 画面：看板と選択窓 ---- */
  function injectStyle(){
    if(document.getElementById('tsAiPickStyle')) return;
    var s = document.createElement('style'); s.id = 'tsAiPickStyle';
    s.textContent =
      '.ai-sign{display:inline-block;margin:0 auto 10px;padding:3px 14px;border:1px solid var(--border-gold,#c9a84c);border-radius:4px;'
      + 'color:var(--gold,#c9a84c);font-size:0.8rem;font-weight:700;letter-spacing:0.12em}'
      + '.ai-pick{margin:4px 0 10px}'
      + '.ai-pick .ai-model{display:inline-block;font-size:0.78rem;padding:4px 10px;border-radius:4px;'
      + 'background:var(--bg3,#1b2a3d);color:var(--text,#f5f0e8);border:1px solid var(--border-gold,#c9a84c)}'
      + '.ai-pick-note{font-size:0.68rem;color:var(--text-dim,#9aa4b2);margin-top:4px}'
      + '.ai-pick select{font-family:inherit;font-size:0.8rem;padding:5px 8px;border-radius:4px;max-width:100%;'
      + 'background:var(--bg3,#12122a);color:var(--text,#e8e0d0);border:1px solid var(--border-gold,#c9a84c44);cursor:pointer}'
      + '.ts-pro-tag{font-size:1rem;margin-left:10px;padding:1px 10px;border:1px solid var(--gold,#c9a84c);border-radius:4px;letter-spacing:0.12em;vertical-align:middle;font-family:\'Zen Kaku Gothic New\',sans-serif}'
      + '.ts-flowbox{background:var(--bg2,#0d0d1e);border:1px solid var(--border,#2a2a3e);border-radius:12px;padding:18px 16px 22px;margin-bottom:40px}'
      + '.ts-flow-title{text-align:center;font-size:0.85rem;color:var(--gold-light,#e0be6a);letter-spacing:0.12em;margin:0 0 14px;font-family:\'Zen Kaku Gothic New\',sans-serif}'
      + '.ts-flowbox .flow-diagram{background:none;border:0;padding:0;margin:0;gap:4px;flex-wrap:nowrap;overflow-x:auto}'
      + '.ts-flowbox .flow-node{background:#1a1a36;border:1.5px solid var(--gold,#c9a84c);color:var(--gold-light,#e0be6a);padding:7px 9px;font-size:0.78rem;flex:none}'
      + '.ts-flowbox .flow-arrow{color:var(--gold,#c9a84c);font-size:1.05rem;padding:0 1px;flex:none}'
      + '#tsAskPicks{text-align:center;margin:14px 0 26px}#tsAskPicks button{font:inherit;font-size:0.85rem;padding:8px 20px;border-radius:999px;border:1px solid var(--gold,#c9a84c);background:transparent;color:var(--gold-light,#e0be6a);cursor:pointer}'
      + '#tsAskBox{position:fixed;inset:0;z-index:100001;background:rgba(5,8,20,.7);display:flex;align-items:center;justify-content:center;padding:14px}#tsAskBox form{background:#fff;color:#1f2328;border-radius:14px;width:min(560px,100%);max-height:92vh;overflow:auto;padding:20px 22px;font-family:\'Zen Kaku Gothic New\',sans-serif;font-size:15px;line-height:1.7;box-sizing:border-box}'
      + '#tsAskBox h3{margin:0 0 8px;font-size:19px;color:#0f1d3a}#tsAskBox p{margin:0 0 10px}#tsAskBox fieldset{border:1px solid #d9dce4;border-radius:8px;margin:0 0 10px;padding:8px 12px}#tsAskBox fieldset label{display:block}#tsAskBox .f{display:block;margin:0 0 10px;font-weight:700}'
      + '#tsAskBox .f input,#tsAskBox textarea{display:block;width:100%;box-sizing:border-box;font:inherit;font-weight:400;padding:8px 10px;border:1px solid #afb8c1;border-radius:8px;background:#fff;color:#1f2328;margin-top:3px;min-height:0}#tsAskBox .n{font-size:13.5px;background:#fff8e1;border-radius:8px;padding:8px 12px}#tsAskBox .m{min-height:1.6em;color:#b42318}'
      + '#tsAskBox .r{display:flex;justify-content:flex-end;gap:10px}#tsAskBox .r button{font:inherit;padding:8px 20px;border-radius:999px;border:1px solid #0f1d3a;background:#0f1d3a;color:#fff;cursor:pointer}#tsAskBox .r .x{background:#fff;color:#0f1d3a}#tsAskBox button:disabled{opacity:.5}@media print{#tsAskPicks,#tsAskBox{display:none}}'
      + '.ts-pro-links a{cursor:pointer}';
    document.head.appendChild(s);
  }
  function render(){
    var cards = document.querySelectorAll('#launcher .trinity .ai-card');
    if(cards.length < 3) return;
    injectStyle();
    var picks = current();
    ROLES.forEach(function(r, i){
      var card = cards[i];
      if(!card.querySelector('.ai-sign')){
        var sign = document.createElement('div'); sign.className = 'ai-sign'; sign.textContent = SIGN[r];
        card.insertBefore(sign, card.firstChild);
        var role = card.querySelector('.ai-role'); if(role) role.style.display = 'none';   /* 看板と同じ文言なので二重に出さない */
      }
      var box = card.querySelector('.ai-pick');
      if(!box){
        box = document.createElement('div'); box.className = 'ai-pick';
        var nameEl = card.querySelector('.ai-name');
        if(nameEl && nameEl.nextSibling) card.insertBefore(box, nameEl.nextSibling); else card.appendChild(box);
      }
      var c = byId(picks[r]) || byId(STD[r]);
      if(optWin){                          /* 選択窓オプション付きのプロ：3人それぞれ選べる */
        var sel = document.createElement('select'); sel.setAttribute('data-role', r); sel.setAttribute('aria-label', SIGN[r] + 'に使うAI');
        CHOICES.forEach(function(ch){ var o = document.createElement('option'); o.value = ch.id; o.textContent = label(ch); if(ch.id === c.id) o.selected = true; sel.appendChild(o); });
        sel.onchange = function(){ var p = current(); var q = { azusa: p.azusa, nagisa: p.nagisa, tsukasa: p.tsukasa }; q[sel.getAttribute('data-role')] = sel.value; saveOwn(q); apply(current()); render(); };
        box.innerHTML = ''; box.appendChild(sel);
        return;
      }
      var tag = document.createElement('span'); tag.className = 'ai-model'; tag.setAttribute('data-role', r);
      tag.textContent = label(c);
      box.innerHTML = ''; box.appendChild(tag);
      if(r === 'nagisa'){
        var note = document.createElement('div'); note.className = 'ai-pick-note';
        note.textContent = isPro ? 'ご契約で決めたAIの組み合わせです'
                                 : '標準の構成です';
        box.appendChild(note);
      }
    });
    renderAsk();
    renderFlow();
    renderProCover();
  }

  /* ---- AIの組み合わせの変更を依頼する（2026-12-24）。管理PC（選択窓のある端末）には出さない ---- */
  function renderAsk(){
    var tri = document.querySelector('#launcher .trinity'), b = document.getElementById('tsAskPicks'); if(!tri) return;
    if(optWin || !code()){ if(b) b.remove(); return; }
    if(b) return;
    b = document.createElement('div'); b.id = 'tsAskPicks'; b.innerHTML = '<button type="button">AIの組み合わせの変更を依頼する</button>';
    tri.parentNode.insertBefore(b, tri.nextSibling); b.firstChild.addEventListener('click', openAsk);
  }
  function openAsk(){
    if(document.getElementById('tsAskBox')) return;
    var w = document.createElement('div'); w.id = 'tsAskBox'; w.setAttribute('role', 'dialog'); w.setAttribute('aria-modal', 'true'); w.setAttribute('aria-label', 'AIの組み合わせの変更を依頼する');
    var p = current(); function nm(r){ var c = byId(p[r]) || byId(STD[r]); return SIGN[r] + '：' + c.maker + '（' + c.grade + '）'; }
    w.innerHTML = '<form><h3>AIの組み合わせの変更を依頼する</h3>'
      + '<p>今の組み合わせ<br><b>' + ROLES.map(nm).join('　') + '</b></p>'
      + '<fieldset><legend>ご希望</legend><label><input type="radio" name="w" value="high" checked> もっと高度な検討をさせたい</label><label><input type="radio" name="w" value="std"> 標準に戻したい</label><label><input type="radio" name="w" value="ask"> どれがよいか相談したい</label></fieldset>'
      + '<label class="f">どんなことに使いたいですか（任意）<textarea name="why" rows="3" maxlength="500" placeholder="例：複数の部署にまたがる改善計画を、深く検討したい"></textarea></label>'
      + '<label class="f">お名前<input name="name" maxlength="40" autocomplete="name"></label><label class="f">ご連絡先（電話またはメール）<input name="contact" maxlength="80"></label>'
      + '<p class="n">高度なAIは1回あたりの利用料が高く、トークンパックが早く減ります。金額と組み合わせは、当社からご連絡してご案内します。<b>この依頼だけでは、組み合わせも料金も変わりません。</b></p>'
      + '<div class="m" role="status"></div><div class="r"><button type="button" class="x">やめる</button><button type="submit">依頼を送る</button></div></form>';
    document.body.appendChild(w); var f = w.querySelector('form'), m = w.querySelector('.m'), last = document.activeElement;
    function shut(){ w.remove(); try{ last.focus(); }catch(_){} }
    w.querySelector('.x').addEventListener('click', shut); w.addEventListener('keydown', function(e){ if(e.key === 'Escape') shut(); });
    f.addEventListener('submit', async function(e){
      e.preventDefault(); var g = function(n){ return f.elements[n].value.trim(); };
      if(!g('name') || !g('contact')){ m.textContent = 'お名前とご連絡先を入れてください。'; return; }
      var s = f.querySelector('[type=submit]'); s.disabled = true; m.textContent = '送っています…';
      try{
        var r = await fetch(RELAY + 'gemini', { method: 'POST', headers: { 'Content-Type': 'application/json', 'x-trisight-code': code() }, body: JSON.stringify({ op: 'requestPicks', want: f.elements.w.value, why: g('why'), name: g('name'), contact: g('contact') }) });
        var j = await r.json().catch(function(){ return null; });
        if(!r.ok || !j || !j.ok) throw new Error((j && j.error) || ('受け付けられませんでした（' + r.status + '）'));
        f.innerHTML = '<h3>依頼を受け付けました</h3><p>当社からご連絡します。それまでは、今の組み合わせのままお使いいただけます。</p><div class="r"><button type="button">閉じる</button></div>'; var c = f.querySelector('button'); c.addEventListener('click', shut); c.focus();
      }catch(err){ s.disabled = false; m.textContent = '送れませんでした：' + err.message; }
    });
    f.elements.name.focus();
  }

  /* ---- プロの表紙（2026-10-01 確定）：プロのコードのときだけ ---- */
  /* ---- 流れの図（2026-10-01 改2）：標準版も含むすべてのコード ---- */
  function renderFlow(){
    var fd = document.querySelector('#launcher .flow-diagram');
    if(fd && !fd.parentNode.classList.contains('ts-flowbox')){
      var box = document.createElement('div'); box.className = 'ts-flowbox';
      var h = document.createElement('div'); h.className = 'ts-flow-title'; h.textContent = '出口を解決するプロセス構造';
      fd.parentNode.insertBefore(box, fd); box.appendChild(h); box.appendChild(fd);
    }
  }
  function renderProCover(){
    if(!isPro) return;
    var t = document.querySelector('#launcher .launcher-title');
    if(t && !t.querySelector('.ts-pro-tag')){ var g = document.createElement('span'); g.className = 'ts-pro-tag'; g.textContent = 'Pro'; t.appendChild(g); }
    var sl = document.querySelector('#launcher .sheet-links');
    if(!sl) return;
    var row = document.getElementById('tsProLinks');
    if(!row){ row = document.createElement('div'); row.id = 'tsProLinks'; row.className = 'sheet-links ts-pro-links'; sl.parentNode.insertBefore(row, sl.nextSibling); }
    row.innerHTML = 'プロ：'
      + (optWin ? '<a role="button" id="tsBackContract">契約時組合せに戻す</a>' : '')
      + '<a href="TriNight.html" target="_blank" rel="noopener">自動発掘</a>'
      + '<a href="TriGate.html" target="_blank" rel="noopener">トライゲイト</a>';
    var b = document.getElementById('tsBackContract');
    if(b) b.onclick = function(e){ e.preventDefault(); saveOwn(null); apply(current()); render();
      var x = document.getElementById('tsBackContract'); if(!x) return; x.textContent = '契約時組合せに戻しました';
      setTimeout(function(){ var y = document.getElementById('tsBackContract'); if(y) y.textContent = '契約時組合せに戻す'; }, 2000); };
  }

  /* ---- 呼び出しの振り分け：選んだ会社の口へ送る ---- */
  /* 表が見えないときは、呼ばれた口をそのまま使う（勝手に別の会社へ寄せない） */
  function vendorOf(role, dflt){ return (typeof TS_MODELS !== 'undefined' && TS_MODELS[role] && TS_MODELS[role].vendor) || dflt; }
  function splitForAnthropic(messages){
    var sys = [], usr = [];
    (messages || []).forEach(function(m){ (m && m.role === 'system' ? sys : usr).push(String((m && m.content) || '')); });
    return { system: sys.join('\n\n'), user: usr.join('\n\n') };
  }
  async function callGemini(role, messages, errLabel, temperature){
    var cfg = TS_MODELS[role];
    var tries = [cfg.primary, cfg.fallback].filter(function(m, i, a){ return m && a.indexOf(m) === i; });
    var lastErr = null;
    for(var i = 0; i < tries.length; i++){
      var model = tries[i];
      var body = { model: model, messages: messages, max_tokens: 16000 };
      if(typeof temperature === 'number') body.temperature = temperature;
      var r = await fetch(RELAY + 'gemini', { method: 'POST',
        headers: { 'Content-Type': 'application/json', 'x-trisight-code': code() }, body: JSON.stringify(body) });
      if(r.status === 401){ if(typeof tsAuthFail === 'function') tsAuthFail(401); throw new Error((errLabel || '') + '認証コードが合いません'); }
      if(r.ok){
        var t = '';
        try{ var j = await r.json(); t = (j.choices && j.choices[0] && j.choices[0].message && j.choices[0].message.content) || ''; }catch(_){ t = ''; }
        if(t && String(t).trim()){
          window.TS_AI_USED = window.TS_AI_USED || {};
          window.TS_AI_USED[role] = { model: model, fellBack: i > 0 };
          try{ if(typeof tsModelLine === 'function') tsModelLine(); }catch(_){}
          return t;
        }
        lastErr = new Error((errLabel || '') + '空の答えが返りました（' + model + '）');
      }else{
        var e = null; try{ e = await r.json(); }catch(_){}
        lastErr = new Error((errLabel || '') + ((e && e.error && (e.error.message || e.error)) || r.status) + '（' + model + '）');
      }
    }
    throw lastErr;
  }
  function wrap(){
    if(typeof window.tsCallOpenAI !== 'function' || typeof window.tsCallAnthropic !== 'function' || window.__tsAiPickWrapped) return;
    window.__tsAiPickWrapped = true;
    var _openai = window.tsCallOpenAI, _anthropic = window.tsCallAnthropic;
    window.tsCallOpenAI = async function(role, messages, errLabel){
      var v = vendorOf(role, 'openai');
      if(v === 'anthropic'){ var x = splitForAnthropic(messages); return _anthropic(role, x.system, x.user); }
      if(v === 'google') return callGemini(role, messages, errLabel);
      return _openai(role, messages, errLabel);
    };
    window.tsCallAnthropic = async function(role, system, user, temperature){
      var v = vendorOf(role, 'anthropic');
      var msgs = [{ role: 'system', content: String(system || '') }, { role: 'user', content: String(user || '') }];
      if(v === 'openai') return _openai(role, msgs, '');
      if(v === 'google') return callGemini(role, msgs, '', temperature);
      return _anthropic(role, system, user, temperature);
    };
  }

  /* ---- プロかどうかを、当社のリレーに聞く（聞けなければ標準版として扱う） ---- */
  async function askPlan(){
    var c = code(); if(!c) return { pro: false, picks: null };
    try{
      var r = await fetch(RELAY + 'gemini', { method: 'POST',
        headers: { 'Content-Type': 'application/json', 'x-trisight-code': c }, body: JSON.stringify({ op: 'plan' }) });
      if(!r.ok) return { pro: false, picks: null };
      var j = await r.json();
      return { pro: !!(j && j.pro), picks: (j && j.picks) || null };
    }catch(_){ return { pro: false, picks: null }; }
  }

  async function start(){
    wrap();
    apply(STD); render();                 /* まず標準で描き、答えが来たら描き直す */
    var plan = await askPlan();
    isPro = plan.pro;
    contracted = null;
    if(plan.picks){ var ok = ROLES.every(function(r){ return !!byId(plan.picks[r]); }); if(ok) contracted = { azusa: plan.picks.azusa, nagisa: plan.picks.nagisa, tsukasa: plan.picks.tsukasa }; }
    optWin = !!(isPro && contracted && plan.picks.win === true);
    apply(current()); render();
  }
  window.tsAiPick = { choices: CHOICES, std: STD, checked: CHECKED, isPro: function(){ return isPro; } };
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
