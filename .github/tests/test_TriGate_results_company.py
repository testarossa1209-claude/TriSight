# -*- coding: utf-8 -*-
"""獲得実績を会社ごと・決算期の年度ごとに出すことの試験（2026-12-08・宏史さんの決定）
・「この会社の実績」は、「診断する会社」で選んでいる会社の分だけを出す（会社の記録が無い実績はノア・コーポレーション合同会社の分）
・年度は企業基礎情報の決算期で区切る（ノア＝9月決算→10月〜翌9月）。決算期が無い会社は4月〜翌3月で区切り、その旨を出す
・内訳は「今年度の実績」「前年度実績」の表に分かれる
・会社を切り替えると描き直す。登録欄の「会社」には選んでいる会社が入り、登録した実績に会社が付く
・右上の「いまの状況」は、選んでいる会社の今年度の実績だけを数える
今日の日付は試験の側で 2026-12-08 に固定する。"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, ROOT, SHOTS

DATA = {'TEST': [
    {'id': 'TR-1', 'program_name': '旧の実績（会社なし・前年度）', 'amount': 100000, 'acquired_at': '2025-11-10'},
    {'id': 'TR-2', 'program_name': '旧の実績（会社なし・今年度）', 'amount': 200000, 'acquired_at': '2026-11-01'},
    {'id': 'TR-3', 'program_name': '別の会社の実績', 'amount': 300000, 'acquired_at': '2026-11-15', 'company': '久富交通株式会社'},
]}
NOA = {'会社': {'名称': 'ノア・コーポレーション合同会社', '決算期': '9月'}}
HISA = {'会社': {'名称': '久富交通株式会社'}}

async def test(p):
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    try:
        ctx = await b.new_context(viewport={'width': 1600, 'height': 900}, service_workers='block')
        async def gate(route):
            await route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
        await ctx.route('**/api/gate*', gate)
        await ctx.add_init_script("""(function(){var D=Date,f=new D('2026-12-08T10:00:00+09:00').getTime();window.Date=class extends D{constructor(...a){super(...(a.length?a:[f]));}static now(){return f;}};
          if(!sessionStorage.getItem('seeded')){sessionStorage.setItem('seeded','1');
          localStorage.setItem('trisight_access_code','TEST');localStorage.setItem('trisight_open_trigate','1');localStorage.setItem('trisight_open_trigate_code','TEST');
          localStorage.setItem('trigate_results',%s);localStorage.setItem('trisight_dig_company',%s);localStorage.setItem('trisight_dig_company_name','ノア・コーポレーション合同会社');}
          window.prompt=()=>'TEST';})();""" % (json.dumps(json.dumps(DATA, ensure_ascii=False)), json.dumps(json.dumps(NOA, ensure_ascii=False))))
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://127.0.0.1:%d/TriGate.html' % port); await pg.wait_for_timeout(1500)
        if await pg.query_selector('#ogGo'):
            await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
        figs = await pg.inner_text('#rcFigs')
        assert '1件今年度 ¥200,000' in figs.replace('\n', '') and '1件前年度 ¥100,000' in figs.replace('\n', '') and '2件累計 ¥300,000' in figs.replace('\n', ''), 'ノアの数字が違います：%r' % figs
        assert '2025年10月〜2026年9月' not in figs and '2026年10月〜2027年9月' in figs and '決算期 9月' in figs, '年度の区切りが決算期になっていません：%r' % figs
        await pg.click('#rcToggleBtn'); await pg.wait_for_timeout(400)
        det = await pg.inner_text('#rcDetail')
        assert '今年度の実績（2026年10月〜2027年9月）' in det and '前年度実績（2025年10月〜2026年9月）' in det, '内訳が年度の表に分かれていません'
        assert '別の会社の実績' not in det, 'ほかの会社の実績がノアの内訳に出ています'
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'TriGate_results_company.png'))
        board = await pg.evaluate("document.getElementById('tsBoard') ? document.getElementById('tsBoard').innerText : ''")
        # いまの状況：今年度の実績だけ（ノアの今年度は1件）
        await pg.evaluate("window.tsBoardRefresh && window.tsBoardRefresh()")
        board = await pg.evaluate("document.getElementById('tsBoard') ? document.getElementById('tsBoard').innerText : ''")
        assert '今年度に獲得した案件\n1件' in board or '今年度に獲得した案件1件' in board.replace('\n', '').replace('\t', ''), '「いまの状況」の実績の数が違います：%r' % board[:400]
        # 会社を切り替える（決算期なし）
        await pg.evaluate("localStorage.setItem('trisight_dig_company', %s); localStorage.setItem('trisight_dig_company_name','久富交通株式会社');" % json.dumps(json.dumps(HISA, ensure_ascii=False)))
        await pg.wait_for_timeout(1500)
        figs = (await pg.inner_text('#rcFigs')).replace('\n', '')
        assert '1件今年度 ¥300,000' in figs and '1件累計 ¥300,000' in figs and '4月〜翌3月で区切っています' in figs, '会社を切り替えても描き直されません：%r' % figs
        det = await pg.inner_text('#rcDetail')
        assert '旧の実績' not in det, 'ノアの実績が久富交通の内訳に出ています'
        # 登録
        await pg.click('#rcAddBtn'); await pg.wait_for_timeout(300)
        assert await pg.input_value('#rcCompany') == '久富交通株式会社', '登録欄の会社に選んでいる会社が入りません'
        await pg.fill('#rcName', '試験の制度'); await pg.fill('#rcAmount', '50000'); await pg.fill('#rcDate', '2026-12-01')
        await pg.click('#rcSaveBtn'); await pg.wait_for_timeout(500)
        saved = await pg.evaluate("JSON.parse(localStorage.getItem('trigate_results')).TEST.filter(r=>r.program_name==='試験の制度')[0]")
        assert saved and saved.get('company') == '久富交通株式会社', '登録した実績に会社が付いていません：%r' % saved
        assert not errs, '画面の中で誤りが出ました：%r' % errs
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
