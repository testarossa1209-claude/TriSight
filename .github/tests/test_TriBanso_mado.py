# -*- coding: utf-8 -*-
"""質問の窓が画面の中に収まり、「閉じる」で消えることの試験（2026-12-30 9:53・宏史さんの指摘「一番上が消えており、ラップトップでは見えません」「閉じるボタンがない」）
低い画面とiPhoneの幅で、会話を8往復入れ、帯の文も長くする。トライゲイト（なぎさに聞く）・トライタイム（つかさに聞く）・トライサイト（秘書と話す）
① 窓の上端が画面の中にあり、「閉じる」がいちばん手前に出ていて、入力欄も見える ② 開いたまま画面が低くなっても保つ ③ 押すと窓が消え、聞き取りと読み上げが止まる ④ 帯が無いときも収まる"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO
NAGAI = '調べる会社は、試験交通株式会社です。違うときは、「診断する会社」の欄で選び直せます。よろしければ、操作をお願いします。まず、光っている「新着探索」を押してください。'
W = {'TriGate': ('#tgAzBox', '#tgAzLog', '.hd .x', '#tgAzIn'), 'TriTime': ('#tgKiku', '#tgKikuLog', '[data-k=x]', '.ft input'), 'TriSight_v5': ('#tkPanel', '#tkLog', '#tkClose', '#tkText')}
JS = """([b, l, x, i]) => { const q = document.querySelector(b), k = q.querySelector(x), n = q.querySelector(i), r = q.getBoundingClientRect(), c = k.getBoundingClientRect(), m = n.getBoundingClientRect(), H = innerHeight;
  const at = (e, z) => { const p = document.elementFromPoint(z.x + z.width / 2, z.y + z.height / 2); return p === e || e.contains(p); };
  return { top: r.top, bottom: H - r.bottom, left: r.left, right: innerWidth - r.right, kt: c.top, kh: c.height, t: k.textContent.trim(), kHit: at(k, c), iHit: at(n, m), log: q.querySelector(l).clientHeight }; }"""

async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox']); errs = []
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*'}
    async def gate(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    try:
        for name, (box, log, x, inp) in W.items():
            for w, h in ((1366, 650), (1280, 560), (390, 664)):
                c = await b.new_context(viewport={'width': w, 'height': h}, service_workers='block'); await c.route('**/api/*', gate); await c.add_init_script(FAKE_AUDIO)
                pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); await pg.goto(base() + name + '.html'); await pg.wait_for_timeout(1500)
                if await pg.query_selector('#ogGo'): await pg.click('#ogGo'); await pg.wait_for_timeout(1500)
                await pg.wait_for_timeout(3500)   # 開いたときの挨拶（試験の道具が閉じる）が済んでから、帯を出す
                await pg.evaluate("async t => { await TriBanso.parts(); window.__stop = 0; const s = TriVoice.stopListen; TriVoice.stopListen = function(){ __stop++; return s.apply(this, arguments); }; TriVoice.listen = () => {}; TriBanso.guide(t, null); }", NAGAI); await pg.wait_for_timeout(400)
                who = '%s %dx%d' % (name, w, h)
                async def miru(tag):
                    r = await pg.evaluate(JS, [box, log, x, inp])
                    assert r['top'] >= 8 and r['bottom'] >= 0 and r['left'] >= 0 and r['right'] >= 0, who + tag + '：窓が画面の外へ出ています：' + str(r)
                    assert r['t'] == '閉じる' and r['kHit'] and r['iHit'] and r['log'] >= 40, who + tag + '：「閉じる」か入力欄が隠れています：' + str(r)
                    if name != 'TriSight_v5': assert r['kh'] >= 34, who + '：「閉じる」が小さすぎます：' + str(r)
                await pg.click('#tgBansoKao'); await pg.wait_for_timeout(700); await miru('（開いた直後）')
                await pg.evaluate("l => { const e = document.querySelector(l); for(let i = 0; i < 16; i++){ const d = document.createElement('p'); d.textContent = (i % 2 ? 'なぎさ　' : 'あなた　') + '今は新着探索の所を見ています。取得エラーが出ています。'.repeat(3); e.appendChild(d); } }", log); await pg.wait_for_timeout(500); await miru('（8往復の後）')
                assert await pg.evaluate("l => { const e = document.querySelector(l); return e.scrollHeight > e.clientHeight; }", log), who + '：会話の中を送れません'
                if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'mado_%s_%d.png' % (name, h)))
                if w > 1000: await pg.set_viewport_size({'width': w, 'height': h - 60}); await pg.wait_for_timeout(500); await miru('（画面を低くした後）')
                n = await pg.evaluate("window.__stop"); await pg.click(box + ' ' + x); await pg.wait_for_timeout(300)
                assert not await pg.is_visible(box), who + '：「閉じる」を押しても窓が消えません'
                if name != 'TriSight_v5': assert await pg.evaluate("window.__stop") > n and await pg.evaluate("window.__koe.now") == 0, who + '：閉じても、聞き取りか読み上げが続いています'
                # ④ 帯が無いとき
                if name == 'TriGate':
                    await pg.evaluate("TriBanso.end()"); await pg.evaluate("document.getElementById('tgAzBtn').click()"); await pg.wait_for_timeout(500); await miru('（帯なし）')
                await c.close()
        assert not errs, '画面の中で誤り：' + str(errs[:3])
    finally:
        await b.close()

if __name__ == '__main__':
    sys.exit(run(test))
