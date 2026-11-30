# -*- coding: utf-8 -*-
"""トライゲイト 2026-11-30-04 の試験：発掘結果の一覧の「上限額」「受付期間の終わり」（宏史さんの指摘：先着順の制度で「—」になる）
① 額があれば額を出し、補助率もあれば添える
② 額の定めが無く補助率だけなら「補助率 費用の1/3」と出す
③ 受付期間の終わりがあれば日付を出し、注記（交付申請の締切 など）を添える
④ 先着順で資料に終わりの日が無いときは「—」に「予算到達まで」の理由を添える
⑤ 予算到達で受付を終えた制度（中継の ts_closed_note）は「—」に終了の理由を添える"""
import sys, os, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriGate.html')
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT); H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    await pg.goto('http://127.0.0.1:%d/TriGate.html' % srv.server_address[1])
    await pg.wait_for_function("typeof window.tsAmountCell === 'function'", timeout=30000)
    s.errs.clear()
    try:
        # 画面が開いた直後に読み込み直しが入ることがあるので、落ち着いてから確かめる（読み込み直しで消えたら、もう一度）
        await pg.wait_for_timeout(3000)
        JS = """(function(){
          var fy = function(n){ return (n == null || n === '') ? '—' : '¥' + Number(n).toLocaleString('ja-JP'); };
          var fd = function(iso){ if(!iso) return '—'; var d = new Date(iso); return d.getFullYear() + '/' + String(d.getMonth()+1).padStart(2,'0') + '/' + String(d.getDate()).padStart(2,'0'); };
          function txt(h){ var d = document.createElement('div'); d.innerHTML = h; return d.innerText || d.textContent; }
          return {
            a1: txt(tsAmountCell({ id: 'mlit-x', title: '試験', subsidy_max_limit: 1000000, subsidy_rate: '1/3' }, fy)),
            a2: txt(tsAmountCell({ id: 'mlit-x', title: '試験', subsidy_max_limit: null, subsidy_rate: '1/3' }, fy)),
            a3: txt(tsAmountCell({ id: 'mlit-x', title: '試験', subsidy_max_limit: null, subsidy_rate: null }, fy)),
            e1: txt(tsEndCell({ acceptance_end_datetime: '2026-12-25T17:00:00+09:00', ts_end_note: '交付申請の締切（試験）' }, fd)),
            e2: txt(tsEndCell({ acceptance_end_datetime: null, detail: '先着順で予算消化次第終了。' }, fd)),
            e3: txt(tsEndCell({ acceptance_end_datetime: null, ts_closed_note: '予算上限に達し、受付終了（試験）' }, fd)),
            e4: txt(tsEndCell({ acceptance_end_datetime: null, detail: '通年で受け付けています。' }, fd))
          };
        })()"""
        r = None
        for _ in range(4):
            try:
                await pg.wait_for_function("typeof window.tsAmountCell === 'function'", timeout=30000)
                r = await pg.evaluate(JS); break
            except Exception:
                await pg.wait_for_timeout(2000)
        assert r, '上限額・受付の終わりの欄を作る処理を確かめられません'
        assert '¥1,000,000' in r['a1'] and '費用の1/3' in r['a1'], '①額と補助率：' + r['a1']
        assert '補助率' in r['a2'] and '費用の1/3' in r['a2'] and '—' not in r['a2'], '②補助率だけの制度：' + r['a2']
        assert '—' in r['a3'] and '記載なし' in r['a3'], '③額も補助率も無い制度の理由：' + r['a3']
        assert '2026/12/25' in r['e1'] and '交付申請の締切' in r['e1'], '④終わりの日と注記：' + r['e1']
        assert '予算到達まで' in r['e2'], '⑤先着順で終わりの日が無いときの理由：' + r['e2']
        assert '受付終了' in r['e3'], '⑥受付を終えた制度の理由：' + r['e3']
        assert '記載なし' in r['e4'] and '予算到達' not in r['e4'], '⑦先着でない制度の理由：' + r['e4']
        assert not s.errs, '画面の中で誤り：' + ' / '.join(s.errs[:3])
    finally:
        await s.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
