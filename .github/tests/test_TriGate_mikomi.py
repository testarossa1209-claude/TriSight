# -*- coding: utf-8 -*-
"""トライゲイトの見込みの予定の試験（2026-12-15-04・宏史さんの決定）
①締切を過ぎた（前年度の）公募で「この補助金を取る」→公募要領を STEP 2 で読み取る：
  あずさが「これは前年度の公募で、締切は過ぎています。今年度の予定は見込みで組みます。」と伝え、工程の日付が1年後ろ・全部が見込み（est）になり、
  申請締切も1年後ろの見込みになる。予定表の画面（TriTimeCal.html）では（見込み）付きで、今月以降の月に出る
②締切が今日以降の公募は、これまでどおり（ずらさない・見込みにしない）
③締切の日付が読めない公募は、ずらさず、あずさが「締切の日付が読めませんでした。日付を確かめてください。」と伝える
④見込みの制度で今年度の公募要領を読み取ると、同じカードのまま本当の日付の工程に置き換わり、見込みの印が外れ、取ると決まった印（go）が残る。
  今年度の公募は別の制度の id（制度名は年度の部分だけが違う）で出る
⑤見込みの制度の今年度の公募が発掘の結果（画面を開いたときに呼び戻した結果）に出ると、あずさが「〇〇の今年度の公募が出ました。公募要領を読み取ってください。」と知らせ、
  その制度の詳細を開いて公募要領のボタンを光らせる
⑥画面の中で誤りが出ない
日付はすべて試験の中で今日から作る。中継（詳細・取り寄せ・読み取り）は page.route で答え、声は切にする。開き方は test_TriGate_seiri_azusa.py と同じ。試験の会社・制度は架空。"""
import sys, os, json, base64, datetime
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, SHOTS
from test_TriTimeCal_kyotsu import serve, page, CORS

CO = '架空見込商事株式会社'
COMPANY = {"様式版": "3.0", "会社": {"名称": CO, "本店所在地_都道府県": "東京都"}, "事業": {"業種_大分類": "運輸業、郵便業"}}
TODAY = datetime.date.today()
def ymd(d): return d.strftime('%Y-%m-%d')
def jp(d): return '%d年%d月%d日' % (d.year, d.month, d.day)
def plus1(d):
    try: return d.replace(year=d.year + 1)
    except ValueError: return d.replace(year=d.year + 1, day=28)

OLD_END = TODAY - datetime.timedelta(days=60)     # 前年度の公募の締切（過ぎている）
NEW_END = TODAY + datetime.timedelta(days=90)     # 今年度の公募の締切
FUT_END = TODAY + datetime.timedelta(days=40)     # 締切前の公募

def detail(i, title, end, pdf):
    return {"id": i, "title": title, "name": title, "front_subsidy_detail_page_url": "https://www.example.invalid/mikomi/page.html", "detail": "",
            "subsidy_catch_phrase": "", "subsidy_max_limit": 1000000, "subsidy_rate": "1/2", "use_purpose": "", "industry": "", "target_number_of_employees": "",
            "target_area_search": "全国", "target_area_detail": "", "acceptance_start_datetime": None, "acceptance_end_datetime": end,
            "application_guidelines": [], "outline_of_grant": [], "application_form": [],
            "ts_guidelines": [{"url": "https://www.example.invalid/mikomi/" + pdf + ".pdf", "label": "公募要領", "name": pdf + ".pdf"}]}

OLD_T, NEW_T = '令和7年度 架空の見込補助金', '令和8年度 架空の見込補助金'
DETAILS = {
    'mlit-mikomi-old': detail('mlit-mikomi-old', OLD_T, ymd(OLD_END) + 'T17:00:00+09:00', 'koubo-old'),
    'mlit-mikomi-new': detail('mlit-mikomi-new', NEW_T, ymd(NEW_END) + 'T17:00:00+09:00', 'koubo-new'),
    'mlit-mikomi-fut': detail('mlit-mikomi-fut', '令和8年度 架空の締切前補助金', ymd(FUT_END) + 'T17:00:00+09:00', 'koubo-fut'),
    'mlit-mikomi-nod': detail('mlit-mikomi-nod', '令和8年度 架空の日付なし補助金', None, 'koubo-nod'),
}

def read(name, end):
    a, b = end - datetime.timedelta(days=20), end - datetime.timedelta(days=10)
    return {"program_name": name, "issuer": "架空の役所", "summary": "架空の要約",
            "deadlines": [{"label": "申請締切", "date_text": jp(end), "date_iso": ymd(end), "is_absolute": True, "type": "必着"}],
            "reverse_tasks": [{"due_text": jp(a), "action": "架空の見積書をそろえる（御社）", "must_verify": False},
                              {"due_text": jp(b), "action": "架空の申請書を作る", "must_verify": False}],
            "required_documents": [{"name": "架空の賃金台帳"}], "verify_items": [], "contact": ""}, [ymd(a), ymd(b)]

READS = {'koubo-old': read(OLD_T, OLD_END), 'koubo-new': read(NEW_T, NEW_END), 'koubo-fut': read('令和8年度 架空の締切前補助金', FUT_END),
         'koubo-nod': read('令和8年度 架空の日付なし補助金', OLD_END)}
META = {'relay_version': '2026-12-12-02', 'read_version': 'r2', 'model': 'claude-sonnet-4-6'}
AZ_PAST = 'これは前年度の公募で、締切は過ぎています。今年度の予定は見込みで組みます。'
AZ_NODATE = '締切の日付が読めませんでした。日付を確かめてください。'
SHOT = lambda n: os.path.join(SHOTS, n)

def make_pdf(tag):
    """読み取りの記憶が制度ごとに分かれるよう、PDFごとに中の文字を変える"""
    stream = b"BT /F1 12 Tf 72 700 Td (" + tag.encode() + b" mikomi test document) Tj ET"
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

def init():
    v = json.dumps(json.dumps(COMPANY, ensure_ascii=False), ensure_ascii=False)
    return ("(function(){ if(sessionStorage.getItem('seeded')) return; sessionStorage.setItem('seeded','1');"
            "localStorage.setItem('trisight_access_code','TEST'); localStorage.setItem('trisight_open_trigate','1'); localStorage.setItem('trisight_open_trigate_code','TEST');"
            "localStorage.setItem('tg_yomiage','0'); localStorage.setItem('tg_azusa_voice','0');"
            "localStorage.setItem('trisight_dig_company', %s); localStorage.setItem('trisight_dig_company_name', %s); })();" % (v, json.dumps(CO, ensure_ascii=False)))

def tag_of(s):
    for k in READS:
        if k in s: return k
    return ''

async def routes(pg):
    async def fetchdoc(route):
        if route.request.method == 'OPTIONS':
            await route.fulfill(status=204, headers=CORS); return
        k = tag_of(route.request.url + (route.request.post_data or '')) or 'koubo-old'
        await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'base64': base64.b64encode(make_pdf(k)).decode(), 'name': k + '.pdf'}))
    async def gate(route):
        if route.request.method == 'OPTIONS':
            await route.fulfill(status=204, headers=CORS); return
        q = {}
        try: q = json.loads(route.request.post_data or '{}')
        except Exception: q = {}
        if q.get('task') == 'read':
            raw = json.dumps(q)
            try: raw += base64.b64decode((q.get('payload') or {}).get('pdfBase64') or '').decode('latin-1')
            except Exception: pass
            k = tag_of(raw) or 'koubo-old'
            body = dict(META, text=json.dumps(READS[k][0], ensure_ascii=False))
        else:
            body = {'portal': True, 'ok': True, 'items': [], 'records': []}
        await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps(body, ensure_ascii=False))
    async def mlit(route):
        if route.request.method == 'OPTIONS':
            await route.fulfill(status=204, headers=CORS); return
        s = route.request.url + (route.request.post_data or '')
        d = [v for k, v in DETAILS.items() if k in s] or [DETAILS['mlit-mikomi-old']]
        await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'result': [d[0]]}, ensure_ascii=False))
    async def gem(route):
        if route.request.method == 'OPTIONS':
            await route.fulfill(status=204, headers=CORS); return
        await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'ok': True, 'pro': False}))
    await pg.route('**/api/fetchdoc*', fetchdoc)
    await pg.route('**/api/gate*', gate)
    await pg.route('**/api/mlit*', mlit)
    await pg.route('**/api/gemini*', gem)

async def open_gate(pg, url):
    await pg.goto(url); await pg.wait_for_timeout(1500)
    if await pg.query_selector('#ogGo'):
        await pg.click('#ogGo'); await pg.wait_for_timeout(2500)

async def put_row(pg, i):
    d = DETAILS[i]
    await pg.evaluate("""([i, t]) => { const o = document.getElementById('digOut'); o.style.display = 'block';
      o.innerHTML = '<table><tbody><tr><td></td></tr></tbody></table>';
      const tr = o.querySelector('tr'); tr.dataset.id = i; tr.dataset.title = t;
      tr.innerHTML = '<td>' + t + '</td><td></td><td></td><td></td><td><button class="rbtn" data-act="detail">詳細</button></td>'; }""", [i, d['title']])

async def take(pg, i):
    await put_row(pg, i)
    await pg.click('#digOut button[data-act="detail"]')
    await pg.wait_for_selector('#digOut button[data-act="take"]', timeout=15000)
    await pg.click('#digOut button[data-act="take"]'); await pg.wait_for_timeout(700)
    inbox = await pg.evaluate("JSON.parse(localStorage.getItem('tritask_inbox') || '[]')")
    card = [c for c in inbox if c.get('src_id') == i]
    assert len(card) == 1, '受け渡し箱にこの制度のカードができていません：%s' % inbox
    return card[0]

async def read_guide(pg, card_id, before=''):
    await pg.click('#digOut tr.digdetail button[data-act="guide"]')
    await pg.wait_for_function("() => !document.getElementById('go').disabled", timeout=15000)
    await pg.click('#go')
    await pg.wait_for_function("([id, t]) => (JSON.parse(localStorage.getItem('tritask_inbox') || '[]')).some(c => c.id === id && c.tt_source === 'youryou' && c.guideline_read && c.tt_read_at !== t)", arg=[card_id, before], timeout=20000)
    await pg.wait_for_timeout(500)
    inbox = await pg.evaluate("JSON.parse(localStorage.getItem('tritask_inbox') || '[]')")
    return inbox

def steps_of(card):
    return [s for s in card.get('tt_steps') or [] if s.get('kind') == 'plan']

async def test(p):
    srv, base = serve()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    if SHOTS: os.makedirs(SHOTS, exist_ok=True)
    try:
        # ① 締切を過ぎた公募
        pg, errs = await page(b, init(), w=1400, h=950)
        await routes(pg)
        await open_gate(pg, base + 'TriGate.html')
        card = await take(pg, 'mlit-mikomi-old')
        cid = card['id']
        msg = await pg.inner_text('#tgBansoMsg')
        assert msg == AZ_PAST + '公募要領を押して、PDFを保存してください。', '前年度の公募のあずさの文が違います：' + msg
        assert card.get('est') is True and card.get('tg_mikomi', {}).get('base') == ymd(OLD_END), '見込みの印が付いていません：%s' % card
        assert card.get('deadlines') == [ymd(plus1(OLD_END))], '申請締切が1年後ろになっていません：%s' % card.get('deadlines')
        assert await pg.evaluate("document.querySelector('#digOut tr.digdetail button[data-act=\"guide\"]').classList.contains('tgGlow')"), '公募要領のボタンが光っていません'
        if SHOTS: await pg.screenshot(path=SHOT('1_zennendo_azusa.png'))
        inbox = await read_guide(pg, cid)
        assert len(inbox) == 1, '読み取りで別のカードができています：%s' % [c.get('id') for c in inbox]
        c0 = inbox[0]
        got = [s['due'] for s in steps_of(c0)]
        want = [ymd(plus1(datetime.date.fromisoformat(x))) for x in READS['koubo-old'][1]]
        assert got == want, '工程の日付が1年後ろになっていません：%s／期待 %s' % (got, want)
        assert c0['tt_steps'] and all(s.get('est') is True for s in c0['tt_steps']), '工程の全部に見込みの印が付いていません：%s' % c0['tt_steps']
        assert c0.get('est') is True and c0.get('deadlines') == [ymd(plus1(OLD_END))], '読み取った後に、申請締切の見込みが外れています：%s' % c0
        ks = await pg.evaluate("JSON.parse(localStorage.getItem('tg_kessai') || '{}')")
        assert ks.get(cid) == 'go', '取ると決まった印が消えています：%s' % ks
        await pg.click('#tgSchTab', force=True); await pg.wait_for_timeout(500)
        sch = await pg.inner_text('#tgSchBody')
        assert '申請締切（見込み）' in sch and '過ぎています' not in sch, '獲得スケジュールで申請締切が見込みになっていないか、過ぎた日が出ています：' + sch
        await pg.click('#tgSchClose'); await pg.wait_for_timeout(300)
        assert not errs, '画面の中で誤り：%s' % errs
        await pg.click('#tgBansoNext button[data-bs="cal"]'); await pg.wait_for_url('**/TriTimeCal.html?co=*', timeout=8000)
        await pg.wait_for_selector('#calBox[data-month]', timeout=8000)
        mon = await pg.evaluate("document.getElementById('calBox').getAttribute('data-month')")
        assert mon >= TODAY.strftime('%Y-%m') and mon == want[0][:7], '予定表が今月以降の、見込みの予定のある月で開いていません：%s（期待 %s）' % (mon, want[0][:7])
        cal = ''
        for _ in range(4):
            cal += await pg.evaluate("[].map.call(document.querySelectorAll('#cal .ttcC'), function(e){ return e.innerText; }).join('｜')") + '｜'
            await pg.click('#nextMon'); await pg.wait_for_timeout(150)
        assert '（見込み）' in cal and '申請締切（見込み）' in cal, '予定表に（見込み）の札が出ていません：' + cal
        await pg.goto(base + 'TriTimeCal.html?co=' + CO); await pg.wait_for_selector('#calBox[data-month]', timeout=8000)
        if SHOTS:
            el = await pg.query_selector('#calBox')
            await el.screenshot(path=SHOT('2_yoteihyo_mikomi.png'))
        assert not errs, '予定表の画面の中で誤り：%s' % errs

        # ⑤ 見込みの制度の今年度の公募が、発掘の結果（呼び戻し）に出る
        nd = DETAILS['mlit-mikomi-new']
        saved = {'company': CO, 'savedAt': datetime.datetime.now().isoformat(), 'status': '試験',
                 'rows': [{'id': nd['id'], 'title': nd['title'], 'acceptance_end_datetime': nd['acceptance_end_datetime'], 'target_area_search': '全国',
                           'ts_guidelines': nd['ts_guidelines'], 'front_subsidy_detail_page_url': nd['front_subsidy_detail_page_url']}]}
        await pg.goto(base + 'TriGate.html'); await pg.wait_for_timeout(300)
        await pg.evaluate("(s) => localStorage.setItem('trisight_dig_saved', s)", json.dumps(saved, ensure_ascii=False))
        await open_gate(pg, base + 'TriGate.html')
        await pg.wait_for_function("() => document.getElementById('tgBanso').style.display !== 'none'", timeout=15000)
        msg = await pg.inner_text('#tgBansoMsg')
        assert msg == NEW_T + 'の今年度の公募が出ました。公募要領を読み取ってください。', '今年度の公募の知らせの文が違います：' + msg
        await pg.wait_for_function("() => { const b = document.querySelector('#digOut tr.digdetail button[data-act=\"guide\"]'); return b && b.classList.contains('tgGlow'); }", timeout=15000)
        opened = await pg.evaluate("document.querySelector('#digOut tr.digdetail').previousElementSibling.dataset.id")
        assert opened == 'mlit-mikomi-new', '知らせの後に、今年度の公募の詳細が開いていません：' + opened
        if SHOTS: await pg.screenshot(path=SHOT('3_konnendo_shirase.png'))

        # ④ 今年度の公募要領を読み取る → 同じカードのまま本当の日付へ置き換え
        inbox = await read_guide(pg, cid, c0.get('tt_read_at'))
        assert len(inbox) == 1 and inbox[0]['id'] == cid, '今年度の読み取りで別のカードができたか、カードが変わっています：%s' % [(c.get('id'), c.get('program_name')) for c in inbox]
        c1 = inbox[0]
        got = [s['due'] for s in steps_of(c1)]
        assert got == READS['koubo-new'][1], '工程が今年度の本当の日付に置き換わっていません：%s' % got
        assert not any(s.get('est') for s in c1['tt_steps']) and 'est' not in c1 and 'tg_mikomi' not in c1, '置き換えた後も見込みの印が残っています：%s' % c1
        assert c1.get('deadlines') == [ymd(NEW_END)] and c1.get('src_id') == 'mlit-mikomi-new' and c1.get('program_name') == NEW_T, '締切・結び付けた制度が今年度のものになっていません：%s' % c1
        ids_old = [s['id'] for s in steps_of(c0)]; ids_new = [s['id'] for s in steps_of(c1)]
        assert ids_old == ids_new, '同じ題名の工程の id が引き継がれていません：%s／%s' % (ids_old, ids_new)
        ks = await pg.evaluate("JSON.parse(localStorage.getItem('tg_kessai') || '{}')")
        assert ks.get(cid) == 'go', '置き換えた後に、取ると決まった印が消えています：%s' % ks
        await pg.click('#tgSchTab', force=True); await pg.wait_for_timeout(500)
        sch = await pg.inner_text('#tgSchBody')
        assert '決裁待ち（' not in sch and sch.count('架空の見込補助金') == 1 and '（見込み）' not in sch, '獲得スケジュールで二重に出ているか、見込みが残っています：' + sch
        await pg.click('#tgSchClose'); await pg.wait_for_timeout(300)
        assert not errs, '画面の中で誤り：%s' % errs
        await pg.context.close()

        # ② 締切前の公募はずらさない
        pg, errs = await page(b, init(), w=1400, h=950)
        await routes(pg)
        await open_gate(pg, base + 'TriGate.html')
        card = await take(pg, 'mlit-mikomi-fut')
        msg = await pg.inner_text('#tgBansoMsg')
        assert msg == '公募要領を押して、PDFを保存してください。', '締切前の公募のあずさの文が違います：' + msg
        assert 'est' not in card and 'tg_mikomi' not in card, '締切前の公募に見込みの印が付いています：%s' % card
        inbox = await read_guide(pg, card['id'])
        c = inbox[0]
        assert [s['due'] for s in steps_of(c)] == READS['koubo-fut'][1] and not any(s.get('est') for s in c['tt_steps']), '締切前の公募の工程がずれているか、見込みになっています：%s' % c['tt_steps']
        assert not errs, '画面の中で誤り：%s' % errs
        await pg.context.close()

        # ③ 締切の日付が読めない公募はずらさず、文が出る
        pg, errs = await page(b, init(), w=1400, h=950)
        await routes(pg)
        await open_gate(pg, base + 'TriGate.html')
        card = await take(pg, 'mlit-mikomi-nod')
        msg = await pg.inner_text('#tgBansoMsg')
        assert msg == AZ_NODATE + '公募要領を押して、PDFを保存してください。', '締切の日付が読めないときのあずさの文が違います：' + msg
        assert 'est' not in card and 'tg_mikomi' not in card, '締切の日付が読めないのに見込みの印が付いています：%s' % card
        inbox = await read_guide(pg, card['id'])
        c = inbox[0]
        assert [s['due'] for s in steps_of(c)] == READS['koubo-nod'][1] and not any(s.get('est') for s in c['tt_steps']), '締切の日付が読めない公募の工程をずらしています：%s' % c['tt_steps']
        assert not errs, '画面の中で誤り：%s' % errs
        await pg.context.close()
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
