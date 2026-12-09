# -*- coding: utf-8 -*-
"""申請の素のカードの「あずさに次の一手を聞く」で、そのカードの書類集めの一覧があずさに渡ることの試験（2026-12-08に作り、2026-12-10-01の直しで使う）
・「診断する会社」が見本交通株式会社のとき、実演用の見本（久富交通株式会社）は「ほかの会社の申請の素」に入る。
  そのカードから聞いたとき、あずさに渡す画面の読み取りに、そのカードの一覧（全8点・あと5点）が入る
  （2026-12-08-02までは、診断している会社の分だけを渡していたため、あずさが「必要書類をまだ確かめていません」と答えた）
・聞く前（ほかの会社の欄を閉じている間）は、ほかの会社の一覧を渡さない
中継には問い合わせない（あずさの窓は試験の側で受ける）。"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, ROOT, SHOTS

CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
CO = {'会社': {'名称': '見本交通株式会社'}}

async def test(p):
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    try:
        ctx = await b.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
        errs = []
        async def gate(route):
            if route.request.method == 'OPTIONS':
                await route.fulfill(status=200, headers=CORS, body=''); return
            await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
        await ctx.route('**/api/gate*', gate)
        await ctx.add_init_script("localStorage.setItem('trisight_access_code','TEST');localStorage.setItem('trisight_open_trigate','1');localStorage.setItem('trisight_open_trigate_code','TEST');window.prompt=()=>'TEST';"
                                  + "localStorage.setItem('trisight_dig_company', %s);" % json.dumps(json.dumps(CO, ensure_ascii=False)))
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append('TriGate: ' + str(e)))
        await pg.goto('http://127.0.0.1:%d/TriGate.html' % port); await pg.wait_for_timeout(1500)
        if await pg.query_selector('#ogGo'):
            await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
        await pg.click('#tgMotoTab'); await pg.wait_for_timeout(400)
        await pg.click('#tgMotoBody [data-act=sample]'); await pg.wait_for_timeout(300)
        assert await pg.locator('#tgMotoOther').count() == 1, '見本が「ほかの会社の申請の素」に入っていません（試験の前提が崩れています）'
        st = await pg.evaluate('window.tgAzusaScreenState()')
        assert '久富交通' not in st, 'ほかの会社の欄を閉じているのに、その一覧をあずさに渡しています'
        await pg.evaluate("(function(){ var d = document.getElementById('tgMotoOther'); d.open = true; d.dispatchEvent(new Event('toggle')); })()")
        await pg.wait_for_timeout(200)
        # 聞いた文と、聞いた時点の画面の読み取りを残す（あずさへの問い合わせはそのまま送る。中継は試験の側で受ける）
        await pg.evaluate("(function(){ var o = window.tgAzusaAsk; window.tgAzusaAsk = function(q, f){ window.__q = q; o(q, f); window.__st = window.tgAzusaScreenState(); }; })()")
        await pg.click('#tgMotoBody .it[data-id=moto_sample_hisadomi] [data-act=azusa]'); await pg.wait_for_timeout(300)
        q = await pg.evaluate('window.__q'); st = await pg.evaluate('window.__st')
        assert q and 'バリアフリー化設備等整備事業' in q, 'あずさに聞く文が渡っていません：%r' % q
        assert st and '【いま聞かれている申請の素' in st and '久富交通' in st and 'あと5点' in st, 'カードから聞いても、そのカードの書類集めの一覧があずさに渡っていません'
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True)
            await pg.locator('#tgMotoBody [data-act=azusa]').scroll_into_view_if_needed()
            await pg.screenshot(path=os.path.join(SHOTS, 'TriGate_moto_azusa.png'))
        # 欄を閉じても・引き出しを閉じても、聞いたカードの一覧は渡し続ける
        await pg.evaluate("(function(){ var d = document.getElementById('tgMotoOther'); if(d){ d.open = false; d.dispatchEvent(new Event('toggle')); } })()")
        st2 = await pg.evaluate('window.tgAzusaScreenState()')
        assert '久富交通' in st2 and 'あと5点' in st2, '欄を閉じると、聞いたカードの一覧が渡らなくなります'
        await pg.click('#tgMotoClose'); await pg.wait_for_timeout(200)
        st3 = await pg.evaluate('window.tgAzusaScreenState()')
        assert '久富交通' in st3 and 'あと5点' in st3, '引き出しを閉じると、聞いたカードの一覧が渡らなくなります'
        # あずさの窓を閉じたら、聞いたカードの一覧は渡さない
        await pg.click('#tgAzBox .x'); await pg.wait_for_timeout(200)
        st4 = await pg.evaluate('window.tgAzusaScreenState()')
        assert '【いま聞かれている申請の素' not in st4, 'あずさの窓を閉じても、聞いたカードの一覧を渡し続けています'
        assert not errs, '画面の中で誤りが出ました：%r' % errs
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
