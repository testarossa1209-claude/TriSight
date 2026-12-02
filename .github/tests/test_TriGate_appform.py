# -*- coding: utf-8 -*-
"""トライゲイトの「申請書を作る」の試験（2026-12-02・宏史さん「申請書を出力できるところまでが出来るボタンをつけて下さい」）
・制度の詳細を開くと「申請書」の行に「申請書を作る」ボタンが出る
・押すと公式ページに並ぶファイルから申請様式を上に並べ（記入例・要領は下げる）、周知の文が出る
・Word の様式を選ぶと、表の空いたますに申請者の名称・所在地・代表者・電話・法人番号が書き込まれ、保存のボタンが出る
・Excel の様式（結合したます付き）を手元から入れると、結合の右の空いたますに書き込まれる
・PDF を入れると、書き込めない理由と代わりの手順（原本と一覧の印刷）が出る
中継（詳細・公式ページ・ファイルの取り寄せ）は試験の側で答える。製品の画面は変えない。"""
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
            await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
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
        await pg.add_init_script("localStorage.setItem('trisight_access_code','TEST');localStorage.setItem('trisight_open_trigate','1');localStorage.setItem('trisight_open_trigate_code','TEST');window.prompt=()=>'TEST';"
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
        await pg.wait_for_selector('#digOut .tsAppPick', timeout=15000)
        notice = await pg.inner_text('#digOut .tsAppNotice')
        assert '作成者は、ご利用者ご本人です' in notice, '周知の文が出ていません'
        picks = await pg.eval_on_selector_all('#digOut .tsAppPick', 'els => els.map(e => e.innerText)')
        assert '交付申請書' in picks[0], '申請様式（Word）が先頭に来ていません：' + str(picks)
        assert not any('公募要領' in x for x in picks), '公募要領が様式の候補に混ざっています：' + str(picks)
        assert any('記入例' in x for x in picks), '記入例の印が出ていません：' + str(picks)
        await pg.click('#digOut .tsAppPick[data-i="0"]')
        await pg.wait_for_selector('#digOut .tsAppSave', timeout=15000)
        res = await pg.inner_text('#digOut .tsAppRes')
        assert '様式に書き込みました（6か所）' in res, '書き込んだ数が違います：' + res
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True)
            el = await pg.query_selector('#digOut .digdetail')
            await el.screenshot(path=os.path.join(SHOTS, 'TriGate_appform.png'))
        async with pg.expect_download() as dl:
            await pg.click('#digOut .tsAppSave')
        d = await dl.value
        assert d.suggested_filename == '記入済_youshiki1.docx', '保存の名前が違います：' + d.suggested_filename
        path = await d.path()
        xml = zipfile.ZipFile(path).read('word/document.xml').decode('utf-8')
        for want in ['さくら在宅ケア合同会社', '東京都東村山市恩多町9丁目99番99号', '代表社員　桜井 一郎', '042-000-0099', '2012803009999', '桜井 花子']:
            assert want in xml, 'Wordに「%s」が書き込まれていません' % want
        assert xml.index('代表社員　桜井 一郎') < xml.index('>印<'), '代表者が「印」の前に入っていません'
        assert '実演用サンプル' not in xml, '正式名称でなく画面用の名称が入っています'
        # Excel（手元のファイルを入れる口）
        tmp = tempfile.mkdtemp()
        xp = os.path.join(tmp, '様式第3号.xlsx'); open(xp, 'wb').write(make_xlsx())
        await pg.set_input_files('#digOut .tsAppFile', xp)
        await pg.wait_for_function("() => /記入済_様式第3号/.test((document.querySelector('#digOut .tsAppSave')||{}).getAttribute ? document.querySelector('#digOut .tsAppSave').getAttribute('download') : '')", timeout=15000)
        res = await pg.inner_text('#digOut .tsAppRes')
        assert '様式に書き込みました（3か所）' in res, 'Excelの書き込み数が違います：' + res
        assert '電話番号' in res and '書き込めなかった' in res, '書き込めなかった項目（電話）が知らされていません：' + res
        async with pg.expect_download() as dl:
            await pg.click('#digOut .tsAppSave')
        sx = zipfile.ZipFile(await (await dl.value).path()).read('xl/worksheets/sheet1.xml').decode('utf-8')
        assert 'r="D2"' in sx and sx.index('さくら在宅ケア合同会社') > sx.index('r="D2"'), '結合のますの右（D2）に名称が入っていません'
        assert '<v>123</v>' in sx, '埋まっていたます（C5）を書き換えています'
        assert sx.index('r="C3"') < sx.index('東京都東村山市'), '住所の右（C3）に書かれていません'
        # PDF（書き込めない形式）
        pp = os.path.join(tmp, '様式第2号.pdf'); open(pp, 'wb').write(b'%PDF-1.4\n%%EOF\n')
        await pg.set_input_files('#digOut .tsAppFile', pp)
        await pg.wait_for_function("() => /直接は書き込めません/.test(document.querySelector('#digOut .tsAppRes').innerText)", timeout=15000)
        res = await pg.inner_text('#digOut .tsAppRes')
        assert '理由' in res and '書き写す内容の一覧を印刷する' in res, 'PDFのときの理由と代わりの手順が出ていません：' + res
        assert not errs, '画面の中で誤りが出ました：' + errs[0]
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
