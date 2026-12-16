# -*- coding: utf-8 -*-
"""公募要領を読み取って獲得の予定表を作る（2026-12-14・宏史さんが承認した施策）の試験
・トライゲイトの獲得スケジュールの引き出しで、取ると決まった制度のうち逆算工程の無いもの（受給計画書の「進める」で作ったカード）に
  「公募要領を読み取って獲得の予定表を作る」が出る
・公募要領の在りかが発掘結果から取れる制度は、押すと取り寄せて読み取り、逆算工程と必要書類がカードの工程（tt_steps）に入れ替わる
  （日付まであるものはその日／日付の無い当社の工程は申請書を最終確認する日／必要書類は書類をそろえ終える日、逆算工程に日付があればその日／
   担当の欄があればそれ、無ければ文の判定／締切の行は入らない／題名が同じ前の工程のidを引き継ぐ／印 tt_source='youryou'）
・2026-12-15-07：交付決定の後の作業（変更交付申請・補助金請求など）で期日が読めないものは、締切の前の決まった日を入れず日付を空にし、予定表には出さない
・在りかが取れない制度は、URLかPDFを入れる欄が出て、PDFを入れると読み取る（年の無い日付は締切より前の日として読む）
・トライタイム：読み取った制度は書類ごと・日ごとの工程で、やり残しに出る（月単位の工程は出ない）。済の状態は引き継がれる。
  まだ読み取っていない制度の工程が並ぶときだけ、読み取りを勧める1行が添えられる
・画面の中で誤りが出ない
中継への問い合わせは試験の側で答えを作る。試験の会社・制度は架空。"""
import sys, os, json, base64, datetime, tempfile, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT, SHOTS

T = datetime.date.today()
def d(n): return (T + datetime.timedelta(days=n)).isoformat()
def md(n): x = T + datetime.timedelta(days=n); return '%d/%d' % (x.month, x.day)

CO = '架空交通株式会社'
OLD_A = [{"id": "t1", "title": "見積書の取得のご準備", "who": "御社", "due": d(-5), "est": False, "kind": "plan"},
         {"id": "d2", "title": "賃金台帳", "who": "御社", "due": d(-2), "est": False, "kind": "doc"}]
OLD_C = [{"id": "t1", "title": "必要書類のご準備", "who": "御社", "due": d(-2), "est": False, "kind": "plan"}]
def card(cid, name, due, steps):
    return {"id": cid, "source_product": "TriGate®", "source_detail": "受給計画書（TriPlan）", "auth_code": "TEST", "company_name": CO,
            "program_name": name, "deadlines": [due], "reverse_tasks": [], "required_documents": [], "verify_items": [], "status": "未着手", "tt_steps": steps}
INBOX = [card("TP-KY-a1", "架空の設備導入補助金", d(40), OLD_A), card("TP-KY-b2", "架空の人材育成助成金", d(50), []), card("TP-KY-c3", "架空の省力化補助金", d(60), OLD_C)]
KESSAI = {"TP-KY-a1": "go", "TP-KY-b2": "go", "TP-KY-c3": "go"}
MGMT = [{"id": "josei", "tgStep": {"TP-KY-a1": {"d2": {"st": "done", "at": d(-1)}}}}]
DIG = {"rows": [{"id": "a1", "title": "架空の設備導入補助金", "ts_guidelines": [{"label": "公募要領", "name": "公募要領.pdf", "url": "https://example.invalid/kakuu/youryou_a.pdf"}]}]}

READ_A = {"program_name": "架空の設備導入補助金", "issuer": "架空省", "summary": "試験", "deadlines": [{"label": "申請締切", "date_text": d(40), "date_iso": d(40), "type": "必着", "is_absolute": True}],
          "reverse_tasks": [{"due_text": d(-3) + "まで", "action": "GビズIDプライムを取得する", "who": "御社", "must_verify": False},
                            {"due_text": d(10) + "まで", "action": "見積書を2社から取得する", "must_verify": False},
                            {"due_text": "交付申請の前に", "action": "交付申請書を作成する", "must_verify": False},
                            {"due_text": d(30) + "まで", "action": "申請書をご提出いただく", "must_verify": False},
                            {"due_text": d(40), "action": "締切", "must_verify": False},
                            {"due_text": "交付決定後、計画に変更が生じたとき", "action": "変更交付申請書を事務局に提出し、変更交付決定を受ける", "must_verify": False},
                            {"due_text": "事業完了後30日以内", "action": "補助金請求書を提出する", "must_verify": False}],
          "required_documents": [{"name": "賃金台帳", "note": ""}, {"name": "見積書（2社）", "note": ""}, {"name": "履歴事項全部証明書", "note": "3か月以内"}],
          "verify_items": [{"item": "試験の確認事項", "why": "試験", "contact": ""}]}
READ_B = {"program_name": "架空の人材育成助成金", "issuer": "架空局", "summary": "試験", "deadlines": [],
          "reverse_tasks": [{"due_text": md(5) + "まで", "action": "職業訓練計画を作成する", "must_verify": False}],
          "required_documents": ["出勤簿"], "verify_items": []}

def make_pdf(path, tag):
    # 点検の環境に無い部品（reportlab）を使わず、文字の入った最小のPDFを手で組む（2026-12-14 機械の点検で落ちたため）
    text = ''.join('BT /F1 11 Tf 50 %d Td (KAKUU YOURYOU %s line %d : this is a fictional guideline for the test only.) Tj ET\n' % (780 - i * 20, tag, i) for i in range(8)).encode('latin-1')
    objs = [b'<< /Type /Catalog /Pages 2 0 R >>', b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
            b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>',
            b'<< /Length %d >>\nstream\n' % len(text) + text + b'endstream', b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
    out = b'%PDF-1.4\n'; offs = []
    for i, o in enumerate(objs):
        offs.append(len(out)); out += b'%d 0 obj\n' % (i + 1) + o + b'\nendobj\n'
    x = len(out)
    out += b'xref\n0 %d\n0000000000 65535 f \n' % (len(objs) + 1) + b''.join(b'%010d 00000 n \n' % o for o in offs)
    out += b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objs) + 1, x)
    open(path, 'wb').write(out)
    return out

def seed_js(inbox):
    return ("(function(){ if(sessionStorage.getItem('seeded')) return; sessionStorage.setItem('seeded','1');"
            "localStorage.setItem('tritask_inbox', %s); localStorage.setItem('tg_kessai', %s); localStorage.setItem('tritime_mgmt', %s);"
            % tuple(json.dumps(json.dumps(x, ensure_ascii=False), ensure_ascii=False) for x in (inbox, KESSAI, MGMT)))

async def shot_it(pg, name, fname):
    # 引き出しの中の制度の欄を見える所へ出し、その範囲を写す（引き出しは描き直されることがあるため、要素ではなく範囲で写す）
    r = await pg.evaluate("(function(n){ var e = [].filter.call(document.querySelectorAll('#tgSchBody .it'), function(x){ return x.innerText.indexOf(n) >= 0; })[0]; e.scrollIntoView({ block:'start' }); var b = e.getBoundingClientRect(); return { x:b.left, y:b.top, width:b.width, height:Math.min(b.height, innerHeight - b.top) }; })(%s)" % json.dumps(name, ensure_ascii=False))
    await pg.screenshot(path=os.path.join(SHOTS, fname), clip=r)

CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}

async def test(p):
    tmp = tempfile.mkdtemp()
    pdf_a = make_pdf(os.path.join(tmp, 'youryou_a.pdf'), 'PLAN-A')
    make_pdf(os.path.join(tmp, 'youryou_b.pdf'), 'PLAN-B')
    # 1. トライゲイト（file:// で開くと本番へ飛ぶ作りのため、手元の http で開く。開き方は test_TriGate_sch_close.py と同じ）
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    ex = {}; asked = []
    try:
        ctx = await b.new_context(viewport={'width': 1600, 'height': 1000}, service_workers='block')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        async def gate(route):
            rq = route.request
            if rq.method == 'OPTIONS':
                await route.fulfill(status=204, headers=CORS); return
            body = {}
            try: body = json.loads(rq.post_data or '{}')
            except Exception: pass
            if body.get('task') == 'read':
                pl = body.get('payload') or {}; asked.append(pl)
                ans = READ_A if 'PLAN-A' in (pl.get('text') or '') else READ_B
                await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps(
                    {'text': json.dumps(ans, ensure_ascii=False), 'relay_version': ex.get('relay'), 'read_version': ex.get('readV'), 'model': ex.get('model')}, ensure_ascii=False)); return
            await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
        async def fetchdoc(route):
            if route.request.method == 'OPTIONS':
                await route.fulfill(status=204, headers=CORS); return
            await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'base64': base64.b64encode(pdf_a).decode(), 'name': '公募要領.pdf'}))
        async def box(route):
            rq = route.request
            if rq.method == 'OPTIONS':
                await route.fulfill(status=204, headers=CORS); return
            body = {}
            try: body = json.loads(rq.post_data or '{}')
            except Exception: pass
            if body.get('op') in ('read_get', 'read_put'):
                await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'box_version': ex.get('box'), 'hit': False})); return
            await route.abort()
        await pg.route('**/api/gate*', gate); await pg.route('**/api/fetchdoc*', fetchdoc); await pg.route('**/api/box*', box)  # 中継の呼び先には ?p=trigate が付くため、後ろを * で受ける
        # 準備の書き込みは add_init_script で入れる（開き直す直前の書き込みが試験用のブラウザで見えなくなることがあるため）
        await pg.add_init_script("localStorage.setItem('trisight_access_code','TEST');localStorage.setItem('trisight_open_trigate','1');localStorage.setItem('trisight_open_trigate_code','TEST');window.prompt=()=>'TEST';"
                                 + seed_js(INBOX) + "localStorage.setItem('trisight_dig_saved', %s); })();" % json.dumps(json.dumps(DIG, ensure_ascii=False), ensure_ascii=False))
        await pg.goto('http://127.0.0.1:%d/TriGate.html' % port); await pg.wait_for_timeout(1500)
        if await pg.query_selector('#ogGo'):
            await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
        ex.update(await pg.evaluate("window.TS_EXPECT"))
        await pg.click('#tgSchTab', force=True); await pg.wait_for_timeout(600)
        btns = await pg.evaluate("[].map.call(document.querySelectorAll('#tgSchBody [data-yr]'), function(e){ return e.getAttribute('data-yr') + '|' + e.textContent; })")
        assert sorted(btns) == sorted(['%s|公募要領を読み取って獲得の予定表を作る' % i for i in ('TP-KY-a1', 'TP-KY-b2', 'TP-KY-c3')]), '読み取りのボタンの出方が合いません：%s' % btns
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'TriGate_yoteihyo_mae.png'))
        # 在りかが取れる制度：押すと取り寄せて読み取る
        await pg.click('[data-yr="TP-KY-a1"]')
        for _ in range(40):
            if await pg.evaluate("!!document.querySelector('#tgSchBody') && document.querySelector('#tgSchBody').innerText.indexOf('公募要領から作った書類ごとの予定表') >= 0"): break
            await pg.wait_for_timeout(300)
        inbox = json.loads(await pg.evaluate("localStorage.getItem('tritask_inbox')") or '[]')
        a = [x for x in inbox if x['id'] == 'TP-KY-a1'][0]
        assert a.get('tt_source') == 'youryou', '読み取った後のカードに印（tt_source）が付いていません：%s' % (await pg.evaluate("document.getElementById('tgSchBody').innerText"))[-600:]
        st = {x['title']: x for x in a['tt_steps']}
        assert set(st) == {'GビズIDプライムを取得する', '見積書を2社から取得する', '交付申請書を作成する', '申請書をご提出いただく', '賃金台帳', '見積書（2社）', '履歴事項全部証明書',
                           '変更交付申請書を事務局に提出し、変更交付決定を受ける', '補助金請求書を提出する'}, '工程の中身が合いません（締切の行と月単位の工程は入らないはず）：%s' % list(st)
        assert st['GビズIDプライムを取得する']['who'] == '御社' and st['GビズIDプライムを取得する']['due'] == d(-3), '担当の欄がある工程：%s' % st['GビズIDプライムを取得する']
        # 2026-12-15-13（宏史さんの指摘 22:05）：見積の取得は申請者の名義で行うので御社
        assert st['見積書を2社から取得する']['who'] == '御社' and st['見積書を2社から取得する']['due'] == d(10), '日付まである工程：%s' % st['見積書を2社から取得する']
        assert st['交付申請書を作成する']['who'] == '当社' and st['交付申請書を作成する']['due'] == d(33), '日付の無い当社の工程は申請書を最終確認する日（締切の7日前）のはず：%s' % st['交付申請書を作成する']
        assert st['申請書をご提出いただく']['who'] == '御社' and st['申請書をご提出いただく']['due'] == d(30), '文で御社と分かる工程：%s' % st['申請書をご提出いただく']
        assert st['賃金台帳']['who'] == '御社' and st['賃金台帳']['due'] == d(26), '必要書類は書類をそろえ終える日（締切の14日前）のはず：%s' % st['賃金台帳']
        assert st['見積書（2社）']['due'] == d(10), '逆算工程に日付がある書類はその日のはず：%s' % st['見積書（2社）']
        # 2026-12-15-07：交付決定の後の作業で期日が読めないものは、締切の前の決まった日を入れず日付を空にする（工程には残る）
        for k in ('変更交付申請書を事務局に提出し、変更交付決定を受ける', '補助金請求書を提出する'):
            assert st[k]['due'] == '', '交付決定の後の作業が、申請締切より前の日に置かれています：%s' % st[k]
        assert st['賃金台帳']['id'] == 'd2', '題名が同じ前の工程のidが引き継がれていません：%s' % st['賃金台帳']
        assert 't1' not in [x['id'] for x in a['tt_steps']], '引き継げない前の工程（月単位）が残っています'
        assert a['reverse_tasks'] == [] and a['deadlines'] == [d(40)] and a['program_name'] == '架空の設備導入補助金', 'カードの締切・名前が変わっています：%s' % {k: a[k] for k in ('reverse_tasks', 'deadlines', 'program_name')}
        assert len(asked) == 1 and asked[0].get('premise') == '' and asked[0].get('focus') == '', '中継の read の呼び方が合いません：%s' % [{k: v for k, v in x.items() if k != 'text'} for x in asked]
        assert not await pg.query_selector('[data-yr="TP-KY-a1"]'), '読み取った後も、読み取りのボタンが出ています'
        # 在りかが取れない制度：URLかPDFを入れる欄が出て、PDFを入れると読み取る
        await pg.click('[data-yr="TP-KY-b2"]'); await pg.wait_for_timeout(600)
        t = await pg.evaluate("document.getElementById('tgSchBody').innerText")
        assert '公募要領のURLを入れるか、PDFを選んでください' in t and await pg.query_selector('input[data-yrurl="TP-KY-b2"]'), '在りかが取れない制度に、URLかPDFを入れる欄が出ません：' + t[:400]
        if SHOTS:
            await shot_it(pg, '架空の人材育成助成金', 'TriGate_yoteihyo_ireru.png')
        await pg.set_input_files('input[data-yrpdf="TP-KY-b2"]', os.path.join(tmp, 'youryou_b.pdf'))
        for _ in range(40):
            inbox = json.loads(await pg.evaluate("localStorage.getItem('tritask_inbox')") or '[]')
            bb = [x for x in inbox if x['id'] == 'TP-KY-b2'][0]
            if bb.get('tt_source') == 'youryou': break
            await pg.wait_for_timeout(300)
        assert bb.get('tt_source') == 'youryou', 'PDFを入れても読み取られません：' + (await pg.evaluate("document.getElementById('tgSchBody').innerText"))[:400]
        sb = {x['title']: x for x in bb['tt_steps']}
        assert sb.get('職業訓練計画を作成する', {}).get('due') == d(5) and sb.get('出勤簿', {}).get('due') == d(36), '年の無い日付・書類の期限：%s' % sb
        await pg.wait_for_timeout(300)
        if SHOTS:
            await shot_it(pg, '架空の人材育成助成金', 'TriGate_yoteihyo_ato.png')
        assert not errs, 'トライゲイトの画面の中で誤り：%s' % errs
        inbox = json.loads(await pg.evaluate("localStorage.getItem('tritask_inbox')") or '[]')
        # 2026-12-15-07：予定表（TriTimeCal.html）に、日付の空の交付決定の後の作業は出ない（申請前の作業は出る）
        await pg.goto('http://127.0.0.1:%d/TriTimeCal.html?co=%s' % (port, CO)); await pg.wait_for_selector('#calBox[data-month]', timeout=8000)
        cal = ''
        for _ in range(4):
            cal += await pg.evaluate("[].map.call(document.querySelectorAll('#cal .ttcC'), function(e){ return e.innerText; }).join('｜')") + '｜'
            await pg.click('#nextMon'); await pg.wait_for_timeout(80)
        assert '架空の設備導入補助金：見積書を2社から取得する' in cal, '予定表に申請前の作業が出ません：%s' % cal
        assert '変更交付' not in cal and '補助金請求書' not in cal, '予定表に、日付の無い交付決定の後の作業が出ています：%s' % cal
        assert not errs, '予定表の画面の中で誤り：%s' % errs
    finally:
        await b.close(); srv.shutdown()
    # 2. トライタイム（経営企画事務職・管理者）
    s = Screen(); pg = await s.open(p, 'TriTime.html', w=1300, h=1000)
    try:
        await pg.context.add_init_script(seed_js(inbox) + """
          localStorage.setItem('tritime_staff', '[]'); localStorage.setItem('tritime_patients', '[]'); localStorage.setItem('tritime_weekly', '[]');
          localStorage.setItem('tritime_events', '[]'); localStorage.setItem('tritime_settings', JSON.stringify({ work:{} }));
          localStorage.setItem('tritime_device', JSON.stringify({ share:false })); localStorage.setItem('tritime_dept', 'office'); })();""")
        await pg.reload(); await pg.wait_for_timeout(2500)
        for _ in range(20):
            if await pg.evaluate("(function(e){ return !!e && e.style.display !== 'none'; })(document.getElementById('cardJsTodo'))"): break
            await pg.wait_for_timeout(300)
        t = await pg.evaluate("(document.getElementById('jsTodo')||{}).innerText||''")
        assert '【御社】GビズIDプライムを取得する' in t, '読み取った制度の日ごとの工程が、やり残しに出ません：' + t
        assert '見積書の取得のご準備' not in t, '読み取った制度の月単位の工程が、まだ出ています：' + t
        assert '架空の省力化補助金' in t and '公募要領を読み取ると、書類ごとの予定表になります（トライゲイトの獲得スケジュールの引き出しで読み取ってください）' in t, 'まだ読み取っていない制度の工程に、読み取りを勧める1行が添えられていません：' + t
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True)
            r = await pg.evaluate("(function(){ var e = document.getElementById('cardJsTodo'); e.scrollIntoView({ block:'start' }); var b = e.getBoundingClientRect(); return { x:b.left, y:b.top, width:b.width, height:Math.min(b.height, innerHeight - b.top) }; })()")
            await pg.screenshot(path=os.path.join(SHOTS, 'TriTime_yoteihyo_yarinokoshi.png'), clip=r)
        mg = [x for x in json.loads(await pg.evaluate("localStorage.getItem('tritime_mgmt')") or '[]') if x and x.get('id') == 'josei'][0]
        ga = [g for g in mg.get('tg', []) if g['id'] == 'TP-KY-a1'][0]
        assert ga.get('src') == 'youryou', 'トライタイムの写しに、読み取りから作った印が入っていません：%s' % ga
        assert [x['id'] for x in ga['steps'] if x['title'] == '賃金台帳'] == ['d2'] and mg['tgStep']['TP-KY-a1']['d2']['st'] == 'done', '前の工程の「済」が、題名が同じ新しい工程に引き継がれていません'
        # まだ読み取っていない制度の工程が無くなれば、1行は消える（届いている→確かめて済にする）
        await pg.click('[data-jsst="recv"][data-jsk="TP-KY-c3|t1"]'); await pg.wait_for_timeout(500)
        await pg.click('[data-jsst="done"][data-jsk="TP-KY-c3|t1"]'); await pg.wait_for_timeout(500)
        t = await pg.evaluate("(document.getElementById('jsTodo')||{}).innerText||''")
        assert 'GビズIDプライムを取得する' in t and '公募要領を読み取ると' not in t, '読み取った制度の工程だけのときに、読み取りを勧める1行が残っています：' + t
        assert not s.errs, 'トライタイムの画面の中で誤り：%s' % s.errs
    finally:
        await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
