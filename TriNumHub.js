/*! ===========================================================================
 *  TriNumHub.js — 数字の保管庫（2026-12-13 新設・宏史さんの決定）
 *  ---------------------------------------------------------------------------
 *  宏史さんの決定（2026-12-13）：
 *   「数値解析ロボはすべてのトライサイトシステムで利用する数値情報を一元管理して、
 *     すべてのシステムが同じ情報数値において作成されているとするのが良い」
 *   「そこにＨ＆Ｎパトリオットを当てると、パトリオットは複数のシステムを見なくても
 *     数値情報だけはきっちりとチェックが簡単にできる」
 *  ・数字の窓口は数値解析ロボ1つ。各システムは数字を「受け取り口」（INBOX）に置き、ロボが保管庫に入れる。
 *  ・保管庫の記録には、出所（どのシステム・どの書類）と受け取った日時を必ず付ける。
 *  ・照合（check）はロボとH&Nパトリオットの両方が同じこの部品で行う（同じ決まりで見る）。
 *  ・同じブラウザの中だけで持つ（localStorage）。別の端末とは、ファイルで受け渡す。
 *
 *  受け取り口に置く形（どのシステムからでも同じ）：
 *    { app:'TriTime'|'TriGate'|…, kind:'numbers', company:'会社名（分かれば）', scope:'部署名など',
 *      title:'見出し', text:'本体のベース資料に入れる文章', items:[{metric:'指標名', month:'2026-11', value:数, live:真偽}] }
 *    トライタイムの売上資料（kind:'salesReport'）は、そのままの形で受け取れる（fromTriTime で読み替える）。
 * ========================================================================== */
(function () {
  'use strict';
  if (window.TriNumHub) return;
  var KEY = 'trisight_numhub_v1', INBOX = 'trisight_numhub_inbox', MAX = 60;

  function rd(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function wr(k, v) { localStorage.setItem(k, v); }
  function all() { try { var a = JSON.parse(rd(KEY) || '[]'); return Array.isArray(a) ? a : []; } catch (e) { return []; } }
  function save(a) { while (a.length > MAX) a.shift(); wr(KEY, JSON.stringify(a)); }
  function pad(n) { return ('0' + n).slice(-2); }
  function now() { var d = new Date(); return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()) + ' ' + pad(d.getHours()) + ':' + pad(d.getMinutes()); }
  /* 月の書き方をそろえる（2026-9 → 2026-09） */
  function month(s) { var m = String(s || '').match(/(\d{4})\s*[-\/年]\s*(\d{1,2})/); return m ? m[1] + '-' + pad(+m[2]) : String(s || ''); }

  /* 保管庫に入れる。会社名が分からない記録（トライタイム等）は、保管庫に入っている決算の数字の会社が1社だけならその会社とみなす（画面に出して直せる） */
  function add(rec) {
    var a = all();
    rec = Object.assign({}, rec);
    rec.id = 'n' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
    rec.at = now();
    rec.items = (rec.items || []).filter(function (x) { return x && x.metric && typeof x.value === 'number' && isFinite(x.value); })
      .map(function (x) { return { metric: String(x.metric), month: month(x.month), value: x.value, live: !!x.live }; });
    if (!rec.company) {
      var cs = {}; a.forEach(function (r) { if (r.kind === 'monthlyPL' && r.company) cs[r.company] = 1; });
      var ks = Object.keys(cs); if (ks.length === 1) { rec.company = ks[0]; rec.companyGuess = true; }
    }
    a.push(rec); save(a); return rec;
  }
  function setCompany(id, c) { var a = all(); a.forEach(function (r) { if (r.id === id) { r.company = String(c || '').trim(); r.companyGuess = false; } }); save(a); }
  function remove(id) { save(all().filter(function (r) { return r.id !== id; })); }
  function clear() { try { localStorage.removeItem(KEY); } catch (e) {} }

  /* 受け取り口（各システムが置く）。置いてから30分を過ぎたものは受け取らない（本体への受け渡しと同じ決まり） */
  function put(obj) { wr(INBOX, JSON.stringify({ at: Date.now(), data: obj })); }
  function take() {
    var v = rd(INBOX); if (!v) return null;
    try { localStorage.removeItem(INBOX); } catch (e) {}
    try { var o = JSON.parse(v); if (!o || !o.at || Date.now() - o.at > 30 * 60 * 1000) return null; return o.data || null; } catch (e) { return null; }
  }

  /* トライタイムの売上資料（画面の「数値解析ロボへ送る」・「数字を書き出す」のファイル）を、保管庫の形に読み替える。
     職員ごとの数字（名前）は保管庫に入れない。部署の月ごとの数字だけを入れる */
  function fromTriTime(d) {
    var items = [], ms = d.months || {};
    Object.keys(ms).sort().forEach(function (k) {
      var x = ms[k] || {}, m = month(x.month || k), live = !!x.live;
      var push = function (metric, v) { if (typeof v === 'number' && isFinite(v)) items.push({ metric: metric, month: m, value: v, live: live }); };
      if (x.goal) push('目標', x.goal);
      push('売上（モデル）', x.sModel); push('売上（予定）', x.sPlan); push('売上（見込み）', x.sFc);
      if (x.actDone > 0) push('売上（実績）', x.sAct);
    });
    return { app: 'TriTime', kind: 'deptSales', src: 'トライタイム（月次の売上資料）', company: d.company || '', scope: d.dept || '',
      title: (d.dept || '') + ' 月次の売上資料', text: d.text || '', hidden: !!d.hidden, made: d.made || '', items: items };
  }

  function yen(v) { return Math.round(v).toLocaleString('ja-JP') + '円'; }

  /* 照合。返すのは指摘の並び：{ level:'ng'|'warn', kind, msg }
     1 合計の不一致：月次推移の書類で、各月を足した額と「累計」の欄が合わない
     2 部署＞会社：部署の売上（実績）が、同じ会社・同じ月の会社全体の売上高を上回っている
     3 値の変化：同じ出所・同じ会社と部署・同じ指標・同じ月なのに、前に受け取った値と違う（保存前の計算は除く） */
  function check(recs) {
    recs = recs || all();
    var out = [];
    recs.forEach(function (r) {
      (r.sums || []).forEach(function (s) {
        if (s.total !== s.sum) out.push({ level: 'ng', kind: '合計の不一致', rid: r.id,
          msg: (r.company || r.scope || '') + '「' + s.metric + '」：各月を足すと ' + yen(s.sum) + '、書類の累計の欄は ' + yen(s.total) + '（差 ' + yen(s.total - s.sum) + '）。出所：' + (r.src || '') + '（' + r.at + ' 受け取り）' });
      });
    });
    var sales = {};
    recs.forEach(function (r) {
      if (r.kind !== 'monthlyPL' || !r.company) return;
      r.items.forEach(function (x) { if (x.metric === '売上高') sales[r.company + '|' + x.month] = { v: x.value, r: r }; });
    });
    recs.forEach(function (r) {
      if (r.kind !== 'deptSales' || !r.company) return;
      r.items.forEach(function (x) {
        if (x.metric !== '売上（実績）') return;
        var c = sales[r.company + '|' + x.month];
        if (c && x.value > c.v) out.push({ level: 'ng', kind: '部署＞会社', rid: r.id,
          msg: r.company + ' ' + x.month + '：' + (r.scope || '部署') + 'の売上（実績）' + yen(x.value) + ' が、会社全体の売上高 ' + yen(c.v) + ' を上回っています。出所：' + (r.src || '') + '（' + r.at + '）と ' + (c.r.src || '') + '（' + c.r.at + '）' });
      });
    });
    var seen = {};
    recs.forEach(function (r) {
      r.items.forEach(function (x) {
        if (x.live) return;
        var k = [r.app || '', r.company || '', r.scope || '', x.metric, x.month].join('|');
        var p = seen[k];
        if (p && p.v !== x.value) out.push({ level: 'warn', kind: '値の変化', rid: r.id,
          msg: [r.company, r.scope].filter(Boolean).join(' ') + '「' + x.metric + '」' + x.month + '：前に受け取った値 ' + yen(p.v) + '（' + p.at + '）と、後で受け取った値 ' + yen(x.value) + '（' + r.at + '）が違います。出所：' + (r.src || '') });
        seen[k] = { v: x.value, at: r.at };
      });
    });
    return out;
  }

  /* ===== 2026-12-14-01：保管庫の分け方（宏史さんの指摘「保管場所が分かり難い傾向にあります。もっと、明確に分類できるように」）=====
     会社 → 部署など → 出所 の3段に分け、同じ出所は最新の1件だけを表に出し、前の受け取りは畳む。
     照合の指摘は、その会社の段の中に出す。数値解析ロボとH&Nパトリオットは、この同じ表示を使う */
  function srcKind(r) { return r.app === 'NumericParser' ? '月次推移PDF' : r.app === 'TriTime' ? 'トライタイム（月次の売上資料）' : (r.app || r.src || '出所不明'); }
  function summary(r) {
    var ms = r.items.map(function (x) { return x.month; }).filter(function (m) { return /^\d{4}-\d{2}$/.test(m); }).sort();
    var mt = [], seen = {};
    r.items.forEach(function (x) { if (x.metric.indexOf('貸借対照表：') === 0 || seen[x.metric]) return; seen[x.metric] = 1; mt.push(x.metric); });
    if (mt.indexOf('売上高') > 0) { mt.splice(mt.indexOf('売上高'), 1); mt.unshift('売上高'); }
    return { months: ms.length ? (ms[0] === ms[ms.length - 1] ? ms[0] : ms[0] + '〜' + ms[ms.length - 1]) : '―',
      metrics: mt.length ? mt.slice(0, 3).join('、') + (mt.length > 3 ? ' ほか' + (mt.length - 3) + '項目' : '') : '―' };
  }
  function groups(recs, chk) {
    recs = recs || all(); chk = chk || check(recs);
    var byId = {}, cs = {}, order = [];
    recs.forEach(function (r) { byId[r.id] = r; });
    /* 新旧は保管庫に入った順で決める（受け取った日時は分までなので、同じ分の記録の新旧が分からないため） */
    recs.forEach(function (r, i) {
      var c = r.company || '', k = srcKind(r), sc = r.scope || '（部署の記載なし）';
      if (!cs[c]) { cs[c] = { company: c, issues: [], scopes: {}, last: -1 }; order.push(c); }
      var g = cs[c]; g.last = i;
      g.scopes[sc] = g.scopes[sc] || {}; (g.scopes[sc][k] = g.scopes[sc][k] || []).push(r);
    });
    chk.forEach(function (x) { var r = byId[x.rid]; var c = r ? (r.company || '') : ''; if (cs[c]) cs[c].issues.push(x); });
    return order.map(function (c) { return cs[c]; }).sort(function (a, b) {
      if (!a.company !== !b.company) return a.company ? -1 : 1; return b.last - a.last; })
      .map(function (g) {
        var names = Object.keys(g.scopes).sort(function (a, b) { return a === '会社全体' ? -1 : b === '会社全体' ? 1 : a < b ? -1 : 1; });
        return { company: g.company, issues: g.issues, scopes: names.map(function (sc) {
          return { scope: sc, srcs: Object.keys(g.scopes[sc]).sort().map(function (k) {
            var l = g.scopes[sc][k].slice().reverse();
            return { kind: k, latest: l[0], older: l.slice(1) }; }) }; }) };
      });
  }
  function esc(v) { return String(v == null ? '' : v).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  var CSS = '.nh-co{border:1px solid #d8d2c4;margin:0 0 14px;background:#fff}.nh-coh{background:#1a3050;color:#fff;padding:8px 12px;font-weight:700;font-size:14px}' +
    '.nh-coh small{font-weight:400;margin-left:10px;color:#e8dfc8}.nh-in{padding:8px 10px}.nh-t{width:100%;border-collapse:collapse;font-size:12.5px}' +
    '.nh-t th,.nh-t td{border:1px solid #e0dacd;padding:6px 8px;text-align:left;vertical-align:top}.nh-t th{background:#f4f1ea;color:#1a3050}' +
    '.nh-sc{background:#faf8f3;font-weight:700;color:#1a3050}.nh-t input{font:inherit;width:100%;box-sizing:border-box;padding:3px 5px;border:1px solid #d8d2c4}' +
    '.nh-t button{font:inherit;font-size:12px;padding:3px 10px;margin:2px 2px 2px 0;border:1px solid #d8d2c4;background:#fff;cursor:pointer}' +
    '.nh-iss{margin:0 0 8px;padding:7px 10px;font-size:12.5px;line-height:1.6}.nh-iss.ng{background:#fbeceb;color:#b3261e;border-left:4px solid #b3261e}' +
    '.nh-iss.warn{background:#fdf4e0;color:#7a5600;border-left:4px solid #c9a84c}.nh-old summary{cursor:pointer;color:#1a3050;font-size:12px}.nh-file{font-size:11px;color:#7a7f88}';
  /* 分けた表を作る。edit=真のとき（数値解析ロボ）は会社名の入力と「本体へ送る」「消す」を付ける */
  function html(recs, opt) {
    opt = opt || {};
    if (!document.getElementById('nhCss')) { var st = document.createElement('style'); st.id = 'nhCss'; st.textContent = CSS; document.head.appendChild(st); }
    var gs = groups(recs);
    var row = function (r, first) {
      var sm = summary(r);
      return '<td>' + esc(r.at) + (r.app === 'NumericParser' ? '<div class="nh-file">' + esc(r.src) + '</div>' : '') + '</td><td>' + esc(sm.months) + '</td><td>' + esc(sm.metrics) + '</td>' +
        (opt.edit ? '<td><input data-co="' + r.id + '" value="' + esc(r.company) + '" placeholder="会社名">' + (r.companyGuess ? '<div class="nh-file" style="color:#9a6b00">保管庫の決算の会社から当てはめました。違えば直してください</div>' : '') + '</td>' +
          '<td><button data-send="' + r.id + '">本体へ送る</button><button data-del="' + r.id + '">消す</button></td>' : '');
    };
    var head = '<tr><th>出所</th><th>最新の受け取り</th><th>対象の月</th><th>主な指標</th>' + (opt.edit ? '<th>会社名</th><th></th>' : '') + '</tr>';
    return gs.map(function (g) {
      var n = 0; g.scopes.forEach(function (s) { s.srcs.forEach(function (x) { n += 1 + x.older.length; }); });
      var t = '';
      g.scopes.forEach(function (s) {
        t += '<tr><td class="nh-sc" colspan="' + (opt.edit ? 6 : 4) + '">' + esc(s.scope) + '</td></tr>';
        s.srcs.forEach(function (x) {
          t += '<tr><td>' + esc(x.kind) + '</td>' + row(x.latest) + '</tr>';
          if (x.older.length) t += '<tr><td></td><td colspan="' + (opt.edit ? 5 : 3) + '"><details class="nh-old"><summary>前の受け取り（' + x.older.length + '件）</summary><table class="nh-t" style="margin-top:6px">' +
            x.older.map(function (r) { return '<tr>' + row(r) + '</tr>'; }).join('') + '</table></details></td></tr>';
        });
      });
      return '<div class="nh-co"><div class="nh-coh">' + esc(g.company || '会社名なし（会社名を入れてください）') + '<small>記録 ' + n + '件・指摘 ' + g.issues.length + '件</small></div><div class="nh-in">' +
        g.issues.map(function (x) { return '<div class="nh-iss ' + x.level + '"><b>' + esc(x.kind) + '</b>　' + esc(x.msg) + '</div>'; }).join('') +
        '<div style="overflow-x:auto"><table class="nh-t">' + head + t + '</table></div></div></div>';
    }).join('');
  }

  window.TriNumHub = { KEY: KEY, INBOX: INBOX, all: all, add: add, setCompany: setCompany, remove: remove, clear: clear,
    put: put, take: take, fromTriTime: fromTriTime, check: check, month: month, groups: groups, summary: summary, html: html };
})();
