# -*- coding: utf-8 -*-
"""自動発掘登録会社一覧の引き出しの試験（2026-11-30・宏史さんの発案）
① 自動発掘に「ノア・コーポレーション合同会社」が登録され、選んでいる会社は見本交通株式会社の端末：
   メイン画面に別会社の名前が出ない。右に「自動発掘登録会社一覧」のつまみが出て、開くと一覧に登録会社が出る
   （2026-12-15-03 宏史さんの決定：右の端のつまみは無くし、左の端の「その他の機能」の中のボタン「自動発掘登録会社一覧」から開く。
    ①〜③の「つまみ」は、いまはその「その他の機能」の中のボタン。右の端につまみが無いことも見る）
② トライトークから開いた発掘の画面（?talkdig=）：つまみも別会社の名前も出ない
③ 登録が無く、プロ版でもない端末：つまみが出ない"""
import sys, os, re, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, ROOT

BOXV = re.search(r"box:\s*['\"]([^'\"]+)['\"]", open(os.path.join(ROOT, 'TriGate.html'), encoding='utf-8').read()).group(1)

async def one(b, port, reg, query):
    ctx = await b.new_context(viewport={'width': 1500, 'height': 900}, service_workers='block')
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    hdr = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
    async def relay(route):
        u = route.request.url.split('?')[0]; body = {'portal': True, 'ok': True, 'items': [], 'records': [], 'result': []}
        if u.endswith('/api/box'):
            data = {}
            if reg:
                data = {'trisight_dig_company_name': 'ノア・コーポレーション合同会社',
                        'trisight_dig_company': json.dumps({'会社': {'名称': 'ノア・コーポレーション合同会社'}, '自動発掘用の写し': {'作成日時': '2026-11-20T03:00:00+09:00', '実行時刻': 3}}, ensure_ascii=False)}
            body = {'ok': True, 'box_version': BOXV, 'data': data, 'hidden': {}}
        if u.endswith('/api/gemini'): body = {'ok': True, 'pro': False}
        await route.fulfill(status=200, content_type='application/json', headers=hdr, body=json.dumps(body, ensure_ascii=False))
    await pg.route('**/api/**', relay)
    comp = json.dumps({'会社': {'名称': '見本交通株式会社', '本店所在地_都道府県': '東京都', '本店所在地_市区町村': '大田区'}, '機械足切り条件': {'業種': 'タクシー'}}, ensure_ascii=False)
    await pg.add_init_script("""localStorage.setItem('trisight_access_code','TEST');localStorage.setItem('trisight_open_trigate','1');localStorage.setItem('trisight_open_trigate_code','TEST');
      localStorage.setItem('trisight_dig_company', %s); localStorage.setItem('trisight_dig_company_name','見本交通株式会社'); window.prompt=()=>'TEST';""" % json.dumps(comp))
    await pg.goto('http://127.0.0.1:%d/TriGate.html%s' % (port, query))
    await pg.wait_for_function("window.tsBoxReady !== undefined", timeout=20000)
    await pg.evaluate("window.tsBoxReady.then(function(){})"); await pg.wait_for_timeout(2500)
    main = await pg.evaluate("(function(){ var t = document.body.cloneNode(true); var n = t.querySelector('#tgNight'); if(n) n.remove(); var y = t.querySelector('#tgYz'); if(y) y.remove(); t.querySelectorAll('script,style').forEach(function(x){ x.remove(); }); return t.innerText; })()")
    assert not await pg.query_selector('#tgNightTab'), '右の端に自動発掘登録会社一覧のつまみが残っています'
    await pg.click('#tgYzTab'); await pg.wait_for_timeout(400)
    shown = await pg.is_visible('#yzNight')
    lst = ''
    if shown:
        await pg.click('#yzNight'); await pg.wait_for_timeout(800)
        lst = await pg.inner_text('#tgNightList')
    await ctx.close()
    return main, shown, lst, errs

async def test(p):
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT); H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    try:
        main, shown, lst, errs = await one(b, port, True, '')
        assert 'ノア・コーポレーション' not in main, '①メイン画面に別会社の名前が出ています'
        assert shown, '①登録がある端末なのに、つまみが出ません'
        assert 'ノア・コーポレーション合同会社' in lst and '3時ごろ' in lst, '①一覧に登録会社が出ません：' + lst
        main, shown, lst, errs2 = await one(b, port, True, '?talkdig=%E3%82%BF%E3%82%AF%E3%82%B7%E3%83%BC&talkid=9&talkpref=%E6%9D%B1%E4%BA%AC%E9%83%BD&talksrc=mlit')
        assert 'ノア・コーポレーション' not in main and not shown, '②トライトークの発掘の画面に、つまみか別会社の名前が出ています'
        main, shown, lst, errs3 = await one(b, port, False, '')
        assert not shown, '③登録が無くプロ版でもない端末に、つまみが出ています'
        assert not (errs or errs2 or errs3), '画面の中で誤り：' + ' / '.join((errs + errs2 + errs3)[:3])
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
