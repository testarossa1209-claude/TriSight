# -*- coding: utf-8 -*-
"""トライタイムの改修画面（2026-12-30・宏史さんの指示 14:20「改修、アップデート専用の画面を作っておきたい」）
① 野木画面を開ける端末でだけ開く。トライタイムの「改修画面」ボタンも、その端末だけに出る
② 本番の画面を見本の記録で動かし、だれの画面かを替えられる。その人に出ない引き出しも開ける。本番の記録には触れず、中継へは何も送らない
③ 全部の引き出しを点検し、壊れた引き出しを見つける。渡す文に、版・画面・点検の結果が入る
④ 申請中の直し（まだ本番に出ていないもの）を「直した後」で見られ、出すときの申請の住所が出る"""
import sys, os, json, re
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, ROOT, SHOTS

async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox']); errs = []; soto = []; H = {'Access-Control-Allow-Origin': '*'}
    html = open(os.path.join(ROOT, 'TriTime.html'), encoding='utf-8').read(); VER = re.search(r'id="verLabel">([^<]+)<', html).group(1)
    kowa = html.replace('id="kpPanel"', 'id="kpPanelX"', 1).replace('id="verLabel">' + VER, 'id="verLabel">2099-01-01-01', 1); assert kowa != html
    async def api(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps([
        {'number': 999, 'title': 'トライタイム：試験の直し', 'updated_at': '2099-01-01T00:00:00Z', 'html_url': 'https://github.com/x/pull/999', 'head': {'sha': 'abc'}}, {'number': 998, 'title': 'トライゲイトの直し', 'updated_at': '2099-01-01T00:00:00Z', 'html_url': 'x', 'head': {'sha': 'def'}}]))
    async def raw(r):
        f = r.request.url.split('/')[-1]; await r.fulfill(status=200, content_type='text/plain; charset=utf-8', headers=H, body=kowa if f == 'TriTime.html' else open(os.path.join(ROOT, f), encoding='utf-8').read())
    async def relay(r): soto.append(r.request.url); await r.fulfill(status=200, headers=H, body='{}')
    async def ver(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=open(os.path.join(ROOT, 'version.json'), encoding='utf-8').read())
    try:
        c = await b.new_context(viewport={'width': 1500, 'height': 1000}, service_workers='block')
        await c.route('https://api.github.com/**', api); await c.route('https://raw.githubusercontent.com/**', raw); await c.route('https://trisight-relay.vercel.app/**', relay); await c.route('**/version.json*', ver)
        pg = await c.new_page(); pg.on('pageerror', lambda e: None if 'serviceWorker' in str(e) else errs.append(str(e)))
        # ①
        await pg.goto(base() + 'TriKaishu.html'); assert await pg.is_visible('#tojiru') and not await pg.query_selector('#waku iframe'), '登録の無い端末で開いています'
        await pg.evaluate("localStorage.setItem('tritime_zreg','1'); localStorage.setItem('tritime_staff','HONBAN')"); await pg.reload()
        async def matsu(t): await pg.wait_for_function("t => document.getElementById('jotai').textContent.includes(t) && /開きました/.test(document.getElementById('jotai').textContent)", arg=t, timeout=40000)
        # ②
        await matsu('訪問看護部の職員'); t = await pg.inner_text('#jotai'); assert VER in t and '誤り' not in t, t
        dw = "[...document.querySelectorAll('.dw')].filter(x => !/この人には出ません/.test(x.textContent)).map(x => x.querySelector('span').textContent)"
        assert 'ご要望' in await pg.evaluate(dw) and '使い方' in await pg.evaluate(dw), str(await pg.evaluate(dw))
        await pg.select_option('#dare', 'nogi'); await matsu('宏史さん'); L = await pg.evaluate(dw); assert 'ご要望' not in L and '使い方' not in L and '対照表' not in L, str(L)
        await pg.click('.dw[data-id="mnTab"]'); await pg.wait_for_function("() => /○/.test(document.querySelector('.dw[data-id=\"mnTab\"]').textContent)", timeout=8000)
        fr = pg.frames[-1]; assert '使い方' in await fr.inner_text('#mnPanel') and await fr.evaluate("document.body.classList.contains('mnOpen')"), '出していない引き出しが開けません'
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(600); await pg.screenshot(path=os.path.join(SHOTS, 'kaishu_1.png'))
        # ③
        await pg.select_option('#dare', 'kangoM'); await matsu('訪問看護部の管理者'); await pg.click('#zenbu'); await pg.wait_for_function("() => /のうち、/.test(document.getElementById('jotai').textContent)", timeout=60000)
        t = await pg.inner_text('#jotai'); assert '不具合はありません' in t, t
        if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, 'kaishu_2.png'))
        assert not errs, '画面の中で誤り：' + str(errs[:3])
        # ④（わざと壊した画面なので、ここからの誤りは出てよい）
        assert await pg.evaluate("[...document.querySelectorAll('#ban option')].map(o => o.textContent)") == ['いまの本番', '直した後（申請 999）トライタイム：試験の直し']
        await pg.select_option('#ban', 'abc'); await matsu('直した後（版 2099-01-01-01）'); assert await pg.inner_text('#url') == 'https://github.com/x/pull/999'
        await pg.click('#zenbu'); await pg.wait_for_function("() => /のうち、/.test(document.getElementById('jotai').textContent)", timeout=60000)
        t = await pg.inner_text('#jotai'); assert '1 つに不具合があります（対照表）' in t, t
        await pg.fill('#kiita', '島さん。対照表が開かない'); t = await pg.evaluate("TK.bun()"); assert '島さん。対照表が開かない' in t and '2099-01-01-01' in t and '対照表＝' in t and '訪問看護部の管理者' in t, t
        if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, 'kaishu_3.png'))
        assert await pg.evaluate("localStorage.getItem('tritime_staff')") == 'HONBAN' and not soto, '本番の記録に触れたか、中継へ送っています：' + str(soto[:2])
    finally:
        await b.close()

if __name__ == '__main__':
    sys.exit(run(test))
