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

  window.TriNumHub = { KEY: KEY, INBOX: INBOX, all: all, add: add, setCompany: setCompany, remove: remove, clear: clear,
    put: put, take: take, fromTriTime: fromTriTime, check: check, month: month };
})();
