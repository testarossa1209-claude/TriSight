# -*- coding: utf-8 -*-
"""調べる前に、基本情報の登録と会社を選ぶことの2つが要ると先に言い、登録の様子に合わせて今すること1つをお願いする（2026-12-30 10:24・宏史さんの指摘）
① 基本情報がどこにも無い → 基本情報の登録が先 ② シートに登録がある → 「シートから読み込む」 ③ 欄に会社がある → 登録は済んでいると言い、選ぶだけをお願いする"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO
CO = {"会社": {"名称": "試験交通株式会社"}}
def ls(k, v): return "localStorage.setItem(%s,%s);" % (json.dumps(k), json.dumps(json.dumps(v)))
async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required']); errs = []
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*'}
    async def gate(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    try:
        for n, init, key, sel, yes, no in ((1, '', 'まず無い', '#digSheetWrap', 'それでは、1つ目からお願いします。', '済んでいます'),
                (2, ls('trisight_office_master_v1', {'orgs': [{'id': 'a', 'gateJSON': CO}]}), 'シート', '#digFromSheet', '光っている「シートから読み込む」を押してください。', '表札'),
                (3, ls('trisight_dig_company_lib', {'試験交通株式会社': CO}), '欄', '#digCompanySel', '「診断する会社」の欄で、会社を選んでください。', '登録してから')):
            c = await b.new_context(viewport={'width': 1366, 'height': 720}, service_workers='block'); await c.route('**/api/*', gate); await c.add_init_script(FAKE_AUDIO + "try{localStorage.setItem('tribanso_yobina', JSON.stringify({ _: { no: 1 } }));%s}catch(_){}" % init)
            pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); await pg.goto(base() + 'TriGate.html'); await pg.wait_for_timeout(1000)
            if await pg.query_selector('#ogGo'): await pg.click('#ogGo')
            await pg.wait_for_function("w => document.getElementById('tgBansoMsg').innerText.indexOf(w) >= 0", arg=yes, timeout=30000)
            t = await pg.inner_text('#tgBansoMsg'); assert no not in t and '調べる前に' in t and '診断する会社を選ぶこと' in t, key + '：' + t
            assert await pg.evaluate("s => document.querySelector('.tgGlow').matches(s)", sel), key + '：光る所が違います'
            if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(900); await pg.screenshot(path=os.path.join(SHOTS, 'kaisha_%d.png' % n))
            if n == 3:   # つながらずに止まったとき
                await pg.select_option('#digCompanySel', index=1)
                await pg.evaluate("async () => { const w = ms => new Promise(r => setTimeout(r, ms)), b = document.getElementById('digBtn'); b.disabled = true; await w(900); document.getElementById('digStatus').textContent = '取得エラー：どこにもつながりませんでした。'; b.disabled = false; }")
                await pg.wait_for_function("() => /入れ方のせいではありません/.test(document.getElementById('tgBansoMsg').innerText)", timeout=9000)
                t = await pg.inner_text('#tgBansoMsg'); assert '語を変え' not in t, t
            await c.close()
        assert not errs, str(errs[:3])
    finally: await b.close()
if __name__ == '__main__':
    sys.exit(run(test, navi=True, tsuzuki=False, yobina=False))
