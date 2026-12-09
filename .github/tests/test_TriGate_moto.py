# -*- coding: utf-8 -*-
"""トライゲイトの右の引き出し「申請の素」と書類集めの伴走、実演ページが申請の素から埋めることの試験（2026-12-08・宏史さんの決定＝12/18 笛木氏への動画）
・「申請の素」のつまみの上に他の物が乗っていない（2026-12-08-02：右上の「いまの状況」の枠に隠れていた）
・「見本を入れる」で、久富交通株式会社（実演用ダミー）の申請の素が入り、預かっている欄と「全8点・あと5点」が出る
・書類の状態を「そろった」に変えると「あと4点」に減り、そろう予定日を過ぎた行は赤（tr.over）になる
・Web申請の一覧から預ける口（tgMoto.fromWeb）で、同じ会社・同じ制度を預け直しても、書類の状態を引き継ぐ
・あずさに渡す画面の読み取りに、開いている申請の素の一覧が入る
・カードの「あずさに次の一手を聞く」で、そのカードの一覧が必ずあずさに渡る（2026-12-10：別の会社のカードだと渡っていなかった）
・「この申請の素でWeb申請の画面を埋める（実演）」で実演ページが開き、その申請の素を選んだ状態になる。
  中継には「そろった」書類だけが渡り、埋めた後に、そろっていない書類・作業が出る
中継は試験の側で答える。トライゲイトは file:// で開くと本番へ飛ぶ作りのため、手元の http で開く。"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, ROOT, SHOTS

CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
ASKED = []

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
            q = {}
            try: q = json.loads(route.request.post_data or '{}')
            except Exception: pass
            if q.get('task') == 'form_fill':
                ASKED.append(q)
                ans = {'fill': [{'id': 'f_name', 'value': '久富交通株式会社'}],
                       'files': [{'id': 'f_kyoka', 'file': '運送事業許可証の写し.pdf'}, {'id': 'f_mitsu1', 'file': '見積書_A自動車販売.pdf'},
                                 {'id': 'f_mitsu2', 'file': '見積書_B自動車販売.pdf'}, {'id': 'f_tsucho', 'file': '通帳の写し.pdf'}],
                       'human': []}
                await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'text': json.dumps(ans, ensure_ascii=False)}, ensure_ascii=False)); return
            await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
        await ctx.route('**/api/gate*', gate)
        await ctx.add_init_script("localStorage.setItem('trisight_access_code','TEST');localStorage.setItem('trisight_open_trigate','1');localStorage.setItem('trisight_open_trigate_code','TEST');window.prompt=()=>'TEST';")
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append('TriGate: ' + str(e)))
        await pg.goto('http://127.0.0.1:%d/TriGate.html' % port); await pg.wait_for_timeout(1500)
        if await pg.query_selector('#ogGo'):
            await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
        top = await pg.evaluate("(function(){ var r = document.getElementById('tgMotoTab').getBoundingClientRect(); var e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return e ? (e.id || String(e.className) || e.tagName) : ''; })()")
        assert top == 'tgMotoTab', '「申請の素」のつまみの上に別の物が乗っていて押せません：' + str(top)
        await pg.click('#tgMotoTab'); await pg.wait_for_timeout(400)
        assert await pg.evaluate("document.getElementById('tgMoto').classList.contains('open')"), '「申請の素」の引き出しが開きません'
        await pg.click('#tgMotoBody [data-act=sample]'); await pg.wait_for_timeout(300)
        it = '#tgMotoBody .it[data-id=moto_sample_hisadomi]'
        cnt = await pg.eval_on_selector_all(it + ' .cnt', 'a => a.map(e => e.textContent)')
        assert cnt == ['14／16か所', '全8点・あと5点'], '見本の点数が違います：%r' % cnt
        await pg.select_option(it + " tr:has-text('見積書（1者目）') select", 'そろった'); await pg.wait_for_timeout(300)
        cnt = await pg.eval_on_selector_all(it + ' .cnt', 'a => a.map(e => e.textContent)')
        assert cnt[1] == '全8点・あと4点', '「そろった」にしても残りの点数が減りません：%r' % cnt
        await pg.fill(it + " tr:has-text('GビズID') input[type=date]", '2026-01-01'); await pg.wait_for_timeout(300)
        assert await pg.locator(it + ' tr.over').count() == 1, '予定日を過ぎた行が赤になりません'
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'TriGate_moto.png'))
        st = await pg.evaluate('window.tgAzusaScreenState()')
        assert '【開いている申請の素' in st and 'あと4点' in st, 'あずさに申請の素の一覧が渡っていません'
        # 2026-12-10：カードの「あずさに次の一手を聞く」は、引き出しを閉じても・選んでいる会社と別でも、そのカードの一覧を渡す
        await pg.click(it + ' [data-act=azusa]'); await pg.wait_for_timeout(300)
        await pg.click('#tgMotoClose'); await pg.wait_for_timeout(200)
        st = await pg.evaluate('window.tgAzusaScreenState()')
        assert '【開いている申請の素' not in st, '引き出しを閉じても開いている一覧として渡っています'
        assert '【いま聞かれている申請の素' in st and '久富交通株式会社' in st and 'あと4点' in st, 'カードから聞いたとき、そのカードの書類集めの一覧があずさに渡っていません'
        await pg.click('#tgMotoTab'); await pg.wait_for_timeout(300)
        # Web申請の一覧から預ける→預け直し
        web = "window.tgMoto.fromWeb({title:'試験の制度', rows:[{'区分':'申請者','項目':'法人名','打ち込む内容':'X社'},{'区分':'計画','項目':'目的','打ち込む内容':''}], att:[{'書類':'見積書','用意する人':'外部'}]})"
        await pg.evaluate(web)
        await pg.evaluate("(function(){var a=JSON.parse(localStorage.getItem('tg_shinsei_moto'));a.forEach(function(m){if(m.program==='試験の制度')m.docs[0]['状態']='外部に依頼済み'});localStorage.setItem('tg_shinsei_moto',JSON.stringify(a));})()")
        await pg.evaluate(web)
        t = await pg.evaluate("window.tgMoto.all().filter(function(m){return m.program==='試験の制度'})")
        assert len(t) == 1, '同じ制度を預け直すと二重になります'
        assert t[0]['docs'][0]['状態'] == '外部に依頼済み', '預け直すと書類の状態が消えます'
        assert [i['ご本人'] for i in t[0]['items']] == [False, True], '中身の無い欄がご本人の欄になっていません'
        # 実演ページ
        async with ctx.expect_page() as np:
            await pg.click(it + ' [data-act=fill]')
        jp = await np.value; jp.on('pageerror', lambda e: errs.append('TriJitsuen: ' + str(e)))
        await jp.wait_for_load_state(); await jp.wait_for_timeout(800)
        assert await jp.eval_on_selector('#motoSel', 'e => e.value') == 'moto_sample_hisadomi', '実演ページで申請の素が選ばれていません'
        await jp.uncheck('#voice')
        await jp.click('#go'); await jp.wait_for_timeout(3000)
        assert ASKED, '中継に問い合わせていません'
        mat = ASKED[-1]['payload']['material']
        assert sorted(mat['書類']) == sorted(['運送事業許可証の写し.pdf', '通帳の写し.pdf', '見積書_A自動車販売.pdf']), '中継に渡る書類が「そろった」ものだけになっていません：%r' % mat['書類']
        assert mat['会社']['法人名_正式名称'] == '久富交通株式会社' and len(mat['預かっている欄と中身']) == 14, '申請の素の中身が中継に渡っていません'
        assert await jp.eval_on_selector('#f_mitsu2', 'e => e.files.length') == 0, 'そろっていない見積書（2者目）を添付しています'
        res = await jp.inner_text('#res')
        assert 'まだそろっていない書類・作業' in res and '見積書（2者目）' in res and 'GビズIDプライムの取得' in res, 'そろっていない書類・作業が出ません'
        if SHOTS:
            await jp.screenshot(path=os.path.join(SHOTS, 'TriJitsuen_moto.png'))
        assert not errs, '画面の中で誤りが出ました：%r' % errs
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
