# -*- coding: utf-8 -*-
"""トライサイト本体の「施策を予定表に載せる」（2026-12-15-01・宏史さんの承認）の試験
・あずさの出力が出ると「📅 施策を予定表に載せる」が出る。押すと、出力の施策が一覧の表（載せる・施策の名前・誰が・いつまでに）に起こされる
  （中継の口の応答は試験の側で差し替える）
・推測で日付を作らない：出力に書かれた日付だけが入る。AIが出力に無い日付を返しても、いつまでにの欄は空く
・「予定表に保存する」で、受け渡し箱 tritask_inbox にカードが1枚（source_product は TriSight®・会社名は「予定表（トライタイム）」と同じ決め方）書かれ、
  決裁の印 tg_kessai が go になる。「載せる」の印を外した施策は入らない。もとからあるカードは変わらない
・保存し直しても、カードは重ならず、同じカードが書き換わる
・会社が決まらないとき（起案基礎情報も企業基礎情報も無い）は保存させず、会社を選ぶ案内が出る
・予定表の画面で「トライサイトの施策」にだけ出て、「トライゲイトの補助金・助成金」には出ない
・画面の中で誤りが出ない
試験の会社・施策は架空。"""
import sys, os, json, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, SHOTS
from test_TriTimeCal_kyotsu import serve, page, seed_js, all_months, d, CO_A, INBOX, KESSAI, CORS
from test_TriSight_v5_yoteihyo_btn import UNLOCK, sheets

def jd(s): return '%d年%d月%d日' % (int(s[:4]), int(s[5:7]), int(s[8:10]))

NAME = '架空の職員定着の施策'
AZUSA = ('■ 5. 施策\n施策1：架空の面談の仕組みを作る。誰が：当社。いつまでに：' + jd(d(30)) + 'までに。\n'
         '施策2：架空の職員アンケートを取る。誰が：御社。いつまでに：3か月以内。\n'
         '施策3：架空の研修の計画を立てる。誰が：御社。いつまでに：来期中。\n■ 6. 確かめること\n架空の確認。')
# AIの答え（差し替え）。施策3には、出力に無い日付をわざと返させる（画面がそれを日付にしないことを確かめる）
AI = {"name": NAME, "items": [{"title": "架空の面談の仕組みを作る", "who": "当社", "due_text": jd(d(30))},
                              {"title": "架空の職員アンケートを取る", "who": "御社", "due_text": ""},
                              {"title": "架空の研修の計画を立てる", "who": "御社", "due_text": jd(d(60))}]}

async def relay(pg, calls):
    async def h(route):
        if route.request.method == 'OPTIONS':
            await route.fulfill(status=204, headers=CORS); return
        calls.append(route.request.post_data or '')
        await route.fulfill(status=200, content_type='application/json', headers=CORS,
                            body=json.dumps({"content": [{"type": "text", "text": json.dumps(AI, ensure_ascii=False)}], "stop_reason": "end_turn", "model": "test"}, ensure_ascii=False))
    await pg.route('**/api/anthropic*', h)

async def open_main(pg, base):
    await pg.goto(base + 'TriSight_v5.html'); await pg.wait_for_timeout(1200)
    await pg.evaluate(UNLOCK); await pg.evaluate("startWorkflow()"); await pg.wait_for_timeout(500)
    await pg.evaluate("kbRefresh(); kbSelect();"); await pg.wait_for_timeout(200)
    assert not await pg.is_visible('#sesakuBtn'), 'あずさの出力が出る前に「施策を予定表に載せる」が出ています'
    await pg.evaluate("showOutput('A', %s)" % json.dumps(AZUSA, ensure_ascii=False))
    assert await pg.is_visible('#sesakuBtn'), 'あずさの出力が出ても「施策を予定表に載せる」が出ません'
    await pg.click('#sesakuBtn'); await pg.wait_for_selector('#sesakuTbl .sesakuRow', timeout=8000)

def box(pg):
    return pg.evaluate("""(function(){ var L = JSON.parse(localStorage.getItem('tritask_inbox') || '[]'), K = JSON.parse(localStorage.getItem('tg_kessai') || '{}');
        return { ts: L.filter(function(c){ return /^TS-SESAKU-/.test(c.id); }), n: L.length, k: K, others: L.filter(function(c){ return !/^TS-SESAKU-/.test(c.id); }) }; })()""")

async def test(p):
    srv, base = serve()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    try:
        # 1. 会社が決まっているとき：表に起こして、保存する
        sh, key = sheets({"会社": {"名称": CO_A}})
        pg, errs = await page(b, seed_js(extra="localStorage.setItem('trisight_kian_sheets', %s); localStorage.setItem('trisight_kian_current', %s);" % (sh, json.dumps(key, ensure_ascii=False))))
        calls = []; await relay(pg, calls)
        await open_main(pg, base)
        assert len(calls) == 1 and '架空の面談の仕組みを作る' in json.loads(calls[0])['messages'][0]['content'], '施策の書き出しで、中継の口にあずさの出力が渡っていません'
        rows = await pg.evaluate("[].map.call(document.querySelectorAll('#sesakuTbl .sesakuRow'), function(r){ return [r.querySelector('.sk-on').checked, r.querySelector('.sk-title').value, r.querySelector('.sk-who').value, r.querySelector('.sk-due').value]; })")
        assert rows == [[True, '架空の面談の仕組みを作る', '当社', d(30)], [True, '架空の職員アンケートを取る', '御社', ''], [True, '架空の研修の計画を立てる', '御社', '']], \
            '施策の表が合いません（出力に無い日付が入っていないか）：%s' % rows
        assert await pg.evaluate("document.getElementById('sesakuName').value") == NAME, '施策のまとまりの名前が入っていません'
        # 2つ目は「載せる」を外し、3つ目に人が日付を入れる
        await pg.evaluate("(function(){ var r = document.querySelectorAll('#sesakuTbl .sesakuRow'); r[1].querySelector('.sk-on').checked = false; })()")
        await pg.fill('#sesakuTbl .sesakuRow:nth-of-type(4) .sk-due', d(45))
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True); el = await pg.query_selector('#sesakuBox'); await el.screenshot(path=os.path.join(SHOTS, 'TriSight_v5_sesaku_hyo.png'))
        await pg.click('#sesakuSave'); await pg.wait_for_timeout(200)
        x = await box(pg)
        assert len(x['ts']) == 1, '保存しても、受け渡し箱にカードが1枚になりません：%s' % x['ts']
        c = x['ts'][0]
        assert c['source_product'] == 'TriSight®' and c['company_name'] == CO_A and c['program_name'] == NAME and c['deadlines'] == [], 'カードの中身が合いません：%s' % c
        assert [(s['title'], s['who'], s['due'], s['est']) for s in c['tt_steps']] == [('架空の面談の仕組みを作る', '当社', d(30), False), ('架空の研修の計画を立てる', '御社', d(45), False)], '工程が合いません：%s' % c['tt_steps']
        assert x['k'].get(c['id']) == 'go', '保存したカードに決裁の印 go が付いていません：%s' % x['k']
        assert x['others'] == INBOX and all(x['k'].get(k) == v for k, v in KESSAI.items()), 'もとからある受け渡し箱のカードか決裁の印が変わっています'
        assert '保存しました' in await pg.evaluate("document.getElementById('sesakuMsg').textContent"), '保存しましたの知らせが出ません'
        # 保存し直す：重ならず、同じカードが書き換わる
        await pg.fill('#sesakuTbl .sesakuRow:nth-of-type(2) .sk-title', '架空の面談の仕組みを作り直す')
        await pg.click('#sesakuSave'); await pg.wait_for_timeout(200)
        y = await box(pg)
        assert len(y['ts']) == 1 and y['ts'][0]['id'] == c['id'] and y['ts'][0]['tt_steps'][0]['title'] == '架空の面談の仕組みを作り直す' and y['n'] == x['n'], '保存し直したとき、カードが重なったか書き換わっていません：%s' % y['ts']
        assert '書き換えました' in await pg.evaluate("document.getElementById('sesakuMsg').textContent"), '書き換えましたの知らせが出ません'
        assert not errs, 'トライサイト本体の画面の中で誤り：%s' % errs
        # 予定表の画面：「トライサイトの施策」にだけ出る
        await pg.goto(base + 'TriTimeCal.html?co=' + urllib.parse.quote(CO_A)); await pg.wait_for_timeout(800)
        await pg.click('#fltBox [data-flt=ts]'); await pg.wait_for_timeout(200)
        li = await pg.evaluate("[].map.call(document.querySelectorAll('#caseList li'), function(e){ return e.innerText; })")
        assert len(li) == 1 and NAME + '（トライサイト）' in li[0] and jd(d(45)) in li[0], '予定表の「トライサイトの施策」の箇条書きが合いません：%s' % li
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, 'TriTimeCal_sesaku_hozon.png'), full_page=True)
        first, chips = await all_months(pg)
        t = '\n'.join(z['t'] for z in chips)
        assert '【当社】' + NAME + '：架空の面談の仕組みを作り直す' in t and '【御社】' + NAME + '：架空の研修の計画を立てる' in t and '架空の職員アンケート' not in t and '架空の設備助成金' not in t, \
            '予定表の「トライサイトの施策」のカレンダーが合いません：%s' % t
        await pg.click('#fltBox [data-flt=tg]'); await pg.wait_for_timeout(200)
        first, chips = await all_months(pg)
        t = '\n'.join(z['t'] for z in chips) + await pg.evaluate("document.getElementById('caseList').innerText")
        assert NAME not in t and '架空の設備助成金' in t, '「トライゲイトの補助金・助成金」に施策が出ているか、補助金が出ません：%s' % t
        assert not errs, '予定表の画面の中で誤り：%s' % errs
        await pg.context.close()
        # 2. 会社が決まらないとき：保存させず、会社を選ぶ案内を出す
        pg, errs = await page(b, seed_js(extra="localStorage.removeItem('trisight_kian_sheets'); localStorage.removeItem('trisight_kian_current');"))
        calls = []; await relay(pg, calls)
        await open_main(pg, base)
        await pg.click('#sesakuSave'); await pg.wait_for_timeout(200)
        msg = await pg.evaluate("document.getElementById('sesakuMsg').textContent")
        assert '会社が決まっていない' in msg and 'クライアント' in msg, '会社が決まらないときの案内が出ません：%s' % msg
        z = await box(pg)
        assert not z['ts'], '会社が決まらないのに、カードが保存されています'
        assert not errs, 'トライサイト本体の画面の中で誤り（会社が決まらないとき）：%s' % errs
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
