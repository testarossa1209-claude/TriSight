# -*- coding: utf-8 -*-
"""トライゲイトの「申請書を作る」のWeb申請の試験（2026-12-03・宏史さんの指示「Web申請は紙申請とは別に、笛木氏・久冨氏に見せるものとして必要」）
実例：被害者保護増進等事業費補助金（社内安全教育）は、紙の様式が無く、事務局の申請システムで申請する制度だった。
・公式ページに申請様式らしいファイルが無く、「申請システム」「アカウント登録」の案内があると、Web申請の一覧へ自動で切り替える
・公募要領（PDF）を当社で取り寄せて読み、その中身を判定エンジン（app_web）へ渡す
・計画書作成窓のボタンは「この内容でWeb申請の一覧を作る」になり、押すと打ち込む内容の一覧・添付書類の一覧が出る
・中身の無い欄は「ご本人がご記入ください」と出す。「写す」「一覧を印刷する」「一覧を保存する（Excelで開けます）」が使える
・案内も様式も無い公式ページでは、理由の行（様式らしいファイルが見つからない）と「Web申請の一覧を作る」ボタンが出る
中継は試験の側で答える。製品の画面は変えない。試験の会社は架空。"""
import sys, os, json, base64, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, SHOTS, ROOT

COMPANY = {"様式版": "3.0", "会社": {"名称": "試験交通株式会社", "法人名_正式名称": "試験交通株式会社", "代表者_役職": "代表取締役",
           "代表者_氏名": "試験 太郎", "連絡先_電話番号": "03-0000-0000", "本店所在地_都道府県": "東京都"}, "事業": {"業種_大分類": "運輸業、郵便業"}}
MODE = {'page': 'web'}
PAGES = {
  'web': '<html><body><h1>令和8年度 試験の補助金</h1><p>申請は補助金ホームページの申請システムで行います。</p><a href="/acc">アカウント登録</a><a href="/files/koubo.pdf">公募要領（PDF）</a></body></html>',
  'none': '<html><body><h1>令和8年度 試験の補助金</h1><p>お知らせ</p><a href="/files/koubo.pdf">公募要領（PDF）</a></body></html>'}
DETAIL = {"id": "mlit-webtest", "title": "試験の補助金（Web申請）", "name": "試験の補助金",
          "front_subsidy_detail_page_url": "https://www.mlit.go.jp/test/page.html", "detail": "", "subsidy_catch_phrase": "",
          "subsidy_max_limit": 1000000, "subsidy_rate": "1/3", "use_purpose": "", "industry": "", "target_number_of_employees": "",
          "target_area_search": "全国", "target_area_detail": "", "acceptance_start_datetime": None, "acceptance_end_datetime": None,
          "application_guidelines": [], "outline_of_grant": [], "application_form": [],
          "ts_guidelines": [{"url": "https://www.mlit.go.jp/test/koubo.pdf", "label": "公募要領", "name": "koubo.pdf"}]}
META = {'relay_version': '2026-12-12-02', 'read_version': 'r2', 'model': 'claude-sonnet-4-6'}
ASKED = {}
PLAN = {"plan": [{"text": "事故防止コンサルティングを受ける", "rec": True}, {"text": "乗務員の研修を行う", "rec": False}],
        "amounts": [{"label": "標準", "total": 900000, "request": 300000, "basis": "補助率1/3"}], "amount_note": ""}
WEB = {"申請方法": "補助金ホームページの申請システムでアカウント登録のうえ申請する。",
       "欄": [{"区分": "申請者情報", "項目": "事業者名", "打ち込む内容": "試験交通株式会社", "ご本人": False},
             {"区分": "事業の内容", "項目": "事業の目的", "打ち込む内容": "事故防止コンサルティングの活用による安全性の向上", "ご本人": False},
             {"区分": "申請者情報", "項目": "事業者番号", "打ち込む内容": "", "ご本人": True}],
       "添付": [{"書類": "見積書の写し", "用意する人": "取引先", "注意": "宛名は申請者名"}],
       "手順": ["1. 特設サイト（https://example.go.jp）でアカウント登録", "2. 交付申請（締切：2020年5月29日15:00）"], "注意": ["予算に達すると受付終了"], "出所": "公募要領"}

def make_pdf():
    stream = b"BT /F1 12 Tf 72 700 Td (KOUBO-TEST shinsei system) Tj ET"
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
    try:
        ctx = await b.new_context(viewport={'width': 1400, 'height': 1000}, service_workers='block', accept_downloads=True)
        await ctx.grant_permissions(['clipboard-read', 'clipboard-write'])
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
            elif t == 'app_web': ASKED['web'] = q.get('payload', {}); body = dict(META, text=json.dumps(WEB, ensure_ascii=False))
            else: body = {'portal': True, 'ok': True, 'items': [], 'records': []}
            await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps(body, ensure_ascii=False))
        async def mlit(route):
            await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'result': [DETAIL]}))
        async def fetchdoc(route):
            if route.request.method == 'OPTIONS':
                await route.fulfill(status=200, headers=CORS, body=''); return
            q = json.loads(route.request.post_data or '{}'); u = q.get('url', '')
            if u.endswith('page.html'): body = base64.b64encode(PAGES[MODE['page']].encode('utf-8')).decode()
            elif u.endswith('koubo.pdf'): body = base64.b64encode(make_pdf()).decode()
            else:
                await route.fulfill(status=404, content_type='application/json', headers=CORS, body=json.dumps({'error': 'none'})); return
            await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'base64': body, 'name': u.split('/')[-1]}))
        await pg.route('**/api/gate*', gate)
        await pg.route('**/api/mlit*', mlit)
        await pg.route('**/api/fetchdoc*', fetchdoc)
        await pg.add_init_script("try{localStorage.setItem('trisight_access_code','TEST');localStorage.setItem('trisight_open_trigate','1');localStorage.setItem('trisight_open_trigate_code','TEST');window.prompt=()=>'TEST';window.print=()=>{window.__printed=(window.__printed||0)+1;};"
                                 + "localStorage.setItem('trisight_dig_company', %s);}catch(_){}" % json.dumps(json.dumps(COMPANY, ensure_ascii=False)))
        await pg.goto('http://127.0.0.1:%d/TriGate.html' % port); await pg.wait_for_timeout(1500)
        if await pg.query_selector('#ogGo'):
            await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
        await pg.evaluate("""() => { const o = document.getElementById('digOut'); o.style.display = 'block';
          o.innerHTML = '<table><tbody><tr data-id="mlit-webtest"><td>試験の補助金</td><td></td><td></td><td></td><td><button class="rbtn" data-act="detail">詳細</button></td></tr></tbody></table>'; }""")
        await pg.click('#digOut button[data-act="detail"]')
        await pg.wait_for_selector('#digOut button[data-act="appform"]', timeout=15000)
        # 1 申請システムの案内がある公式ページ → 自動でWeb申請へ
        await pg.click('#digOut button[data-act="appform"]')
        await pg.wait_for_selector('#digOut .tsAppGo', timeout=20000)
        note = await pg.inner_text('#digOut .tsAppWebNote')
        assert '申請システム（Web）で申請する制度です' in note, 'Web申請の制度だと知らせていません：' + note
        assert (await pg.inner_text('#digOut .tsAppGo')).strip() == 'この内容でWeb申請の一覧を作る', 'ボタンの文字が違います'
        assert 'KOUBO-TEST' in ASKED.get('plan', {}).get('source', ''), '公募要領の中身を候補づくりに渡していません'
        await pg.click('#digOut .tsAppGo')
        await pg.wait_for_selector('#digOut .tsAppWebPrint', timeout=20000)
        w = ASKED.get('web', {})
        assert 'KOUBO-TEST' in w.get('yoryo', ''), '公募要領の中身をWeb申請の一覧づくりに渡していません'
        assert w.get('plan') == ['事故防止コンサルティングを受ける'] and w.get('amount') == {'total': 900000, 'request': 300000}, '選んだ計画・金額が渡っていません：' + json.dumps(w.get('plan'), ensure_ascii=False)
        res = await pg.inner_text('#digOut .tsAppRes')
        assert 'Web申請の一覧を作りました' in res and '打ち込む欄 3か所' in res and '添付書類 1点' in res, '一覧の見出しが違います：' + res
        assert 'ご本人がご記入ください' in res and '事業者番号' in res, 'ご本人が書く欄が知らされていません'
        assert '見積書の写し' in res and '公式ページ（申請システムの入口）を開く' in res, '添付書類か入口の案内が出ていません'
        # 2026-12-16-10（宏史さんの指摘 22:07〜12「ラップトップだと表が切れています」「ちゃんと改行をするように」）：詳細の中身は折り返し、表と添付書類の行が枠を超えない
        # 本番の発掘一覧は table.digtbl（右端の欄は折り返さない決まり）。試験の一覧にも同じ印を付けて確かめる
        await pg.evaluate("() => { const tb = document.querySelector('#digOut tr.digdetail').closest('table'); tb.classList.add('digtbl'); }")
        lay = await pg.evaluate("""() => { const td = document.querySelector('#digOut tr.digdetail > td'), li = document.querySelector('#digOut .tsAppRes li'), t = document.querySelector('#digOut table.tgapp-web');
          return { inTbl: !!td.closest('table.digtbl'), ws: getComputedStyle(td).whiteSpace, liws: li ? getComputedStyle(li).whiteSpace : '', fixed: getComputedStyle(t).tableLayout, over: t.scrollWidth - t.parentElement.clientWidth }; }""")
        assert lay['ws'] == 'normal' and lay['liws'] == 'normal' and lay['fixed'] == 'fixed' and lay['over'] <= 0, '詳細の中身が折り返していないか、表が枠を超えています：%s' % lay
        # 2026-12-16-05：一覧ができたら、ボタンを押さなくても申請の素に預けられる（同じ会社・同じ制度は置き換え）
        assert '申請の素に預けました' in res and not await pg.query_selector('#digOut .tsAppMoto'), '一覧ができても申請の素に自動で預けられていません：' + res
        moto = await pg.evaluate("JSON.parse(localStorage.getItem('tg_shinsei_moto') || '[]')")
        assert len(moto) == 1 and moto[0]['items'] and moto[0]['docs'], '申請の素の中身が入っていません：%s' % moto
        # 2026-12-16-05（宏史さんの指示 20:11）：一覧ができたら、あずさがご本人の欄 → ②添付する書類 → ③手順 → 注意 → 申請の素 を、光らせて一つずつ読む
        # 2026-12-16-09（宏史さんの指摘 21:39）：読んでいる欄・書類・手順の1つずつに「→」と光る枠を移す（段の中は自動で次へ）。帯に「もう一度読む」
        await pg.evaluate("""() => { window.__msgs = []; const m = document.getElementById('tgBansoMsg');
          new MutationObserver(() => { window.__msgs.push(m.innerText + '｜' + ((document.querySelector('.tgGlow') || {}).innerText || '').slice(0, 40)); }).observe(m, { childList: true, characterData: true, subtree: true }); }""")
        await pg.wait_for_function("() => /ご本人がご記入ください.*欄が/.test(document.getElementById('tgBansoMsg').innerText)", timeout=10000)
        assert await pg.query_selector('#tgBansoNext [data-bs="wnext"]') and await pg.query_selector('#tgSetBox [data-bs="ask"]') and await pg.query_selector('#tgSetBox [data-bs="again"]'), '帯に「次へ」「もう一度読む」「あずさに聞く」が出ていません'
        await pg.wait_for_function("() => /事業者番号/.test(document.getElementById('tgBansoMsg').innerText)", timeout=15000)
        assert await pg.evaluate("() => { const g = document.querySelector('.tgGlow'); const a = document.querySelector('.tgArrow'); return !!g && g.tagName === 'TR' && /事業者番号/.test(g.innerText) && !!a && g.contains(a); }"), '読んでいる「ご本人がご記入ください」の行に「→」と光る枠が移っていません'
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'honnin_yajirushi.png'))
        # 「もう一度読む」：段の最初から読み直す
        await pg.click('#tgBansoSet'); await pg.click('#tgSetBox [data-bs="again"]'); await pg.wait_for_timeout(300)
        assert 'ご本人がご記入ください' in await pg.inner_text('#tgBansoMsg'), '「もう一度読む」で段の最初から読み直していません'
        # 2026-12-16-10：段の終わりで黙らず「次へ」を押すよう言い、「次へ」を光らせる
        await pg.wait_for_function("() => /確かめたら、帯の「次へ」を押してください。②の添付する書類へ進みます。/.test(document.getElementById('tgBansoMsg').innerText)", timeout=20000)
        assert await pg.evaluate("document.querySelector('#tgBansoNext [data-bs=wnext]').classList.contains('tgGlow')"), '段の終わりに「次へ」が光っていません'
        await pg.click('#tgBansoNext [data-bs="wnext"]')
        await pg.wait_for_function("() => /見積書の写し/.test(document.getElementById('tgBansoMsg').innerText)", timeout=15000)
        assert await pg.evaluate("() => { const g = document.querySelector('.tgGlow'); return !!g && g.tagName === 'LI' && /見積書の写し/.test(g.innerText); }"), '読んでいる添付書類に光る枠が移っていません'
        m_att = await pg.inner_text('#tgBansoMsg')
        assert m_att == '一つ目、見積書の写し。取引先から取り寄せます。', '添付書類の読み方が簡潔になっていません：' + m_att
        for _ in range(6):
            if not await pg.query_selector('#tgBansoNext [data-bs="wnext"]'): break
            await pg.click('#tgBansoNext [data-bs="wnext"]')
            # 段の中は自動で次の1つへ進むので、帯の文が動かなくなるまで待つ
            prev, still = None, 0
            for _ in range(60):
                await pg.wait_for_timeout(500)
                cur = await pg.inner_text('#tgBansoMsg')
                still = still + 1 if cur == prev else 0
                prev = cur
                if still >= 8: break
        msgs = await pg.evaluate("window.__msgs")
        allm = ' '.join(m.split('｜')[0] for m in msgs)   # 帯の文だけ（｜の後ろは光っている所の中身）
        # 2026-12-16-07：もとの番号と重ねて読まない・アドレスを読まない・過ぎた日付は前年度のものと断る
        assert '1、特設サイト' in allm and '1、1.' not in allm and 'https://' not in allm and '前年度の公募要領のもの' in allm, '③手順の読み方が違います：' + ' ／ '.join(m[:60] for m in msgs)
        assert '金額は、必ず同じに' in allm, '注意で金額をそろえることを言っていません'
        last = await pg.inner_text('#tgBansoMsg')
        assert last.startswith('お疲れさまでした。') and 'Web申請の画面が発表されたら、すぐに申請書を作り、御社が用意する書類の予定表に沿って、申請書を提出できます。' in last and await pg.evaluate("document.getElementById('tgMotoTab').classList.contains('tgGlow')"), '最後に申請の素を案内していません：' + last
        copies = await pg.query_selector_all('#digOut .tsAppCopy')
        assert len(copies) == 2, '「写す」は中身のある欄だけに出すはず：%d' % len(copies)
        await copies[1].click(); await pg.wait_for_timeout(300)
        clip = await pg.evaluate('navigator.clipboard.readText()')
        assert clip == '事故防止コンサルティングの活用による安全性の向上', '写した中身が違います：' + clip
        await pg.click('#digOut .tsAppWebPrint')
        assert (await pg.evaluate('window.__printed || 0')) >= 1, '印刷が呼ばれていません'
        area = await pg.inner_text('#tgAppPrintArea')
        assert 'Web申請　打ち込む内容の一覧' in area and '作成者は、ご利用者ご本人です' in area, '印刷用の一覧に見出しか周知の文が入っていません'
        async with pg.expect_download() as dl:
            await pg.click('#digOut .tsAppWebSave')
        d = await dl.value
        assert d.suggested_filename.startswith('Web申請_打ち込む内容_') and d.suggested_filename.endswith('.csv'), '保存の名前が違います：' + d.suggested_filename
        csv = open(await d.path(), 'rb').read().decode('utf-8-sig')
        assert '事業者番号' in csv and '見積書の写し' in csv, '保存した一覧に中身が入っていません'
        # 2 案内も様式も無い公式ページ → 理由の行と「Web申請の一覧を作る」
        MODE['page'] = 'none'; ASKED.clear()
        await pg.click('#digOut button[data-act="appform"]')
        await pg.wait_for_selector('#digOut .tsAppWebGo', timeout=20000)
        note = await pg.inner_text('#digOut .tsAppWebNote')
        assert '申請様式らしいファイル' in note, '様式が見つからない理由の行が出ていません：' + note
        assert not ASKED, 'ボタンを押す前に判定エンジンへ頼んでいます'
        await pg.click('#digOut .tsAppWebGo')
        await pg.wait_for_selector('#digOut .tsAppGo', timeout=20000)
        assert (await pg.inner_text('#digOut .tsAppGo')).strip() == 'この内容でWeb申請の一覧を作る', 'ボタンからWeb申請へ進んでいません'
        assert not errs, '画面の中で誤りが出ました：' + errs[0]
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
