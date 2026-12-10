# -*- coding: utf-8 -*-
"""トライゲイトの「受給計画書を作る」で、途中の回が届かなかったときの試験（2026-12-11-01・受給計画書が「3／4」のまま20分以上止まった件）
・届かなかった回があると、待ち続けずに知らせが出る。届いた回の答えは端末に残る（triplan_parts）
・もう一度押すと、届かなかった回だけを頼み直し、計画データ（triplan_last）ができる。できたら残した分は消える
中継（判定エンジン）は試験の側で答える。製品の画面は変えない。試験の会社は架空。"""
import sys, os, json, threading, http.server, socketserver, functools, io, wave
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, ROOT, SHOTS

CO = "試験運輸株式会社"
COMPANY = {"様式版": "3.0", "会社": {"名称": CO, "法人名_正式名称": CO, "代表者_役職": "代表取締役", "代表者_氏名": "試験 一郎",
           "本店所在地_都道府県": "神奈川県", "本店所在地_市区町村": "相模原市"}, "事業": {"業種_大分類": "運輸業、郵便業"}}
ROWS = [{"id": "mlit-t%d" % i, "title": "試験の補助金%d（令和8年度）" % i, "ts_source": "国土交通省",
         "subsidy_max_limit": 1000000, "acceptance_end_datetime": "2026-12-25T17:00:00", "target_area_search": "全国",
         "front_subsidy_detail_page_url": "https://www.mlit.go.jp/test/%d.html" % i} for i in range(1, 9)]
META = {'relay_version': '2026-12-01-01', 'read_version': 'r2', 'model': 'claude-sonnet-4-6'}
CALLS = {'plan': [], 'tts': []}
FAIL = True

def plan_answer(items):
    seido = [{"id": it["id"], "名称": "試験の補助金" + it["id"][-1], "発出元": "国土交通省", "使い道": "試験", "締切": "2026-12-25",
              "AIアドバイス": {"整えること": ["試験の整えること"], "理由": "試験"},
              "採点": {"取りやすさ": 4, "締切の早さ": 2, "金額のうまみ": 3, "書類量": 3, "受給までの期間": 2, "一言": "試験の一言"}} for it in items]
    return {"はじめに": "試験のはじめに", "前提": ["試験"], "制度": seido[:-1], "来期候補": seido[-1:],
            "確認待ち": [{"項目": "共通の確認", "決まること": "試験", "確認先": "国土交通省"}], "見送り": [],
            "約束ごと": ["試験の約束"], "当社の受け持ち": "試験", "当社が受け持たないこと": "試験"}

def silent_wav():
    b = io.BytesIO(); w = wave.open(b, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
    w.writeframes(b'\x00\x00' * 800); w.close(); return b.getvalue()

async def test(p):
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required'])
    errs = []
    try:
        ctx = await b.new_context(viewport={'width': 1400, 'height': 1000}, service_workers='block')
        pg = await ctx.new_page()
        pg.on('pageerror', lambda e: errs.append(str(e)))
        CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS', 'Access-Control-Expose-Headers': '*'}
        async def gate(route):
            if route.request.method == 'OPTIONS':
                await route.fulfill(status=200, headers=CORS, body=''); return
            q = {}
            try: q = json.loads(route.request.post_data or '{}')
            except Exception: q = {}
            if q.get('task') == 'plan_make':
                items = q.get('payload', {}).get('items', [])
                CALLS['plan'].append(q.get('payload', {}))
                if FAIL and any(it['id'] == 'mlit-t4' for it in items):
                    await route.fulfill(status=502, content_type='application/json', headers=CORS, body=json.dumps({'error': '試験の失敗'}, ensure_ascii=False)); return
                body = dict(META, text=json.dumps(plan_answer(items), ensure_ascii=False))
            else:
                body = {'portal': True, 'ok': True, 'items': [], 'records': []}
            await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps(body, ensure_ascii=False))
        async def tts(route):
            if route.request.method == 'OPTIONS':
                await route.fulfill(status=200, headers=CORS, body=''); return
            CALLS['tts'].append(json.loads(route.request.post_data or '{}'))
            await route.fulfill(status=200, content_type='audio/wav', headers=CORS, body=silent_wav())
        await ctx.route('**/api/gate*', gate)
        await ctx.route('**/api/tts*', tts)
        saved = {"company": CO, "kw": "", "status": "試験", "savedAt": "2026-12-03T09:00:00+09:00", "rows": ROWS}
        # 新しい窓を開いた直後の空の画面（about:blank）では端末の記憶に触れないため、下準備は try で包む
        await ctx.add_init_script("try{localStorage.setItem('trisight_access_code','TEST');localStorage.setItem('trisight_open_trigate','1');localStorage.setItem('trisight_open_trigate_code','TEST');window.prompt=()=>'TEST';"
                                  + "localStorage.setItem('trisight_dig_company', %s);" % json.dumps(json.dumps(COMPANY, ensure_ascii=False))
                                  + "localStorage.setItem('trisight_dig_company_name', %s);" % json.dumps(CO)
                                  + "if(!localStorage.getItem('__t_saved')){localStorage.setItem('trisight_dig_saved', %s);localStorage.setItem('__t_saved','1');}}catch(_){}" % json.dumps(json.dumps(saved, ensure_ascii=False)))
        await pg.goto('http://127.0.0.1:%d/TriGate.html' % port); await pg.wait_for_timeout(1500)
        if await pg.query_selector('#ogGo'):
            await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
        for _ in range(30):
            if await pg.is_visible('#digPlanBtn'): break
            fb = await pg.query_selector('#digForceBtn')
            if fb and await fb.is_visible(): await fb.click()
            await pg.wait_for_timeout(500)
        assert await pg.is_visible('#digPlanBtn'), '発掘結果があるのに「受給計画書を作る」が出ていません'
        assert (await pg.inner_text('#digPlanBtn')).startswith('受給計画書を作る'), 'ボタンの文字が違います'
        global FAIL
        await pg.click('#digPlanBtn')
        await pg.wait_for_function("() => /受給計画書を作りました|届いた分は残してあります/.test(document.getElementById('digPlanMsg').innerText)", timeout=20000)
        msg = await pg.inner_text('#digPlanMsg')
        assert '2／3 まで届きました' in msg and '1 回分だけを頼み直します' in msg, '届かなかった回の知らせが違います：' + msg
        kept = json.loads(await pg.evaluate("localStorage.getItem('triplan_parts')") or 'null')
        assert kept and len(kept.get('got', {})) == 2, '届いた回の答えが端末に残っていません'
        assert not await pg.evaluate("localStorage.getItem('triplan_last')"), '全部そろう前に計画データを作っています'
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True)
            await pg.locator('#digPlanMsg').scroll_into_view_if_needed()
            await pg.screenshot(path=os.path.join(SHOTS, 'TriGate_plan_resume.png'))
        n1 = len(CALLS['plan']); FAIL = False
        await pg.click('#digPlanBtn')
        await pg.wait_for_function("() => /受給計画書を作りました/.test(document.getElementById('digPlanMsg').innerText)", timeout=20000)
        again = CALLS['plan'][n1:]
        assert len(again) == 1 and [x['id'] for x in again[0]['items']] == ['mlit-t4', 'mlit-t5', 'mlit-t6'], '届かなかった回だけを頼み直していません：%s' % [[x['id'] for x in c['items']] for c in again]
        plan = json.loads(await pg.evaluate("localStorage.getItem('triplan_last')"))
        assert len(plan['制度']) + len(plan['来期候補']) == 8, '頼み直した後の計画データの件数が違います'
        assert not await pg.evaluate("localStorage.getItem('triplan_parts')"), '計画ができた後も残した分が消えていません'
        assert not errs, '画面の中で誤りが出ました：' + errs[0]
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
