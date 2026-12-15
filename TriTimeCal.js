/*! ===========================================================================
 *  TriTimeCal.js — トライタイムの予定表の共通の部品（2026-12-14 新設）
 *  ---------------------------------------------------------------------------
 *  宏史さんの指示（2026-12-14）「予定表が、どのシステムでもトライタイムを利用して開ける・利用できるようにする」
 *  ・月のカレンダーの描き方と、予定の集め方を、この1つにまとめる。
 *    使う画面：受給計画書（TriPlan.html）の「いつまでに何をするか（カレンダー）」のページ、
 *              トライタイムの予定表だけを出す画面（TriTimeCal.html）、
 *              トライタイムの野木画面「野木の予定（1か月）」の助成金・補助金の工程の札（札の色と【御社】【当社】【締切】の文字）。
 *  ・札の分け方：【御社】御社にお願いする作業（橙）／【当社】当社が行う作業（青）／【締切】申請締切（赤）。
 *  ・予定の集め方（collect）：集める先は今ある置き場だけ。受け渡し箱 tritask_inbox のカードのうち、決裁の印 tg_kessai が go のもの。
 *    工程はカードの tt_steps（トライゲイトで公募要領を読み取った工程があれば、それに入れ替わっている）、締切はカードの deadlines。
 *    入金の見込みは載せない。会社名（company_name）とシステム（source_product・source_detail）で絞れる。
 *  ・クライアント（エンドユーザー）が見るためのもの。トライタイムの内部の記録（josei の tgStep〔済・届いていない〕・tgMail〔送った〕・
 *    tgCo〔宛先〕、あずさの下書き、背中押しの予定）は読まない。野木画面の済の印などは、野木画面の側で足す。
 * ========================================================================== */
(function () {
  'use strict';
  if (window.TriTimeCal) return;
  var KIND = { '御社': 'on', '当社': 'us', '締切': 'dl' };

  function esc(t) { return String(t == null ? '' : t).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function lj(k, d) { try { var v = JSON.parse(localStorage.getItem(k) || 'null'); return v == null ? d : v; } catch (e) { return d; } }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function ymd(d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  /* 締切の日付の読み方は、受給計画書・トライタイムと同じ（「2027-03-31」「2027年3月31日」「令和9年3月31日」）。日まで無いものは読まない */
  function day(s) {
    var t = String(s || '').replace(/[０-９]/g, function (c) { return String.fromCharCode(c.charCodeAt(0) - 0xFEE0); }), m, y, mo, d;
    if ((m = t.match(/(20\d{2})\s*[-\/年.]\s*(\d{1,2})\s*[-\/月.]\s*(\d{1,2})/))) { y = +m[1]; mo = +m[2]; d = +m[3]; }
    else if ((m = t.match(/令和\s*(元|\d{1,2})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日/))) { y = 2018 + (m[1] === '元' ? 1 : +m[1]); mo = +m[2]; d = +m[3]; }
    else return '';
    if (!(mo >= 1 && mo <= 12 && d >= 1 && d <= 31)) return '';
    return y + '-' + pad(mo) + '-' + pad(d);
  }

  /* 2026-12-15-07：カードの締切を種類ごとに（トライゲイトが作業ごとの日数を見積った制度だけ。tg_nissu.dls＝段が向かう締切の名前と日付）。
     見積りの無いカード・締切が1つだけのカードは空の配列 */
  function deadlinesOf(c) {
    var a = c && c.tg_nissu && Array.isArray(c.tg_nissu.dls) ? c.tg_nissu.dls : [];
    return a.filter(function (x) { return x && x.label && /^\d{4}-\d{2}-\d{2}$/.test(String(x.date || '')); }).map(function (x) { return { label: String(x.label), date: x.date, est: !!(c.tg_nissu.est) }; });
  }
  /* 2026-12-15-07：札に出す短い制度名（予定表の画面）。最初の「」の中、無ければ先頭から全角15字＋…。全文は予定表の上の箇条書きに出す */
  function shortName(nm) {
    nm = String(nm || ''); var m = nm.match(/「([^」]+)」/);
    if (m) return m[1];
    return nm.length > 15 ? nm.slice(0, 15) + '…' : nm;
  }
  /* 2026-12-15-07：お休みの日（土日・祝日・年末年始12月29日〜1月3日）。祝日の決め方は、トライタイム（TriTime.html の jpHolidays）の決め方をそのまま写したもの。
     戻り：お休みの名前（土曜・日曜・年末年始・祝日の名前）、平日なら空 */
  var HOL = {};
  function holidays(y) {
    if (HOL[y]) return HOL[y];
    var h = {}, put = function (m, d, n) { h[y + '-' + pad(m) + '-' + pad(d)] = n; };
    var nthMon = function (m, n) { var d = new Date(y, m - 1, 1), first = (8 - d.getDay()) % 7 + 1; return first + (n - 1) * 7; };
    var pd = function (k) { return new Date(+k.slice(0, 4), +k.slice(5, 7) - 1, +k.slice(8, 10)); };
    var add = function (d, n) { var x = new Date(d.getTime()); x.setDate(x.getDate() + n); return x; };
    put(1, 1, '元日'); put(1, nthMon(1, 2), '成人の日'); put(2, 11, '建国記念の日'); put(2, 23, '天皇誕生日');
    put(3, Math.floor(20.8431 + 0.242194 * (y - 1980) - Math.floor((y - 1980) / 4)), '春分の日');
    put(4, 29, '昭和の日'); put(5, 3, '憲法記念日'); put(5, 4, 'みどりの日'); put(5, 5, 'こどもの日');
    put(7, nthMon(7, 3), '海の日'); put(8, 11, '山の日'); put(9, nthMon(9, 3), '敬老の日');
    put(9, Math.floor(23.2488 + 0.242194 * (y - 1980) - Math.floor((y - 1980) / 4)), '秋分の日');
    put(10, nthMon(10, 2), 'スポーツの日'); put(11, 3, '文化の日'); put(11, 23, '勤労感謝の日');
    Object.keys(h).sort().forEach(function (k) {   /* 振替休日 */
      if (pd(k).getDay() !== 0) return;
      var d = add(pd(k), 1); while (h[ymd(d)]) d = add(d, 1); h[ymd(d)] = '休日（振替休日）';
    });
    for (var m = 1; m <= 12; m++) for (var d = 2; d <= 30; d++) {   /* 国民の休日 */
      var k = y + '-' + pad(m) + '-' + pad(d), dt = pd(k); if (dt.getMonth() !== m - 1 || h[k] || dt.getDay() === 0) continue;
      var p = h[ymd(add(dt, -1))], q = h[ymd(add(dt, 1))];
      if (p && q && p.indexOf('振替') < 0 && q.indexOf('振替') < 0) h[k] = '休日（国民の休日）';
    }
    return (HOL[y] = h);
  }
  function offDay(s) {
    s = String(s || ''); if (!/^\d{4}-\d{2}-\d{2}$/.test(s)) return '';
    var dt = new Date(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10)), md = s.slice(5);
    if (md >= '12-29' || md <= '01-03') return '年末年始';
    var w = dt.getDay(); if (w === 0) return '日曜'; if (w === 6) return '土曜';
    return holidays(dt.getFullYear())[s] || '';
  }

  /* カードの並びから予定を作る。予定＝{ d:日付, k:on/us/dl, w:御社/当社/締切, nm:制度名, t:やること, co:会社名 }
     カードの est が true（受給計画書の来期の候補）か、工程がすべて見込みなら、締切にも（見込み）を付ける */
  function fromCards(cards) {
    var out = [];
    (cards || []).forEach(function (c) {
      if (!c) return;
      var nm = String(c.program_name || ''), co = String(c.company_name || ''), sts = Array.isArray(c.tt_steps) ? c.tt_steps : [], dg = {};
      /* 2026-12-15（宏史さんの指摘「同じ日にばかみたいに予定がずーっと入っている」）：公募要領から読み取った必要書類（kind が doc の工程）は、
         同じカード・同じ日・同じ【御社】【当社】のものを札1枚「必要書類をそろえる（○点）」にまとめる。1点だけの日はその書類の名前のまま。
         書類1点ごとの一覧は獲得スケジュール・トライタスクで見る。御社・当社の作業（doc 以外）はこれまでどおり1つずつ。
         トライタイムの野木画面（工程を1つずつ済にする札）はこの集め方を使っていないので、1つずつのまま */
      sts.forEach(function (st) {
        if (!st || !/^\d{4}-\d{2}-\d{2}$/.test(String(st.due || ''))) return;
        /* 2026-12-15-07（トライゲイト 2026-12-15-07）：今日から最短の日数で詰めた工程（st.tight）は「（最短で組んでいます）」を添える */
        var w = st.who === '御社' ? '御社' : '当社', x = { d: st.due, k: KIND[w], w: w, nm: nm, co: co, t: String(st.title || '') + (st.tight ? '（最短で組んでいます）' : '') + (st.short ? '（標準より短い期間で組んでいます）' : '') + (st.est ? '（見込み）' : '') };   /* 2026-12-15-07：st.short＝事前準備を標準より短い期間で組んだもの（トライゲイト 2026-12-15-12） */
        if (st.kind === 'doc') {
          var g = dg[st.due + '|' + w];
          if (g) { g.n++; g.est = g.est || !!st.est; g.x.t = '必要書類をそろえる（' + g.n + '点）' + (g.est ? '（見込み）' : ''); return; }
          dg[st.due + '|' + w] = { n: 1, est: !!st.est, x: x };
        }
        out.push(x);
      });
      var dl = '';
      (Array.isArray(c.deadlines) ? c.deadlines : []).forEach(function (x) { var r = day(x); if (r && (!dl || r < dl)) dl = r; });
      var est = c.est === true || (sts.length > 0 && sts.every(function (st) { return st && st.est; }));
      /* 2026-12-15-07：作業ごとの日数を見積った制度で、段が向かう締切が2つ以上あるとき（参加申込の締切と交付申請の締切など）は、
         締切の種類の名前で札を1枚ずつ出す（deadlinesOf）。締切が1つの公募はこれまでどおり「申請締切」の1枚 */
      var ds = deadlinesOf(c);
      if (ds.length >= 2) ds.forEach(function (x) { out.push({ d: x.date, k: 'dl', w: '締切', nm: nm, co: co, t: x.label + (x.est ? '（見込み）' : '') }); });
      else if (dl) out.push({ d: dl, k: 'dl', w: '締切', nm: nm, co: co, t: '申請締切' + (est ? '（見込み）' : '') });
    });
    out.sort(function (a, b) { return a.d < b.d ? -1 : a.d > b.d ? 1 : 0; });
    return out;
  }
  /* 決裁の印が go のカード（受け渡し箱）。opt.company：会社名が同じものだけ／opt.source：source_product・source_detail にその文字を含むものだけ */
  function cards(opt) {
    opt = opt || {};
    var inb = lj('tritask_inbox', []), ks = lj('tg_kessai', {}), co = String(opt.company || '').trim(), src = String(opt.source || '');
    if (!Array.isArray(inb)) inb = [];
    if (!ks || typeof ks !== 'object') ks = {};
    /* 2026-12-15-10（トライゲイト 2026-12-15-10）：取ると決まった印は、トライゲイトの獲得スケジュールと同じく、トライタイムの助成金タブの印（josei.tgKessai）と合わせて読む。
       予定表と獲得スケジュールで、載る制度が食い違わないようにする（端末の印 tg_kessai が後から勝つ） */
    var mg = lj('tritime_mgmt', []), jo = Array.isArray(mg) ? mg.filter(function (x) { return x && x.id === 'josei' && !x.del; })[0] : null;
    ks = Object.assign({}, (jo && jo.tgKessai) || {}, ks);
    return inb.filter(function (c) {
      if (!c || !c.id || ks[c.id] !== 'go') return false;
      if (co && String(c.company_name || '').trim() !== co) return false;
      if (src && (String(c.source_product || '') + ' ' + String(c.source_detail || '')).indexOf(src) < 0) return false;
      return true;
    });
  }
  function collect(opt) { return fromCards(cards(opt)); }
  /* 決裁の印が go のカードの会社名（会社を選ぶ欄に使う） */
  function companies() {
    var m = {};
    cards({}).forEach(function (c) { var n = String(c.company_name || '').trim(); if (n) m[n] = 1; });
    return Object.keys(m).sort();
  }
  function byDay(evs) { var m = {}; (evs || []).forEach(function (x) { (m[x.d] = m[x.d] || []).push(x); }); return m; }
  /* 予定のある最初の月から最後の月まで [{ y, m(0〜11) }] */
  function months(evs) {
    if (!evs || !evs.length) return [];
    var a = evs[0].d, b = evs[evs.length - 1].d, y = +a.slice(0, 4), m = +a.slice(5, 7) - 1, ey = +b.slice(0, 4), em = +b.slice(5, 7) - 1, out = [], g = 0;
    while ((y < ey || (y === ey && m <= em)) && g++ < 36) { out.push({ y: y, m: m }); m++; if (m > 11) { m = 0; y++; } }
    return out;
  }
  /* 札1枚。opt.tag（既定 span）・opt.cls（足す class）・opt.attrs（足す属性の文字）・opt.text（文字を差し替える）・opt.sub（2行目の小さい文字）・opt.done（済の印） */
  function chip(x, opt) {
    opt = opt || {}; css();
    var tag = opt.tag || 'span', k = x.k || KIND[x.w] || 'us';
    var tx = opt.text != null ? opt.text : '【' + (x.w || '') + '】' + (opt.short ? shortName(x.nm) : (x.nm || '')) + '：' + (x.t || '');
    return '<' + tag + (tag === 'button' ? ' type="button"' : '') + ' class="' + (opt.cls ? opt.cls + ' ' : '') + 'cc ttcC ' + k + (opt.done ? ' done' : '') + '"' + (opt.attrs ? ' ' + opt.attrs : '') + '>' +
      (opt.done ? '済　' : '') + esc(tx) + (opt.sub != null ? '<br><small>' + esc(opt.sub) + '</small>' : '') + '</' + tag + '>';
  }
  /* 札の色の見本（【御社】【当社】【締切】） */
  function legend() {
    css();
    return '<span class="ttcC on">【御社】御社にお願いする作業</span><span class="ttcC us">【当社】当社が行う作業</span><span class="ttcC dl">【締切】申請締切</span>';
  }
  /* 1か月のカレンダーの表（月曜はじまり）。map＝byDay の戻り。opt.short（2026-12-15-07）：札の制度名を短く（shortName）
     opt.fit：紙の1ページ（A4横）に収める描き方。日の枠の高さを週の数で決めて固定し、札は2つまで。
       3つ以上あるときは、5週までの月は2つ・6週の月は1つと「ほか○件」（受給計画書のカレンダーのページ）
     opt.fit が無いときは、札を全部出し、枠は中身に合わせて伸ばす（予定表の画面） */
  function month(y, m, map, opt) {
    opt = opt || {}; css();
    var WD = ['月', '火', '水', '木', '金', '土', '日'], lead = (new Date(y, m, 1).getDay() + 6) % 7, last = new Date(y, m + 1, 0).getDate(), cells = [], i;
    for (i = 0; i < lead; i++) cells.push(null);
    for (i = 1; i <= last; i++) cells.push(i);
    while (cells.length % 7) cells.push(null);
    var wk = cells.length / 7, st = opt.fit ? ' style="height:' + (wk >= 6 ? 19 : 22) + 'mm"' : '', today = ymd(new Date()), rows = '';
    for (i = 0; i < cells.length; i += 7) {
      rows += '<tr>' + cells.slice(i, i + 7).map(function (dn, j) {
        var wc = j === 5 ? 'sat' : j === 6 ? 'sun' : '';
        if (dn == null) return '<td class="out' + (wc ? ' ' + wc : '') + '"><div class="cb"' + st + '></div></td>';
        var key = ymd(new Date(y, m, dn)), L = ((map || {})[key] || []).slice().sort(function (a, b) { return (a.k === 'dl' ? 0 : 1) - (b.k === 'dl' ? 0 : 1); });
        var sh = !opt.fit ? L.length : L.length <= 2 ? L.length : (wk >= 6 ? 1 : 2);
        return '<td class="' + wc + (!opt.fit && key === today ? ' today' : '') + '" data-day="' + key + '"><div class="cb"' + st + '><div class="dn">' + dn + '</div>' +
          L.slice(0, sh).map(function (x) { return chip(x, { short: !!opt.short }); }).join('') + (L.length > sh ? '<div class="more">ほか' + (L.length - sh) + '件</div>' : '') + '</div></td>';
      }).join('') + '</tr>';
    }
    return '<table class="ttc cal' + (opt.fit ? '' : ' big') + '"><tr>' + WD.map(function (w, j) { return '<th' + (j === 5 ? ' class="sat"' : j === 6 ? ' class="sun"' : '') + '>' + w + '</th>'; }).join('') + '</tr>' + rows + '</table>';
  }
  /* 見た目（受給計画書のカレンダーのページの見た目をそのまま移したもの）。最初に使ったときに1度だけ入れる */
  function css() {
    if (document.getElementById('ttcCss')) return;
    var s = document.createElement('style'); s.id = 'ttcCss';
    s.textContent =
      'table.ttc{border-collapse:collapse;width:100%;table-layout:fixed;font-size:10px;color:#16213a}' +
      'table.ttc th,table.ttc td{border:1px solid #d7dce6;vertical-align:top;text-align:left}' +
      'table.ttc th{background:#eef1f6;font-weight:bold;text-align:center;padding:2px;font-size:10.5px}' +
      'table.ttc th.sun,table.ttc td.sun .dn{color:#b0203a}' +
      'table.ttc th.sat,table.ttc td.sat .dn{color:#2b5ea8}' +
      'table.ttc td{padding:1px 2px}' +
      'table.ttc .cb{overflow:hidden}' +
      'table.ttc td.out{background:#f7f8fb}' +
      'table.ttc .dn{font-size:10px;font-weight:bold;line-height:1.2}' +
      'table.ttc .cc{display:block;font-size:8.5px;line-height:1.25;border-radius:3px;padding:1px 3px;margin:1px 0;max-height:calc(2.5em + 2px);overflow:hidden}' +
      'table.ttc .more{font-size:8.5px;color:#5b6478}' +
      'table.ttc.big{font-size:13px}table.ttc.big th{font-size:13px;padding:4px}table.ttc.big td{padding:3px 4px}table.ttc.big .cb{min-height:64px}' +
      'table.ttc.big .dn{font-size:13px}table.ttc.big .cc{font-size:11.5px;line-height:1.35;max-height:none;padding:2px 5px;margin:2px 0}table.ttc.big td.today{background:#fffbe6}' +
      '.ttcC{border:1px solid}' +
      '.ttcC.on{background:#fff4e0;border-color:#e8c17a;color:#6b4500}' +
      '.ttcC.us{background:#e8f0fb;border-color:#a9c1e6;color:#1f3f73}' +
      '.ttcC.dl{background:#fdeef1;border-color:#e6a3b0;color:#8a1830;font-weight:bold}' +
      '.ttcC.done{opacity:.55;text-decoration:line-through}' +
      '.ttcKey .ttcC{display:inline-block;font-size:10.5px;border-radius:3px;padding:0 6px;margin-right:6px}';
    (document.head || document.documentElement).appendChild(s);
  }

  window.TriTimeCal = { deadlinesOf: deadlinesOf, shortName: shortName, offDay: offDay, collect: collect, cards: cards, fromCards: fromCards, companies: companies, byDay: byDay, months: months, month: month, chip: chip, legend: legend, css: css, day: day };
})();
