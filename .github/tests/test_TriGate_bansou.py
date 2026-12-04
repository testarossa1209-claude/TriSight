# -*- coding: utf-8 -*-
"""トライゲイトのあずさの伴走の試験（2026-12-04・宏史さんの決定「申請書を作成している横で、次これを押して、添付書類はこれですがありますか？などを言ってくれると安心感がある」）
・左下の「🙋 あずさに聞く」で窓が開く
・窓を開いたまま「申請書を作る」を進めると、計画書作成窓が出たところで、あずさから自動で次の一手が出る
・あずさに渡す画面の状態に、開いている制度の名前と、画面に実在するボタンの名前（「この内容で申請書類（データ）とWeb申請の一覧を作る」）が入る。案内してよいのはその名前だけという決まりも入る
・計画書作成窓が出たときは、印が付いている計画と選んだ金額をあずさに渡し、1つずつ説明させる（2026-12-04-02）
・「次は何をすれば？」で答えが出る
・計画書作成窓が出た段階で、詳細の中身が右端で切れていない（PC 1440・iPhone 390）
・金額の候補のため、要領は別表・上限額の資料を先に読む
中継は試験の側で答える。製品の画面は変えない。試験の会社は架空。"""
import sys, os, io, json, base64, zipfile, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, ROOT

COMPANY = {"様式版": "3.0", "会社": {"名称": "久富交通株式会社（実演用ダミー）", "法人名_正式名称": "久富交通株式会社", "代表者_役職": "代表取締役",
           "代表者_氏名": "見本 太郎", "連絡先_電話番号": "042-000-0000", "本店所在地_都道府県": "神奈川県"}, "事業": {"業種_大分類": "運輸業、郵便業"}}
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
PAGE = ('<html><body><h1>交通DX・GX補助金</h1><p>申請は特設Webサイトでアカウント登録のうえ、交付申請フォームから行います。</p>'
        '<a href="/acc">アカウント登録</a>'
        '<a href="/api/menu-files/zip/barrier_free">事業申請書一括ダウンロード（バリアフリー、2.46MB）</a>'
        '<a href="/api/menu-files/zip/haisha">事業申請書一括ダウンロード（配車システム、1.20MB）</a>'
        '<a href="/files/koubo.pdf">公募要領（PDF）</a></body></html>')
DETAIL = {"id": "mlit-bftest", "title": "令和8年度 交通DX・GX補助金（バリアフリー化設備等整備事業）", "name": "バリアフリー化設備等整備事業",
          "front_subsidy_detail_page_url": "https://www.kotsu-dxgx-hojo.go.jp/menu/page.html", "detail": "", "subsidy_catch_phrase": "",
          "subsidy_max_limit": 1000000, "subsidy_rate": "1/3", "use_purpose": "", "industry": "", "target_number_of_employees": "",
          "target_area_search": "全国", "target_area_detail": "", "acceptance_start_datetime": None, "acceptance_end_datetime": None,
          "application_guidelines": [], "outline_of_grant": [], "application_form": [],
          "ts_guidelines": [{"url": "https://www.kotsu-dxgx-hojo.go.jp/files/koubo.pdf", "label": "公募要領（共通）", "name": "koubo.pdf"}, {"url": "https://www.kotsu-dxgx-hojo.go.jp/files/beppyo.pdf", "label": "交付申請の手引き_別表（上限額はこちら）", "name": "beppyo.pdf"}]}
META = {'relay_version': '2026-12-01-01', 'read_version': 'r2', 'model': 'claude-sonnet-4-6'}
ASKED = {'fetched': [], 'az': []}
PLAN = {"plan": [{"text": "UDタクシーを2台導入する", "rec": True}], "amounts": [{"label": "標準", "total": 1200000, "request": 600000, "basis": "上限額"}], "amount_note": ""}
WEB = {"申請方法": "特設Webサイトでアカウント登録のうえ、交付申請フォームから申請する。",
       "欄": [{"区分": "申請者情報", "項目": "事業者名", "打ち込む内容": "久富交通株式会社", "ご本人": False},
             {"区分": "申請者情報", "項目": "事業者番号", "打ち込む内容": "", "ご本人": True}],
       "添付": [{"書類": "車両の見積書", "用意する人": "販売店", "注意": ""}], "手順": ["アカウント登録", "交付申請"], "注意": [], "出所": "公募要領"}

def make_docx(title):
    def tc(t):
        return '<w:tc><w:p>' + ('<w:r><w:t>%s</w:t></w:r>' % t if t else '') + '</w:p></w:tc>'
    rows = [('名　称', ''), ('代表者の職・氏名', ''), ('補助金の額', '')]
    tbl = '<w:tbl>' + ''.join('<w:tr>%s%s</w:tr>' % (tc(a), tc(b)) for a, b in rows) + '</w:tbl>'
    doc = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document %s><w:body><w:p><w:r><w:t>%s</w:t></w:r></w:p>%s<w:sectPr/></w:body></w:document>' % (W, title, tbl)
    b = io.BytesIO(); z = zipfile.ZipFile(b, 'w')
    z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
    z.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
    z.writestr('word/document.xml', doc); z.close()
    return b.getvalue()

def make_bundle():
    b = io.BytesIO(); z = zipfile.ZipFile(b, 'w')
    z.writestr('バリアフリー/様式第1号_交付申請書.docx', make_docx('様式第1号（交付申請書）'))
    z.writestr('バリアフリー/様式第1号_記入例.docx', make_docx('記入例'))
    z.writestr('__MACOSX/._x.docx', b'x'); z.close()
    return b.getvalue()

def make_pdf():
    stream = b"BT /F1 12 Tf 72 700 Td (KOUBO-BF account toroku) Tj ET"
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream", b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out = b"%PDF-1.4\n"; offs = []
    for i, o in enumerate(objs):
        offs.append(len(out)); out += b"%d 0 obj\n" % (i + 1) + o + b"\nendobj\n"
    x = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % n for n in offs)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, x)
    return out

async def test(p):
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    errs = []
    bundle = make_bundle()
    try:
        ctx = await b.new_context(viewport={'width': 1400, 'height': 1000}, service_workers='block', accept_downloads=True)
        pg = await ctx.new_page()
        pg.on('pageerror', lambda e: errs.append(str(e)))
        CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
        async def gate(route):
            if route.request.method == 'OPTIONS':
                await route.fulfill(status=200, headers=CORS, body=''); return
            q = {}
            try: q = json.loads(route.request.post_data or '{}')
            except Exception: q = {}
            t = q.get('task')
            if t == 'app_plan': ASKED['plan'] = q.get('payload', {}); body = dict(META, text=json.dumps(PLAN, ensure_ascii=False))
            elif t == 'app_fill':
                pl = q.get('payload', {}); ASKED['fill'] = pl
                fill = {f['id']: '600,000円' for f in pl.get('fields', []) if '補助金の額' in f.get('label', '')}
                body = dict(META, text=json.dumps({"fill": fill, "human": ["車両の型式"]}, ensure_ascii=False))
            elif t == 'app_web': ASKED['web'] = q.get('payload', {}); body = dict(META, text=json.dumps(WEB, ensure_ascii=False))
            else: body = {'portal': True, 'ok': True, 'items': [], 'records': []}
            await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps(body, ensure_ascii=False))
        async def mlit(route):
            await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'result': [DETAIL]}, ensure_ascii=False))
        async def fetchdoc(route):
            if route.request.method == 'OPTIONS':
                await route.fulfill(status=200, headers=CORS, body=''); return
            q = json.loads(route.request.post_data or '{}'); u = q.get('url', '')
            ASKED['fetched'].append(u)
            if u.endswith('page.html'): body, name = base64.b64encode(PAGE.encode('utf-8')).decode(), 'page.html'
            elif u.endswith('barrier_free'): body, name = base64.b64encode(bundle).decode(), 'barrier_free.bin'
            elif u.endswith('koubo.pdf'): body, name = base64.b64encode(make_pdf()).decode(), 'koubo.pdf'
            elif u.endswith('beppyo.pdf'): body, name = base64.b64encode(make_pdf().replace(b'KOUBO-BF account toroku', b'BEPPYO-JOGEN 1dai 600man')).decode(), 'beppyo.pdf'
            else:
                await route.fulfill(status=404, content_type='application/json', headers=CORS, body=json.dumps({'error': 'none'})); return
            await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'base64': body, 'name': name}))
        async def ai(route):
            if route.request.method == 'OPTIONS':
                await route.fulfill(status=200, headers=CORS, body=''); return
            q = json.loads(route.request.post_data or '{}'); ASKED['az'].append(q)
            await route.fulfill(status=200, content_type='application/json', headers=CORS,
                body=json.dumps({'choices': [{'message': {'content': '試験の答えです。「この内容で申請書類（データ）とWeb申請の一覧を作る」を押してください。'}}]}, ensure_ascii=False))
        await pg.route('**/api/openai*', ai)
        await pg.route('**/api/anthropic*', ai)
        await pg.route('**/api/gate*', gate)
        await pg.route('**/api/mlit*', mlit)
        await pg.route('**/api/fetchdoc*', fetchdoc)
        await pg.add_init_script("try{localStorage.setItem('trisight_access_code','TEST');localStorage.setItem('trisight_open_trigate','1');localStorage.setItem('trisight_open_trigate_code','TEST');window.prompt=()=>'TEST';window.print=()=>{window.__printed=(window.__printed||0)+1;};localStorage.setItem('tg_azusa_voice','0');"
                                 + "localStorage.setItem('trisight_dig_company', %s);}catch(_){}" % json.dumps(json.dumps(COMPANY, ensure_ascii=False)))
        await pg.goto('http://127.0.0.1:%d/TriGate.html' % port); await pg.wait_for_timeout(1500)
        if await pg.query_selector('#ogGo'):
            await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
        await pg.evaluate("""() => { const o = document.getElementById('digOut'); o.style.display = 'block';
          o.innerHTML = '<table><tbody><tr data-id="mlit-bftest"><td>バリアフリー化設備等整備事業</td><td></td><td></td><td></td><td><button class="rbtn" data-act="detail">詳細</button></td></tr></tbody></table>'; }""")
        await pg.click('#digOut button[data-act="detail"]')
        await pg.wait_for_selector('#digOut button[data-act="appform"]', timeout=15000)
        await pg.click('#tgAzBtn')
        assert await pg.is_visible('#tgAzBox'), '「あずさに聞く」で窓が開きません'
        await pg.click('#digOut button[data-act="appform"]')
        await pg.wait_for_selector('#digOut .tsAppGo', timeout=20000)
        for _ in range(40):
            if ASKED['az']: break
            await pg.wait_for_timeout(250)
        assert ASKED['az'], '計画書作成窓が出ても、あずさから自動の案内が出ません'
        sysmsg = ASKED['az'][0]['messages'][0]['content']
        user0 = ASKED['az'][0]['messages'][-1]['content']
        assert '計画書作成窓が出ました' in user0, '自動の案内の頼みが違います：' + user0
        assert 'この内容で申請書類（データ）とWeb申請の一覧を作る' in sysmsg and '案内してよいのはこれだけ' in sysmsg, 'あずさに画面のボタンの名前が渡っていません'
        assert 'バリアフリー化設備等整備事業' in sysmsg, 'あずさに開いている制度の名前が渡っていません'
        # 2026-12-04-02：計画書作成窓の印（印が付いている計画）と選んだ金額をあずさに渡し、印の付いた計画を1つずつ説明させる
        assert '印が付いている計画（1件）' in sysmsg and 'UDタクシーを2台導入する' in sysmsg.split('印が付いている計画')[1], 'あずさに計画の印の状態が渡っていません'
        assert 'いま選ばれている金額：' in sysmsg, 'あずさに選んだ金額が渡っていません'
        assert '印が付いている計画を1つずつ' in user0, '計画書作成窓が出たときに、印の付いた計画の説明を頼んでいません'
        assert '「あずさに聞く」' not in sysmsg and '次は何をすれば？' not in sysmsg.split('【画面に出ているボタンの名前')[1], 'あずさの窓自身のボタンを画面のボタンとして渡しています'
        await pg.wait_for_function("() => document.querySelectorAll('#tgAzLog .tgaz-msg.azusa').length >= 2", timeout=10000)
        n = len(ASKED['az'])
        await pg.click('#tgAzBox .tgazNext')
        await pg.wait_for_function("() => document.querySelectorAll('#tgAzLog .tgaz-msg.user').length >= 1", timeout=10000)
        for _ in range(40):
            if len(ASKED['az']) > n: break
            await pg.wait_for_timeout(250)
        assert len(ASKED['az']) > n and ASKED['az'][-1]['messages'][-1]['content'] == '次は何をすればいいですか？', '「次は何をすれば？」があずさに届きません'
        y = ASKED['plan'].get('source', '')
        assert y.find('BEPPYO-JOGEN') >= 0 and (y.find('KOUBO-BF') < 0 or y.find('BEPPYO-JOGEN') < y.find('KOUBO-BF')), '金額の候補づくりに別表が渡っていないか、別表が後回しです'
        for w, hh in [(1440, 900), (390, 844)]:
            await pg.set_viewport_size({'width': w, 'height': hh}); await pg.wait_for_timeout(500)
            r = await pg.evaluate("""() => { const td = document.querySelector('#digOut tr.digdetail > td'); const n = td.querySelector('.tsAppNotice');
                return [td.scrollWidth, td.clientWidth, n ? Math.round(n.getBoundingClientRect().right) : 0, Math.round(td.getBoundingClientRect().right)] }""")
            assert r[0] <= r[1] + 1 and r[2] <= r[3] + 1, '幅%dで詳細の中身が右端で切れています：%s' % (w, r)
        assert not errs, '画面の中で誤りが出ました：' + errs[0]
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
