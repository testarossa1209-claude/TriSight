# -*- coding: utf-8 -*-
"""トライタイムの予定表（TriTimeCal.html）と共通の部品（TriTimeCal.js）の試験（2026-12-14・宏史さんの指示「予定表が、どのシステムでもトライタイムを利用して開ける・利用できるようにする」）
・会社を渡して開くと、その会社の分だけを月のカレンダーで出す（決裁の印が go のカードの工程と申請締切。go でないカード・ほかの会社の分は出ない）
・エンドユーザー仕様：当社の内部の予定（トライタイムの josei の tgStep〔済〕・tgMail〔送った〕・tgCo〔宛先〕）と入金の見込みは出ない
・札は【御社】【当社】【締切】の色と文字（受給計画書のカレンダーと同じ色）
・会社を渡さずに開くと、会社を選ぶ欄が出て、選ぶとその会社の分が出る（端末にある会社が2社以上のとき）。1社だけなら聞かずにその会社の分が出る（2026-12-14-02）
・画面の中で誤りが出ない
試験の会社・制度は架空。ほかの試験（トライゲイト・受給計画書・トライサイト本体のボタン、野木画面）も、ここの準備を使う。"""
import sys, os, json, datetime, urllib.parse, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, ROOT, SHOTS

T = datetime.date.today()
def d(n): return (T + datetime.timedelta(days=n)).isoformat()

CO_A = '架空精機株式会社'
CO_B = '架空物流株式会社'
def card(cid, co, name, due, steps, src='TriGate®', detail='受給計画書（TriPlan）'):
    return {"id": cid, "source_product": src, "source_detail": detail, "auth_code": "TEST", "company_name": co,
            "program_name": name, "deadlines": [due], "reverse_tasks": [], "status": "未着手", "tt_steps": steps}
STEPS_A = [{"id": "s1", "title": "架空の賃金台帳をそろえる", "who": "御社", "due": d(20), "est": False, "kind": "doc"},
           {"id": "s2", "title": "架空の申請書を作る", "who": "当社", "due": d(25), "est": False, "kind": "plan"}]
STEPS_B = [{"id": "s1", "title": "架空の見積書をそろえる", "who": "御社", "due": d(20), "est": False, "kind": "doc"},
           {"id": "s2", "title": "架空の計画書を作る", "who": "当社", "due": d(26), "est": False, "kind": "plan"}]
INBOX = [card("TP-KY-A1", CO_A, "架空の設備助成金", d(40), STEPS_A),
         card("TP-KY-A2", CO_A, "架空の見送り補助金", d(45), [{"id": "x1", "title": "架空の出してはいけない工程", "who": "御社", "due": d(21), "est": False, "kind": "doc"}]),
         card("TP-KY-B1", CO_B, "架空の物流補助金", d(41), STEPS_B)]
KESSAI = {"TP-KY-A1": "go", "TP-KY-A2": "stop", "TP-KY-B1": "go"}
# 当社の内部の予定（トライタイムの josei）。予定表の画面には出てはいけない
MGMT = [{"id": "josei", "tgStep": {"TP-KY-A1": {"s1": {"st": "done", "at": d(0)}, "s2": {"st": "miss", "at": d(0)}}},
         "tgMail": {"P|TP-KY-A1|s1": d(0)}, "tgCo": {CO_A: {"to": "kakuu-a@example.invalid", "person": "架空 一郎"}}}]
INTERNAL = ['済', '届いていない', 'example.invalid', '架空 一郎', 'あずさ', CO_B, '架空の物流補助金', '架空の見積書', '架空の見送り補助金', '架空の出してはいけない工程']

def seed_js(inbox=INBOX, kessai=KESSAI, extra=''):
    """準備の書き込み（add_init_script で、開く前に1度だけ入れる）"""
    v = lambda x: json.dumps(json.dumps(x, ensure_ascii=False), ensure_ascii=False)
    return ("(function(){ if(sessionStorage.getItem('seeded')) return; sessionStorage.setItem('seeded','1');"
            "localStorage.setItem('trisight_access_code','TEST'); localStorage.setItem('tritask_inbox', %s); localStorage.setItem('tg_kessai', %s);"
            "localStorage.setItem('tritime_mgmt', %s); %s })();" % (v(inbox), v(kessai), v(MGMT), extra))

def serve():
    """手元の http（トライゲイトは file:// で開くと本番へ飛ぶ作りのため。開き方は test_TriGate_sch_close.py と同じ）"""
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    H = functools.partial(Q, directory=ROOT)
    srv = socketserver.TCPServer(('127.0.0.1', 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, 'http://127.0.0.1:%d/' % srv.server_address[1]

CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}

async def page(b, init, w=1300, h=1000):
    ctx = await b.new_context(viewport={'width': w, 'height': h}, service_workers='block')
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('dialog', lambda dg: __import__('asyncio').ensure_future(dg.dismiss()))
    async def gate(route):
        if route.request.method == 'OPTIONS':
            await route.fulfill(status=204, headers=CORS); return
        await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    await pg.route('**/api/gate*', gate)
    await pg.add_init_script("window.prompt=()=>'TEST';" + init)
    return pg, errs

async def all_months(pg):
    """予定表の画面で、予定のある月を全部めくって、札の文字と札の種類を集める"""
    got = []
    await pg.wait_for_selector('#calBox[data-month]', timeout=8000)
    first = await pg.evaluate("document.getElementById('calBox').getAttribute('data-month')")
    for _ in range(4):
        got += await pg.evaluate("[].map.call(document.querySelectorAll('#cal .ttcC'), function(e){ return { t:e.innerText, c:e.className, d:e.closest('td').getAttribute('data-day') }; })")
        await pg.click('#nextMon'); await pg.wait_for_timeout(150)
    return first, got

async def check_only_a(pg, where):
    """会社Aの分だけが出ていて、内部の予定・ほかの会社の分が出ていないこと"""
    head = await pg.evaluate("document.getElementById('coBox').innerText")
    assert (CO_A + ' 様の予定') in head, where + '：予定表の頭に会社名が出ません：' + head
    first, got = await all_months(pg)
    txt = '\n'.join(x['t'] for x in got)
    want = {'【御社】架空の設備助成金：架空の賃金台帳をそろえる': ('on', d(20)), '【当社】架空の設備助成金：架空の申請書を作る': ('us', d(25)),
            '【締切】架空の設備助成金：申請締切': ('dl', d(40))}
    for k, (cls, day) in want.items():
        hit = [x for x in got if x['t'].strip() == k]
        assert hit, where + '：札「%s」が出ません：%s' % (k, txt)
        assert (' ' + cls) in (' ' + hit[0]['c'] + ' ') and hit[0]['d'] == day, where + '：札「%s」の色か日が合いません：%s' % (k, hit[0])
    whole = await pg.evaluate("document.body.innerText") + txt
    bad = [w for w in INTERNAL if w in whole] + (['入金'] if '入金' in txt else [])
    assert not bad, where + '：エンドユーザーの予定表に、当社の内部の予定かほかの会社の分が出ています：%s' % bad
    return first

async def test(p):
    srv, base = serve()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    try:
        # 1. 会社を渡して開く
        pg, errs = await page(b, seed_js())
        await pg.goto(base + 'TriTimeCal.html?co=' + urllib.parse.quote(CO_A)); await pg.wait_for_timeout(800)
        first = await check_only_a(pg, '会社を渡して開いたとき')
        assert first == d(20)[:7], 'はじめに出す月が、予定のある最初の月になっていません：%s' % first
        # 札の色は受給計画書のカレンダーと同じ（御社＝橙・当社＝青・締切＝赤）
        await pg.click('#thisMon'); await pg.wait_for_timeout(150)
        col = await pg.evaluate("(function(){ var o = {}; ['on','us','dl'].forEach(function(k){ var e = document.querySelector('#calKey .ttcC.' + k); o[k] = getComputedStyle(e).backgroundColor; }); return o; })()")
        assert col == {'on': 'rgb(255, 244, 224)', 'us': 'rgb(232, 240, 251)', 'dl': 'rgb(253, 238, 241)'}, '札の色が受給計画書のカレンダーと違います：%s' % col
        assert await pg.evaluate("document.getElementById('verLabel').textContent") == json.load(open(os.path.join(ROOT, 'version.json')))['tritimecal'], '画面の版と version.json の版が違います'
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True)
            await pg.evaluate("(function(){ var m = %s; while(document.getElementById('calBox').getAttribute('data-month') < m) document.getElementById('nextMon').click(); })()" % json.dumps(d(20)[:7]))
            await pg.screenshot(path=os.path.join(SHOTS, 'TriTimeCal_kaisha.png'), full_page=True)
        assert not errs, '予定表の画面の中で誤り：%s' % errs
        await pg.context.close()
        # 2. 会社を渡さずに開く：会社を選ぶ欄（go のカードの会社だけ）が出て、選ぶとその会社の分が出る
        pg, errs = await page(b, seed_js())
        await pg.goto(base + 'TriTimeCal.html'); await pg.wait_for_timeout(800)
        assert not await pg.is_visible('#calBox'), '会社を選ぶ前にカレンダーが出ています'
        opts = await pg.evaluate("[].map.call(document.querySelectorAll('#coSel option'), function(o){ return o.value; }).filter(Boolean)")
        assert opts == sorted([CO_A, CO_B]), '会社を選ぶ欄の中身が合いません：%s' % opts
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, 'TriTimeCal_erabu.png'))
        await pg.select_option('#coSel', CO_A); await pg.wait_for_timeout(300)
        await check_only_a(pg, '会社を選んだとき')
        assert not errs, '予定表の画面の中で誤り（会社を選ぶとき）：%s' % errs
        await pg.context.close()
        # 2b. 会社を渡さずに開き、端末にある会社が1社だけのとき（エンドユーザーの端末）：聞かずにその会社の予定表を開く（2026-12-14-02）
        pg, errs = await page(b, seed_js(inbox=INBOX[:2], kessai={"TP-KY-A1": "go", "TP-KY-A2": "stop"}))
        await pg.goto(base + 'TriTimeCal.html'); await pg.wait_for_timeout(800)
        assert not await pg.query_selector('#coSel'), '会社が1社だけなのに、会社を選ぶ欄が出ています'
        assert 'どの会社の予定表を出しますか' not in await pg.evaluate("document.body.innerText"), '会社が1社だけなのに「どの会社の予定表を出しますか」と聞いています'
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, 'TriTimeCal_1sha.png'))
        await check_only_a(pg, '会社が1社だけの端末で、会社を渡さずに開いたとき')
        assert not errs, '予定表の画面の中で誤り（1社だけの端末）：%s' % errs
        await pg.context.close()
        # 3. 予定の集め方（共通の部品）：会社とシステムで絞れる
        pg, errs = await page(b, seed_js())
        await pg.goto(base + 'TriTimeCal.html'); await pg.wait_for_timeout(500)
        r = await pg.evaluate("""[TriTimeCal.collect({ company:%s }).length, TriTimeCal.collect({}).length, TriTimeCal.collect({ source:'受給計画書' }).length,
            TriTimeCal.collect({ source:'トライサイト本体' }).length, TriTimeCal.collect({}).some(function(x){ return /入金/.test(x.t); })]""" % json.dumps(CO_A, ensure_ascii=False))
        assert r == [3, 6, 6, 0, False], '予定の集め方（会社・システムで絞る、go だけ、入金なし）が合いません：%s' % r
        assert not errs, '予定表の画面の中で誤り（集め方）：%s' % errs
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
