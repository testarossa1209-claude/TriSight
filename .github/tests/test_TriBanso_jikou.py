# -*- coding: utf-8 -*-
"""日付と時候の挨拶・返事の窓（2026-12-30・宏史さんの指示）の試験
① 2回目からの挨拶に、開いた日付・曜日と時候のひと言が入る。同じ日に開き直すと別の文になる
② 返事の窓はトライゲイトだけ。何もしなければ案内へ進み、書き始めたら勝手に進まない
③ 雑談は受けて返し、3回目で必ず区切って申請の案内へ入る。申請の話なら回数を待たない
④ 担当外は、受け持ちの画面を案内して開くボタンを出す。体調の話の後は勝手に進めない
⑤ AIに届かなくても案内へ進む。AIに会社名・呼び名・画面の中身を渡さない。やり取りを端末に残さない。iPhoneの幅でもはみ出さない"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO
CO = '試験時候株式会社'
D = """(function(){ const O = Date, s = new O(); const f = () => new O(%s).getTime() + (new O() - s); window.Date = class extends O { constructor(...a){ if(a.length) super(...a); else super(f()); } static now(){ return f(); } }; })();"""
NAME = "try{ localStorage.setItem('tribanso_yobina', JSON.stringify({ _: { n: '花子', y: 'はなこ' } })); localStorage.setItem('trisight_dig_company', %s); localStorage.setItem('trisight_dig_company_name', %s); }catch(_){}" % (json.dumps(json.dumps({"会社": {"名称": CO}})), json.dumps(CO))
MSG = "document.getElementById('tgNaviMsg').innerText"

async def shot(pg, f):
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(400); await pg.screenshot(path=os.path.join(SHOTS, f))

async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required']); errs = []; ask = []; ans = []
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
    async def gate(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    async def tts(r): await r.fulfill(status=200, content_type='audio/wav', headers=H, body=json.loads(r.request.post_data or '{}').get('text', '') if r.request.method != 'OPTIONS' else '')
    async def ai(r):
        if r.request.method == 'OPTIONS': await r.fulfill(status=200, headers=H); return
        ask.append(r.request.post_data or ''); a = ans.pop(0) if ans else None
        if a is None: await r.fulfill(status=500, content_type='application/json', headers=H, body='{"error":"試験"}'); return
        t = json.dumps(a, ensure_ascii=False)
        await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'choices': [{'message': {'content': t}}], 'content': [{'type': 'text', 'text': t}]}))
    async def ctx(d, w=1300):
        c = await b.new_context(viewport={'width': w, 'height': 850}, service_workers='block')
        await c.route('**/api/*', gate); await c.route('**/api/tts*', tts); await c.route('**/api/openai*', ai); await c.route('**/api/anthropic*', ai)
        await c.add_init_script(FAKE_AUDIO + D % d + NAME); return c
    async def open_(c, name='TriGate.html'):
        pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); await pg.goto(base() + name); await pg.wait_for_timeout(1000)
        if await pg.query_selector('#ogGo'): await pg.click('#ogGo')
        await pg.wait_for_selector('#tgNavi', timeout=20000); return pg
    async def msg(pg, w): await pg.wait_for_function("w => { const m = document.getElementById('tgNaviMsg'); return m && m.innerText.indexOf(w) >= 0; }", arg=w, timeout=9000)
    async def send(pg, t, a): ans.append(a); await pg.fill('#tgHjT', t); await pg.click('#tgHjS')
    Z = lambda t: {'区分': '雑談', '行き先': 'なし', '返事': t}
    try:
        # ① 年の瀬 → 開き直すと冬の朝の問いかけ
        c = await ctx('2026, 11, 30, 6, 0'); pg = await open_(c); t = await pg.evaluate(MSG)
        assert 'おはようございます、花子さん。トライゲイトナビゲーターのなぎさです。12月30日、水曜日です。' in t and '年の瀬' in t, '日付か時候が入っていません：' + t
        # ② 何もしなければ、つなぎの一言を話してから進む
        await msg(pg, '今年の締めくくりに、助成金の申請を始めたいと思います。'); assert await pg.query_selector('#tgNavi'), 'つなぎを話す前に画面が変わっています'
        # 画面が変わったら、名乗り → あずさがナビをすること → いらないときのボタン。押せば案内は終わる
        await pg.wait_for_function("() => { const t = document.getElementById('tgBansoMsg').innerText; return /^こちらは、助成金・補助金受給システム、トライゲイトです。/.test(t) && /なぎさがナビゲートします/.test(t) && /「ナビはいらない」/.test(t); }", timeout=15000)
        assert await pg.text_content('#tgBansoEnd') == 'ナビはいらない' and await pg.evaluate("document.querySelector('.tgGlow').id") == 'tgBansoSet', '「設定」が光っていません'; await shot(pg, 'jikou_8_nanori.png')
        await pg.click('#tgBansoSet'); await pg.click('#tgBansoEnd'); await pg.wait_for_timeout(6500); assert not await pg.is_visible('#tgBanso'), '「ナビはいらない」を押したのに、案内が続いています'
        await pg.close()
        pg = await open_(c); t = await pg.evaluate(MSG); assert '年の瀬' not in t and 'お寒くないですか' in t, '開き直しても同じ挨拶です：' + t; await shot(pg, 'jikou_1_aisatsu.png'); await msg(pg, '防寒の対策がお済みでしたら、助成金の申請を始めたいと思います。'); await shot(pg, 'jikou_6_tsunagi.png')
        await pg.fill('#tgHjT', 'は'); await pg.wait_for_timeout(13500); assert await pg.query_selector('#tgHjT'), '書いている途中で勝手に進みました'
        # ③ 3回で区切る
        await send(pg, '寒いですね', Z('そうですね。ひざ掛けがあると安心です。')); await msg(pg, 'ひざ掛け'); await shot(pg, 'jikou_2_henji.png')
        await send(pg, 'お茶を飲んでいます', Z('温まりますね。')); await msg(pg, '温まりますね')
        await send(pg, 'あなたは寒くない？', Z('お気づかい、ありがとうございます。')); await msg(pg, 'では、そろそろ助成金の申請を始めましょう。'); assert not await pg.query_selector('#tgHjT'), '3回で区切られていません'
        await pg.wait_for_selector('#tgBanso', state='visible', timeout=9000)
        x = ' '.join(ask); assert CO not in x and '花子' not in json.loads(ask[0]).get('messages', [{}])[0].get('content', '') and '最後の返事' in ask[2], 'AIに渡す中身が違います'
        ls = await pg.evaluate("JSON.stringify(Object.assign({}, localStorage))"); assert 'お茶を飲んで' not in ls and 'ひざ掛け' not in ls, 'やり取りが端末に残っています'
        await pg.close(); pg = await open_(c); await send(pg, '補助金を探したい', {'区分': '本題', '行き先': 'なし', '返事': 'はい'}); await msg(pg, 'はい。では、助成金の申請を始めましょう。'); await pg.wait_for_selector('#tgBanso', state='visible', timeout=9000); await pg.close()
        # ④
        pg = await open_(c); await send(pg, '明日の訪問の予定を入れて', {'区分': '担当外', '行き先': 'tritime', '返事': '予定ですね'}); await msg(pg, 'それは私の担当外なので、トライタイムにお願いします。')
        assert (await pg.get_attribute('#tgHjL', 'href')) == 'TriTime.html' and await pg.inner_text('#tgHjL') == 'トライタイムを開く'; await shot(pg, 'jikou_3_tantougai.png')
        await send(pg, '熱がある', {'区分': '体調', '行き先': 'なし', '返事': 'それはおつらいですね。今日は無理をなさらないでください。'}); await msg(pg, 'おつらいですね'); assert not await pg.query_selector('#tgHjL')
        await send(pg, 'つらい', {'区分': '体調', '行き先': 'なし', '返事': 'まずはお体を休めてください。'}); await msg(pg, 'ご無理のないときに'); await pg.wait_for_timeout(7000)
        assert await pg.query_selector('#tgNavi') and 'そろそろ' not in await pg.evaluate(MSG), 'つらい話の後に、勝手に申請へ進んでいます'
        await pg.click('#tgNaviGo'); await pg.wait_for_selector('#tgBanso', state='visible', timeout=5000); await pg.close()
        # ⑤ 届かないとき
        pg = await open_(c); ans.clear(); await pg.fill('#tgHjT', 'こんにちは'); await pg.press('#tgHjT', 'Enter'); await msg(pg, 'お返事、ありがとうございます'); await pg.wait_for_selector('#tgBanso', state='visible', timeout=9000); await pg.close()
        # トライサイト：挨拶 → つなぎ → 「必要」「不必要」。押すまで進まない
        c3 = await ctx('2026, 11, 30, 6, 0'); pg = await open_(c3, 'TriSight_v5.html'); t = await pg.evaluate(MSG); assert '12月30日' in t and 'ご案内は' not in t and await pg.query_selector('#tgHjT'), t; await shot(pg, 'jikou_4_trisight.png')
        await msg(pg, '起案を始めたいと思います。'); await msg(pg, 'ご案内は、必要ですか？'); assert await pg.inner_text('#tgNaviGo') == '必要' and await pg.inner_text('#tgNaviNo') == '不必要' and not await pg.query_selector('#tgHjT'); await shot(pg, 'jikou_7_hitsuyo.png')
        await pg.wait_for_timeout(6000); assert await pg.query_selector('#tgNavi'), '押す前に進みました'
        await pg.click('#tgNaviGo'); await pg.wait_for_selector('#tgBanso', state='visible', timeout=5000); await pg.close()
        # 相談ごとを書いたら、すぐ「必要」「不必要」へ。「すぐに始める」でも同じ
        pg = await open_(c3, 'TriSight_v5.html'); await send(pg, '離職が多くて困っている', {'区分': '本題', '行き先': 'なし', '返事': 'はい'}); await msg(pg, 'はい。では、起案を始めましょう。'); await msg(pg, 'ご案内は、必要ですか？'); await pg.click('#tgNaviNo'); await pg.wait_for_timeout(800); assert not await pg.is_visible('#tgBanso'); await pg.close()
        pg = await open_(c3, 'TriSight_v5.html'); await pg.click('#tgNaviGo'); await msg(pg, 'ご案内は、必要ですか？'); await c3.close(); await c.close()
        # 夏の昼・iPhoneの幅
        c = await ctx('2027, 7, 5, 14, 0', 390); pg = await open_(c); t = await pg.evaluate(MSG); assert 'こんにちは' in t and '8月5日、木曜日' in t and '寒' not in t, t
        assert await pg.evaluate("() => [...document.querySelectorAll('#tgNavi button, #tgNavi input, #tgNavi>div')].every(e => { const r = e.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth; })"), 'iPhoneの幅ではみ出しています'; await shot(pg, 'jikou_5_iphone.png'); await c.close()
        assert not errs, errs[0]
    finally: await b.close()

if __name__ == '__main__':
    sys.exit(run(test, navi=True, tsuzuki=False, yobina=False))
