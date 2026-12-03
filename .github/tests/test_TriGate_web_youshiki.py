# -*- coding: utf-8 -*-
"""トライゲイトの「申請書を作る」の、様式ありのWeb申請の試験（2026-12-03・宏史さんの決定「A方式」）
実例：交通DX・GX補助金のバリアフリー化設備等整備事業（UDタクシー）は、事務局のページに拡張子の無いリンク
「事業申請書一括ダウンロード（バリアフリー、2.46MB）」でZIPの様式一式があり、特設Webサイトでアカウント登録→交付申請フォームに添付して出す。
・拡張子の無い様式のリンクを拾い、ZIPを開いて中の様式（Word）を読む。記入例は外す
・ほかの事業の様式（「事業申請書一括ダウンロード（配車システム、1.2MB）」）は取り寄せない
・「アカウント登録」の案内があるので、様式をデータで作りWebで添付して出す制度だと知らせる
・ボタンは「この内容で申請書類（データ）とWeb申請の一覧を作る」。押すと様式に書き込み、印刷はせず、
  打ち込む一覧・添付書類の一覧と「添付する申請書類を保存する（ファイル一式）」が出る。保存したZIPに記入済みの様式が入る
・AIの答えが2つのデータに分かれていても、後ろに文が付いていても読める（2026-12-03-10）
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
          "ts_guidelines": [{"url": "https://www.kotsu-dxgx-hojo.go.jp/files/koubo.pdf", "label": "公募要領", "name": "koubo.pdf"}]}
META = {'relay_version': '2026-12-01-01', 'read_version': 'r2', 'model': 'claude-sonnet-4-6'}
ASKED = {'fetched': []}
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
            else:
                await route.fulfill(status=404, content_type='application/json', headers=CORS, body=json.dumps({'error': 'none'})); return
            await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'base64': body, 'name': name}))
        await pg.route('**/api/gate*', gate)
        await pg.route('**/api/mlit*', mlit)
        await pg.route('**/api/fetchdoc*', fetchdoc)
        await pg.add_init_script("try{localStorage.setItem('trisight_access_code','TEST');localStorage.setItem('trisight_open_trigate','1');localStorage.setItem('trisight_open_trigate_code','TEST');window.prompt=()=>'TEST';window.print=()=>{window.__printed=(window.__printed||0)+1;};"
                                 + "localStorage.setItem('trisight_dig_company', %s);}catch(_){}" % json.dumps(json.dumps(COMPANY, ensure_ascii=False)))
        await pg.goto('http://127.0.0.1:%d/TriGate.html' % port); await pg.wait_for_timeout(1500)
        if await pg.query_selector('#ogGo'):
            await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
        await pg.evaluate("""() => { const o = document.getElementById('digOut'); o.style.display = 'block';
          o.innerHTML = '<table><tbody><tr data-id="mlit-bftest"><td>バリアフリー化設備等整備事業</td><td></td><td></td><td></td><td><button class="rbtn" data-act="detail">詳細</button></td></tr></tbody></table>'; }""")
        await pg.click('#digOut button[data-act="detail"]')
        await pg.wait_for_selector('#digOut button[data-act="appform"]', timeout=15000)
        await pg.click('#digOut button[data-act="appform"]')
        await pg.wait_for_selector('#digOut .tsAppGo', timeout=20000)
        f = ASKED['fetched']
        assert any(u.endswith('barrier_free') for u in f), '拡張子の無い様式のリンク（ZIP）を取り寄せていません：' + json.dumps(f)
        assert not any(u.endswith('haisha') for u in f), 'ほかの事業（配車システム）の様式を取り寄せています'
        note = await pg.inner_text('#digOut .tsAppWebNote')
        assert '様式をデータで作り、事務局の申請システム（Web）に添付して出す制度です' in note, '様式ありのWeb申請だと知らせていません：' + note
        go = (await pg.inner_text('#digOut .tsAppGo')).strip()
        assert go == 'この内容で申請書類（データ）とWeb申請の一覧を作る', 'ボタンの文字が違います：' + go
        await pg.click('#digOut .tsAppGo')
        await pg.wait_for_selector('#digOut .tsAppWebFiles', timeout=20000)
        labels = [x.get('label', '') for x in ASKED.get('fill', {}).get('fields', [])]
        assert any('補助金の額' in l for l in labels), 'ZIPの中の様式の欄を判定エンジンへ渡していません：' + json.dumps(labels, ensure_ascii=False)
        assert 'KOUBO-BF' in ASKED.get('web', {}).get('yoryo', ''), '公募要領の中身をWeb申請の一覧づくりに渡していません'
        assert (await pg.evaluate('window.__printed || 0')) == 0, '様式ありのWeb申請で印刷を呼んでいます'
        res = await pg.inner_text('#digOut .tsAppRes')
        assert '申請書類（データ 1点）と' in res and 'Web申請の一覧を作りました' in res, '見出しが違います：' + res
        assert '様式第1号_交付申請書.docx' in res and '記入例' not in res.split('④')[1].split('添付する見積書')[0], '添付する申請書の欄が違います：' + res
        assert '車両の型式' in res and '事業者番号' in res, 'ご本人が書く欄が知らされていません'
        async with pg.expect_download() as dl:
            await pg.click('#digOut .tsAppWebFiles')
        d = await dl.value
        assert d.suggested_filename.startswith('申請書類一式_') and d.suggested_filename.endswith('.zip'), '保存の名前が違います：' + d.suggested_filename
        z = zipfile.ZipFile(open(await d.path(), 'rb'))
        names = z.namelist()
        assert names == ['記入済_様式第1号_交付申請書.docx'], 'ファイル一式の中身が違います：' + json.dumps(names, ensure_ascii=False)
        x = zipfile.ZipFile(io.BytesIO(z.read(names[0]))).read('word/document.xml').decode('utf-8')
        assert '600,000円' in x and '久富交通株式会社' in x, '記入済みの様式に書き込みが入っていません'
        # 2026-12-03-10：AIの答えが2つのデータに分かれている・後ろに文が付いている・文字列の中に括弧がある場合も読める
        j = await pg.evaluate("""() => [tsAppJson('{"fill":{"a":"1"}}\\n{"human":["車両の型式"]}'),
            tsAppJson('```json\\n{"fill":{"b":"x}y{"}}\\n```\\n以上です。'), tsAppJson('{"plan":[{"text":"A"}]}')]""")
        assert j[0] == {'fill': {'a': '1'}, 'human': ['車両の型式']}, 'データが2つに分かれた答えを読めません：' + json.dumps(j[0], ensure_ascii=False)
        assert j[1] == {'fill': {'b': 'x}y{'}} and j[2] == {'plan': [{'text': 'A'}]}, '後ろに文が付いた答え・ふつうの答えを読めません：' + json.dumps(j, ensure_ascii=False)
        assert not errs, '画面の中で誤りが出ました：' + errs[0]
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
