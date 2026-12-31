# -*- coding: utf-8 -*-
"""秘書の話せる言葉（2026-12-31 7:33・7:36・7:37 の宏史さんの指示。TriSecretaries.js v1.9）の試験
① 起案作成窓・秘書と話す・アゴラ・トライトーク・よろず相談の札に、話せる言葉が12px以上で出る。iPhoneの幅でもはみ出さない
② 起案作成窓：選ぶと自己紹介が文字で出る。声は、同じ日に同じ相手なら1回だけ
③ 頼み方：話せる言葉と4人の表が渡る。えりさは「国際」。画面の決まり（system）を自分で渡す頼みには足さない
④ 起案作成窓：外国語で話しても、もとの言葉は原文のまま出る。余計な1字が付いた写しは、ご本人の文で出す。言い換えた年月・ほかの言葉の数は騒がず、言っていない数は知らせる
⑤ 聞き取りに、その秘書の言葉の候補が渡る。文字を送る欄が、何語でも1つずつ付く"""
import sys, os, json, datetime
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*'}
J = lambda o: json.dumps(o, ensure_ascii=False)
B = lambda t, *m: {'文': t, 'もと': list(m)}
FUDA = {'azusa': '日・英・中', 'nagisa': '日・英・ポルトガル・ロシア', 'tsukasa': '日・英・スペイン', 'erisa': '日・英・仏・伊・独'}
CHIISAI = "s => [...document.querySelectorAll(s)].filter(e => e.offsetParent && parseFloat(getComputedStyle(e).fontSize) < 12).length"
HAMI = "s => [...document.querySelectorAll(s)].filter(e => { const r = e.getBoundingClientRect(); return e.scrollWidth > e.clientWidth + 1 || r.right > innerWidth + 0.5 || r.left < -0.5; }).length"

async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox']); errs = []; sent = []; kotae = []
    async def ai(route):
        if route.request.method == 'OPTIONS': await route.fulfill(status=200, headers=H); return
        q = json.loads(route.request.post_data or '{}')
        if q.get('op') == 'plan': await route.fulfill(status=200, content_type='application/json', headers=H, body=J({'ok': True, 'pro': True})); return
        sent.append((route.request.url.split('/api/')[1].split('?')[0], J(q))); x = kotae.pop(0) if kotae else 'Bonjour.'
        await route.fulfill(status=200, content_type='application/json', headers=H, body=J({'choices': [{'message': {'content': x}}], 'content': [{'type': 'text', 'text': x}]}))
    async def gate(route): await route.fulfill(status=200, content_type='application/json', headers=H, body=J({'portal': True, 'ok': True, 'items': [], 'records': []}))
    async def hiraku(f, w=1300, h=900):
        c = await b.new_context(viewport={'width': w, 'height': h}, service_workers='block'); await c.route('**/api/*', gate)
        for x in ('openai', 'anthropic', 'gemini'): await c.route('**/api/' + x + '*', ai)
        await c.add_init_script("try{ localStorage.setItem('trisight_access_code','TEST'); }catch(_){}")
        pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(f + '：' + str(e))); await pg.goto(base() + f); await pg.wait_for_timeout(1200)
        if await pg.query_selector('#ogGo'):
            if await pg.is_visible('#ogGo'): await pg.click('#ogGo')
        return pg
    async def shot(pg, f, sel=None):
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(500); await (pg.locator(sel) if sel else pg).screenshot(path=os.path.join(SHOTS, f))
    async def kian(w=1300):
        pg = await hiraku('TriSight_v5.html', w)
        try: await pg.click('#tgNaviNo', timeout=12000)
        except Exception: pass
        await pg.evaluate("() => { if(document.getElementById('workflow').style.display !== 'flex') startWorkflow(); }"); await pg.wait_for_selector('.aite button'); return pg
    try:
        # ①② 起案作成窓
        pg = await kian()
        for k, f in FUDA.items(): assert (await pg.inner_text('[data-aite=%s]' % k)).endswith(f), k
        assert 'えりさ' in await pg.inner_text('[data-aite=erisa]') and '国際' in await pg.inner_text('[data-aite=erisa]') and 'Gemini' not in await pg.inner_text('.aite')
        await pg.wait_for_function("() => /erisa.png/.test(document.querySelector('[data-aite=erisa] .tknK').style.background)"); assert await pg.inner_text('[data-aite=erisa] .tknK') == ''   # 絵
        assert (await pg.inner_text('#kianSho')).startswith('4人で、日本語・英語のほか、中国語・'); await pg.click('[data-aite=azusa]')   # 初めは全員（2026-12-31-06）
        assert 'あずさです。日本語のほか、英語・中国語でも' in await pg.inner_text('#kianSho')
        await pg.evaluate("() => { window.__K = []; TriBanso.say = t => { window.__K.push(t); return null; }; }")
        for k in ('erisa', 'nagisa', 'erisa'): await pg.click('[data-aite=%s]' % k)
        ks = await pg.evaluate('window.__K'); assert ks[0].startswith('えりさです。日本語のほか、英語・フランス語・イタリア語・ドイツ語でもお話しいただけます。') and 'ポルトガル語' in ks[1] and ks[2].startswith('えりさです。お話を'), ks
        assert 'えりさです。日本語のほか' in await pg.inner_text('#kianSho'); await pg.evaluate("document.getElementById('kianMado').scrollIntoView()"); await shot(pg, 'kotoba_kian_pc.png', '#kianMado')
        # ④ 外国語で話す
        n = datetime.date.today(); m6 = n.year * 12 + n.month - 1 + 6; y, m = m6 // 12, m6 % 12 + 1
        fr = 'Je suis la responsable du service. Nous avons cinquante patients et personne ne répond le soir. Dans 6 mois, je veux que ça change.'
        async def okuru(t, mai):
            await pg.fill('#kianHanashi', t); kotae.append(J({'質問': '', '選択肢': [], '例': [], '仕上がり': True})); kotae.append(J(mai)); await pg.click('#kianBox button:has-text("に渡す")')
            await pg.wait_for_selector('[data-mai=purpose]', timeout=9000); return await pg.inner_text('#kianBox')
        t = await okuru(fr, {'目的': [B('%d年%d月までに、夜の電話に出られる。利用者は50人。' % (y, m), 'Dans 6 mois, je veux que ça change')], '立ち位置': [B('私は責任者である。', 'JE SUIS la responsable du service')], 'インプット': [B('夜の対応を考えてほしい。', 'personne ne répond le soir')], 'ベース資料': [], '分からないこと': []})
        assert t.count('ご本人の言葉：') == 3 and '「personne ne répond le soir」' in t and 'もとの言葉が見つかりません' not in t and '無かった数字' not in t, t
        s = sent[-1][1]; assert sent[-1][0] == 'gemini' and '必ず日本語で書く' in s and '海外の話を' in s and '確かめていませんが' in s and 'スペイン語' in s, 'えりさへの頼み方が違います'
        await pg.click('#kianBox button:has-text("話を足す・直す")')
        t = await okuru('私は管理者です。利用者が38人で、この半年増えていません。半年後までに50人にしたいです。ケアマネさんへの挨拶回りはしましたが、紹介が来ません。',
            {'目的': [B('%d年%d月までに50人、紹介は77件になる。' % (y, m), '半年後までに50人にしたいです')], '立ち位置': [B('私は管理者である。', 'I私は管理者です')], 'インプット': [B('挨拶回りの次の手を考えてほしい。', 'ケアマネさんへの挨拶回りはしましたが、紹介が来ません'), B('予算は無い。', 'お金はまったく使えないと言った')], 'ベース資料': [], '分からないこと': []})
        assert '「私は管理者です」' in t and 'I私' not in t and t.count('もとの言葉が見つかりません') == 1 and '確かめてください：77' in t and '77、' not in t, t
        for moto, bun in (('trente-huit patients', '38人'), ('achtunddreißig Patienten', '38人'), ('trentotto pazienti', '38人'), ('treinta y ocho', '38人'), ('тридцать восемь', '38人'), ('trinta e oito', '38人'), ('fifty people', '50人')):
            assert await pg.evaluate("([b, m]) => TriKian.tashita(b, m)", [bun, moto]) == [], moto
        assert await pg.evaluate("TriKian.tashita('38人と77件', 'trente-huit')") == ['77']
        # ⑤ 聞き取りの候補
        await pg.click('#kianBox button:has-text("話を足す・直す")'); await pg.evaluate("() => { window.__L = []; const o = TriVoice; window.TriVoice = Object.assign({}, o, { listen: x => window.__L.push(x.language), stopListen: () => {} }); }")
        await pg.click('#kianBox button:has-text("声で話す")'); await pg.wait_for_function('() => window.__L.length'); assert await pg.evaluate('window.__L[0]') == ['ja', 'en', 'fr', 'it', 'de']
        # 秘書と話す・アゴラ
        await pg.click('#tkOpen'); await pg.click('#tkSec [data-s=tsukasa]'); assert '日・英・スペイン' in await pg.inner_text('#tkSec') and 'スペイン語でもお話し' in await pg.inner_text('#tkStatus')
        assert not await pg.evaluate(CHIISAI, '#tkSec *') and not await pg.evaluate(HAMI, '#tkSec button'); await shot(pg, 'kotoba_hanasu_pc.png', '#tkPanel')
        await pg.click('#agEnter'); await pg.wait_for_selector('#agBar .ag-seat:has-text("つかさ")'); assert '日・英・中' in await pg.inner_text('#agBar') and not await pg.evaluate(CHIISAI, '#agBar .ag-kt'); await pg.context.close()
        # ③ 頼み方
        pg = await hiraku('TriTalk.html'); assert '日・英・ポルトガル・ロシア' in await pg.inner_text('#secs')
        n0 = len(sent); await pg.evaluate("async () => { const T = TriSecretaries, h = [{ role: 'user', content: 'x' }]; await T.ask('nagisa', h, {}); await T.ask('nagisa', h, { system: '決まり' }); }")
        a, c = [x[1] for x in sent[n0:n0 + 2]]; assert '日本語・英語・ポルトガル語・ロシア語だけ' in a and 'えりさ＝日本語・英語・フランス語・イタリア語・ドイツ語' in a and '起案作成窓' in a and '【話せる言葉】' not in c
        assert await pg.evaluate("['Hello there. Nice','はい。次','It is 3.5 now'].map(x => TriSecretaries.kugiri(x, true))") == [12, 3, -1]
        # ⑤ 送る形
        L = await pg.evaluate("""async () => { const got = []; const F = window.fetch; window.fetch = async (u, o) => { if(/transcribe/.test(u)){ got.push(o.body.getAll('languages[]')); return new Response('{"text":"ok"}'); } return F(u, o); };
          const ac = new AudioContext(); navigator.mediaDevices.getUserMedia = async () => ac.createMediaStreamDestination().stream;
          for(const l of [TriSecretaries.kikitori('azusa'), undefined]){ await new Promise(r => { TriVoice.listen(Object.assign(l ? { language: l } : {}, { onText: r, onEnd: r, status: () => {}, maxMs: 900, noSpeechMs: 9000 })); setTimeout(r, 2500); }); } window.fetch = F; return got; }""")
        assert L == [['ja', 'en', 'zh'], ['ja']], L
        await pg.click('#sec_nagisa'); assert 'ロシア語でもお話し' in await pg.inner_text('#st'); await shot(pg, 'kotoba_talk_pc.png'); await pg.context.close()
        pg = await hiraku('TriYorozu.html'); assert '日・英・スペイン' in await pg.inner_text('#secs'); await pg.context.close()
        # ① iPhoneの幅
        for w in (390, 375):
            pg = await hiraku('TriTalk.html', w, 800); assert await pg.is_visible('#sec_nagisa .kt') and not await pg.evaluate(CHIISAI, '#secs .sec *') and not await pg.evaluate(HAMI, '#secs .sec'), 'トライトークの札'
            if w == 390: await shot(pg, 'kotoba_talk_iphone.png')
            await pg.context.close(); pg = await kian(w)
            assert not await pg.evaluate(CHIISAI, '#kianMado .aite *, #kianSho') and not await pg.evaluate(HAMI, '#kianMado .aite button, #kianSho'), '起案作成窓の札'
            if w == 390: await pg.click('[data-aite=erisa]'); await shot(pg, 'kotoba_kian_iphone.png', '#kianMado')
            await pg.context.close()
        assert not kotae and not errs, str(errs[:2])
    finally: await b.close()

if __name__ == '__main__':
    sys.exit(run(test, navi=True))
