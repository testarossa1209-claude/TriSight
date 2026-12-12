# -*- coding: utf-8 -*-
"""印の付いた案件を隠す部品（TriGateMarks.js 2026-12-12-01）の試験
2026-12-12、宏史さんのトライゲイトで「受付が終わった案件　1件」を開くと、表の見出しだけで中身が出なかった件。
・一覧の中の印の付いた行は、これまでどおり隠す
・畳んだ置き場（<details>の中＝受付が終わった案件・前回までに拾った案件）の行は、印が付いていても隠さない（開けば見える）
TriGate.html を開き、発掘結果の置き場（#digOut）に試験の行を入れて確かめる。製品の画面は変えない。"""
import sys, os, threading, http.server, socketserver, functools, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, ROOT

HTML = ('<table class="digtbl"><tbody>'
        '<tr data-id="t-a1"><td>印の付いた行<div class="tg-offbiz">事業外の可能性<br></div></td></tr>'
        '<tr data-id="t-a2"><td>印の無い行</td></tr></tbody></table>'
        '<details id="tClosed"><summary>受付が終わった案件　1件</summary>'
        '<table class="digtbl"><tbody><tr data-id="t-c1"><td>受付が終わった案件<div class="tg-offbiz">規模大<br></div></td></tr></tbody></table></details>')

async def test(p):
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    errs = []
    try:
        ctx = await b.new_context(viewport={'width': 1400, 'height': 1000}, service_workers='block')
        async def gate(route):
            await route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*'},
                                body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
        await ctx.route('**/api/gate*', gate)
        await ctx.add_init_script("try{localStorage.setItem('trisight_access_code','TEST');localStorage.setItem('trisight_open_trigate','1');localStorage.setItem('trisight_open_trigate_code','TEST');localStorage.removeItem('trigate_show_marked');window.prompt=()=>'TEST';}catch(_){}")
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://127.0.0.1:%d/TriGate.html' % port); await pg.wait_for_timeout(1500)
        if await pg.query_selector('#ogGo'):
            await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
        await pg.evaluate("(h)=>{ var o = document.getElementById('digOut'); o.innerHTML = h; window.TriGateMarks.apply(); }", HTML)
        await pg.evaluate("document.getElementById('tClosed').open = true")
        await pg.wait_for_timeout(300)
        disp = lambda i: pg.evaluate("getComputedStyle(document.querySelector('tr[data-id=%s]')).display" % i)
        assert await disp('t-a1') == 'none', '一覧の中の印の付いた行が隠れていません'
        assert await disp('t-a2') != 'none', '印の無い行が隠れています'
        assert await disp('t-c1') != 'none', '「受付が終わった案件」を開いても、中の行が隠れたままです（空の表に見える）'
        assert not errs, '画面の中で誤り：' + ' / '.join(errs[:3])
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
