# -*- coding: utf-8 -*-
"""あずさの声の音量ボタン（2026-12-30-01・宏史さんの指示「様々な人が利用するのでボリュームボタンは必須」）の試験
① ご挨拶の画面と帯の両方に「音量 － つまみ ＋」が出る。初めは50。押すと鳴っている声もすぐ変わる
② 0 で「音なし」になり「－」が押せない。100 で「＋」が押せない
③ 決めた音量は、同じ端末のほかの画面（トライタイム・トライサイト）と、読み込み直した後にも効く
④ 質問への答え（秘書の声）も同じ音量で鳴る
⑤ 音量を変えられない端末（iPhone・iPad）では、声のデータそのものを小さくする
⑥ iPhoneの幅でも、ボタンが画面からはみ出さない"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS

AUD = r"""window.__a = []; window.Audio = function(src){ var a = this; a.src = src; a.paused = true; a.ended = false;
  %s
  a.play = function(){ a.paused = false; window.__a.push(a); a._t = setTimeout(function(){ a.ended = true; if(a.onended) a.onended(); }, 4000); return Promise.resolve(); };
  a.pause = function(){ a.paused = true; clearTimeout(a._t); }; };"""
IOS = "Object.defineProperty(a, 'volume', { get: function(){ return 1; }, set: function(){} });"
WAV = """window.__wav = function(){ var b = new ArrayBuffer(48), d = new DataView(b); d.setUint32(0, 0x52494646); d.setUint32(8, 0x57415645); d.setUint32(12, 0x666d7420); d.setUint32(16, 16, true); d.setUint32(36, 0x64617461); d.setUint32(40, 4, true); d.setInt16(44, 8000, true); d.setInt16(46, -8000, true); return new Blob([b], { type: 'audio/wav' }); };"""
KOE = "() => { window.TriVoice.synth = function(){ return Promise.resolve({ blob: window.__wav(), route: '' }); }; window.__a = []; }"
NOW = "document.querySelector('#tgBanso .tgVol b').textContent"

async def shot(pg, f):
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(600); await pg.screenshot(path=os.path.join(SHOTS, f))

async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required'])
    from tt_helper import base
    errs = []; CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*'}
    async def ctx_(ios=False, w=1300, h=900):
        c = await b.new_context(viewport={'width': w, 'height': h}, service_workers='block')
        async def gate(r): await r.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
        async def tts(r): await r.fulfill(status=200, content_type='audio/wav', headers=CORS, body=b'x' * 60)
        await c.route('**/api/gate*', gate); await c.route('**/api/tts*', tts)
        await c.add_init_script(AUD % (IOS if ios else 'a.volume = 1;') + WAV + "localStorage.setItem('trisight_access_code','TEST');window.prompt=()=>'TEST';")
        return c
    async def open_(c, name):
        pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(base() + name); await pg.wait_for_timeout(1000)
        if await pg.query_selector('#ogGo'): await pg.click('#ogGo')
        return pg
    try:
        # ① ご挨拶の画面
        c = await ctx_(); pg = await open_(c, 'TriGate.html')
        await pg.wait_for_selector('#tgNavi .tgVol', timeout=15000)
        assert '50' in await pg.inner_text('#tgNavi .tgVol'), '初めの音量が50ではありません'
        await pg.wait_for_function("window.__a.length === 1", timeout=10000)
        assert await pg.evaluate("window.__a[0].volume") == 0.25, 'ご挨拶の声に音量が効いていません'
        await shot(pg, 'onryo_1_aisatsu.png')
        await pg.click('#tgNavi [data-vol="-10"]')
        assert abs(await pg.evaluate("window.__a[0].volume") - 0.16) < 1e-6, '鳴っている声の音量が、すぐ変わっていません'
        assert not await pg.evaluate("window.__a[0].paused"), '音量を押したら声が止まりました'
        # ② 帯
        await pg.click('#tgNaviGo'); await pg.wait_for_selector('#tgBanso', state='visible', timeout=8000); await pg.click('#tgBansoVol'); await pg.wait_for_selector('#tgBanso .tgVol', state='visible', timeout=8000)
        assert await pg.evaluate(NOW) == '40', '帯の音量が、ご挨拶の画面で決めた値と違います'
        await shot(pg, 'onryo_2_obi.png')
        for _ in range(4): await pg.click('#tgBanso [data-vol="-10"]')
        assert await pg.evaluate(NOW) == '音なし' and await pg.is_disabled('#tgBanso [data-vol="-10"]'), '0 で「音なし」になっていません'
        for _ in range(10): await pg.click('#tgBanso [data-vol="10"]')
        assert await pg.evaluate(NOW) == '100' and await pg.is_disabled('#tgBanso [data-vol="10"]'), '100 で止まっていません'
        await pg.evaluate("() => { const i = document.querySelector('#tgBanso .tgVol input'); i.value = 30; i.dispatchEvent(new Event('input', { bubbles: true })); }")
        assert await pg.evaluate(NOW) == '30', 'つまみで変わりません'
        # ④ 質問への答えの声
        await pg.evaluate("() => TriBanso.parts()"); await pg.evaluate(KOE)
        await pg.evaluate("() => { var s = TriSecretaries.streamVoice('azusa'); s.feed('はい。', true); }")
        await pg.wait_for_function("window.__a.length === 1", timeout=5000); assert abs(await pg.evaluate("window.__a[0].volume") - 0.09) < 1e-6, '会話の答えの声に音量が効いていません'
        await pg.evaluate("() => { window.__a = []; TriVoice.speak('はい。', TriSecretaries.SEC.azusa.voice); }")
        await pg.wait_for_function("window.__a.length === 1", timeout=5000); assert abs(await pg.evaluate("window.__a[0].volume") - 0.09) < 1e-6, '読み上げの声に音量が効いていません'
        await pg.close()
        # ③ ほかの画面にも効く
        for f in ['TriGate.html', 'TriSight_v5.html']:
            pg = await open_(c, f); await pg.wait_for_selector('#tgNavi .tgVol', timeout=20000)
            assert '30' in await pg.inner_text('#tgNavi .tgVol'), f + ' に、決めた音量が引き継がれていません'
            if 'v5' in f: await shot(pg, 'onryo_3_trisight.png')
            await pg.close()
        await c.close()
        # ⑤ 音量を変えられない端末
        c = await ctx_(ios=True, w=390, h=800); pg = await open_(c, 'TriGate.html'); await pg.wait_for_selector('#tgNavi .tgVol', timeout=15000)
        v = await pg.evaluate("async () => { const q = await TriBanso.fit(window.__wav()); const d = new DataView(await q.arrayBuffer()); return [d.getInt16(44, true), d.getInt16(46, true)]; }")
        assert v == [2000, -2000], 'iPhoneで声が小さくなりません：' + str(v)
        # ⑥ iPhoneの幅
        IN = "s => { const r = document.querySelector(s).getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && r.height > 0; }"
        assert await pg.evaluate(IN, '#tgNavi .tgVol'), 'ご挨拶の画面で、音量が画面からはみ出しています'
        await pg.click('#tgNaviGo'); await pg.wait_for_selector('#tgBanso', state='visible', timeout=8000); await pg.click('#tgBansoVol'); await pg.wait_for_selector('#tgBanso .tgVol', state='visible', timeout=8000)
        assert await pg.evaluate(IN, '#tgBanso .tgVol'), '帯の音量が画面からはみ出しています'
        await shot(pg, 'onryo_4_iphone.png')
        await c.close()
        assert not errs, '画面の中で誤りが出ました：' + errs[0]
    finally:
        await b.close()

if __name__ == '__main__':
    sys.exit(run(test, navi=True))
