# -*- coding: utf-8 -*-
"""トライタイムの、画面ごとのつかさの案内と、マイクが使えない時の知らせ（2026-12-31・宏史さんの指摘 10:09「最初の部分だけ説明をしてその他の部分の説明はなにもありません」「マイクも利用できません」）
経営企画事務職（宏史さんの画面）と、看護の管理者・看護の職員の3通りで、出ているタブと引き出しを全部開いて確かめる。
① ひと回りで、出ているタブと引き出しを全部紹介する。出ていない所は言わない。経営企画事務職では「訪問」と言わない
② 開いた画面ごとに案内が出て、光る所が画面に実在する。「」の中の名前は、画面の文字と同じ
③ 声は、同じ日に同じ画面では1回だけ。「もう一度読む」で聞き直せる。画面を移ると、前の案内は止まる
④ 書き始めたら声を止めて待ち、「続きを聞く」で続ける。「ナビはいらない」の後は出ない
⑤ iPhoneの幅で、帯が画面を隠しすぎない
⑥ マイクが無い・許可が無い時の知らせが、することの分かる言葉になっている。偽のマイクでは、話した言葉が欄に入る
⑦ （10:43 の指摘「ちゃんとすべてのボタンについての説明をしないとナビとはいえません」）出ている全部のボタンに説明がある。帯の「使い方」で一覧が出て、押すと光って声で説明する。
   つかさに渡す文に、出ていない「使い方」や、「事務局に聞く」が入らない"""
import sys, os, re, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS, ROOT
from test_TriGate_koe_junban import FAKE_AUDIO
STAFF = "localStorage.setItem('tritime_staff', JSON.stringify([{id:'n1', name:'見本 一郎', emp:'常勤', job:'代表社員', dept:'経営企画事務職', mgr:true, upd:Date.now()},{id:'k1', name:'見本 二子', emp:'常勤', job:'看護師（正看）', dept:'訪問看護部', mgr:true, upd:Date.now()},{id:'k2', name:'見本 三子', emp:'常勤', job:'看護師（正看）', dept:'訪問看護部', upd:Date.now()}]));localStorage.setItem('tritime_patients', JSON.stringify([{no:'2010-01-看-9001', name:'試験 太郎', area:'東町', status:'利用中', freq:'週1回', upd:Date.now()}]));localStorage.setItem('tritime_weekly', JSON.stringify([{id:'w1', dow:'1', time:'09:30', min:30, no:'2010-01-看-9001', staffId:'k2', upd:Date.now()}]));"
HITO = {
    'office': "localStorage.setItem('tritime_zreg','1');localStorage.setItem('tritime_device', JSON.stringify({share:true, me:'n1'}));localStorage.setItem('tritime_mkey','TESTKEY');localStorage.setItem('tritime_dept','office');sessionStorage.setItem('tritime_okey','TESTKEY');",
    'kanri': "localStorage.setItem('tritime_device', JSON.stringify({share:true, me:'k1'}));localStorage.setItem('tritime_mkey','TESTKEY');localStorage.setItem('tritime_dept','nurse');",
    'shokuin': "localStorage.setItem('tritime_device', JSON.stringify({share:true, me:'k2'}));localStorage.setItem('tritime_dept','nurse');localStorage.setItem('tritime_events', JSON.stringify([{id:'s1', type:'shoshin', staffId:'k2', v:'ok', n:30, date:'2026-12-01', upd:Date.now()}]));" }   # 職員は、初心者ナビを終えた人で確かめる（初心者は test_TriTime_shoshin.py）
MSG = "document.getElementById('tgBansoMsg').innerText"
DETERU = "() => ({ tab: [...document.querySelectorAll('#tabs button')].filter(b => b.getClientRects().length).map(b => [b.dataset.tab, b.textContent.trim()]), hiki: TriTimeAnnai.HIKI.map(h => [h[0], h[1], document.getElementById(h[1])]).filter(h => h[2] && h[2].getClientRects().length).map(h => [h[0], h[1], h[2].getAttribute('aria-label')]) })"
NASHI = """() => { document.querySelectorAll('.ssPanel details, section.tab details').forEach(d => { if(d.getClientRects().length) d.open = true; });
  return TriTimeAnnai.ichiran(1).concat(TriTimeAnnai.ichiran(2)).filter(x => !x.t || !x.doko).map(x => x.n + '＠' + x.doko); }"""
KIKU = """t => { const S = window.TriSecretaries; window.__w = null; S.ask = (k, h, o) => { window.__w = o.extra; return Promise.resolve('はい。'); }; window.TriVoice.listen = () => {}; document.getElementById('tgBansoKao').click(); const i = document.querySelector('#tgKiku input'); i.value = t; document.querySelector('#tgKiku [data-k=send]').click(); }"""
OBI = "() => { const v = innerHeight, r = document.getElementById('tgBanso').getBoundingClientRect(); return [r.height / v, r.left >= 0 && r.right <= innerWidth + 1, [...document.querySelectorAll('#tgBanso button')].every(b => { const q = b.getBoundingClientRect(); return !q.width || (q.left >= 0 && q.right <= innerWidth + 1); })]; }"

async def hiraku(p, hito, w=1300, h=850, args=(), perm=(), koe=True):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required', *args])
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, GET, OPTIONS'}
    async def api(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    async def tts(r):
        t = json.loads(r.request.post_data or '{}').get('text', '') if r.request.method != 'OPTIONS' else ''
        await r.fulfill(status=200, content_type='audio/wav', headers=H, body=t + ' ' * 60)
    async def stt(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'text': '渋谷さんと面談'}))
    c = await b.new_context(service_workers='block', viewport={'width': w, 'height': h}, permissions=list(perm)); await c.route('**/api/**', api); await c.route('**/api/tts*', tts); await c.route('**/api/transcribe*', stt)
    await c.add_init_script(FAKE_AUDIO + "try{ if(!localStorage.getItem('shikomi')){ localStorage.setItem('shikomi','1'); localStorage.setItem('trisight_open_tritime','1');localStorage.setItem('tribanso_yobina', JSON.stringify({ '_': {no:1}, 'id:n1': {no:1}, 'id:k1': {no:1}, 'id:k2': {no:1} }));" + STAFF + HITO[hito] + ("" if koe else "localStorage.setItem('tritime_banso_koe','0');") + "} }catch(_){}")
    pg = await c.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.dismiss()))
    await pg.goto(base() + 'TriTime.html'); await pg.wait_for_timeout(1500)
    if await pg.query_selector('#ogGo'): await pg.click('#ogGo'); await pg.wait_for_timeout(1500)
    for q in ('#lgLater', '#lgOpen'):
        if await pg.query_selector(q) and await pg.is_visible(q): await pg.click(q); break
    await pg.wait_for_selector('#tgNaviGo', timeout=20000); await pg.wait_for_timeout(300)
    await pg.evaluate("document.getElementById('tgNaviGo').click()")
    await pg.wait_for_function("() => /^こちらは、/.test(" + MSG + ")", timeout=15000)
    return b, pg

async def osu(pg, k): await pg.evaluate("k => document.querySelector('#tgBansoNext [data-tta=' + k + ']').click()", k)
async def okuru(pg):
    """「次へ」を押しながら最後まで進め、出た文を集める。光る所が実在するかも見る"""
    L = []
    for _ in range(60):
        t = await pg.evaluate(MSG); L.append(t)
        g = await pg.evaluate("() => { const e = document.querySelector('.tgGlow'); return e ? e.getClientRects().length > 0 : null; }")
        assert g is not False, '光らせている所が画面にありません：' + t
        if not await pg.query_selector('#tgBansoNext [data-tta=tsugi]'): return L
        await osu(pg, 'tsugi'); await pg.wait_for_function("t => " + MSG + " !== t", arg=t, timeout=5000)
    raise AssertionError('案内が終わりません：' + str(L[-3:]))

async def test(p):
    src = open(os.path.join(ROOT, 'TriTime.html'), encoding='utf-8').read(); annai = open(os.path.join(ROOT, 'TriTimeAnnai.js'), encoding='utf-8').read()
    # ② 案内の文の「」の中が、画面の文字にあるか
    G = annai[annai.index('  var G = {'):annai.index('  G.rq = G.req;')]
    tag = re.sub(r'<[^>]+>', '', src).replace('&nbsp;', ' ')
    for n in sorted(set(re.findall(r'「([^」"+]+)」', G))): assert n in tag or n in ('明日10時 会議', '12月20日に毛がにを2杯、楽天カード、30日に届く'), '画面に無い名前を案内しています：「%s」' % n
    for s in re.findall(r'\["#([\w]+)', G): assert 'id="%s"' % s in src or "'%s'" % s in src or s.startswith('tab-'), '案内の指す所が画面にありません：#' + s

    # ⑦ 画面の元に書いてある全部のボタン（データがある時だけ出る物も）に、説明がある
    H = annai[annai.index('  var HYO = ['):annai.index('  /* いま使っている端末で')]
    MADO = {'ogGo', 'ttMouichido', 'tsPortalNo', 'tsPortalGo', 'stLater', 'lgLater', 'lgOpen', 'shPickClose', 'zgSkip', 'zgGo', 'labLockGo', 'pc_load', 'pc_mine', 'pw_mix', 'pw_ai', 'pw_hand', 'pw_no'}   # 画面をふさいで選ばせる窓（ナビは出ない）
    for at in sorted(set(m for m in re.findall(r'<button\b([^>]*)>', src))):
        d = re.search(r'\bid="([\w-]+)"', at); da = re.findall(r'\b(data-[\w-]+)=', at)
        if 'ssClose' in at or 'btn who' in at: continue   # 引き出しの×は1つの説明。使う人を選ぶ窓は、ナビが出る前
        if d and d.group(1) not in MADO and not d.group(1).startswith(('hb_', 'ptr_', "' +")): assert '#' + d.group(1) in H or any('[' + x in H for x in da), 'ボタンの説明がありません：#' + d.group(1)
        elif not d and da and not set(da) & {'data-pg'}: assert any('[' + x in H for x in da), 'ボタンの説明がありません：' + at

    subete = {}
    for hito in ('office', 'kanri', 'shokuin'):
        b, pg = await hiraku(p, hito, h=768 if hito == 'office' else 850)
        try:
            D = await pg.evaluate(DETERU); L = await okuru_tour(pg); t = ' '.join(L)
            for k, n in D['tab']: assert ('「%s」は' % n) in t, '%s：タブ「%s」を紹介していません：%s' % (hito, n, t)
            for k, i, n in D['hiki']: assert ('「%s」は' % n) in t, '%s：引き出し「%s」を紹介していません：%s' % (hito, n, t)
            deteru = [n for _, n in D['tab']] + [n for _, _, n in D['hiki']]
            for n in re.findall(r'「([^」]+)」は、', t): assert n in deteru, '%s：出ていない「%s」を紹介しています' % (hito, n)
            if hito == 'office': assert '訪問' not in t, '経営企画事務職で「訪問」と言っています：' + t
            # ひと回りに続けて、いま開いている画面の案内が出る
            await pg.wait_for_function("() => TriTimeAnnai.narabi(TriTimeAnnai.ima())[0].t === " + MSG, timeout=8000)
            print(hito, 'タブ', deteru)
            gamen = []
            for shurui, k in [('tab', x[0]) for x in D['tab']] + [('hiki', x[1]) for x in D['hiki']]:
                await pg.evaluate("a => { const c = [...document.querySelectorAll('.ssPanel .ssClose')].filter(x => { const r = x.getBoundingClientRect(); return r.width && r.left >= 0 && r.right <= innerWidth; })[0]; if(c) c.click(); (a[0] === 'tab' ? document.querySelector('#tabs button[data-tab=' + a[1] + ']') : document.getElementById(a[1])).click(); }", [shurui, k])
                await pg.wait_for_timeout(1100); m = await pg.evaluate("TriTimeAnnai.ima()"); assert m, '%s：%s の案内がありません' % (hito, k)
                if m in gamen: continue
                gamen.append(m); N = await pg.evaluate("TriTimeAnnai.narabi(TriTimeAnnai.ima()).map(x => x.t)"); assert N, '%s：%s の案内が空です' % (hito, m)
                now = await pg.evaluate(MSG); assert now in N or m in ('watashi', 'plan') and 'もう一度読む' in now, '%s：%s を開いても案内が替わりません：%s' % (hito, m, now)
                if 'もう一度読む' in now: await osu(pg, 'mata'); await pg.wait_for_timeout(300)
                if SHOTS and (hito, m) in (('office', 'josei'), ('kanri', 'pt'), ('kanri', 'ss'), ('office', 'watashi')): os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(700); await pg.screenshot(path=os.path.join(SHOTS, 'annai_%s_%s.png' % (hito, m)))
                S = await okuru(pg); assert S[-1] == N[-1] or len(S) >= len(N) - 1, '%s：%s の案内が途中で終わっています：%s' % (hito, m, S)
                if hito == 'office': assert '訪問' not in ' '.join(S), '経営企画事務職で「訪問」と言っています：' + ' '.join(S)
                assert '試験 太郎' not in ' '.join(S) and '9001' not in ' '.join(S), '利用者さんのお名前か番号を読んでいます'
                subete.setdefault(m, S)
                x = await pg.evaluate(NASHI); assert not x, '%s：%s で、説明の無いボタンがあります：%s' % (hito, m, x)
            assert not pg.errs, '%s：画面の中で誤り：%s' % (hito, pg.errs[0])
            # ③ 2回目は声を出さない
            await pg.evaluate("document.querySelector('.ssPanel .ssClose') && [...document.querySelectorAll('.ssClose')].forEach(x => x.click())"); await pg.wait_for_timeout(1500)
            await pg.evaluate("window.__koe.log = []"); await pg.evaluate("document.querySelector('#tabs button[data-tab=setup]').click()"); await pg.wait_for_timeout(2500)
            assert 'もう一度読む' in await pg.evaluate(MSG) and await pg.evaluate("window.__koe.log.length") == 0, '同じ日の2回目に、また声を出しています：' + str(await pg.evaluate("[window.__koe.log, TriTimeAnnai.ima(), localStorage.getItem('tritime_annai_mita'), " + MSG + "]"))
            await osu(pg, 'mata'); await pg.wait_for_function("() => window.__koe.log.length > 0", timeout=5000)
            # ④ 書き始めたら止まり、「続きを聞く」で続く
            await pg.evaluate("() => { const e = [...document.querySelectorAll('#tab-setup input')].filter(x => x.getClientRects().length && /text|password/.test(x.type))[0] || document.querySelector('#tab-setup input'); e.dispatchEvent(new Event('input', { bubbles: true })); }")
            await pg.wait_for_timeout(300); n = await pg.evaluate("window.__koe.log.length"); mae = await pg.evaluate(MSG); await pg.wait_for_timeout(2500)
            assert await pg.evaluate("window.__koe.now") == 0 and await pg.evaluate("window.__koe.log.length") == n and await pg.evaluate(MSG) == mae, '書いている間に話し続けています'
            await osu(pg, 'tsuzuki'); await pg.wait_for_function("n => window.__koe.log.length > n", arg=n, timeout=5000)
            assert await pg.evaluate("window.__koe.max") == 1, '声が重なっています'
            # ⑦ 帯の「使い方」
            await pg.evaluate("document.getElementById('ttaTsukai').click()"); L = await pg.evaluate("[...document.querySelectorAll('#ttaBox [data-ttn] b')].map(b => b.textContent)")
            assert L and len(L) == await pg.evaluate("TriTimeAnnai.ichiran(1).length"), '使い方の一覧が足りません'
            if SHOTS: await pg.wait_for_timeout(300); await pg.screenshot(path=os.path.join(SHOTS, 'annai_tsukai_%s.png' % hito))
            await pg.evaluate("window.__koe.log = []; [...document.querySelectorAll('#ttaBox [data-ttn]')].filter(b => b.querySelector('b').textContent === '今すぐ共有する')[0].click()"); await pg.wait_for_timeout(900)
            assert '「今すぐ共有する」は、' in await pg.evaluate(MSG) and await pg.evaluate("document.getElementById('dv_now').classList.contains('tgGlow') && document.getElementById('ttaBox').hidden") and '共有する' in ' '.join(await pg.evaluate("window.__koe.log")), '押したボタンの説明が出ないか、光りません'
            if SHOTS and hito == 'office': await pg.wait_for_timeout(600); await pg.screenshot(path=os.path.join(SHOTS, 'annai_oshieru.png'))
            await osu(pg, 'ichiran'); assert await pg.is_visible('#ttaBox'); await pg.keyboard.press('Escape')
            # ⑦ つかさに聞いた時
            await pg.evaluate(KIKU, '予定以外のボタンの使い方は？'); await pg.wait_for_function("() => window.__w", timeout=8000); w = await pg.evaluate("window.__w"); deru = await pg.evaluate("TriTimeAnnai.ichiran(1).concat(TriTimeAnnai.ichiran(2)).map(x => x.n)")
            assert '【いま見えているボタン】' in w and all('「%s」：' % n in w for n in ('名簿・設定', '予定', '今すぐ共有する')), '見えているボタンを渡していません'
            kimari = w[:w.index('【今日】')]; assert '事務局' not in kimari and '使い方】' not in kimari, 'つかさの決まり文が、ほかの人へ回しています：' + kimari
            if hito == 'office':
                x = re.sub(r'「[^\n]*?」：', '：', w)   # ボタンの名前そのもの（「メールの返信から読み込む（事務局）」）は除いて見る
                assert '事務局' not in x and '「使い方」' not in w and '【使い方】' not in w and '管理者に' not in kimari and '管理者か' not in kimari, '出ていない「使い方」か、事務局の案内が入っています：' + str(re.findall('.{0,20}(?:事務局|使い方).{0,20}', w))
                await pg.evaluate("window.__w = null"); await pg.evaluate("document.querySelector('#tgKiku input').value = '助成金のボタンは何？'; document.querySelector('#tgKiku [data-k=send]').click()"); await pg.wait_for_timeout(700)
                t = await pg.evaluate("[...document.querySelectorAll('#tgKikuLog p')].pop().innerText"); assert '「助成金」は、画面の上の' in t and '事務局' not in t and await pg.evaluate("window.__w") is None, '助成金のボタンの答えが違います：' + t
                if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, 'annai_kiku.png'))
            for n in ('仮スケジュール表', '管理者の窓', 'お知らせ', '助成金'):
                if hito == 'shokuin': assert n not in deru and '「%s」：' % n not in w, '職員の端末に出ていない「%s」を渡しています' % n
            await pg.evaluate("document.querySelector('#tgKiku [data-k=x]').click()")
            # ⑤ iPhoneの幅
            await pg.set_viewport_size({'width': 390, 'height': 780}); await pg.wait_for_timeout(600)
            o = await pg.evaluate(OBI); assert o[0] <= .4 and o[1] and o[2], '%s：iPhoneの幅で帯が大きすぎるか、はみ出しています：%s' % (hito, o)
            if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, 'annai_iphone_%s.png' % hito))
            # 声の中身が、いま出ている案内の文と合っている
            assert 'いらない' not in ' '.join(await pg.evaluate("window.__koe.log")), '前の案内の声が残っています'
            await pg.evaluate("document.getElementById('tgBansoEnd').click()"); await pg.wait_for_timeout(300); await pg.evaluate("document.querySelector('#tabs button').click()"); await pg.wait_for_timeout(1500)
            assert not await pg.is_visible('#tgBanso'), '「ナビはいらない」を押したのに、また出ています'
        finally: await b.close()
    print('案内のある画面', {k: len(v) for k, v in subete.items()})
    if SHOTS: open(os.path.join(SHOTS, 'annai.json'), 'w', encoding='utf-8').write(json.dumps(subete, ensure_ascii=False, indent=1))
    await mic(p)

async def okuru_tour(pg):
    """ひと回りだけを集める（終わると、続けて画面の案内に入る）"""
    L = []
    for _ in range(40):
        t = await pg.evaluate(MSG); L.append(t)
        if 'ご紹介は以上です' in t: return L
        await osu(pg, 'tsugi'); await pg.wait_for_function("t => " + MSG + " !== t", arg=t, timeout=5000)
    raise AssertionError('ひと回りが終わりません')

async def mic(p):
    # ⑥ マイクが無い
    b, pg = await hiraku(p, 'office', koe=False)
    try:
        await pg.wait_for_timeout(1500)   # 機器を調べ終わるまで
        assert '見つからないので' in ' '.join(await pg.evaluate("TriTimeAnnai.narabi('watashi').map(x => x.t)")), 'マイクの無い端末で、声の入力だけを勧めています'
        assert await pg.evaluate("navigator.mediaDevices.enumerateDevices().then(l => l.filter(d => d.kind === 'audioinput').length)") == 0
        for n, w in (('NotFoundError', 'この端末にマイクが見つかりません。マイクをつなぐか、文字で書いてください。'), ('NotAllowedError', '許可されていません'), ('NotReadableError', 'ほかのアプリ')):
            await pg.evaluate("n => { navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('', n)); }", n)
            await pg.evaluate("document.getElementById('my_mic').click()"); await pg.wait_for_timeout(500); t = await pg.inner_text('#my_msg'); assert w in t and 'Error' not in t, n + ' の知らせが違います：' + t
            if SHOTS and n == 'NotFoundError': await pg.evaluate("document.getElementById('my_box').scrollIntoView()"); await pg.wait_for_timeout(500); await pg.screenshot(path=os.path.join(SHOTS, 'annai_mic.png'))
            await pg.evaluate("document.querySelector('.tv-dict-btn').click()"); await pg.wait_for_timeout(500); t = await pg.evaluate("document.body.innerText"); assert w in t and 'マイクを使用できません' not in t, n + '：右下のマイクの知らせが違います'
    finally: await b.close()
    # 偽のマイク：右下のマイクで録り、押して止めると、欄に入る
    b, pg = await hiraku(p, 'office', args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'], perm=['microphone'], koe=False)
    try:
        assert '話してください' in ' '.join(await pg.evaluate("TriTimeAnnai.narabi('watashi').map(x => x.t)"))
        await pg.click('#my_text'); await pg.click('.tv-dict-btn'); await pg.wait_for_selector('.tv-dict-btn.listening', timeout=5000); await pg.wait_for_timeout(1500); await pg.click('.tv-dict-btn')
        await pg.wait_for_function("() => /渋谷さんと面談/.test(document.getElementById('my_text').value)", timeout=10000)
        assert not pg.errs, pg.errs[0]
    finally: await b.close()

if __name__ == '__main__':
    sys.exit(run(test, navi=True))
