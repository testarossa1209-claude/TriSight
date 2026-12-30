# -*- coding: utf-8 -*-
"""待っていただく間も黙らない（2026-12-30 10:59・宏史さんの指摘「発掘中も黙ってますね」）
① 前の一覧が出たまま新着探索を押しても、発掘の案内に替わり、今の作業に合わせて話し、秒数が出る。終わったら件数を言って「詳細」を光らせる
② 帯に別の案内が出ているときに始めても話す。「ナビはいらない」で閉じていれば出さない
③ 計画書・判定・照合の間も話す ④ 公募要領を取り寄せる間も話し、だめなら次にすることを言う ⑤ 「申請書をすぐ出す」でも30秒の声かけが出る"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO
CO = {"会社": {"名称": "試験交通株式会社"}}
INIT = "try{localStorage.setItem('trisight_dig_company',%s);localStorage.setItem('trisight_dig_company_lib',%s);}catch(_){}" % (json.dumps(json.dumps(CO)), json.dumps(json.dumps({"試験交通株式会社": CO})))
ROW = '<table class="digtbl"><tbody><tr data-id="t1"><td>試験の補助金</td><td><button class="dbtn" data-act="detail">詳細</button></td></tr></tbody></table>'
M = "document.getElementById('tgBansoMsg').innerText"; SUB = "document.getElementById('tgBansoSub').innerText"
async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required']); errs = []
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
    async def gate(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    async def tts(r): await r.fulfill(status=200, content_type='audio/wav', headers=H, body=json.loads(r.request.post_data or '{}').get('text', '') if r.request.method != 'OPTIONS' else '')
    try:
        c = await b.new_context(viewport={'width': 1366, 'height': 720}, service_workers='block'); await c.route('**/api/*', gate); await c.route('**/api/tts*', tts); await c.add_init_script(FAKE_AUDIO + INIT)
        pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); await pg.goto(base() + 'TriGate.html'); await pg.wait_for_timeout(1500)
        if await pg.query_selector('#ogGo'): await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
        async def msg(w, ms=25000): await pg.wait_for_function("w => " + M + ".indexOf(w) >= 0", arg=w, timeout=ms)
        async def st(t): await pg.evaluate("t => { document.getElementById('digStatus').textContent = t; }", t)
        async def dis(i, v): await pg.evaluate("([i, v]) => { document.getElementById(i).disabled = v; }", [i, v])
        # ①
        await pg.evaluate("h => { const o = document.getElementById('digOut'); o.style.display = 'block'; o.innerHTML = h; }", ROW); await pg.evaluate("tgTourAgain()"); await msg('前に調べた一覧')
        await dis('digBtn', True); await st('神奈川県相模原市の独自制度を検索しています…（もう少しかかります）')
        await msg('合う制度を探しています'); assert not await pg.query_selector('.tgGlow'), '探している間も前の矢印が残っています'
        await msg('県や市の制度を、ウェブで探しています'); s = await pg.evaluate(SUB); assert '独自制度を検索しています' in s and '秒）' in s, s
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'matsu_1.png'))
        await st('台帳にある案件を掲載元で確認しています…'); await msg('掲載元のページで確かめています'); await msg('下に一覧が出ます')
        log = await pg.evaluate("window.__koe.log"); assert sum('ウェブで探しています' in x for x in log) == 1 and any('掲載元のページ' in x for x in log), log
        await dis('digBtn', False); await msg('探し終わりました。一覧に1件、出ています。'); assert '秒）' not in await pg.evaluate(SUB)
        await pg.wait_for_function("() => { const g = document.querySelector('.tgGlow'); return g && g.dataset.act === 'detail'; }", timeout=5000)
        # ②
        await pg.evaluate("TriBanso.guide('別の案内です。「開く」を押してください。', null)"); await dis('digBtn', True); await msg('合う制度を探しています'); await dis('digBtn', False)
        await pg.evaluate("TriBanso.end()"); await dis('digBtn', True); await pg.wait_for_timeout(1500); assert not await pg.is_visible('#tgBanso'), '閉じたのに出てきました'; await dis('digBtn', False)
        # ③
        await pg.evaluate("tgTourAgain()")
        for i, w, w2 in (('digPlanBtn', '受給計画書を作っています', '見送るかの考え'), ('digFullGateBtn', '1つずつ詳しく判定しています', '取れそうかどうか'), ('matchBtn', '1つずつ突き合わせています', '確かめが要るもの')):
            await dis(i, True); await msg(w); await msg(w2); await dis(i, False)
        # ④
        await pg.evaluate("""() => { const o = document.getElementById('digOut'); o.innerHTML = '<table><tbody><tr data-id="s"><td>x</td></tr><tr class="digdetail"><td><div id="bx"><dl><dt>公募要領</dt><dd><button data-act="guide" data-id="s" data-field="application_guidelines">公募要領</button><div class="digguide"></div></dd></dl></div></td></tr></tbody></table>';
          tgBanso.start({ cardId: 'c', srcId: 's', name: '', box: document.getElementById('bx') }); }""")
        async def osoi(r):
            import asyncio; await asyncio.sleep(3); await r.fulfill(status=500, content_type='application/json', headers=H, body='{"error":"x"}')
        await c.route('**/api/jgrants*', osoi)
        await pg.evaluate("document.querySelector('#bx button').click()"); await msg('公募要領を取り寄せています'); await msg('取り寄せられませんでした')
        # ⑤
        await pg.evaluate("TriBanso.end(); document.getElementById('digOut').innerHTML = ''; TriBanso.setup({ machi: 2500 }); document.getElementById('tgSuguBtn').click()")
        await pg.wait_for_function("() => document.getElementById('tgSugu') && /分からないことはありますか/.test(" + SUB + ")", timeout=25000)
        if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, 'matsu_2_sugu.png'))
        assert not errs, str(errs[:3])
    finally: await b.close()
if __name__ == '__main__':
    sys.exit(run(test))
