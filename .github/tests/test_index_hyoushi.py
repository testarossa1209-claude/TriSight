# -*- coding: utf-8 -*-
"""表紙とご挨拶の帯の高さ（2026-12-31 17:28 の宏史さんの指摘「3分の1くらい、あずさの帯が出ています」「表紙も立て幅を使いすぎ」「説明はナビがすればいい」）
① 表紙に説明書き・「まとめて認証する」・版の一覧が無い（版の一覧は 17:49 の指摘）。本体・6つの子・共通の部品が、1024×768 の1画面に入る
② 「AI連携オプション」を押すと、ボタンが出て、あずさが声と文で説明する。もう一度押すと閉じる
③ 「この件だけ開く」の行き先、「固定する」→ 固定中の帯 → 「固定を外す」が、これまでどおり効く
④ ご契約に画面が足されていたら、表紙を開いた時に、押さなくても認証済みになる
⑤ トライサイトのご挨拶の帯は、横長の画面で高さの4分の1以下。呼び名のボタンは「すぐに始める」と同じ段。iPhoneの幅でもはみ出さない"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO
async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required']); errs = []
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
    async def api(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'allowed': ['trisight', 'tritime'], 'items': [], 'records': []}))
    async def tts(r):
        t = json.loads(r.request.post_data or '{}').get('text', '') if r.request.method != 'OPTIONS' else ''
        await r.fulfill(status=200, content_type='audio/wav', headers=H, body=t + ' ' * 60)
    async def shot(pg, f):
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(900); await pg.screenshot(path=os.path.join(SHOTS, f))
    try:
        c = await b.new_context(service_workers='block', viewport={'width': 1024, 'height': 768}); await c.route('**/api/**', api); await c.route('**/api/tts*', tts)
        await c.add_init_script(FAKE_AUDIO + """localStorage.setItem('tribanso_yobina', JSON.stringify({ _: { n: '宏史', y: 'ひろし' } })); localStorage.setItem('trisight_open_trisight','1'); localStorage.setItem('trisight_portal_ok','1'); localStorage.setItem('trisight_portal_code','TEST');""")
        pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(base() + 'index.html'); await pg.wait_for_timeout(1500); await shot(pg, 'hyoushi.png')
        t = await pg.inner_text('body')
        for x in ('開きたいものを選んで', 'まとめて認証', '基本は本体', '最初のずれで', '固定は、この端末', 'Versions', '最新の版'): assert x not in t, '表紙に「%s」が残っています' % x
        assert await pg.evaluate("document.querySelector('#engList').getBoundingClientRect().bottom") <= 768 and await pg.locator('.mod').count() == 6, '1画面に入っていません'
        assert not await pg.is_visible('#optRow') and not await pg.is_visible('#tgBanso')
        assert await pg.evaluate("localStorage.getItem('trisight_open_tritime')") == '1', 'ご契約の画面が、認証済みになっていません'
        await pg.click('#optOpen'); await pg.wait_for_timeout(900)
        assert await pg.is_visible('#optOnce') and await pg.is_visible('#optFix') and '3人のAIが、途中で人の確認を待たずに' in await pg.inner_text('#tgBansoMsg') and '3人のAIが、途中で' in ''.join(await pg.evaluate('window.__koe.log')), 'あずさが説明していません'
        assert await pg.evaluate("() => { const l = document.getElementById('tgBansoLine'); return l.scrollHeight <= l.clientHeight + 1; }"), '説明の文が、帯の中で隠れています'
        await shot(pg, 'hyoushi_option.png'); assert (await pg.get_attribute('#optOnce', 'href')) == 'TriSight_v5_auto.html'
        await pg.click('#optOpen'); await pg.wait_for_timeout(300); assert not await pg.is_visible('#optRow') and not await pg.is_visible('#tgBanso') and await pg.evaluate('window.__koe.now') == 0
        await pg.click('#optOpen'); await pg.select_option('#optTerm', 'none'); await pg.click('#optFix'); await pg.wait_for_url('**/TriSight_v5_auto.html*')
        await pg.goto(base() + 'index.html'); await pg.wait_for_timeout(800); assert '固定中（期限なし）' in (await pg.inner_text('#optTop')).replace(' ', '') and 'auto' in await pg.get_attribute('a.parent', 'href')
        await pg.click('#optUnfixTop'); assert not await pg.is_visible('#optTop') and await pg.get_attribute('a.parent', 'href') == 'TriSight_v5.html'
        await pg.set_viewport_size({'width': 390, 'height': 780}); await pg.click('#optOpen'); await pg.wait_for_timeout(500); assert await pg.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'iPhoneの幅で、表紙がはみ出しています'
        await shot(pg, 'hyoushi_iphone.png')
        for w, h, mx in ((1366, 768, .25), (1024, 768, .25), (390, 780, .4)):
            await pg.set_viewport_size({'width': w, 'height': h}); await pg.goto(base() + 'TriSight_v5.html'); await pg.wait_for_selector('#tgYbKae', timeout=15000); await pg.wait_for_timeout(500)
            r = await pg.evaluate("() => { const f = i => document.getElementById(i).getBoundingClientRect(), n = document.querySelector('#tgNavi>div'); return { h: n.offsetHeight / innerHeight, dan: Math.abs(f('tgYbKae').top + f('tgYbKae').height / 2 - f('tgNaviGo').top - f('tgNaviGo').height / 2), hami: n.scrollWidth > n.clientWidth + 1 || n.scrollHeight > n.clientHeight + 1 }; }"); print(w, r)
            assert r['h'] <= mx and not r['hami'], '帯が高すぎるか、はみ出しています：%s' % r
            if w > 640: assert r['dan'] < 3, '呼び名のボタンが、同じ段に並んでいません：%s' % r
            await shot(pg, 'obi_%d.png' % w)
        await pg.set_viewport_size({'width': 1024, 'height': 768}); await pg.click('#tgYbKae'); await pg.wait_for_selector('#tgYbN'); await shot(pg, 'obi_yobina.png')
        assert not errs, errs[0]
    finally: await b.close()
if __name__ == '__main__':
    sys.exit(run(test, navi=True, yobina=False))
