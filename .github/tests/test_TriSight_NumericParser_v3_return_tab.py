# -*- coding: utf-8 -*-
"""数値解析ロボ 2026-12-08-01：本体から別のタブで開かれたときは「TriSight本体に戻る」でタブを閉じる。
直接開いたとき（開いた本体が無いとき）は、従来どおり本体の画面へ移る。"""
import os, sys, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
NAME = 'TriSight_NumericParser_v3.html'

async def test(p):
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    s = Screen(); pg = await s.open(p, NAME)
    ctx = pg.context
    async def gate(route):
        await route.fulfill(status=200, content_type='application/json', body=json.dumps({'portal': True, 'ok': True}))
    await ctx.route('**/api/gate*', gate)
    async def v5(route):
        await route.fulfill(status=200, content_type='text/html', body='<html><body>本体の代わり</body></html>')
    await ctx.route('**/TriSight_v5.html', v5)
    try:
        base = 'http://127.0.0.1:%d/' % port
        # 直接開いたとき：戻るボタンで本体の画面へ移る（従来どおり）
        await pg.goto(base + NAME); await pg.wait_for_timeout(800)
        await pg.evaluate("document.getElementById('returnSection').classList.add('show')")
        async with pg.expect_navigation():
            await pg.evaluate("document.getElementById('returnBtn').click()")
        assert 'TriSight_v5.html' in pg.url, '直接開いたロボで、戻るボタンが本体へ移りませんでした：' + pg.url
        # 本体から別のタブで開かれたとき：タブを閉じる
        await pg.goto(base + 'index.html'); await pg.wait_for_timeout(300)
        async with ctx.expect_page() as pi:
            await pg.evaluate("window.open(%r, 'tsRobo')" % NAME)
        robo = await pi.value
        await robo.wait_for_load_state('domcontentloaded'); await robo.wait_for_timeout(800)
        await robo.evaluate("document.getElementById('returnSection').classList.add('show')")
        await robo.evaluate("document.getElementById('returnBtn').click()"); await pg.wait_for_timeout(600)
        assert robo.is_closed(), '別のタブで開かれたロボが、戻るボタンで閉じませんでした'
    finally:
        await s.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
