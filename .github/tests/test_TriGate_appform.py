# -*- coding: utf-8 -*-
"""トライゲイトの「申請書を作る」の試験（2026-12-02 作成、2026-12-03 作り変えに合わせて書き直し）
2026-12-03：全タク役員会の久富氏の要望「ボタンを押せば押印して出せる申請書が印刷される」に合わせ、流れを
「申請書を作る → 様式一式を自動で取り寄せ → 計画書作成窓（計画と金額をAIの候補から選ぶ）→ 一式を印刷」に変えた。
・制度の詳細の「申請書を作る」を押すと、様式（記入例・要領を除く）を自動で取り寄せ、周知の文と計画書作成窓が出る
・計画の候補は、AIが印を付けたものだけ最初から選ばれている。金額の候補と「自分で入れる」「入れない」が出る
・緑のボタンで、申請者の欄は企業基礎情報から、計画・金額の欄はAIの答えから書き込み、印刷が呼ばれる
・企業基礎情報にも選んだ内容にも無い欄は「ご本人がご記入ください」と出る
・Word は申請者の欄と金額の欄に書かれ、代表者は「印」の前に入る。Excel は結合の右の空いたますに入り、埋まったますは触らない
・PDF は原本の上に書き込みを重ねて印刷用の写しを作る
中継（詳細・公式ページ・ファイルの取り寄せ・判定エンジン）は試験の側で答える。製品の画面は変えない。"""
import sys, os, io, json, base64, zipfile, threading, http.server, socketserver, functools, tempfile
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, ROOT, SHOTS

COMPANY = {"様式版": "3.0", "会社": {
    "名称": "さくら在宅ケア合同会社（実演用サンプル）", "法人名_正式名称": "さくら在宅ケア合同会社", "法人番号": "2012803009999",
    "代表者_役職": "代表社員", "代表者_氏名": "桜井 一郎", "連絡先_電話番号": "042-000-0099", "連絡先_担当者名": "桜井 花子",
    "本店所在地_郵便番号": "1890011", "本店所在地_都道府県": "東京都", "本店所在地_市区町村": "東村山市", "本店所在地_番地以下": "恩多町9丁目99番99号",
    "従業員数_合計": 35}, "事業": {"業種_大分類": "運輸業、郵便業"}, "機械足切り条件": {"対象地域": "東京都"}}

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'

def make_docx():
    def tc(t):
        return '<w:tc><w:p>' + ('<w:r><w:t>%s</w:t></w:r>' % t if t else '') + '</w:p></w:tc>'
    rows = [('名　称', ''), ('所在地', ''), ('代表者の職・氏名', '印'), ('電話番号', ''), ('法人番号', ''), ('補助金の額', '')]
    tbl = '<w:tbl>' + ''.join('<w:tr>%s%s</w:tr>' % (tc(a), tc(b)) for a, b in rows) + '</w:tbl>'
    body = '<w:p><w:r><w:t>様式第1号（交付申請書）</w:t></w:r></w:p>' + tbl + '<w:p><w:r><w:t>担当者氏名　</w:t></w:r></w:p><w:sectPr/>'
    doc = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document %s><w:body>%s</w:body></w:document>' % (W, body)
    b = io.BytesIO(); z = zipfile.ZipFile(b, 'w')
    z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
    z.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
    z.writestr('word/document.xml', doc); z.close()
    return b.getvalue()

def make_xlsx():
    ss = ['申請者の名称', '住所', '代表者', '電話']
    ssx = '<?xml version="1.0" encoding="UTF-8"?><sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" count="4" uniqueCount="4">' + ''.join('<si><t>%s</t></si>' % s for s in ss) + '</sst>'
    # 名称は B2:C2 に結合して、書く先は D2。住所は B3 の右の C3（ますの要素が無い）。代表者は B4、電話は B5
    rows = ('<row r="2"><c r="B2" t="s"><v>0</v></c><c r="C2"/><c r="D2" s="1"/></row>'
            '<row r="3"><c r="B3" t="s"><v>1</v></c></row>'
            '<row r="4"><c r="B4" t="s"><v>2</v></c><c r="C4"/></row>'
            '<row r="5"><c r="B5" t="s"><v>3</v></c><c r="C5"><v>123</v></c></row>')
    sheet = ('<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>%s</sheetData>'
             '<mergeCells count="1"><mergeCell ref="B2:C2"/></mergeCells></worksheet>') % rows
    b = io.BytesIO(); z = zipfile.ZipFile(b, 'w')
    z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/></Types>')
    z.writestr('xl/sharedStrings.xml', ssx); z.writestr('xl/worksheets/sheet1.xml', sheet); z.close()
    return b.getvalue()

PAGE = ('<html><body><h1>令和8年度 試験の補助金</h1>'
        '<a href="/files/koubo.pdf">公募要領（PDF）</a>'
        '<a href="/files/rei.docx">様式第1号 記入例</a>'
        '<a href="/files/youshiki1.docx">様式第1号 交付申請書</a>'
        '<a href="/files/youshiki2.pdf">様式第2号 事業計画書</a></body></html>')

DETAIL = {"id": "mlit-apptest", "title": "試験の補助金（申請書を作る）", "name": "試験の補助金",
          "front_subsidy_detail_page_url": "https://www.mlit.go.jp/test/page.html", "detail": "",
          "subsidy_catch_phrase": "", "subsidy_max_limit": None, "subsidy_rate": None, "use_purpose": "", "industry": "",
          "target_number_of_employees": "", "target_area_search": "全国", "target_area_detail": "",
          "acceptance_start_datetime": None, "acceptance_end_datetime": None,
          "application_guidelines": [], "outline_of_grant": [], "application_form": [], "ts_guidelines": []}

def make_pdf():
    """入力欄の無い1ページのPDF（英字の欄の名前「TEL:」だけ）。欄の名前の右に重ねて印字されるかを見る"""
    stream = b"BT /F1 12 Tf 72 700 Td (TEL:) Tj ET"
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out = b"%PDF-1.4\n"; offs = []
    for i, o in enumerate(objs):
        offs.append(len(out)); out += b"%d 0 obj\n" % (i + 1) + o + b"\nendobj\n"
    x = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % n for n in offs)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, x)
    return out

META = {'relay_version': '2026-12-01-01', 'read_version': 'r2', 'model': 'claude-sonnet-4-6'}
PLAN = {"plan": [{"text": "配車システムを導入し、待ち時間を短くする", "rec": True},
                 {"text": "乗務員の二種免許の取得を支える", "rec": True},
                 {"text": "高齢者の通院の足を確保する", "rec": False}],
        "amounts": [{"label": "控えめ", "total": 600000, "request": 300000, "basis": "上限額の半分"},
                    {"label": "標準", "total": 2000000, "request": 1000000, "basis": "補助率1/2"},
                    {"label": "上限いっぱい", "total": 4000000, "request": 2000000, "basis": "上限額"}],
        "amount_note": "添付する見積書の金額と同じにしてください。"}
ASKED = {}

def gate_answer(q):
    task = q.get('task')
    if task == 'app_plan':
        ASKED['plan'] = q.get('payload', {})
        return dict(META, text=json.dumps(PLAN, ensure_ascii=False))
    if task == 'app_fill':
        pl = q.get('payload', {}); ASKED['fill'] = pl
        fill = {}
        for f in pl.get('fields', []):
            if '補助金の額' in f['label']:
                fill[f['id']] = '1,000,000円'
        return dict(META, text=json.dumps({"fill": fill, "human": ["見積書の番号"]}, ensure_ascii=False))
    return {'portal': True, 'ok': True, 'items': [], 'records': []}

async def test(p):
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    errs = []
    docx = make_docx()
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
            await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps(gate_answer(q), ensure_ascii=False))
        async def mlit(route):
            await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'result': [DETAIL]}))
        async def fetchdoc(route):
            if route.request.method == 'OPTIONS':
                await route.fulfill(status=200, headers=CORS, body=''); return
            q = json.loads(route.request.post_data or '{}'); u = q.get('url', '')
            if u.endswith('page.html'):
                body = base64.b64encode(PAGE.encode('utf-8')).decode()
            elif u.endswith('youshiki1.docx'):
                body = base64.b64encode(docx).decode()
            else:
                await route.fulfill(status=404, content_type='application/json', headers=CORS, body=json.dumps({'error': 'none'})); return
            await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'base64': body, 'name': u.split('/')[-1]}))
        await pg.route('**/api/gate*', gate)
        await pg.route('**/api/mlit*', mlit)
        await pg.route('**/api/fetchdoc*', fetchdoc)
        await pg.add_init_script("localStorage.setItem('trisight_access_code','TEST');localStorage.setItem('trisight_open_trigate','1');localStorage.setItem('trisight_open_trigate_code','TEST');window.prompt=()=>'TEST';window.print=()=>{window.__printed=(window.__printed||0)+1;};"
                                 + "localStorage.setItem('trisight_dig_company', %s);" % json.dumps(json.dumps(COMPANY, ensure_ascii=False)))
        await pg.goto('http://127.0.0.1:%d/TriGate.html' % port); await pg.wait_for_timeout(1500)
        if await pg.query_selector('#ogGo'):
            await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
        # 一覧の1行を置いて「詳細」を押す（一覧そのものは発掘の試験の受け持ち）
        await pg.evaluate("""() => { const o = document.getElementById('digOut'); o.style.display = 'block';
          o.innerHTML = '<table><tbody><tr data-id="mlit-apptest"><td>試験の補助金</td><td></td><td></td><td></td><td><button class="rbtn" data-act="detail">詳細</button></td></tr></tbody></table>'; }""")
        await pg.click('#digOut button[data-act="detail"]')
        await pg.wait_for_selector('#digOut button[data-act="appform"]', timeout=15000)
        btn = await pg.query_selector('#digOut button[data-act="appform"]')
        assert (await btn.inner_text()).strip() == '申請書を作る', '「申請書を作る」の文字が違います'
        await btn.scroll_into_view_if_needed(); await btn.click()
        await pg.wait_for_selector('#digOut .tsAppGo', timeout=20000)
        notice = await pg.inner_text('#digOut .tsAppNotice')
        assert '作成者は、ご利用者ご本人です' in notice, '周知の文が出ていません'
        # 様式は記入例・要領を除いて自動で取り寄せる（記入例の docx・公募要領の PDF には取りに行かない）
        assert ASKED.get('plan'), '計画と金額の候補を判定エンジンに頼んでいません'
        labels = [f['label'] for f in ASKED['plan'].get('fields', [])]
        assert any('補助金の額' in x for x in labels), '金額の欄がAIに渡っていません：' + str(labels)
        assert not any('名称' == x or '所在地' == x for x in labels), '申請者の欄（企業基礎情報で書く欄）までAIに渡しています：' + str(labels)
        boxes = await pg.eval_on_selector_all('#digOut .tsAppPl', 'els => els.map(e => e.checked)')
        assert boxes == [True, True, False], '計画の候補の初めの選び方が違います：' + str(boxes)
        plan_txt = await pg.inner_text('#digOut .tsAppPlan')
        assert '計画書作成窓' in plan_txt and '事業費の総額 2,000,000円' in plan_txt, '金額の候補が出ていません：' + plan_txt
        assert '金額を自分で入れる' in plan_txt and '見積書の金額' in plan_txt, '「自分で入れる」と見積書の注意が出ていません'
        await pg.click('#digOut .tsAppGo')
        await pg.wait_for_selector('#digOut .tsAppReprint', timeout=20000)
        res = await pg.inner_text('#digOut .tsAppRes')
        assert '申請書一式を作りました' in res, '仕上がりが出ていません：' + res
        assert 'ご本人がご記入ください' in res and '見積書の番号' in res, 'ご本人が書く欄が知らされていません：' + res
        fl = ASKED.get('fill', {})
        assert fl.get('plan') == ['配車システムを導入し、待ち時間を短くする', '乗務員の二種免許の取得を支える'], '選んだ計画が渡っていません：' + str(fl.get('plan'))
        assert fl.get('amount') == {'total': 2000000, 'request': 1000000}, '選んだ金額（標準）が渡っていません：' + str(fl.get('amount'))
        assert (await pg.evaluate('window.__printed || 0')) >= 1, '印刷が呼ばれていません'
        area = await pg.inner_text('#tgAppPrintArea')
        assert '申請書一式の確認表' in area and 'さくら在宅ケア合同会社' in area and '1,000,000円' in area, '印刷用の写しに中身が入っていません'
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True)
            el = await pg.query_selector('#digOut .digdetail')
            await el.screenshot(path=os.path.join(SHOTS, 'TriGate_appform.png'))
        async with pg.expect_download() as dl:
            await pg.click('#digOut .tsAppSaveAll')
        d = await dl.value
        assert d.suggested_filename == '記入済_youshiki1.docx', '保存の名前が違います：' + d.suggested_filename
        xml = zipfile.ZipFile(await d.path()).read('word/document.xml').decode('utf-8')
        for want in ['さくら在宅ケア合同会社', '東京都東村山市恩多町9丁目99番99号', '代表社員　桜井 一郎', '042-000-0099', '2012803009999', '桜井 花子', '1,000,000円']:
            assert want in xml, 'Wordに「%s」が書き込まれていません' % want
        assert xml.index('代表社員　桜井 一郎') < xml.index('>印<'), '代表者が「印」の前に入っていません'
        assert '実演用サンプル' not in xml, '正式名称でなく画面用の名称が入っています'
        # Excel と PDF（手元のファイルを入れる口）。入れると一式に足して、計画書作成窓からやり直す
        tmp = tempfile.mkdtemp()
        xp = os.path.join(tmp, '様式第3号.xlsx'); open(xp, 'wb').write(make_xlsx())
        pp = os.path.join(tmp, 'yoshiki4.pdf'); open(pp, 'wb').write(make_pdf())
        await pg.set_input_files('#digOut .tsAppFile', [xp, pp])
        await pg.wait_for_selector('#digOut .tsAppGo', timeout=20000)
        await pg.click('#digOut .tsAppGo')
        await pg.wait_for_selector('#digOut .tsAppSaveAll', timeout=20000)
        res = await pg.inner_text('#digOut .tsAppRes')
        assert '様式3点' in res, '一式の数が違います：' + res
        ov = await pg.eval_on_selector_all('#tgAppPrintArea .tgapp-pdf .tgapp-ov', 'els => els.map(e => e.innerText)')
        assert '042-000-0099' in ov, 'PDFの「TEL:」の右に電話が重なっていません：' + str(ov)
        async with pg.expect_download() as dl:
            await pg.click('#digOut .tsAppSaveAll')
        d = await dl.value
        assert d.suggested_filename.startswith('申請書一式_') and d.suggested_filename.endswith('.zip'), '一式の保存の名前が違います：' + d.suggested_filename
        z = zipfile.ZipFile(await d.path())
        xn = [n for n in z.namelist() if n.endswith('.xlsx')][0]
        sx = zipfile.ZipFile(io.BytesIO(z.read(xn))).read('xl/worksheets/sheet1.xml').decode('utf-8')
        assert 'r="D2"' in sx and sx.index('さくら在宅ケア合同会社') > sx.index('r="D2"'), '結合のますの右（D2）に名称が入っていません'
        assert '<v>123</v>' in sx, '埋まっていたます（C5）を書き換えています'
        assert sx.index('r="C3"') < sx.index('東京都東村山市'), '住所の右（C3）に書かれていません'
        assert not errs, '画面の中で誤りが出ました：' + errs[0]
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
