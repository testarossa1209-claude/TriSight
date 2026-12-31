# -*- coding: utf-8 -*-
"""2回目からのご挨拶の名乗り（2026-12-30 9:26・宏史さんの指示）の試験
① ナビの付いた全画面で「おはようございます、花子さん。〇〇ナビゲーターの〇〇です。12月30日、水曜日です。」の順になる
   あずさは、どの画面でも「トライサイトシステムメインナビゲーターのあずさです。」と名乗る（2026-12-31 6:09・宏史さんの指示。画面ごとの肩書きは利用者が混乱する）
② 声でも同じ順。呼び名が「あずさ」の方は、呼び名が消えない
③ 呼び名が無い方は「おはようございます。トライゲイトナビゲーターの…」。自己紹介を聞き直した後と、呼び名を決めた直後には名乗りを重ねない
④ 返事の窓でAIに渡す文に、呼び名が入らない
⑥ 画面の紹介は「こちらは、（目的の分かるシステム名）、（画面の名前）です。」で始まり、続く文は変わらない（同 9:30 の指示）
⑤ iPhoneの幅で、ご挨拶の窓が画面からはみ出さず、下のボタンまで届く"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS, ROOT
from test_TriGate_koe_junban import FAKE_AUDIO
from test_TriBanso_jikou import D
MAIN = 'トライサイトシステムメイン'
GAMEN = [('TriGate.html', 'トライゲイト', 'なぎさ'), ('TriSight_v5.html', MAIN, 'あずさ'), ('TriTime.html', 'トライタイム', 'つかさ'), ('TriTask.html', MAIN, 'あずさ'),
         ('TriForm.html', MAIN, 'あずさ'), ('TriSheet.html', MAIN, 'あずさ'), ('TriPlan.html', MAIN, 'あずさ'), ('TriReward.html', MAIN, 'あずさ')]
SHOKAI = {'TriGate.html': '助成金・補助金受給システム、トライゲイト', 'TriSight_v5.html': '戦略・事業施策策定システム、トライサイト', 'TriTime.html': '訪問・勤務スケジュール管理システム、トライタイム', 'TriTask.html': '作業工程・進捗管理システム、トライタスク',
          'TriForm.html': '申請書類・作業工程作成システム、トライフォーム', 'TriSheet.html': '会社情報登録システム、基本情報シート', 'TriPlan.html': '補助金・助成金の受給計画を決める、受給計画書', 'TriReward.html': '処遇改善加算の計算・届出システム、トライリワード'}
MSG = "document.getElementById('tgNaviMsg').innerText"

async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required']); errs = []; ai = []
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
    async def gate(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    async def tts(r): await r.fulfill(status=200, content_type='audio/wav', headers=H, body=json.loads(r.request.post_data or '{}').get('text', '') if r.request.method != 'OPTIONS' else '')
    async def ans(r):
        if r.request.method == 'OPTIONS': await r.fulfill(status=200, headers=H); return
        ai.append(r.request.post_data or ''); t = json.dumps({'区分': '雑談', '行き先': 'なし', '返事': 'そうですね。'}, ensure_ascii=False)
        await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'choices': [{'message': {'content': t}}], 'content': [{'type': 'text', 'text': t}]}))
    async def open_(f, yobi, w=1300, h=900):
        c = await b.new_context(viewport={'width': w, 'height': h}, service_workers='block')
        await c.route('**/api/*', gate); await c.route('**/api/tts*', tts); await c.route('**/api/openai*', ans); await c.route('**/api/anthropic*', ans)
        async def nashi(r): await r.fulfill(status=404, body='')
        await c.route('**/azusa_nanori.wav', nashi)   # 2026-12-31：あずさの名乗りは録音が鳴る（#416）。この試験は、作る声の文を見るので、録音が無い時の動きで確かめる
        await c.add_init_script(FAKE_AUDIO + D % '2026, 11, 30, 9, 30' + "try{ if(!localStorage.getItem('tribanso_yobina')) localStorage.setItem('tribanso_yobina', %s); }catch(_){}" % json.dumps(json.dumps({'_': yobi})))
        pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(f + '：' + str(e))); await pg.goto(base() + f); await pg.wait_for_timeout(1000)
        if await pg.query_selector('#ogGo'): await pg.click('#ogGo')
        if f in ('TriPlan.html', 'TriReward.html'): await pg.evaluate("() => TriBanso.hello(function(){})")   # 自分では開かない条件のある画面
        await pg.wait_for_selector('#tgNavi', timeout=25000); return pg
    async def koe(pg): await pg.wait_for_function("() => window.__koe.log.length > 2 && window.__koe.log.slice(0, 3).indexOf('?') < 0", timeout=15000); return await pg.evaluate("window.__koe.log.slice(0, 3).join('')")   # 2026-12-31：挨拶・名乗り・日付と時候を分けて流す
    async def shot(pg, f):
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(500); await pg.screenshot(path=os.path.join(SHOTS, f))
    try:
        # ①②
        for f, ga, na in GAMEN:
            pg = await open_(f, {'n': '花子', 'y': 'はなこ'}); t = await pg.evaluate(MSG); s = 'おはようございます、花子さん。%sナビゲーターの%sです。12月30日、水曜日です。' % (ga, na)
            assert t.startswith(s), f + ' のご挨拶が違います：' + t; print('文字', t)
            k = await koe(pg); ks = s.replace('花子', 'はなこ'); assert k.startswith(ks), f + ' の声が違います：' + k
            if f in ('TriGate.html', 'TriSight_v5.html', 'TriTime.html', 'TriReward.html'): await shot(pg, 'nanori_%s.png' % f[:-5])
            if f == 'TriGate.html':   # ④
                await pg.fill('#tgHjT', '寒いですね'); await pg.click('#tgHjS'); await pg.wait_for_function("() => /そうですね/.test(" + MSG + ")", timeout=9000)
                assert '花子' not in ai[-1] and 'トライゲイトナビゲーターのなぎさです' in ai[-1], 'AIに渡す文が違います：' + ai[-1][-400:]
            # ⑥
            h = ''.join(open(os.path.join(ROOT, x), encoding='utf-8').read() for x in ([f, 'TriTimeAnnai.js'] if f == 'TriTime.html' else [f])).replace('"こちらは、" + (office() ? "" : "訪問・勤務") + "', '"こちらは、訪問・勤務'); sh = 'こちらは、' + SHOKAI[f] + 'です。'; m = 2 if f == 'TriTime.html' else 1; assert h.count(sh) == m and h.count('"こちらは、') == m, f + ' の紹介の文が違います'
            if f in ('TriGate.html', 'TriTime.html', 'TriSight_v5.html'):
                await pg.evaluate("() => { const b = document.getElementById('tgNaviGo'); if(b) b.click(); }"); await pg.wait_for_timeout(600)
                await pg.evaluate("() => { const b = document.getElementById('tgNaviGo'); if(b) b.click(); }")
                await pg.wait_for_function("w => document.getElementById('tgBansoMsg').innerText.indexOf(w) === 0", arg=sh + 'ここからは、私、' + na + 'がナビゲートします。', timeout=15000)
                await shot(pg, 'shokai_%s.png' % f[:-5])
            await pg.context.close()
        pg = await open_('TriSight_v5.html', {'n': 'あずさ', 'y': 'あずさ'}); k = await koe(pg); assert k.startswith('おはようございます、あずささん。トライサイトシステムメインナビゲーターのあずさです。'), '呼び名が「あずさ」の方の声が違います：' + k; await pg.context.close()
        # ③
        pg = await open_('TriGate.html', {'no': 1}); t = await pg.evaluate(MSG); assert t.startswith('おはようございます。トライゲイトナビゲーターのなぎさです。12月30日'), t
        await pg.click('#tgYbKae'); await pg.click('#tgYbMou'); await pg.wait_for_function("() => /アテンドして/.test(" + MSG + ")", timeout=5000)
        await pg.click('#tgNaviGo'); await pg.wait_for_function("() => /曜日です/.test(" + MSG + ")", timeout=5000); t = await pg.evaluate(MSG); assert 'ナビゲーター' not in t, '聞き直した直後に、名乗りを重ねています：' + t
        await pg.click('#tgYbKae'); await pg.fill('#tgYbN', 'はなこ'); await pg.click('#tgYbOk'); t = await pg.evaluate(MSG); assert t == 'はなこさん、よろしくお願いします。', t; await pg.context.close()
        # ⑤
        for w, h in ((390, 844), (375, 667)):
            for f in ('TriGate.html', 'TriTime.html', 'TriReward.html'):
                pg = await open_(f, {'n': '宏史', 'y': 'ひろし'}, w, h)
                r = await pg.evaluate("() => { const x = document.querySelector('#tgNavi > div'), a = x.getBoundingClientRect(); x.scrollTop = 0; const o = [a.left >= 0 && a.right <= innerWidth && a.top >= 0 && a.bottom <= innerHeight, x.scrollWidth <= x.clientWidth, x.scrollHeight - x.clientHeight]; x.scrollTop = 99999; const g = document.getElementById('tgNaviNo').getBoundingClientRect(); o.push(g.bottom <= a.bottom && g.right <= innerWidth); x.scrollTop = 0; return o; }")
                print(w, f, r); assert r[0] and r[1] and r[3], '%d %s ご挨拶の窓が画面からはみ出しています：%s' % (w, f, r)
                await shot(pg, 'nanori_%s_%d.png' % (f[:-5], w)); await pg.context.close()
        assert not errs, '画面の中で誤り：' + str(errs[:3])
    finally:
        await b.close()

if __name__ == '__main__':
    sys.exit(run(test, navi=True, tsuzuki=False, yobina=False))
