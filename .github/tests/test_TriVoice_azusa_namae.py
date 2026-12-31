# -*- coding: utf-8 -*-
"""声で「あずさ」の名前を読み違えない（2026-12-30・宏史さんの指摘「あずさがあさみになってます」）
① 声にする文からだけ名前が外れ、文がおかしくならない。別の方の名前（姓に続く「あずさ」・梓を含む言葉）は変えない
② 耳で確かめた録音があれば、ご挨拶はその録音を鳴らす（中継で声を作らない）。無ければ、新しいモデルの声で名前を言う（2026-12-30 11:25 の指摘）。画面の文字は「あずさ」のまま
③ 聞き比べの画面：作った声を聞き、「この声に決めて保存」で、聞いた声そのものが決まったファイル名で保存される。作り直すと名前の書き方が変わる"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO

HYO = [
  ('こんにちは。ナビゲーターのあずさです。ここからは、あずさがアテンドしていきますので、安心してついてきてくださいね。', 'こんにちは。ナビゲーターです。ここからは、私がアテンドしていきますので、安心してついてきてくださいね。'),
  ('はい、起動しました。あずさです。どうぞお話しください。', 'はい、起動しました。どうぞお話しください。'),
  ('はい、あずさです。', 'はい。'), ('あずさです。', 'はい。'), ('はい、梓です。続けます。', 'はい。続けます。'),
  ('私の名前は、あずさです。', '私の名前は、秘書です。'), ('秘書のあずさがお調べします。', '秘書がお調べします。'),
  ('私、あずさがお調べします。', '私がお調べします。'), ('帯の「あずさに聞く」を押してください。', '帯の「私に聞く」を押してください。'),
  ('田中あずささんの予定です。', '田中あずささんの予定です。'), ('梓川の事業所です。', '梓川の事業所です。'), ('光っている「新着探索」を押してください。', '光っている「新着探索」を押してください。'),
]
SEND = []
CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS', 'Access-Control-Expose-Headers': '*', 'x-tts-route': 'vertex'}

async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required'])
    errs = []; sent = []
    async def gate(route): await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    async def tts(route):
        t = json.loads(route.request.post_data or '{}').get('text', '') if route.request.method != 'OPTIONS' else ''
        if t: sent.append(t); SEND.append(json.loads(route.request.post_data).get('model'))
        await route.fulfill(status=200, content_type='audio/wav', headers=CORS, body=t + '／' + str(len(sent)))
    async def page(path, rec):
        ctx = await b.new_context(viewport={'width': 1100, 'height': 900}, service_workers='block', accept_downloads=True)
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        await ctx.route('**/api/gate*', gate); await ctx.route('**/api/tts*', tts)
        async def roku(route):
            if rec: await route.fulfill(status=200, content_type='audio/wav', body='録音' + os.path.basename(route.request.url) + '－' * 40)
            else: await route.fulfill(status=404, body='')
        await ctx.route('**/azusa_nanori*.wav', roku)
        await ctx.add_init_script(FAKE_AUDIO); await pg.goto(base() + path); await pg.wait_for_timeout(500)
        return pg
    SHIRO = "document.open();document.write('<!DOCTYPE html><meta charset=utf-8><body><script src=\"TriBanso.js\"></' + 'script></body>');document.close();"
    try:
        # ③ 聞き比べの画面
        pg = await page('TriVoiceSample.html', False)
        for moto, saki in HYO:
            got = await pg.evaluate("t => TriVoice.nameOff(t, true)", moto); assert got == saki, '①%s → %s（正：%s）' % (moto, got, saki)
        got = await pg.evaluate("TriVoice.nameOff('次は、あずさがお答えします。', false)"); assert got == '次は、構想担当がお答えします。', '①ほかの秘書の声：' + got
        V = "{ voice: 'Sulafat', model: 'gemini-3.8-flash-tts' }"
        for a, z in (('秘書の梓です。', '秘書のあずさです。'), ('アズサです。', 'あずさです。'), ('梓川の事業所です。', '梓川の事業所です。')): assert await pg.evaluate("t => TriVoice.namae(t, " + V + ")", a) == z, a
        assert await pg.evaluate("TriVoice.namae('あずさです。', { voice: 'Sulafat', model: 'gemini-3.1-flash-tts-preview' })") == 'はい。', '読めないモデルで名前を外していません'
        words = await pg.evaluate("[].map.call(document.querySelectorAll('#aisatsu .read'), e => e.textContent)")
        src = open(os.path.join(os.path.dirname(__file__), '..', '..', 'TriBanso.js'), encoding='utf-8').read().replace('{係}', 'トライサイトシステムメインナビゲーター').replace('{名}', 'あずさ')   # 2026-12-30-10：ご挨拶の名前は、担当の名前が入る
        assert len(words) == 1 and words[0] in src.replace('トライサイトシステムメインナビゲーター"', 'トライサイトシステムメインナビゲーターのあずさです。"') , '③選ぶ画面の言葉が、TriBanso.js のご挨拶と違います：%s' % words
        row = '#aisatsu [data-ai="0"] '
        assert await pg.is_disabled(row + '[data-ai-do="save"]'), '③聞く前に保存できてしまいます'
        for i in range(2):
            await pg.click(row + '[data-ai-do="make"]'); await pg.wait_for_function("s => !document.querySelector(s).disabled", arg=row + '[data-ai-do="save"]', timeout=8000); await pg.wait_for_timeout(300)
        assert 'あずさです' in sent[0] and 'あづさです' in sent[1], '③作り直しても名前の書き方が変わりません：%s' % sent
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.locator('#aisatsu').screenshot(path=os.path.join(SHOTS, 'azusa_namae_erabu.png'))
        async with pg.expect_download() as di: await pg.click(row + '[data-ai-do="save"]')
        d = await di.value; body = open(await d.path(), encoding='utf-8').read()
        assert d.suggested_filename == 'azusa_nanori.wav' and body == await pg.evaluate("window.__koe.log[1]") and len(sent) == 2, '③聞いた声と保存した声が違います：' + body
        await pg.context.close()
        # ② 録音なし・あり
        for rec in (False, True):
            for ask, f in ((False, 'azusa_nanori.wav'), (True, 'azusa_nanori.wav')):
                sent.clear(); pg = await page('TriVoiceSample.html', rec); await pg.evaluate(SHIRO); await pg.wait_for_function("window.TriBanso", timeout=8000)
                await pg.evaluate("a => TriBanso.hello(function(){}, { ask: a })", ask)
                await pg.wait_for_function("window.__koe.log.length > 1 && window.__koe.log[1] !== '?'", timeout=15000)   # 2026-12-31：挨拶と名乗りを分けて流す。2つ目が名乗り
                k = await pg.evaluate("window.__koe.log[1]"); assert 'ナビゲーターのあずさです' in await pg.inner_text('#tgNaviMsg'), '②画面の文字が変わっています'
                if rec: assert k.startswith('録音' + f) and not any('ナビゲーター' in x for x in sent), '②録音を鳴らしていません：' + k
                else: assert 'ナビゲーターのあずさです。' in k and '梓' not in k and SEND[-1] == 'gemini-3.8-flash-tts', '②声で名前を言っていません：' + k + str(SEND[-1:])
                await pg.context.close()
        assert not errs, errs
    finally: await b.close()

if __name__ == '__main__':
    sys.exit(run(test, navi=True, yobina=False))
