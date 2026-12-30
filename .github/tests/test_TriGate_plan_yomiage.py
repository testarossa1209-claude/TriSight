# -*- coding: utf-8 -*-
"""トライゲイトの「受給計画書を作る」と、発掘後の読み上げの試験（2026-12-03・宏史さんの決定 12/2）
・発掘結果があると「受給計画書を作る」が出る。押すと、一覧を3件ずつ（2026-12-11-01で6件から変更）に分けて判定エンジン（plan_make）へ頼み、
  答えを1つの計画データに合わせて端末に置く（triplan_last）。宛先は選んでいる会社。確認待ちは同じ項目を1つにまとめる
・「できた計画書を開く」で計画書の画面が開き、補足資料（レーダーチャート）まで出る
・読み上げ：件数と上位3件の文を、なぎさの声（Google Achernar・2026-12-30-10 から）で中継の /api/tts に頼む。スイッチを切ると頼まない
中継（判定エンジン・声）は試験の側で答える。製品の画面は変えない。試験の会社は架空。"""
import sys, os, json, threading, http.server, socketserver, functools, io, wave
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, ROOT

CO = "試験運輸株式会社"
COMPANY = {"様式版": "3.0", "出所": "試験のヒアリングシート", "会社": {"名称": CO, "法人名_正式名称": CO, "代表者_役職": "代表取締役", "代表者_氏名": "試験 一郎",
           "除外条件宣言": {"会社都合の解雇・退職勧奨なし": False, "会社都合の解雇・退職勧奨の注記": "試験の会社都合の離職の注記"},
           "本店所在地_都道府県": "神奈川県", "本店所在地_市区町村": "相模原市"}, "事業": {"業種_大分類": "運輸業、郵便業"}}
ROWS = [{"id": "mlit-t%d" % i, "title": "試験の補助金%d（令和8年度）" % i, "ts_source": "国土交通省",
         "subsidy_max_limit": 1000000, "acceptance_end_datetime": "2026-12-25T17:00:00", "target_area_search": "全国",
         "front_subsidy_detail_page_url": "https://www.mlit.go.jp/test/%d.html" % i} for i in range(1, 9)]
META = {'relay_version': '2026-12-12-02', 'read_version': 'r2', 'model': 'claude-sonnet-4-6'}
CALLS = {'plan': [], 'tts': []}

def plan_answer(items):
    seido = [{"id": it["id"], "名称": "試験の補助金" + it["id"][-1], "発出元": "国土交通省", "使い道": "試験", "締切": "2026-12-25", "締切表示": "2026年12月25日（木）17時",
              "AIアドバイス": {"整えること": ["試験の整えること"], "理由": "試験"},
              "採点": {"取りやすさ": 4, "締切の早さ": 2, "金額のうまみ": 3, "書類量": 3, "受給までの期間": 2, "一言": "試験の一言"}} for it in items]
    return {"はじめに": "試験のはじめに", "前提": ["令和8年度の各制度は、いずれも受付終了済み"], "制度": seido[:-1], "来期候補": seido[-1:],
            "確認待ち": [{"項目": "共通の確認", "決まること": "試験", "確認先": "国土交通省"},
                     {"項目": items[0]["id"] + "：記号付きの確認", "決まること": "試験", "確認先": "試験"}], "見送り": [],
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
        await pg.click('#digPlanBtn')
        await pg.wait_for_function("() => /受給計画書を作りました|古い版|できませんでした|読み込まれていない/.test(document.getElementById('digPlanMsg').innerText)", timeout=20000)
        msg = await pg.inner_text('#digPlanMsg')
        assert '受給計画書を作りました' in msg, '計画書ができていません：' + msg
        assert len(CALLS['plan']) == 3, '8件を3件ずつ（3回）に分けて頼んでいません：%d回' % len(CALLS['plan'])
        assert sorted(len(c['items']) for c in CALLS['plan']) == [2, 3, 3], '分け方が違います'
        assert '神奈川県' in json.dumps(CALLS['plan'][0].get('company', {}), ensure_ascii=False), '企業基礎情報が渡っていません'
        first = [c for c in CALLS['plan'] if c['items'][0]['id'] == 'mlit-t1'][0]
        assert '国土交通省' in first['items'][0]['text'] and 'mlit.go.jp/test/1.html' in first['items'][0]['text'], '制度の掲載元・URLが渡っていません'
        plan = json.loads(await pg.evaluate("localStorage.getItem('triplan_last')"))
        assert plan['宛先']['会社名'] == CO and '代表取締役' in plan['宛先']['代表者'], '宛先が違います：' + json.dumps(plan['宛先'], ensure_ascii=False)
        assert len(plan['制度']) == 5 and len(plan['来期候補']) == 3, '答えを合わせた件数が違います'
        assert len([x for x in plan['確認待ち'] if x['項目'] == '共通の確認']) == 1, '同じ確認待ちを1つにまとめていません'
        # 2026-12-12-02：確認待ちの頭の制度の内部の記号は制度名に置き換わる／前提はAIの文でなく企業基礎情報と発掘日から／曜日は暦どおり
        ks = [x['項目'] for x in plan['確認待ち']]
        assert not any('mlit-t' in k for k in ks) and any(k.startswith('試験の補助金') and k.endswith('：記号付きの確認') for k in ks), '確認待ちに制度の記号が残っています：' + json.dumps(ks, ensure_ascii=False)
        pre = ' '.join(plan['前提'])
        assert 'いずれも受付終了済み' not in pre and '試験のヒアリングシート' in pre and '発掘日' in pre and '試験の会社都合の離職の注記' in pre, '前提が企業基礎情報と発掘日から組み立てられていません：' + pre
        sh = [g.get('締切表示', '') for g in plan['制度'] + plan['来期候補']]
        assert sh and all('2026年12月25日（金）' in x for x in sh), '曜日が暦どおりに直っていません：' + json.dumps(sh, ensure_ascii=False)
        # 2026-12-12-01：「はじめに」は1回目の答えの文でなく、まとめた後の件数から組み立てる（一覧と食い違っていた件）
        assert '今期に取りに行く予定の候補 5件' in plan['はじめに'] and '来期に取りに行く予定の候補 3件' in plan['はじめに'] and '試験のはじめに' not in plan['はじめに'], '「はじめに」がまとめた後の件数になっていません：' + plan['はじめに']
        assert plan['様式'] == '受給計画データ' and plan['計画番号'].startswith('TG-'), '計画データの見出しが違います'
        # できた計画書を開く → 補足資料まで出る
        async with ctx.expect_page() as np:
            await pg.click('#digPlanMsg a')
        tp = await np.value
        tp.on('pageerror', lambda e: errs.append('計画書の画面：' + str(e)))
        await tp.wait_for_load_state()
        for _ in range(40):
            if await tp.evaluate("document.querySelectorAll('#out .rdc').length") > 0: break
            if await tp.query_selector('#ogGo'): await tp.click('#ogGo')
            await tp.wait_for_timeout(500)
        n = await tp.evaluate("document.querySelectorAll('#out .rdc').length")
        assert n == 8, '計画書の画面の補足資料にレーダーチャートが出ていません：%d' % n
        await tp.close()
        # 2026-12-29-01：開いた時からの伴走の声は、この試験では見ない（test_TriGate_hiraku_bansou.py が見る）。帯を閉じておく
        await pg.evaluate("() => { window.TriBanso.end(); }")
        await pg.wait_for_timeout(1000); CALLS['tts'].clear()   # 閉じる直前に頼んだ声が届き終わるのを待つ
        # 読み上げ：件数と上位3件を、なぎさの声で頼む
        await pg.evaluate("rows => window.tsDigSpeak(rows)", ROWS[:5])
        for _ in range(30):
            if CALLS['tts']: break
            await pg.wait_for_timeout(300)
        assert CALLS['tts'], '読み上げを中継の声の窓口に頼んでいません'
        t = CALLS['tts'][0]
        assert t.get('voice') == 'Achernar' and t.get('vendor') == 'google', 'なぎさの声になっていません：' + json.dumps(t, ensure_ascii=False)[:200]
        assert '5件見つかりました' in t['text'] and '1つ目、試験の補助金1' in t['text'] and '3つ目、試験の補助金3' in t['text'] and '試験の補助金4' not in t['text'], '読み上げの文が違います：' + t['text']
        assert CO in t['text'], '会社名が読み上げの文に入っていません'
        # スイッチを切ると頼まない（端末に覚える）
        await pg.uncheck('#digSpeakOn')
        k = len(CALLS['tts'])
        await pg.evaluate("rows => window.tsDigSpeak(rows)", ROWS[:2]); await pg.wait_for_timeout(1500)
        assert len(CALLS['tts']) == k, 'スイッチを切ったのに読み上げを頼んでいます'
        assert await pg.evaluate("localStorage.getItem('tg_yomiage')") == '0', 'スイッチの切りを端末に覚えていません'
        assert not errs, '画面の中で誤りが出ました：' + errs[0]
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
