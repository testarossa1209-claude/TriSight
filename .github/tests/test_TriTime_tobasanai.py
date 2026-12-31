# -*- coding: utf-8 -*-
"""トライタイムのつかさの案内で、声が出なかった説明を飛ばさない（2026-12-31 13:11 の宏史さんの指摘「説明はするのですが飛ばす説明があったり」）
① 声づくりが1回だけ失敗：作り直して、その説明を声で読む（止まらない・順番が変わらない）
② 続けて失敗：その説明で止まり、次の説明の声も出さない。「もう一度聞く」で同じ説明を読み、「次へ」で次へ進む
③ 端末が音を止めた：1回鳴らし直し、それでもだめなら、鳴らせなかったと知らせて止まる
④ iPad（画面から音量を変えられない端末）：新しい再生器が止められても、押した時に開けておいた1つで鳴る
⑤ 声を切っている時は、これまでどおり文字だけで進む"""
import sys, os, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, SHOTS
from test_TriTime_annai import hiraku, osu, MSG
SUB = "document.getElementById('tgBansoSub').innerText"
LOG = "window.__koe.log.slice().map(x => x.trim())"

async def main(p):
    b, pg = await hiraku(p, 'office')
    try:
        dame = {}; kita = []   # dame[文]＝あと何回失敗させるか
        H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
        async def tts(r):
            t = json.loads(r.request.post_data or '{}').get('text', '') if r.request.method != 'OPTIONS' else ''
            if t: kita.append(t)
            if t and dame.get('*', 0) > 0: dame['*'] -= 1; await r.fulfill(status=500, content_type='application/json', headers=H, body='{"error":"x"}'); return
            await r.fulfill(status=200, content_type='audio/wav', headers=H, body=t + ' ' * 60)
        await pg.context.route('**/api/tts*', tts)
        await pg.wait_for_function("() => " + SUB + " === ''")
        async def tsugi():
            t = await pg.evaluate(MSG); await osu(pg, 'tsugi'); await pg.wait_for_function("t => " + MSG + " !== t", arg=t, timeout=5000)
        # 画面の案内（文が5つ以上ある名簿・設定）で見る
        async def hajime():
            await pg.evaluate("document.querySelector('#tabs button[data-tab=setup]').click()"); await pg.wait_for_timeout(1300)
            await pg.evaluate("caches.delete('tribanso-koe')")
        await hajime(); N = await pg.evaluate("TriTimeAnnai.narabi('setup').map(x => x.t)"); assert len(N) >= 4, N
        async def mata(): await pg.evaluate("document.querySelector('#tgSetBox [data-bs=again]').click()"); await pg.wait_for_function("t => " + MSG + " === t", arg=N[0], timeout=5000)

        # ① 1回だけ失敗
        await mata(); await pg.evaluate("window.__koe.log = []"); dame['*'] = 1
        await tsugi(); await pg.wait_for_function("t => " + LOG + ".join('').indexOf(t) >= 0", arg=N[1][:8], timeout=9000)
        assert dame['*'] == 0 and await pg.evaluate(SUB) == '', '1回の失敗で止まっています'

        # ② 続けて失敗
        await mata(); await pg.wait_for_timeout(600); await pg.evaluate("window.__koe.log = []"); dame['*'] = 99
        await tsugi(); t = await pg.evaluate(MSG); assert t == N[1]
        await pg.wait_for_function("() => /作れませんでした/.test(" + SUB + ")", timeout=9000)
        await pg.wait_for_timeout(8000)
        assert await pg.evaluate(MSG) == N[1], '声が出ないまま、次の説明へ進んでいます'
        assert await pg.evaluate("window.__koe.now") == 0 and not await pg.evaluate("window.__koe.log.length"), '止まっているのに、次の声が出ています'
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'tobasanai.png'))
        await pg.set_viewport_size({'width': 390, 'height': 780}); await pg.wait_for_timeout(500)
        o = await pg.evaluate("() => { const r = document.getElementById('tgBanso').getBoundingClientRect(); return [r.height / innerHeight, r.right <= innerWidth + 1, [...document.querySelectorAll('#tgBansoNext button')].every(b => { const q = b.getBoundingClientRect(); return q.width && q.right <= innerWidth + 1; })]; }")
        if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, 'tobasanai_iphone.png'))
        assert o[0] <= .5 and o[1] and o[2], 'iPhoneの幅で、帯がはみ出しています：%s' % o
        await pg.set_viewport_size({'width': 1300, 'height': 850})
        dame['*'] = 0; await osu(pg, 'tsuzuki'); await pg.wait_for_function("t => " + LOG + ".join('').indexOf(t) >= 0", arg=N[1][:8], timeout=9000)
        assert await pg.evaluate(MSG) == N[1] and await pg.evaluate(SUB) == '', '「もう一度聞く」で、同じ説明に戻っていません'
        dame['*'] = 99; await mata(); await pg.evaluate("caches.delete('tribanso-koe')"); await tsugi(); await pg.wait_for_function("() => /作れませんでした/.test(" + SUB + ")", timeout=9000)
        dame['*'] = 0; await tsugi(); assert await pg.evaluate(MSG) == N[2] and await pg.evaluate(SUB) == '', '「次へ」で次の説明に進みません'

        # ③ 端末が音を止めた
        await mata(); await pg.wait_for_function("() => window.__koe.now === 1", timeout=5000)
        await pg.evaluate("() => { window.__A = window.Audio; window.__n = 0; window.Audio = function(s){ window.__A.call(this, s); this.play = () => { window.__n++; return Promise.reject(new DOMException('', 'NotAllowedError')); }; }; }")
        await tsugi(); await pg.wait_for_function("() => /鳴らせませんでした/.test(" + SUB + ")", timeout=9000)
        n = await pg.evaluate("window.__n"); assert n == 2, '鳴らし直しが1回ではありません：%s' % n
        await pg.wait_for_timeout(7500); assert await pg.evaluate(MSG) == N[1], '音が止められたまま、次へ進んでいます'
        await pg.evaluate("window.Audio = window.__A")

        # ⑤ 声が切
        await pg.evaluate("TriBanso.setVoice(false)"); await mata(); await pg.wait_for_function("t => " + MSG + " === t", arg=N[1], timeout=9500)
        assert await pg.evaluate(SUB) == '' and not pg.errs, pg.errs
        await pg.evaluate("TriBanso.setVoice(true)")
    finally: await b.close()
    await ipad(p)

# ④ iPadのまね：音量を受け付けず、押した時に鳴らした再生器だけが後から鳴る
IPAD_AUDIO = """(function(){ var A = window.Audio; window.__naru = 0; window.Audio = function(s){ A.call(this, s); var a = this, p = a.play, aku = false; Object.defineProperty(a, 'volume', { get: function(){ return 1; }, set: function(){} });
  a.play = function(){ if(window.event && window.event.type === 'click') aku = true; if(!aku) return Promise.reject(new DOMException('', 'NotAllowedError')); if(a.src.indexOf('data:') === 0) return Promise.resolve(); window.__naru++; return p.call(a); }; }; })();"""
async def ipad(p):
    from tt_helper import base
    from test_TriGate_koe_junban import FAKE_AUDIO
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    try:
        c = await b.new_context(service_workers='block', viewport={'width': 1024, 'height': 768}); H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*'}
        async def tts(r):
            t = json.loads(r.request.post_data or '{}').get('text', '') if r.request.method != 'OPTIONS' else ''
            await r.fulfill(status=200, content_type='audio/wav', headers=H, body=t + ' ' * 60)
        await c.route('**/api/tts*', tts); await c.add_init_script(FAKE_AUDIO + IPAD_AUDIO); pg = await c.new_page()
        await pg.goto(base() + 'version.json'); await pg.set_content('<button id=x>x</button>'); await pg.add_script_tag(url=base() + 'TriBanso.js')
        await pg.click('#x'); await pg.wait_for_timeout(200)
        v = await pg.evaluate("TriBanso.setup({ tantou: 'tsukasa' }), Promise.all([TriBanso.say('いち。'), TriBanso.say('に。')])")
        assert await pg.evaluate("window.__naru") == 2 and not any(v) and await pg.evaluate("window.__koe.max") == 1, 'iPadのまねで、声が鳴りません：%s' % v
    finally: await b.close()

if __name__ == '__main__':
    sys.exit(run(main, navi=True))
