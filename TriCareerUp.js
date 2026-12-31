/* =====================================================================
   TriCareerUp.js — キャリアアップ助成金（正社員化コース）の期間の計算（2026-12-31）
   基本情報シートの職員名簿で使う共通の部品。計算の決まりは、トライタイム（TriTime.html の jsCalc まわり）の式をそのまま移したもの。
   同じ入力で同じ日付になることを、試験 test_TriSheet_jinji.py が確かめる。どちらかを直すときは、両方を直す。

   入れるもの：r = { join:入職日, conv:正社員にする日, pay6:6か月目の賃金を実際に払った日（あれば） }（どれも YYYY-MM-DD）
               cfg = { close:締め日（0＝末日）, payM:支給の月（0＝当月・1＝翌月・2＝翌々月）, payD:支給日（0＝末日） }
   返すもの：six ＝入職から6か月たつ日 ／ planBy ＝計画の届出の期限（正社員にする日の前日）
             st・end6 ＝正社員にした後の6か月の賃金の期間 ／ w1 ＝申請できる期間（6か月目の賃金を払った日の翌日から2か月）
             w2 ＝第2期の申請できる期間 ／ early ＝6か月たつ前に正社員にする日になっている
   ===================================================================== */
(function(){
  'use strict';
  function pad(n){ return (n < 10 ? '0' : '') + n; }
  function ymd(d){ return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function parse(s){ var m = String(s || '').match(/^(\d{4})-(\d{2})-(\d{2})/); return m ? new Date(+m[1], +m[2] - 1, +m[3]) : null; }
  function addDays(d, n){ var x = new Date(d.getTime()); x.setDate(x.getDate() + n); return x; }
  function lastDay(y, m){ return new Date(y, m + 1, 0).getDate(); }
  function addMon(d, n){ var x = new Date(d.getFullYear(), d.getMonth() + n, 1); x.setDate(Math.min(d.getDate(), lastDay(x.getFullYear(), x.getMonth()))); return x; }
  /* 締め日 c（0＝末日）の賃金の期間：その日を含む期間の初日 */
  function perStart(d, c){
    if(!c) return new Date(d.getFullYear(), d.getMonth(), 1);
    return d.getDate() > c ? new Date(d.getFullYear(), d.getMonth(), c + 1) : new Date(d.getFullYear(), d.getMonth() - 1, c + 1);
  }
  function perEnd(st){ return addDays(addMon(st, 1), -1); }
  function payDay(end, cfg){ var m = new Date(end.getFullYear(), end.getMonth() + (+cfg.payM || 0), 1), dd = +cfg.payD || 0, l = lastDay(m.getFullYear(), m.getMonth()); m.setDate(dd ? Math.min(dd, l) : l); return m; }
  /* 正社員にする日から n 期間目（1から）の支給日。その日が期間の途中なら、次の期間から数える */
  function nthPay(conv, n, cfg){
    var c = +cfg.close || 0, p = perStart(conv, c), mid = ymd(p) !== ymd(conv), st = mid ? addMon(p, 1) : p;
    return { st: st, mid: mid, pay: payDay(perEnd(addMon(st, n - 1)), cfg) };
  }
  function win(pay){ var a = addDays(pay, 1); return { from: a, to: addDays(addMon(a, 2), -1) }; }
  function calc(r, cfg){
    cfg = cfg || {}; var j = parse(r.join), cv = parse(r.conv), o = { six: j ? addMon(j, 6) : null };
    if(cv){
      var p1 = nthPay(cv, 6, cfg), p2 = nthPay(cv, 12, cfg);
      o.mid = p1.mid; o.st = p1.st; o.end6 = addDays(addMon(p1.st, 6), -1);
      o.pay1 = parse(r.pay6) || p1.pay; o.w1 = win(o.pay1);
      o.pay2 = p2.pay; o.w2 = win(o.pay2);
      o.planBy = addDays(cv, -1);
      o.early = !!(o.six && cv < o.six);
    }
    return o;
  }
  function hi(d){ return d ? d.getFullYear() + '/' + (d.getMonth() + 1) + '/' + d.getDate() : ''; }
  window.TriCareerUp = { calc: calc, ymd: ymd, hi: hi, version: '1.0' };
})();
