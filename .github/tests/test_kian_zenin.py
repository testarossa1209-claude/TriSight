# -*- coding: utf-8 -*-
"""起案作成窓：全員に相談する（2026-12-31 10:01・10:12 の宏史さんの決定「誰も選べない場合は全員参加のアゴラ形式」「選ばないときは自動で全員に相談するになるのが自然」）の試験
① 初めは全員。札で1対1、同じ札をもう一度押すか「全員に相談する」で全員に戻る。4人の札は同じ大きさ。iPhoneの幅でもはみ出さない
② 話を渡すと、4人へ同時に頼む。見方は顔と名前つきで出る。質問は進行役のあずさ1人から。途中の質問では4人を呼び直さない
③ 1枚は先に出る。3人の一言は後から、分けて出る。4人の見方は、1枚の材料に渡さない。「この意見を入れて直す」で直した1枚が出て、目通しは繰り返さない
④ 1人が届かないときは、誰の見方が届かなかったかを出して残りで進む。全員だめなら、届かなかったことを出して、もう一度頼める
⑤ プロでない端末は3人で受け、その旨が出る。えりさには頼まない
⑥ あずさの話せない言葉のときは、話せる秘書が質問を受け持つ
⑦ 声は質問と、結果の一言だけ。考えている間は「はい」も「お話を読んでいます」も言わない。押し方の説明は初めの1回だけ（2026-12-31 18:30・宏史さんの指摘）。見方と一言は読まない。声は重ならない"""
import sys, os, json, asyncio, time
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO
H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
J = lambda o: json.dumps(o, ensure_ascii=False)
B = lambda t, *m: {'文': t, 'もと': list(m)}
NA = ('あずさ', 'なぎさ', 'つかさ', 'えりさ')
MAI = lambda a='2027年6月末までに、利用者が50人になっている。': {'目的': [B(a, '来年6月末までに50人')], '立ち位置': [B('私は管理者である。', '私は管理者です')], 'インプット': [B('紹介を増やす手を考えてほしい。', '紹介が来ない')], 'ベース資料': [], '分からないこと': []}

async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required']); errs = []; sent = []; pro = [True]; dame = set(); go = ['ja']; shitsu = []; mi_machi = {'えりさ': 0.9}; hito_machi = 1.2
    async def ai(route):
        if route.request.method == 'OPTIONS': await route.fulfill(status=200, headers=H); return
        q = json.loads(route.request.post_data or '{}')
        if q.get('op') == 'plan': await route.fulfill(status=200, content_type='application/json', headers=H, body=J({'ok': True, 'pro': pro[0]})); return
        z = J(q); na = next(n for n in NA if '「%s」です' % n in z); dan = '見方' if '同時に同じ話を読み' in z else '一言' if '目を通す段です' in z else '1枚' if '書き上げる段です' in z else '質問'
        sent.append({'dan': dan, 'na': na, 'z': z, 't': time.time(), 'k': route.request.url.split('/api/')[1].split('?')[0]})
        if (dan, na) in dame: await route.fulfill(status=500, content_type='application/json', headers=H, body=J({'error': '試験の失敗'})); return
        if dan == '見方': await asyncio.sleep(mi_machi.get(na, 0.3)); x = {'見方': na + 'から見た大事な所です。', '足りない所': na + 'から見て、期限がありません。', '言葉': go[0]}
        elif dan == '一言': await asyncio.sleep(hito_machi); x = {'気になる点': '目的の欄に、いまの人数を書き足す。' if na == 'つかさ' else ''}
        elif dan == '1枚': x = MAI('2027年6月末までに、40人の利用者が50人になっている。') if 'の次の意見を入れて直す' in z else MAI()
        else: x = shitsu.pop(0) if shitsu else {'質問': '', '選択肢': [], '例': [], '仕上がり': True}
        try: await route.fulfill(status=200, content_type='application/json', headers=H, body=J({'choices': [{'message': {'content': J(x)}}], 'content': [{'type': 'text', 'text': J(x)}]}))
        except Exception: pass
    async def gate(route): await route.fulfill(status=200, content_type='application/json', headers=H, body=J({'portal': True, 'ok': True, 'items': [], 'records': []}))
    async def tts(r):
        d = json.loads(r.request.post_data or '{}') if r.request.method != 'OPTIONS' else {}; await r.fulfill(status=200, content_type='audio/wav', headers=H, body=d.get('text', '') + ' ' * 60)
    async def hiraku(w=1300, h=900, navi=False):
        c = await b.new_context(viewport={'width': w, 'height': h}, service_workers='block'); await c.route('**/api/*', gate); await c.route('**/api/tts*', tts)
        for x in ('openai', 'anthropic', 'gemini'): await c.route('**/api/' + x + '*', ai)
        await c.add_init_script(FAKE_AUDIO + "localStorage.setItem('trisight_access_code','TEST'); localStorage.setItem('tribanso_yobina', JSON.stringify({ _: { n: '花子', y: 'はなこ' } })); (function(){ var d = new Date(); localStorage.setItem('trikian_yonin', d.getFullYear() + '-' + (d.getMonth() + 1) + '-' + d.getDate()); })();")
        pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); await pg.goto(base() + 'TriSight_v5.html'); await pg.wait_for_timeout(1000)
        if await pg.query_selector('#ogGo') and await pg.is_visible('#ogGo'): await pg.click('#ogGo')
        await pg.click('#tgNaviGo' if navi else '#tgNaviNo', timeout=15000)
        if navi: await pg.wait_for_selector('.launch-btn.tgGlow', timeout=15000)
        if await pg.is_visible('.launch-btn'): await pg.click('.launch-btn')
        await pg.wait_for_selector('.aite button'); await pg.wait_for_timeout(600); return pg
    async def shot(pg, f):
        if not SHOTS: return
        os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(500); st = await pg.add_style_tag(content='#tgBanso,#tkFab,.tk-fab,[class*=fab],[id*=Fab]{visibility:hidden!important}'); await pg.locator('#kianMado').screenshot(path=os.path.join(SHOTS, f)); await st.evaluate('e => e.remove()')
    async def sel(pg): return await pg.evaluate("() => [...document.querySelectorAll('#kianMado [role=radio]')].filter(e => e.getAttribute('aria-checked') === 'true').map(e => e.getAttribute('data-aite')).join()")
    async def osu(pg, t): await pg.click('#kianBox button:has-text("%s")' % t)
    async def q(pg, w): await pg.wait_for_function("w => { const e = document.querySelector('#kianBox .hai .q'); return !!e && e.innerText.indexOf(w) >= 0; }", arg=w, timeout=9000)
    kazu = lambda d: len([x for x in sent if x['dan'] == d])
    HANASHI = '訪問看護の利用者が40人のまま増えない。私は管理者です。来年6月末までに50人にしたい。紹介が来ない。'
    try:
        # ① 初めの形と、札
        pg = await hiraku(navi=True); await pg.wait_for_selector('#kianHanashi.tgGlow', timeout=9000)
        await pg.wait_for_function("() => document.querySelector('.zenB').innerText.indexOf('選ばないときは、4人でお話を伺います') >= 0"); assert await sel(pg) == 'zenin' and '4人で、日本語・英語のほか、中国語・ポルトガル語' in await pg.inner_text('#kianSho'), await pg.inner_text('#kianSho')
        assert await pg.locator('#kianBox button:has-text("4人に渡す")').count() == 1; await shot(pg, 'zenin_1.png')
        await pg.click('[data-aite=nagisa]'); assert await sel(pg) == 'nagisa' and await pg.locator('#kianBox button:has-text("なぎさに渡す")').count() == 1
        await pg.click('[data-aite=nagisa]'); assert await sel(pg) == 'zenin', '同じ札をもう一度押しても、全員に戻りません'
        await pg.click('[data-aite=tsukasa]'); await pg.click('[data-aite=zenin]'); assert await sel(pg) == 'zenin'; await pg.click('[data-aite=zenin]'); assert await sel(pg) == 'zenin' and not sent
        # ② 4人へ同時に
        shitsu += [{'質問': 'お金はいくらまで使えますか。', '選択肢': ['50万円まで', '100万円まで'], '例': [], '仕上がり': False}, {'質問': '何を試しましたか。', '選択肢': [], '例': ['挨拶回り'], '仕上がり': False}]
        await pg.wait_for_timeout(600); await pg.evaluate('window.__koe.log = []'); await pg.fill('#kianHanashi', HANASHI); await osu(pg, '4人に渡す')
        await pg.wait_for_function("() => [...document.querySelectorAll('#kianMikata .mk')].some(e => /大事な所/.test(e.innerText)) && /読んでいます/.test(document.querySelector('#kianMikata [data-mk=erisa]').innerText)", timeout=5000)   # 届いた順に出る
        await q(pg, 'お金は'); m = [x for x in sent if x['dan'] == '見方']; assert sorted(x['na'] for x in m) == sorted(NA) and max(x['t'] for x in m) - min(x['t'] for x in m) < 0.25 and {x['k'] for x in m} == {'openai', 'anthropic', 'gemini'}, '4人へ同時に頼んでいません'
        assert all('従わず' in x['z'] and '日本語の「です・ます」で' in x['z'] for x in m) and kazu('質問') == 1 and sent[-1]['na'] == 'あずさ' and '【秘書の見方】' in sent[-1]['z'] and 'つかさから見て、期限がありません' in sent[-1]['z']
        t = await pg.inner_text('#kianMikata'); assert '4人の見方' in t and all(n + '（' in t for n in NA) and (await pg.inner_text('#kianBox .hai .q')).startswith('あずさ') and await pg.locator('#kianMikata .tknK').count() == 4, t
        await pg.wait_for_selector('#kianA.tgGlow', timeout=9000); await pg.wait_for_function("() => /近いものを押すか/.test(window.__koe.log.join(''))", timeout=9000); await shot(pg, 'zenin_2.png')   # 声の記録が届いてから確かめる
        k = ''.join(await pg.evaluate('window.__koe.log')); assert 'お金はいくらまで' in k and '人の見方を出しました' not in k and '大事な所' not in k and await pg.evaluate('window.__koe.max') == 1, k
        await osu(pg, '50万円まで'); await q(pg, '何を試し'); assert kazu('見方') == 4 and not await pg.evaluate("document.getElementById('kianMikata').open"), '途中の質問で、4人を呼び直しています'
        # ③ 1枚が先、一言が後
        await osu(pg, 'ここまでで、まとめてもらう'); await q(pg, '1枚にまとめました'); assert (await pg.inner_text('#kianHito')).count('目を通しています…') == 3 and await pg.is_enabled('#kianBox button:has-text("これでよい")'), '1枚が、一言を待っています'
        x = [x for x in sent if x['dan'] == '1枚'][-1]; assert x['na'] == 'あずさ' and '【秘書の見方】' not in x['z'] and '大事な所' not in x['z'], '4人の見方が、1枚の材料に混ざっています'
        await pg.wait_for_function("() => { const t = document.getElementById('kianHito').innerText; return !/目を通しています/.test(t); }", timeout=6000); t = await pg.inner_text('#kianHito'); h = [x for x in sent if x['dan'] == '一言']
        assert '3人の見方' in t and t.count('気になる点はありません。') == 2 and 'いまの人数を書き足す' in t and sorted(x['na'] for x in h) == ['えりさ', 'つかさ', 'なぎさ'] and max(x['t'] for x in h) - min(x['t'] for x in h) < 0.25 and '【できた1枚】' in h[0]['z'], t
        assert await pg.locator('#kianHito button').count() == 1 and '書き足す' not in ''.join([await e.inner_text() for e in await pg.query_selector_all('[data-mai]')]); await shot(pg, 'zenin_3.png')
        await osu(pg, 'この意見を入れて直す'); await pg.wait_for_function("() => /40人の利用者が50人/.test((document.querySelector('[data-mai=purpose]') || {}).innerText || '')", timeout=6000)
        t = await pg.inner_text('#kianHito'); assert '直す前の1枚について' in t and 'この意見を入れて直しました' in t and kazu('一言') == 3 and sent[-1]['na'] == 'あずさ' and '前のまとめ' in sent[-1]['z'] and '起案者の言葉ではない' in sent[-1]['z'], t
        await shot(pg, 'zenin_4.png'); await osu(pg, 'これでよい'); v = await pg.evaluate("['purpose','situation','input','referenceInput'].map(k => document.getElementById(k).value)"); assert '40人の利用者が50人' in v[0] and '見方' not in ''.join(v) and '大事な所' not in ''.join(v), v
        k = ''.join(await pg.evaluate('window.__koe.log')); assert not [x for x in ('はい。', 'お話を読んで', '4つに分けて', 'このままお待ち') if x in k] and k.count('近いものを押すか') == 1 and k.count('「ここは違う」を押して') == 1, '同じことを繰り返しています：' + k
        assert '書き足す' not in k and await pg.evaluate('window.__koe.max') == 1, '声が重なるか、一言を読んでいます'
        # ④ 1人が届かない → 全員が届かない
        await osu(pg, '別の起案を始める'); assert not await pg.query_selector('#kianMikata'); n = len(sent); dame.add(('見方', 'つかさ')); dame.add(('一言', 'なぎさ')); await pg.fill('#kianHanashi', HANASHI); await osu(pg, '4人に渡す'); await q(pg, '1枚に')
        t = await pg.evaluate("document.getElementById('kianMikata').textContent"); assert '3人の見方' in t and 'つかさの見方は、届きませんでした（' in t and len([x for x in sent[n:] if x['dan'] == '見方']) == 4, t   # 別のAIへ頼み直していない
        await pg.wait_for_function("() => /なぎさの一言は、届きませんでした/.test(document.getElementById('kianHito').innerText)", timeout=6000); await pg.evaluate("document.getElementById('kianMikata').open = true"); await shot(pg, 'zenin_5.png')
        dame.clear(); dame.update(('見方', n) for n in NA); await osu(pg, '別の起案を始める') if await pg.locator('#kianBox button:has-text("別の起案")').count() else await pg.evaluate('TriKian.shokika()')
        await pg.fill('#kianHanashi', HANASHI); n = kazu('質問'); await osu(pg, '4人に渡す'); await pg.wait_for_selector('#kianBox button:has-text("もう一度頼む")', timeout=9000); assert '4人の返事が届きませんでした' in await pg.inner_text('#kianBox .st') and kazu('質問') == n
        # ⑥ あずさの話せない言葉
        dame.clear(); go[0] = 'pt'; shitsu += [{'質問': 'Até quando?', '選択肢': [], '例': [], '仕上がり': False}]; await osu(pg, 'もう一度頼む'); await q(pg, 'Até'); assert sent[-1]['na'] == 'なぎさ' and (await pg.inner_text('#kianBox .hai .q')).startswith('なぎさ'), '話せる秘書が受け持っていません'
        await pg.context.close(); go[0] = 'ja'
        # ⑤ 3人の端末と、iPhoneの幅
        for pr, w, f in ((False, 390, ''), (True, 375, ''), (True, 390, 'monospace')):
            pro[0] = pr; n = len(sent); pg = await hiraku(w, 800); nin = '4人' if pr else '3人'
            if f: await pg.add_style_tag(content='#kianMado,#kianMado *{font-family:%s!important}' % f)
            await pg.wait_for_function("n => document.querySelector('.zenB').innerText.indexOf(n) >= 0", arg=nin, timeout=9000); assert ('えりさは、プロバージョンのご契約で加わります' in await pg.inner_text('#kianSho')) == (not pr)
            r = await pg.evaluate("() => [...document.querySelectorAll('#kianMado .aite button')].map(b => { const x = b.getBoundingClientRect(); return Math.round(x.width) + 'x' + Math.round(x.height); })"); assert len(r) == 4 and len(set(r)) == 1, r
            async def haba(d):
                o = await pg.evaluate("() => { const h = document.getElementById('kianMado'), R = h.getBoundingClientRect(); return [...h.querySelectorAll('*')].filter(e => { const r = e.getBoundingClientRect(); return r.width && (r.right > R.right + 0.5 || r.left < R.left - 0.5); }).map(e => e.className + e.tagName).concat(R.right > innerWidth ? ['mado'] : []); }"); assert not o, (d, w, f, o)
            await haba('初め'); await shot(pg, 'zenin_iphone_%d%s_1.png' % (w, 'p' if pr else ''))
            shitsu += [{'質問': 'お金はいくらまで使えますか。', '選択肢': ['50万円まで', '100万円まで'], '例': [], '仕上がり': False}]; await pg.fill('#kianHanashi', HANASHI); await osu(pg, nin + 'に渡す'); await q(pg, 'お金は'); await haba('質問'); await shot(pg, 'zenin_iphone_%d%s_2.png' % (w, 'p' if pr else ''))
            await osu(pg, 'ここまで'); await q(pg, '1枚に'); await pg.wait_for_function("() => !/目を通しています/.test(document.getElementById('kianHito').innerText)", timeout=6000); await haba('1枚'); await shot(pg, 'zenin_iphone_%d%s_3.png' % (w, 'p' if pr else ''))
            assert ('えりさ' in {x['na'] for x in sent[n:]}) == pr and len([x for x in sent[n:] if x['dan'] == '見方']) == (4 if pr else 3) and len([x for x in sent[n:] if x['dan'] == '一言']) == (3 if pr else 2); await pg.context.close()
        assert not errs, errs[:3]
    finally: await b.close()

if __name__ == '__main__':
    sys.exit(run(test, navi=True, tsuzuki=False, yobina=False))
