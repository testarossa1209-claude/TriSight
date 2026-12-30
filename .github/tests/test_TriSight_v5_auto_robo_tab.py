# -*- coding: utf-8 -*-
"""AI連携オプション 2026-12-08-01：数値解析ロボを別のタブで開く件の試験（本体とオプションで同じ中身。共通の部品にすると関所が全試験を流すため、各ファイルに置く）
① 「数値解析ロボを起動」を押すと、ロボが別のタブで開き、本体の画面（書きかけの起案内容）はそのまま残る
② ロボが解析結果を書き込むと、開いている本体のベース資料欄に自動で入る（本体を開き直さない）
③ ロボの「TriSight本体に戻る」を押すと、ロボのタブが閉じる
手元の http で開く（別のタブとの受け渡しは同じ置き場所の画面どうしで行うため）。"""
import os, sys, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
DATA = '対象月: 2026-08 / 2026-09\n売上高計 7,532,400 8,026,845\n販売管理費計 8,836,706 13,287,403'

def make(name, shot):
    async def test(p):
        H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
        H.log_message = lambda *a, **k: None
        srv = socketserver.TCPServer(('127.0.0.1', 0), H); port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        s = Screen(); pg = await s.open(p, name)
        ctx = pg.context
        async def gate(route):
            await route.fulfill(status=200, content_type='application/json',
                                body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
        await ctx.route('**/api/gate*', gate)
        await ctx.add_init_script("localStorage.setItem('trisight_access_code','TEST');window.prompt=()=>'TEST';")
        try:
            base = 'http://127.0.0.1:%d/' % port
            await pg.goto(base + name); await pg.wait_for_timeout(1200)
            if await pg.query_selector('#ogGo'):
                await pg.click('#ogGo'); await pg.wait_for_timeout(1500)
            await pg.evaluate("(function(){var g=document.getElementById('openGate'); if(g) g.remove(); document.documentElement.className=document.documentElement.className.replace(/\\s*openLocked/g,'');})()")
            await pg.evaluate("startWorkflow()"); await pg.wait_for_timeout(500)
            await pg.evaluate("document.getElementById('input').value='書きかけの起案内容（消えてはいけない）'")
            # 入口の鍵などで隠れていても押せるよう、ボタンを直接押す（製品の画面は変えない）
            async with ctx.expect_page() as pi:
                await pg.evaluate("Array.from(document.querySelectorAll('button')).find(function(b){return b.textContent.indexOf('数値解析ロボを起動')>=0;}).click()")
            robo = await pi.value
            await robo.wait_for_load_state('domcontentloaded'); await robo.wait_for_timeout(800)
            # ① ロボは別のタブ。本体は同じ画面のまま、書きかけが残っている
            assert 'NumericParser' in robo.url, 'ロボが別のタブで開いていません：' + robo.url
            assert name in pg.url, '本体の画面がロボへ移ってしまいました：' + pg.url
            assert await pg.evaluate("document.getElementById('input').value") == '書きかけの起案内容（消えてはいけない）', '本体の書きかけの起案内容が消えました'
            # ② ロボが解析結果を書き込む（処理実行と同じ順：中身→時刻）と、本体のベース資料欄に入る
            await robo.evaluate("(function(d){localStorage.setItem('trisight_parser_output', d); localStorage.setItem('trisight_parser_output_at', String(Date.now()));})(%s)" % json.dumps(DATA))
            await pg.wait_for_timeout(800)
            ref = await pg.evaluate("document.getElementById('referenceInput').value")
            assert ref == DATA, '開いている本体のベース資料欄に、ロボの数字が入りませんでした：' + ref[:60]
            assert await pg.evaluate("document.getElementById('input').value") == '書きかけの起案内容（消えてはいけない）', '流し込みのあと、書きかけの起案内容が消えました'
            if SHOTS:
                await pg.evaluate("document.getElementById('referenceSection').scrollIntoView()")
                await s.shot('#referenceSection', shot)
            # ③ 「TriSight本体に戻る」でロボのタブが閉じる
            await robo.evaluate("document.getElementById('returnSection').classList.add('show')")
            await robo.evaluate("document.getElementById('returnBtn').click()"); await pg.wait_for_timeout(800)
            assert robo.is_closed(), '「TriSight本体に戻る」でロボのタブが閉じませんでした'
            assert not s.errs, '本体の画面で誤りが出ました：' + ' / '.join(s.errs[:3])
        finally:
            await s.close(); srv.shutdown()
    return test

if __name__ == '__main__':
    sys.exit(run(make('TriSight_v5_auto.html', 'TriSight_v5_auto_robo_tab.png')))
