# -*- coding: utf-8 -*-
"""トライタイム：選ぶまで先へ進めない窓のボタンの説明（2026-12-31-04・宏史さんの指摘 10:43「ちゃんとすべてのボタンについての説明をしないとナビとはいえません」の残り）。
今回足した所だけを確かめる。
① 入口・使う人を選ぶ窓・野木画面の鍵・始める窓・知らせの窓などに「❓ 使い方」が付き、押すと、その窓の全部のボタンの説明が出て、声でも読む
② 画面の上に開く小さな窓（管理者へ上申する、など）が出ている間も、帯の「❓ 使い方」が押せて、その窓のボタンだけが説明つきで並ぶ
③ 画面の元に書いてある該当のボタンに、説明の抜けが無い
「予定表の作り方を選ぶ」と手で組む表（pw_・hb_）は、2026-11-08 から、どの画面にも出ていないので説明を置かない。出すようにした時は、ここで落ちる"""
import sys, os, re, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS, ROOT
from test_TriTime_annai import hiraku
OSU = "i => document.getElementById(i).click()"
MADO_ID = ['ogGo', 'tsPortalNo', 'tsPortalGo', 'stLater', 'lgLater', 'lgOpen', 'shPickClose', 'zgSkip', 'zgGo', 'labLockGo', 'pc_load', 'pc_mine']
AKERU = """q => { const w = document.querySelector(q), b = w.querySelector('.ttaMado button'); if(!b) return null; window.__koe.log = []; b.click(); const r = b.getBoundingClientRect();
  const nokori = [...w.querySelectorAll('button')].filter(x => x !== b && !x.disabled && x.getClientRects().length).map(x => x.textContent.trim());
  return { t: b.nextSibling.innerText, nokori, mieru: document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2) === b }; }"""
ICHI = """() => { const b = document.getElementById('ttaTsukai'), r = b.getBoundingClientRect(), mieru = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2) === b; b.click();
  const L = TriTimeAnnai.ichiran(1).map(x => [x.n, x.doko, x.t]); return { mieru, L, box: document.getElementById('ttaBox').innerText }; }"""

async def mado(pg, q, na, matsu=True):
    await pg.wait_for_selector(q + ' .ttaMado button', state='attached', timeout=8000)
    x = await pg.evaluate(AKERU, q); print(q, x['nokori'])
    assert x['mieru'], q + '：窓の「使い方」が隠れて押せません'
    for n in na: assert '「%s」' % n in x['t'], '%s：「%s」の説明がありません：%s' % (q, n, x['t'])
    assert all(len(p.split('\n')[-1]) > 8 for p in re.split(r'\n\s*\n', x['t'].strip())), q + '：説明が空のボタンがあります：' + x['t']
    if matsu:
        await pg.wait_for_function("() => window.__koe.log.length > 0", timeout=8000)
    await pg.evaluate("q => document.querySelector(q + ' .ttaMado button').click()", q)

async def test(p):
    # ③
    a = open(os.path.join(ROOT, 'TriTimeAnnai.js'), encoding='utf-8').read(); H = a[a.index('  var HYO = ['):a.index('  /* いま使っている端末で')]
    for i in MADO_ID: assert re.search(r"#%s\b" % i, H), 'ボタンの説明がありません：#' + i

    src = open(os.path.join(ROOT, 'TriTime.html'), encoding='utf-8').read()
    assert src.count('pwBtnHTML()') == 1, '「予定表の作り方を選ぶ」を画面に出したら、窓と手で組む表のボタンの説明も TriTimeAnnai.js に足してください'

    b, pg = await hiraku(p, 'kanri')
    try:
        # ② 窓が開いている間の、帯の「使い方」
        await pg.wait_for_selector('#js_open', state='attached', timeout=15000); await pg.evaluate(OSU, 'js_open'); x = await pg.evaluate(ICHI)
        assert x['mieru'], '窓が出ている間、帯の「使い方」が押せません'
        assert [l[0] for l in x['L']] == ['上申する', 'やめる'] and all(l[1] == 'いま開いている「管理者へ上申する」の窓' and l[2] for l in x['L']), '窓のボタンだけが並んでいません：' + str(x['L'])
        await pg.evaluate("window.__koe.log = []; document.querySelector('#ttaBox [data-ttn=\"1\"]').click()"); await pg.wait_for_function("() => window.__koe.log.length > 0", timeout=8000)
        assert await pg.evaluate("document.getElementById('js_no').classList.contains('tgGlow') && !!document.getElementById('ssMv')"), '押したボタンが光らないか、窓が閉じています'
        await pg.evaluate(OSU, 'js_no')
        # ① 進めない窓
        await pg.evaluate("tsPortalAsk()"); await mado(pg, '#tsPortal', ['やめる', '確かめて進む']); await pg.evaluate("document.getElementById('tsPortalNo').click()")
        await pg.keyboard.press('Control+Shift+Z'); await mado(pg, '#zeusGate', ['ふつうの画面で使う', '開く']); await pg.evaluate("document.getElementById('zgSkip').click()")
        assert not pg.errs, pg.errs[0]
    finally: await b.close()

    # 入口（認証コードの前）と、共用端末で使う人を選ぶ窓
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    try:
        c = await b.new_context(service_workers='block', viewport={'width': 390, 'height': 780})
        async def api(r): await r.fulfill(status=200, content_type='application/json', body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
        await c.route('**/api/**', api)
        await c.add_init_script("window.__koe = { log: [] }; localStorage.setItem('tritime_login_test','1'); localStorage.setItem('tritime_dept','nurse'); localStorage.setItem('tritime_device', JSON.stringify({share:true, me:'__shared'})); localStorage.setItem('tritime_staff', JSON.stringify([{id:'h1', name:'見本 五子', emp:'非常勤', job:'看護師（正看）', dept:'訪問看護部', off:['0','2','4','6'], upd:Date.now()}]));")
        pg = await c.new_page(); await pg.goto(base() + 'TriTime.html'); await pg.wait_for_selector('#ogGo', timeout=20000)
        await mado(pg, '#openGate', ['トライタイムを開く'], matsu=False)
        r = await pg.evaluate("() => { const b = document.querySelector('#openGate .ttaMado'), q = b.getBoundingClientRect(); return q.left >= 0 && q.right <= innerWidth + 1; }"); assert r, 'iPhoneの幅で、窓の「使い方」がはみ出しています'
        await pg.fill('#ogCode', 'TEST'); await pg.click('#ogGo'); await pg.wait_for_timeout(1500); await pg.reload(); await pg.wait_for_selector('#ttLogin', timeout=20000)
        await pg.select_option('#lgWho', 'h1'); await mado(pg, '#ttLogin', ['トライタイムを開く'], matsu=False)
        if SHOTS: await pg.evaluate("document.querySelector('#ttLogin .ttaMado button').click()"); await pg.wait_for_timeout(300); await pg.screenshot(path=os.path.join(SHOTS, 'tsukai_login.png'))
        for i in ('lgLater', 'lgOpen'):
            if await pg.query_selector('#' + i): await pg.evaluate(OSU, i); break
        await pg.wait_for_timeout(800); await pg.evaluate("(document.getElementById('shPickBtn') || document.getElementById('shChange')).click()"); await mado(pg, '#shPick', ['名前のボタン'], matsu=False)
    finally: await b.close()

if __name__ == '__main__':
    sys.exit(run(test, navi=True))
