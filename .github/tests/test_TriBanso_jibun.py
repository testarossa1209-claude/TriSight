# -*- coding: utf-8 -*-
"""ナビゲーターが自分のことを答えられる・見えない所で話さない（2026-12-31 22:11・22:28 の宏史さんの指摘）の試験
① ナビのある8画面の全部で、質問の時に「自分のこと」（名前の呼び方・声が聞こえない時・止め方・やめ方）が AI に渡る。説明に出てくるボタンが、画面に本当にある
② ご挨拶に、音量を確かめる一行が出る　③ 窓が隠れたら声を止め、出てきたら続きから話す。隠れている間に次の声を始めない。離れて待つ方への知らせ（enqueue）は止めない"""
import sys, os, re, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO
from test_TriTime_annai import STAFF, HITO
H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, GET, OPTIONS'}
GAMEN = [('TriSight_v5', 'あずさ'), ('TriGate', 'なぎさ'), ('TriTime', 'つかさ'), ('TriForm', 'あずさ'), ('TriTask', 'あずさ'), ('TriPlan', 'あずさ'), ('TriReward', 'あずさ'), ('TriSheet', 'あずさ')]
KAKUSU = "v => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => v }); document.dispatchEvent(new Event('visibilitychange')); }"
async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required'])
    try:
        for f, na in GAMEN:
            c = await b.new_context(service_workers='block', viewport={'width': 1180, 'height': 820})
            async def api(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
            async def tts(r):
                t = json.loads(r.request.post_data or '{}').get('text', '') if r.request.method != 'OPTIONS' else ''; await r.fulfill(status=200, content_type='audio/wav', headers=H, body=t + ' ' * 60)
            await c.route('**/api/**', api); await c.route('**/api/tts*', tts)
            await c.add_init_script(FAKE_AUDIO + "if(!localStorage.getItem('shikomi')){ localStorage.setItem('shikomi','1'); ['trigate','trisight','tritask','tritime'].forEach(k => localStorage.setItem('trisight_open_' + k, '1')); localStorage.setItem('tribanso_yobina', JSON.stringify({ _: { n: '花子', y: 'はなこ' }, 'id:k1': { n: '見本', y: 'みほん' } }));" + STAFF + HITO['kanri'] + "}")
            pg = await c.new_page(); await pg.goto(base() + f + '.html'); await pg.wait_for_timeout(1500)
            if await pg.query_selector('#ogGo') and await pg.is_visible('#ogGo'): await pg.click('#ogGo')
            await pg.wait_for_selector('#tgNaviGo', timeout=20000)
            assert '声が聞こえない時は、この端末の音量を確かめてください' in await pg.inner_text('#tgNavi') and await pg.is_visible('#tgYbKae') and await pg.inner_text('#tgYbKae') == '呼び名を変える', f
            if f == 'TriTime' and SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'jibun_aisatsu.png'))
            await pg.click('#tgNaviGo'); await pg.wait_for_selector('#tgBansoKao', timeout=9000); await pg.wait_for_timeout(500)
            await pg.evaluate("() => { window.__w = ''; TriSecretaries.ask = (k, h, o) => { window.__w = o.extra; return Promise.resolve('はい。'); }; if(window.TriVoice) window.TriVoice.listen = () => {}; }") if await pg.evaluate("!!window.TriSecretaries") else await pg.evaluate("() => { window.__w = ''; window.TriSecretaries = { SEC: { azusa: { voice: {} }, nagisa: { voice: {} }, tsukasa: { voice: {} } }, ask: (k, h, o) => { window.__w = o.extra; return Promise.resolve('はい。'); } }; }")
            await pg.click('#tgBansoKao')
            q = '#tgKiku input' if f != 'TriGate' else '#tgAzBox input[type=text], #tgAzBox textarea'
            await pg.wait_for_selector(q, timeout=8000); await pg.fill(q, '名前は最初に呼んでくれますか'); await pg.press(q, 'Enter')
            await pg.wait_for_function("() => window.__w", timeout=9000); w = await pg.evaluate("window.__w")
            j = w[w.index('【あなた自身（' + na + '）'):]; assert all(x in j for x in ('最初に呼ぶ', '声が聞こえない', 'ナビはいらない')), f + '：自分のことが渡っていません'
            assert ('その日に選んだ職員' in j) == (f == 'TriTime') and ('初心者ナビ' in w and 'トライタイムを閉じる' in w) == (f == 'TriTime'), f
            t = await pg.evaluate("() => document.getElementById('tgBanso').textContent"); on = t + '声を入れる声を切る'
            for n in ('🔊 音量', '⚙ 設定', '読み上げを止める', 'もう一度読む', 'ナビはいらない'): assert n in j and n in t, f + '：画面に無いボタン「%s」' % n
            print(f, 'OK')
            if f == 'TriReward':   # ③
                await pg.evaluate("TriBanso.stop(); window.__koe.log = []"); await pg.evaluate("window.__p = TriBanso.say('一つ目の案内です。'); TriBanso.say('二つ目の案内です。'); 0"); await pg.wait_for_function("() => window.__koe.now === 1", timeout=5000)
                await pg.evaluate(KAKUSU, True); assert await pg.evaluate("window.__koe.now") == 0, '隠れても話し続けています'
                await pg.wait_for_timeout(2500); assert await pg.evaluate("window.__koe.now") == 0 and len(await pg.evaluate("window.__koe.log")) == 1, '隠れている間に、次の声を始めています'
                await pg.evaluate(KAKUSU, False); await pg.wait_for_function("() => window.__koe.log.some(x => /二つ目/.test(x))", timeout=6000); assert await pg.evaluate("window.__koe.max") == 1
                await pg.wait_for_function("() => window.__koe.now === 0", timeout=5000); await pg.evaluate(KAKUSU, True); await pg.evaluate("TriBanso.enqueue('発掘が終わりました。'); 0"); await pg.wait_for_function("() => window.__koe.log.some(x => /発掘が/.test(x))", timeout=5000)
            await c.close()
    finally: await b.close()
if __name__ == '__main__':
    sys.exit(run(test, navi=True))
