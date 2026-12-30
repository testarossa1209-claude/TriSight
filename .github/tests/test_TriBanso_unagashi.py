# -*- coding: utf-8 -*-
"""操作のお願いと、30秒の声かけ（2026-12-30 8:46・宏史さんの指示）の試験
① 挨拶の時候の文と、つなぎの一言で、同じ言葉（お忙しい・温かく）を繰り返さない
② 会社を選ぶ段・新着探索の段は「操作をお願いします。まず、〜ください。」で終わる
③ 声が終わってから操作が無いと「何か、分からないことはありますか？」と声をかけ、次の操作を言う。同じ段では1回だけ。段が変われば消える
④ 操作をすると数え直す。質問の窓を開いている間・待つだけの段・ねぎらいの段では声をかけない。待つ時間は初めは30秒"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO
from test_TriBanso_jikou import D
CO = {"会社": {"名称": "試験交通株式会社"}}
LIB = "localStorage.setItem('trisight_dig_company_lib', %s);" % json.dumps(json.dumps({"試験交通株式会社": CO}))
SEL = "localStorage.setItem('trisight_dig_company', %s);" % json.dumps(json.dumps(CO))
MSG = "document.getElementById('tgBansoMsg').innerText"; SUB = "document.getElementById('tgBansoSub').innerText"
WAKARU = '何か、分からないことはありますか？'

async def shot(pg, f):
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(500); await pg.screenshot(path=os.path.join(SHOTS, f))

async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required']); errs = []
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
    async def gate(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    async def tts(r): await r.fulfill(status=200, content_type='audio/wav', headers=H, body=json.loads(r.request.post_data or '{}').get('text', '') if r.request.method != 'OPTIONS' else '')
    async def open_(name, i, init='', machi=None):
        c = await b.new_context(viewport={'width': 1300, 'height': 900}, service_workers='block')
        await c.route('**/api/*', gate); await c.route('**/api/tts*', tts)
        await c.add_init_script(FAKE_AUDIO + D % '2026, 11, 30, 8, 40' + "try{ localStorage.setItem('tribanso_yobina', JSON.stringify({ _: { n: '花子', y: 'はなこ' } })); if(!localStorage.getItem('tribanso_jikou')) localStorage.setItem('tribanso_jikou', JSON.stringify({ d: '2026-12-30', i: %d }));%s }catch(_){}" % (i, init))
        pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); await pg.goto(base() + name); await pg.wait_for_timeout(800)
        if machi: await pg.evaluate("m => TriBanso.setup({ machi: m })", machi)
        if await pg.query_selector('#ogGo'): await pg.click('#ogGo')
        return pg
    async def bar(pg, w, ms=20000): await pg.wait_for_function("w => " + MSG + ".indexOf(w) >= 0", arg=w, timeout=ms)
    async def shizuka(pg): await pg.wait_for_function("() => window.__koe.now === 0", timeout=30000)
    try:
        # ①
        for i, a, ng in ((3, 'お忙しい時季ですね', '恐れ入りますが'), (2, '温かくして始めましょう', '温かくしていただけましたら')):
            pg = await open_('TriGate.html', i, LIB); await pg.wait_for_selector('#tgNavi', timeout=20000)
            assert a in await pg.inner_text('#tgNaviMsg'), await pg.inner_text('#tgNaviMsg')
            await pg.wait_for_function("() => { const m = document.getElementById('tgNaviMsg'); return m && m.innerText.indexOf('申請を始めたいと思います') >= 0; }", timeout=20000)
            t = await pg.inner_text('#tgNaviMsg'); assert t.startswith('ご準備がよろしければ、') and ng not in t, 'つなぎで同じ言葉を繰り返しています：' + t
            if i == 3: await shot(pg, 'unagashi_1_tsunagi.png')
            await pg.context.close()
        # ② 会社を選ぶ段
        pg = await open_('TriGate.html', 0, LIB, 4000); await pg.wait_for_selector('#tgNavi', timeout=20000); await pg.click('#tgNaviGo')
        await bar(pg, 'はじめに、調べる会社を決めます'); t = await pg.evaluate(MSG)
        assert t.endswith('それでは、操作をお願いします。まず、光っている「診断する会社」の欄で、会社を選んでください。'), t
        assert WAKARU not in await pg.evaluate(SUB); await shot(pg, 'unagashi_2_onegai.png')
        # ③ 声かけ。1回だけ
        await pg.wait_for_function("w => " + SUB + ".indexOf(w) >= 0", arg=WAKARU, timeout=20000); s = await pg.evaluate(SUB)
        assert s.endswith('次の操作は、こちらです。光っている「診断する会社」の欄で、会社を選んでください。'), s
        log = await pg.evaluate("window.__koe.log"); assert any('会社を選んでください' in x and WAKARU not in x for x in log), log
        await pg.wait_for_function("w => window.__koe.log.some(x => x.indexOf(w) >= 0)", arg=WAKARU, timeout=9000); await shot(pg, 'unagashi_3_koekake.png')
        await shizuka(pg); await pg.wait_for_timeout(9000); n = sum(WAKARU in x for x in await pg.evaluate("window.__koe.log")); assert n == 1, '同じ段で何度も声をかけています：%d' % n
        # 段が変わると消え、新しい段のお願いで結ぶ
        await pg.select_option('#digCompanySel', index=1); await bar(pg, '調べる会社は、試験交通株式会社です'); t = await pg.evaluate(MSG)
        assert t.endswith('よろしければ、操作をお願いします。まず、光っている「新着探索」を押してください。') and WAKARU not in await pg.evaluate(SUB), t
        # ④ 触っている間は声をかけない
        await shizuka(pg)
        for _ in range(8): await pg.keyboard.press('Shift'); await pg.wait_for_timeout(1000)
        assert WAKARU not in await pg.evaluate(SUB), '操作しているのに声をかけました'
        await pg.wait_for_function("w => " + SUB + ".indexOf(w) >= 0", arg=WAKARU, timeout=9000); await pg.context.close()
        # ④ 部品だけの画面：待つだけの段・ねぎらいの段・質問の窓・お願いの言葉が無い段
        pg = await open_('TriPlan.html', 0); r = await pg.evaluate("""async () => {
          const B = TriBanso, el = document.body.appendChild(document.createElement('button')), out = [], w = ms => new Promise(r => setTimeout(r, ms));
          const go = async (s, ms) => { B.tour([Object.assign({ key: 'k', when: () => true }, s)], { hello: false }); await w(ms); const o = [B.el.msg.innerText, B.el.sub.innerText]; B.end(); return o; };
          B.setVoice(false); B.setup({ machi: 1500 });
          out.push(await go({ text: '作っています。このままお待ちください。' }, 3500));
          out.push(await go({ el: () => el, text: 'お疲れさまでした。残すときは「保存」を押してください。' }, 3500));
          out.push(await go({ el: () => el, text: '計算は、「按分」で行います。' }, 3500));
          const k = document.body.appendChild(document.createElement('div')); k.id = 'tgKiku'; k.textContent = '質問中';
          out.push(await go({ el: () => el, text: '「開く」を押してください。' }, 3500)); return out; }""")
        assert WAKARU not in r[0][1] and WAKARU not in r[1][1] and WAKARU not in r[3][1], '声をかけない段で声をかけています：' + str(r)
        assert r[1][0].endswith('押してください。') and r[2][0] == '計算は、「按分」で行います。それでは、操作をお願いします。' and r[2][1].endswith('光っている所から、操作をお願いします。'), str(r)
        await pg.context.close()
        # 待つ時間は、初めは30秒
        pg = await open_('TriPlan.html', 0); r = await pg.evaluate("""async () => { const B = TriBanso, el = document.body.appendChild(document.createElement('button')); B.setVoice(false);
          B.tour([{ key: 'k', when: () => true, el: () => el, text: '「開く」を押してください。' }], { hello: false }); const w = ms => new Promise(r => setTimeout(r, ms));
          await w(27000); const a = B.el.sub.innerText; await w(5000); return [a, B.el.sub.innerText]; }""")
        assert not r[0] and WAKARU in r[1], '30秒で声をかけていません：' + str(r)
        assert not errs, '画面の中で誤り：' + str(errs[:3])
    finally:
        await b.close()

if __name__ == '__main__':
    sys.exit(run(test, navi=True, tsuzuki=False, yobina=False))
