# -*- coding: utf-8 -*-
"""トライゲイトの画面の整理と「この補助金を取る」のあずさの伴走の試験（2026-12-15-01・宏史さんが承認）
①上の段（題字の段）に残るリンクは「受給計画書を開く」だけ
②左の端に「その他の機能」のつまみが出る（2026-12-15-03 宏史さんの決定で名前を『その他の機能』に）。契約の印が無い端末では「TriSight ファミリーへ」「TriTask で進捗を管理する」が出ず、
  印（trisight_portal_ok・trisight_open_tritask）がある端末では出る。「トライゲイトの使い方」はいつも出る。
  （2026-12-15-03）「自動発掘登録会社一覧」は、プロ仕様の端末（中継がプロ版と答える）では「その他の機能」の中に出て、押すと一覧の窓が開き登録会社が出る。
  エンドユーザーの端末（プロ版でなく登録も無い）では「その他の機能」の中にも出ない。どちらの端末でも右の端にはつまみが出ない。
  申請の素の引き出しと重なる幅の画面では、後から開いた方だけが残る
③獲得スケジュールの「カレンダーで見る（予定表）」が TriTimeCal.html?co=会社 を開く
④発掘の詳細の「この補助金を取る」を押すと、受け渡し箱にカードができて tg_kessai が go になり、公募要領のボタンが光る。
  別のタブから戻ると STEP 2 の読み取り欄が光り「保存したPDFを、STEP 2に入れてください。」が出る（声は切）。
  読み取りが終わると結果の件数と次にすることが出て、獲得スケジュールの「公募要領を読み取って獲得の予定表を作る」が光り、
  最後の「カレンダーで見る（予定表）」が予定表を開く
⑤画面の中で誤りが出ない
⑥（2026-12-15-02）「この補助金を取る」→公募要領を STEP 2 で読み取る、で同じ制度のカードが1枚のまま（読み取った中身と予定表が入る）、go が残り、決裁待ちに並ばない。
  まとめる先が無い制度（「この補助金を取る」を押していない詳細の公募要領）を読み取ると、これまでどおり新しいカードになる
トライゲイトは file:// で開くと本番へ飛ぶ作りのため、手元の http で開く（開き方は test_TriGate_sch_close.py と同じ）。中継は page.route で答える。試験の会社・制度は架空。"""
import sys, os, json, urllib.parse, datetime
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, SHOTS
from test_TriTimeCal_kyotsu import serve, page, CORS
from test_TriGate_bansou import make_pdf, META

CO = '架空整理商事株式会社'
COMPANY = {"様式版": "3.0", "会社": {"名称": CO, "本店所在地_都道府県": "東京都"}, "事業": {"業種_大分類": "運輸業、郵便業"}}
DETAIL = {"id": "mlit-seiritest", "title": "令和8年度 架空の整理補助金", "name": "架空の整理補助金",
          "front_subsidy_detail_page_url": "https://www.example.invalid/kakuu/page.html", "detail": "", "subsidy_catch_phrase": "",
          "subsidy_max_limit": 1000000, "subsidy_rate": "1/2", "use_purpose": "", "industry": "", "target_number_of_employees": "",
          "target_area_search": "全国", "target_area_detail": "", "acceptance_start_datetime": None,
          # 2026-12-15-04：締切を過ぎた公募・締切の日付が無い公募は、あずさの文が変わる（test_TriGate_mikomi.py で試す）。ここでは締切前の公募として、締切を今日から作る
          "acceptance_end_datetime": (datetime.date.today() + datetime.timedelta(days=60)).isoformat() + "T17:00:00+09:00",
          "application_guidelines": [], "outline_of_grant": [], "application_form": [],
          "ts_guidelines": [{"url": "https://www.example.invalid/kakuu/koubo.pdf", "label": "公募要領", "name": "koubo.pdf"}]}
SHOT_DIR = lambda n: os.path.join(SHOTS, n)
READ = {"program_name": "令和8年度 架空の整理補助金（一般型）", "issuer": "架空の役所", "summary": "架空の要約",
        "deadlines": [{"label": "申請締切", "date_text": "2027年1月29日", "date_iso": "2027-01-29", "is_absolute": True, "type": "必着"}],
        "reverse_tasks": [{"due_text": "2027年1月15日", "action": "架空の見積書をそろえる（御社）", "must_verify": False},
                          {"due_text": "2027年1月22日", "action": "架空の申請書を作る", "must_verify": False}],
        "required_documents": [{"name": "架空の賃金台帳"}], "verify_items": [], "contact": ""}

def init(marks=False):
    v = json.dumps(json.dumps(COMPANY, ensure_ascii=False), ensure_ascii=False)
    return ("(function(){ if(sessionStorage.getItem('seeded')) return; sessionStorage.setItem('seeded','1');"
            "localStorage.setItem('trisight_access_code','TEST'); localStorage.setItem('trisight_open_trigate','1'); localStorage.setItem('trisight_open_trigate_code','TEST');"
            "localStorage.setItem('tg_yomiage','0'); localStorage.setItem('tg_azusa_voice','0');"
            "localStorage.setItem('trisight_dig_company', %s); localStorage.setItem('trisight_dig_company_name', %s);"
            "%s })();" % (v, json.dumps(CO, ensure_ascii=False),
                          "localStorage.setItem('trisight_portal_ok','1'); localStorage.setItem('trisight_open_tritask','1');" if marks else
                          "localStorage.removeItem('trisight_portal_ok'); localStorage.removeItem('trisight_open_tritask');"))

async def plan(pg, pro):
    """中継の「プロ版か」の答え（自動発掘登録会社一覧を出すかの判定に使う）"""
    async def gem(route):
        if route.request.method == 'OPTIONS':
            await route.fulfill(status=204, headers=CORS); return
        await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'ok': True, 'pro': pro}))
    await pg.route('**/api/gemini*', gem)

RIGHT_NIGHT = "[].filter.call(document.querySelectorAll('body *'), function(e){ return !e.closest('#tgYz') && !e.closest('#tgNight') && e.children.length === 0 && e.offsetParent !== null && e.textContent.indexOf('自動発掘登録会社一覧') >= 0; }).length"

async def open_gate(pg, url):
    async def fetchdoc(route):
        if route.request.method == 'OPTIONS':
            await route.fulfill(status=204, headers=CORS); return
        import base64
        await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'base64': base64.b64encode(make_pdf()).decode(), 'name': 'koubo.pdf'}))
    async def gate(route):
        if route.request.method == 'OPTIONS':
            await route.fulfill(status=204, headers=CORS); return
        q = {}
        try: q = json.loads(route.request.post_data or '{}')
        except Exception: q = {}
        body = dict(META, text=json.dumps(READ, ensure_ascii=False)) if q.get('task') == 'read' else {'portal': True, 'ok': True, 'items': [], 'records': []}
        await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps(body, ensure_ascii=False))
    await pg.route('**/api/fetchdoc*', fetchdoc)
    await pg.route('**/api/gate*', gate)
    async def mlit(route):
        if route.request.method == 'OPTIONS':
            await route.fulfill(status=204, headers=CORS); return
        await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'result': [DETAIL]}, ensure_ascii=False))
    await pg.route('**/api/mlit*', mlit)
    await pg.goto(url); await pg.wait_for_timeout(1500)
    if await pg.query_selector('#ogGo'):
        await pg.click('#ogGo'); await pg.wait_for_timeout(2500)

async def test(p):
    srv, base = serve()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    try:
        # ① ② 印の無い端末
        pg, errs = await page(b, init(False), w=1400, h=950)
        await plan(pg, False)
        await open_gate(pg, base + 'TriGate.html')
        links = await pg.evaluate("[].map.call(document.querySelectorAll('header .masthead a'), function(a){ return a.textContent.trim(); })")
        assert links == ['受給計画書を開く ›'], '上の段のリンクが「受給計画書を開く」だけになっていません：%s' % links
        assert await pg.is_visible('#tgYzTab'), '左の端に「その他の機能」のつまみが出ません'
        names = await pg.evaluate("[document.getElementById('tgYzTab').textContent.trim(), document.querySelector('#tgYz header b').textContent.trim(), document.getElementById('tgYz').getAttribute('aria-label')]")
        assert names == ['その他の機能'] * 3, '左の引き出しの名前が「その他の機能」になっていません：%s' % names
        assert 'よろず' not in await pg.evaluate("document.body.innerText + document.documentElement.outerHTML"), '画面かコードに「よろず」が残っています'
        r1 = await pg.evaluate("[document.getElementById('tgMotoTab').getBoundingClientRect().bottom, document.getElementById('tgYzTab').getBoundingClientRect().top]")
        assert r1[1] >= r1[0], '「その他の機能」のつまみが「申請の素」のつまみの下にありません：%s' % r1
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=SHOT_DIR('1_ue_no_dan.png'), clip={'x': 0, 'y': 0, 'width': 1400, 'height': 420})
        await pg.click('#tgYzTab'); await pg.wait_for_timeout(400)
        assert await pg.is_visible('#yzRobo'), '「トライゲイトの使い方」が出ません'
        robo = await pg.evaluate("[document.getElementById('yzRobo').textContent.trim(), document.getElementById('yzRobo').getAttribute('href')]")
        assert robo == ['トライゲイトの使い方 ›', 'TriRobo.html?s=trigate'], '「トライゲイトの使い方」の名前か開く先が違います：%s' % robo
        assert not await pg.is_visible('#yzFam') and not await pg.is_visible('#yzTask'), '契約の印が無いのに、ファミリーかトライタスクが出ています'
        assert not await pg.is_visible('#yzNight'), 'エンドユーザーの端末の「その他の機能」に、自動発掘登録会社一覧が出ています'
        assert await pg.evaluate(RIGHT_NIGHT) == 0 and not await pg.query_selector('#tgNightTab'), 'エンドユーザーの端末の右の端に、自動発掘登録会社一覧が出ています'
        if SHOTS:
            await pg.screenshot(path=SHOT_DIR('2_sonota_enduser.png'))
        await pg.click('#tgYzClose'); await pg.wait_for_timeout(300)
        # 重なる幅：申請の素を開いてから、その他の機能を開く → 申請の素が閉じる
        await pg.set_viewport_size({'width': 900, 'height': 950}); await pg.wait_for_timeout(300)
        await pg.click('#tgMotoTab'); await pg.wait_for_timeout(400)
        await pg.click('#tgYzTab', force=True); await pg.wait_for_timeout(400)
        st = await pg.evaluate("[document.getElementById('tgYz').classList.contains('open'), document.getElementById('tgMoto').classList.contains('open')]")
        assert st == [True, False], '重なる幅で、その他の機能と申請の素が同時に開いています：%s' % st
        await pg.click('#tgYzClose'); await pg.set_viewport_size({'width': 1400, 'height': 950}); await pg.wait_for_timeout(300)
        await pg.click('#tgMotoTab'); await pg.wait_for_timeout(300); await pg.click('#tgYzTab', force=True); await pg.wait_for_timeout(400)
        st = await pg.evaluate("[document.getElementById('tgYz').classList.contains('open'), document.getElementById('tgMoto').classList.contains('open')]")
        assert st == [True, True], '広い画面で、その他の機能と申請の素を両方開けません：%s' % st
        ov = await pg.evaluate("document.getElementById('tgYz').getBoundingClientRect().right <= document.getElementById('tgMoto').getBoundingClientRect().left + 1")
        assert ov, '広い画面で、その他の機能と申請の素が重なっています'
        await pg.click('#tgYzClose'); await pg.click('#tgMotoClose'); await pg.wait_for_timeout(300)

        # ④ 詳細の「この補助金を取る」とあずさの伴走（声は切）
        await pg.evaluate("""() => { const o = document.getElementById('digOut'); o.style.display = 'block';
          o.innerHTML = '<table><tbody><tr data-id="mlit-seiritest" data-title="令和8年度 架空の整理補助金"><td>架空の整理補助金</td><td></td><td></td><td></td><td><button class="rbtn" data-act="detail">詳細</button></td></tr></tbody></table>'; }""")
        await pg.click('#digOut button[data-act="detail"]')
        await pg.wait_for_selector('#digOut button[data-act="take"]', timeout=15000)
        first = await pg.evaluate("(function(){ var td = document.querySelector('#digOut tr.digdetail > td'); return td.firstElementChild.className; })()")
        assert first == 'tgTakeBar', '「この補助金を取る」が詳細のいちばん上にありません：' + first
        await pg.click('#digOut button[data-act="take"]'); await pg.wait_for_timeout(700)
        inbox = await pg.evaluate("JSON.parse(localStorage.getItem('tritask_inbox') || '[]')")
        card = [c for c in inbox if c.get('src_id') == 'mlit-seiritest']
        assert len(card) == 1 and card[0].get('company_name') == CO, '受け渡し箱にこの制度のカードができていません：%s' % inbox
        cid = card[0]['id']
        ks = await pg.evaluate("JSON.parse(localStorage.getItem('tg_kessai') || '{}')")
        assert ks.get(cid) == 'go', '「取ると決まった」の印（tg_kessai の go）が付いていません：%s' % ks
        assert await pg.evaluate("document.querySelector('#digOut button[data-act=\"guide\"]').classList.contains('tgGlow')"), '公募要領のボタンが光っていません'
        msg = await pg.inner_text('#tgBansoMsg')
        assert msg == '公募要領を押して、PDFを保存してください。', '①の文が違います：' + msg
        assert await pg.is_visible('#tgBanso'), '声が切なのに、文字の帯が出ません'
        if SHOTS:
            await pg.screenshot(path=SHOT_DIR('3_kono_hojokin_wo_toru.png'))
        # 同じ制度でもう一度押してもカードは増えない
        await pg.click('#digOut button[data-act="take"]'); await pg.wait_for_timeout(500)
        n = await pg.evaluate("JSON.parse(localStorage.getItem('tritask_inbox') || '[]').filter(function(c){ return c.src_id === 'mlit-seiritest'; }).length")
        assert n == 1, 'もう一度押すとカードが増えます：%d' % n
        # 別のタブへ行って戻る
        await pg.evaluate("window.dispatchEvent(new Event('blur'))"); await pg.wait_for_timeout(100)
        await pg.evaluate("window.dispatchEvent(new Event('focus'))"); await pg.wait_for_timeout(700)
        assert await pg.evaluate("document.getElementById('drop').classList.contains('tgGlow')"), '戻っても STEP 2 の読み取り欄が光りません'
        assert not await pg.evaluate("document.querySelector('#digOut button[data-act=\"guide\"]').classList.contains('tgGlow')"), '公募要領のボタンが光ったままです'
        msg = await pg.inner_text('#tgBansoMsg')
        assert msg == '保存したPDFを、STEP 2に入れてください。', '②の文が違います：' + msg
        if SHOTS:
            await pg.screenshot(path=SHOT_DIR('4_step2.png'))
        # ③ まだ予定表の無いカードで読み取りが終わったとき（画面に出る結果と同じものを渡す。読み取り欄で読まずに伴走の文だけを確かめる）
        await pg.evaluate("""() => window.tgBanso.onRead({ program_name: '令和8年度 架空の整理補助金（一般型）',
            deadlines: [{ label: '申請締切', date_text: '2027年1月29日', date_iso: '2027-01-29', is_absolute: true }],
            reverse_tasks: [{ action: '架空の見積書をそろえる' }, { action: '架空の申請書を作る' }], required_documents: [{ name: '架空の賃金台帳' }] })""")
        msg = await pg.inner_text('#tgBansoMsg')
        want = '読み取りが終わりました。令和8年度 架空の整理補助金。申請締切は2027年1月29日。逆算タスクが2件、必要書類が1件、画面に出ています。次は、獲得スケジュールの「公募要領を読み取って獲得の予定表を作る」を押してください。'
        assert msg == want, '③の文が違います：' + msg
        await pg.click('#tgBansoNext button[data-bs="sch"]'); await pg.wait_for_timeout(800)
        assert await pg.evaluate("document.getElementById('tgSch').classList.contains('open')"), '「獲得スケジュールを開く」で引き出しが開きません'
        sel = '#tgSchBody [data-yr="%s"]' % cid
        assert await pg.query_selector(sel), '取ると決まった制度に「公募要領を読み取って獲得の予定表を作る」が出ません'
        assert await pg.evaluate("document.querySelector('%s').classList.contains('tgGlow')" % sel), '「公募要領を読み取って獲得の予定表を作る」が光りません'
        if SHOTS:
            await pg.screenshot(path=SHOT_DIR('5_kakutoku_schedule.png'))
        await pg.click('#tgSchClose'); await pg.wait_for_timeout(300)
        # ⑥ 詳細の公募要領のボタンで取り寄せ、STEP 2 で読み取る → 同じ制度のカードへまとまる
        await pg.click('#digOut button[data-act="guide"]')
        await pg.wait_for_function("() => document.getElementById('dropTitle').textContent.indexOf('koubo.pdf') >= 0", timeout=15000)
        await pg.wait_for_function("() => !document.getElementById('go').disabled", timeout=15000)
        await pg.click('#go')
        await pg.wait_for_function("() => document.getElementById('resultBar').style.display === 'flex'", timeout=20000); await pg.wait_for_timeout(500)
        inbox = await pg.evaluate("JSON.parse(localStorage.getItem('tritask_inbox') || '[]')")
        assert len(inbox) == 1 and inbox[0]['id'] == cid, '読み取ると別のカードができています：%s' % [(c.get('id'), c.get('program_name')) for c in inbox]
        c0 = inbox[0]
        assert c0.get('src_id') == 'mlit-seiritest' and c0.get('company_name') == CO, 'まとめた先のカードの id・会社が変わっています：%s' % c0
        assert [t.get('action') for t in c0.get('reverse_tasks', [])] == ['架空の見積書をそろえる（御社）', '架空の申請書を作る'] and c0.get('guideline_read') is True, '読み取った中身がカードに入っていません：%s' % c0.get('reverse_tasks')
        assert c0.get('tt_source') == 'youryou' and len(c0.get('tt_steps') or []) == 3, '読み取った結果から予定表（工程）ができていません：%s' % c0.get('tt_steps')
        ks = await pg.evaluate("JSON.parse(localStorage.getItem('tg_kessai') || '{}')")
        assert ks.get(cid) == 'go', 'まとめた後に「取ると決まった」の印が消えています：%s' % ks
        msg = await pg.inner_text('#tgBansoMsg')
        # 2026-12-15-11：読み取りの直後は作業ごとの日数の見積りの最中なので、カレンダーのボタンを指さない文（ボタンは見積りの後に出る）
        assert msg.endswith('作業ごとの日数を見積っています。終わったら、カレンダーで見られるようになります。'), '読み取り後の文が違います：' + msg
        await pg.click('#tgSchTab', force=True); await pg.wait_for_timeout(500)
        sch = await pg.inner_text('#tgSchBody')
        assert '決裁待ち（' not in sch and sch.count('令和8年度 架空の整理補助金') == 1, '同じ制度が決裁待ちに並んでいるか、二重に出ています：' + sch
        if SHOTS:
            await pg.screenshot(path=SHOT_DIR('7_yomitori_matome.png'))
        await pg.click('#tgSchClose'); await pg.wait_for_timeout(300)
        assert not errs, '画面の中で誤り：%s' % errs
        await pg.click('#tgBansoNext button[data-bs="cal"]'); await pg.wait_for_url('**/TriTimeCal.html?co=*', timeout=8000)
        assert urllib.parse.unquote(pg.url.split('co=')[1]) == CO, '伴走の「カレンダーで見る（予定表）」で会社が渡っていません：' + pg.url
        await pg.context.close()

        # ② 印のある端末 ／ ③ 獲得スケジュールの「カレンダーで見る（予定表）」
        pg, errs = await page(b, init(True), w=1400, h=950)
        await plan(pg, True)
        await open_gate(pg, base + 'TriGate.html')
        # ⑥ まとめる先が無い制度（「この補助金を取る」を押していない詳細）の公募要領を読み取る → これまでどおり新しいカード
        await pg.evaluate("""() => { const o = document.getElementById('digOut'); o.style.display = 'block';
          o.innerHTML = '<table><tbody><tr data-id="mlit-seiritest" data-title="令和8年度 架空の整理補助金"><td>架空の整理補助金</td><td></td><td></td><td></td><td><button class="rbtn" data-act="detail">詳細</button></td></tr></tbody></table>'; }""")
        await pg.click('#digOut button[data-act="detail"]')
        await pg.wait_for_selector('#digOut button[data-act="guide"]', timeout=15000)
        await pg.click('#digOut button[data-act="guide"]')
        await pg.wait_for_function("() => !document.getElementById('go').disabled", timeout=15000)
        await pg.click('#go')
        await pg.wait_for_function("() => (JSON.parse(localStorage.getItem('tritask_inbox') || '[]')).length >= 1", timeout=20000)
        inbox = await pg.evaluate("JSON.parse(localStorage.getItem('tritask_inbox') || '[]')")
        assert len(inbox) == 1 and not inbox[0].get('src_id') and inbox[0].get('program_name') == READ['program_name'], 'まとめる先が無いのに、新しいカードになっていません：%s' % inbox
        ks = await pg.evaluate("JSON.parse(localStorage.getItem('tg_kessai') || '{}')")
        assert not ks.get(inbox[0]['id']), 'まとめる先が無い読み取りに、取ると決まった印が付いています：%s' % ks
        await pg.click('#tgYzTab'); await pg.wait_for_timeout(400)
        assert await pg.is_visible('#yzFam') and await pg.is_visible('#yzTask') and await pg.is_visible('#yzRobo'), '契約の印があるのに、ファミリーかトライタスクが出ません'
        # （2026-12-15-03）プロ仕様の端末：「その他の機能」の中に自動発掘登録会社一覧が出て、右の端には出ない
        await pg.wait_for_function("() => !document.getElementById('yzNightIt').hidden", timeout=20000)
        assert await pg.is_visible('#yzNight'), 'プロ仕様の端末の「その他の機能」に、自動発掘登録会社一覧が出ません'
        assert await pg.evaluate(RIGHT_NIGHT) == 0 and not await pg.query_selector('#tgNightTab'), 'プロ仕様の端末の右の端に、自動発掘登録会社一覧のつまみが残っています'
        if SHOTS:
            await pg.screenshot(path=SHOT_DIR('6_sonota_pro.png'))
        await pg.click('#yzNight'); await pg.wait_for_timeout(800)
        st = await pg.evaluate("[document.getElementById('tgNight').classList.contains('open'), document.getElementById('tgYz').classList.contains('open')]")
        assert st == [True, False], '「自動発掘登録会社一覧」を押しても一覧の窓が開かないか、その他の機能が開いたままです：%s' % st
        assert 'まだ登録されている会社はありません。' in await pg.inner_text('#tgNightList'), '一覧の窓に一覧が出ません'
        await pg.click('#tgNightClose'); await pg.wait_for_timeout(300)
        if SHOTS:
            await pg.screenshot(path=SHOT_DIR('8_migi_no_hashi.png'))
        await pg.click('#tgSchTab', force=True); await pg.wait_for_timeout(400)
        top = await pg.evaluate("document.getElementById('tgSchBody').firstElementChild.textContent.trim()")
        assert top == 'カレンダーで見る（予定表）', '獲得スケジュールのいちばん上が「カレンダーで見る（予定表）」ではありません：' + top
        assert not errs, '画面の中で誤り：%s' % errs
        await pg.click('#tgSchCal'); await pg.wait_for_url('**/TriTimeCal.html?co=*', timeout=8000)
        assert urllib.parse.unquote(pg.url.split('co=')[1]) == CO, '診断する会社が渡っていません：' + pg.url
        await pg.context.close()
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
