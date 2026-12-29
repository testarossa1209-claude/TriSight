# -*- coding: utf-8 -*-
"""新しく開いたトライゲイトに、前に調べた会社の名前が出ないこと（2026-12-30-01・宏史さんの指示）の試験
① 前回の会社・一覧・自動発掘の登録・取ると決まった制度が端末に残っていても、開いた画面と声に、前の会社の名前も前の一覧も出ない（F5でも同じ）
② 案内は「診断する会社」の欄から始まる。端末の中身は消えていない
③ その会社を選ぶと、前回の一覧が戻る。別の会社を選ぶと、前の会社の一覧と名前が画面から消える
④ 受給計画書から戻ったときは、会社を引き継ぐ"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO
A, B = '前田試験介護株式会社', '新規試験工業株式会社'
co = lambda n: {"会社": {"名称": n, "本店所在地": "東京都立川市"}}
SV = {"company": A, "keyword": "", "status": "", "savedAt": "2026-12-29T01:00:00Z", "night": True, "nightAt": "2026-12-29T18:00:00Z", "nightNote": A + "の発掘", "nightCompany": A,
      "rows": [{"id": "z1", "title": "前の会社の補助金", "name": "前の会社の補助金"}]}
LS = {"trisight_dig_company": co(A), "trisight_dig_company_lib": {A: co(A), B: co(B)}, "trisight_dig_saved": SV,
      "tritask_inbox": [{"id": "c1", "program_name": "前の会社の補助金", "company_name": A, "tg_kettei": True}]}
SEED = "try{ if(!localStorage.getItem('__s')){ localStorage.setItem('__s','1'); localStorage.setItem('trisight_dig_company_name'," + json.dumps(A) + ");" + "".join("localStorage.setItem(%s,%s);" % (json.dumps(k), json.dumps(json.dumps(v))) for k, v in LS.items()) + " } }catch(_){}"
# 見えている文字（選び欄の中の候補は、欄を押すまで見えないので、選ばれている1つだけを数える）
SEE = """() => { let t = document.body.innerText; document.querySelectorAll('select').forEach(s => { t = t.split(s.innerText).join(s.selectedIndex >= 0 ? s.options[s.selectedIndex].text : ''); }); return t; }"""

async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox']); errs = []
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*'}
    async def gate(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    async def box(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'ok': True, 'data': {'trisight_dig_company_name': A, 'trisight_dig_saved': json.dumps(SV, ensure_ascii=False)}}))
    async def tts(r):
        q = json.loads(r.request.post_data or '{}') if r.request.method != 'OPTIONS' else {}
        await r.fulfill(status=200, content_type='audio/wav', headers=H, body=q.get('text', ''))
    c = await b.new_context(viewport={'width': 1300, 'height': 900}, service_workers='block')
    await c.route('**/api/gate*', gate); await c.route('**/api/box*', box); await c.route('**/api/tts*', tts); await c.add_init_script(FAKE_AUDIO + SEED)
    pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
    async def unlock():
        await pg.wait_for_timeout(1000)
        if await pg.query_selector('#ogGo'): await pg.click('#ogGo')
        await pg.click('#tgNaviGo', timeout=15000)
    async def clean(w):
        await pg.wait_for_function("() => /診断する会社/.test(document.getElementById('tgBansoMsg').innerText)", timeout=15000); await pg.wait_for_timeout(2500)
        t = await pg.evaluate(SEE); i = t.find(A)
        assert i < 0, w + '：前の会社の名前が画面に出ています：' + t[max(0, i - 60):i + 60]
        assert '前の会社の補助金' not in t and '前回の結果' not in t and not await pg.query_selector('#digOut tr[data-id]'), w + '：前の会社の一覧が出ています'
        v = ' '.join(await pg.evaluate("window.__koe.log")); assert A not in v and '前に調べた' not in v, w + '：声に前の会社が出ています：' + v
        g = await pg.evaluate("(document.querySelector('.tgGlow') || {}).id"); assert g == 'digCompanySel', w + '：会社を選ぶ欄が光っていません：' + str(g)
    try:
        await pg.goto(base() + 'TriGate.html'); await unlock(); await clean('新しく開いたとき')
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'mae_1_hiraku.png'))
        await pg.reload(); await unlock(); await clean('F5で開き直したとき')
        raw = await pg.evaluate("() => { const f = document.createElement('iframe'); document.body.appendChild(f); return JSON.stringify(JSON.parse(f.contentWindow.localStorage.getItem('trisight_dig_company'))); }")
        assert A in str(raw), '端末に残しておくはずの会社の情報が消えています'
        # ③
        await pg.select_option('#digCompanySel', A); await pg.wait_for_selector('#digOut tr[data-id="z1"]', timeout=8000)
        assert A in str(await pg.evaluate("window.tsCompanyName()"))
        if SHOTS: await pg.wait_for_timeout(900); await pg.screenshot(path=os.path.join(SHOTS, 'mae_2_erabu.png'))
        await pg.select_option('#digCompanySel', B); await pg.wait_for_timeout(1500)
        t = await pg.evaluate(SEE); i = t.find(A); assert i < 0, '会社を切り替えたのに、前の会社の名前が残っています：' + t[max(0, i - 60):i + 60]
        assert not await pg.query_selector('#digOut tr[data-id]'), '会社を切り替えたのに、前の会社の一覧が残っています'
        await pg.wait_for_function("n => document.getElementById('tgBansoMsg').innerText.indexOf('調べる会社は、' + n) >= 0", arg=B, timeout=8000)
        # ④
        await pg.goto(base() + 'TriGate.html', referer=base() + 'TriPlan.html'); await pg.wait_for_timeout(2500)
        assert await pg.evaluate("window.tsCompanyName()") == B, '受給計画書から戻ったのに、会社が引き継がれていません'
        assert not errs, '画面の中で誤りが出ました：' + errs[0]
    finally:
        await b.close()

if __name__ == '__main__':
    sys.exit(run(test, navi=True, tsuzuki=False))
