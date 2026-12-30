# -*- coding: utf-8 -*-
"""ナビゲーターのあずさを、トライタスク・トライフォーム・基本情報シート・受給計画書・トライリワードにも（2026-12-30・宏史さんの指示「シリーズすべてに付ける」）
① 認証コードを確かめる前は、挨拶も声も出ない。確かめた後、その日初めて開いたときだけ挨拶が出る。同じ日の2回目は出ない
② 画面ごとに、次に押す所を光らせて、最初の仕事が終わる所まで段が進む
③ ほかの画面から続きで来たときは、挨拶で手を止めず、下の帯だけを出す。トライリワードへ戻ってきたとき・埋め込みでは何も出ない
④ 会社名・案件の名前・金額は、声にも、あずさに渡す中身にも入らない
⑤ 受給計画書は、印刷に帯・光・余白が出ない。iPhoneの幅で帯がはみ出さない"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO
from test_TriPlan_kessai import PLAN
CO, AN = '試験花子商会株式会社', '試験の案件ひみつ'
NAME = "try{ localStorage.setItem('tribanso_yobina', JSON.stringify({ _: { no: 1 } })); }catch(_){}"
MSG = "document.getElementById('tgBansoMsg').innerText"
BOX = [{"id": "TG-1", "program_name": AN, "company_name": CO, "source_product": "TriGate®", "status": "未着手", "source_text": "試験の要領",
        "required_documents": [{"name": "就業規則"}, {"name": "見たことのない書類"}], "reverse_tasks": [{"action": "要領を読む", "due_text": "早期"}, {"action": "申請書を出す", "due_text": "締切"}]}]

async def shot(pg, f):
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(700); await pg.screenshot(path=os.path.join(SHOTS, f))

async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required']); errs, koe, ai_ans = [], [], []
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
    async def gate(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    async def tts(r):
        t = json.loads(r.request.post_data or '{}').get('text', '') if r.request.method != 'OPTIONS' else ''
        if t: koe.append(t)
        await r.fulfill(status=200, content_type='audio/wav', headers=H, body=t)
    async def ai(r):
        t = json.dumps(ai_ans[0] if ai_ans else {}, ensure_ascii=False)
        await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'content': [{'type': 'text', 'text': t}]}))
    async def ctx(seed=None, w=1200):
        c = await b.new_context(viewport={'width': w, 'height': 850}, service_workers='block', accept_downloads=True)
        await c.route('**/api/*', gate); await c.route('**/api/tts*', tts); await c.route('**/api/anthropic*', ai)
        await c.add_init_script(FAKE_AUDIO + NAME + ''.join("if(!localStorage.getItem(%s)) localStorage.setItem(%s, %s);" % (json.dumps(k), json.dumps(k), json.dumps(json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v)) for k, v in (seed or {}).items()))
        return c
    async def open_(c, name, kara=None, gate_=True):
        pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(name + '：' + str(e))); pg.on('dialog', lambda d: d.accept())
        if kara:   # ほかの画面のリンクから来た形
            await pg.goto(base() + 'version.json'); await pg.goto(base() + name, referer=base() + kara)
        else: await pg.goto(base() + name)
        if gate_ and await pg.evaluate("document.documentElement.className.indexOf('openLocked') >= 0"): await pg.wait_for_selector('#ogGo'); await pg.click('#ogGo')
        return pg
    async def aisatsu(pg, honrai, na):
        await pg.wait_for_selector('#tgNavi', timeout=20000); await pg.wait_for_selector('#tgHjT', timeout=20000)
        await pg.wait_for_function("w => { const m = document.getElementById('tgNaviMsg'); return !m || m.innerText.indexOf(w) >= 0; }", arg=honrai, timeout=25000)
        await pg.wait_for_selector('#tgBanso', state='visible', timeout=20000); assert not await pg.query_selector('#tgNavi')
        t = await pg.evaluate(MSG); assert t.startswith('こちらは、') and na + 'です。ここからは' in t and 'あずさがナビゲートします' in t and '「ナビはいらない」' in t and '参りましょう。' in t, '名乗りが違います：' + t
    async def msg(pg, w):
        try: await pg.wait_for_function("w => document.getElementById('tgBansoMsg').innerText.indexOf(w) >= 0", arg=w, timeout=12000)
        except Exception: raise AssertionError('「%s」の案内が出ません。いまの案内：%s' % (w, await pg.evaluate(MSG)))
    glow = lambda pg: pg.evaluate("(document.querySelector('.tgGlow') || {}).id || (document.querySelector('.tgGlow') || { innerText: '' }).innerText")
    async def tsuzuki(c, name, kara, w):
        pg = await open_(c, name, kara); await pg.wait_for_selector('#tgBanso', state='visible', timeout=15000)
        assert not await pg.query_selector('#tgNavi'), name + '：続きの作業なのに挨拶が出ています'; await msg(pg, w); return pg
    try:
        # ===== トライタスク：① 入口の前は何も出ない → 挨拶 → 案件 → 分解待ち
        c = await ctx({'tritask_inbox': BOX}); pg = await open_(c, 'TriTask.html', gate_=False); await pg.wait_for_selector('#ogGo'); await pg.wait_for_timeout(4000)
        assert not await pg.query_selector('#tgNavi') and not koe, '認証コードを確かめる前に、挨拶か声が出ています'
        await pg.click('#ogGo'); await aisatsu(pg, '今日の作業をご案内したいと思います。', 'トライタスク'); await msg(pg, '今日進める案件を押してください'); await shot(pg, 'series_tritask_1.png')
        assert AN in await glow(pg); await pg.click('#grantList > .gitem .gname'); await msg(pg, '「TriFormで分解する」を押してください'); await pg.close()
        pg = await open_(c, 'TriTask.html'); await pg.wait_for_timeout(5000); assert not await pg.query_selector('#tgNavi') and not await pg.is_visible('#tgBanso'), '同じ日に二度出ています'; await pg.close(); await c.close()
        # 分けた後の案件：トライフォームから続きで来た形。番号を押すと次へ、全部終わると実績の記録
        bx = json.loads(json.dumps(BOX)); bx[0]['triform_applied'] = True; ai_ans[:] = [{"steps": [{"i": 0, "kind": "human", "human": "読む"}, {"i": 1, "kind": "human", "human": "出す"}], "note": ""}]
        c = await ctx({'tritask_inbox': bx}); pg = await tsuzuki(c, 'TriTask.html', 'TriForm.html', '今日進める案件を押してください')
        await pg.click('#grantList > .gitem .gname'); await msg(pg, '光っている番号が、いまの作業です'); await shot(pg, 'series_tritask_2.png')
        for i in range(2): await pg.wait_for_function("i => { const n = document.querySelectorAll('.step .num')[i]; return n && n.classList.contains('tgGlow'); }", arg=i, timeout=8000); await pg.click('.step >> nth=%d >> .num' % i)
        await msg(pg, '「実績として記録する」を押してください'); assert await glow(pg) == 'aSaveBtn'
        # ④ あずさに渡す中身
        await pg.evaluate("""() => { window.__sys = ''; window.TriVoice.listen = function(o){ window.__lis = o; }; window.TriVoice.stopListen = function(){};
          window.TriSecretaries = { SEC: { azusa: { voice: {} } }, ask: function(k, h, o){ window.__sys = k + JSON.stringify(h) + o.extra; return Promise.resolve('番号を押してください。'); } }; }""")
        await pg.click('#tgBansoKao'); await pg.wait_for_selector('#tgKiku'); await pg.fill('#tgKiku input', '終わったらどうしますか'); await pg.click('#tgKiku [data-k="send"]')
        await pg.wait_for_function("() => /番号を押してください/.test(document.getElementById('tgKikuLog').innerText)", timeout=8000); sy = await pg.evaluate('window.__sys')
        assert '【使い方】' in sy and '案件一覧へ戻る' in sy and AN not in sy and CO not in sy, 'あずさに渡す中身が違います'
        await pg.close(); await c.close()
        # ===== トライフォーム
        ai_ans[:] = [{"items": [{"q": "試験の確かめる点1", "basis": "第1条", "found": True}, {"q": "試験の確かめる点2", "basis": "第2条", "found": True}]}]
        c = await ctx({'tritask_inbox': BOX}); pg = await open_(c, 'TriForm.html'); await aisatsu(pg, '案件を工程に分ける順番を、ご案内したいと思います。', 'トライフォーム'); await msg(pg, '工程に分ける案件を押してください'); await shot(pg, 'series_triform_1.png')
        await pg.click('#gList .gname'); await msg(pg, '用意のしかたが、まだ無い書類があります'); await pg.click('#critBtn'); await msg(pg, '確かめる点が出ました'); await shot(pg, 'series_triform_2.png')
        await pg.check('#critBox input >> nth=0'); await msg(pg, '残りの点も'); await pg.check('#critBox input >> nth=1'); await msg(pg, '「足りないまま先へ進みます」に印'); await pg.check('#factOverride'); await pg.wait_for_function("() => document.getElementById('applyBtn').classList.contains('tgGlow')", timeout=6000)
        await pg.click('#applyBtn'); await msg(pg, 'トライタスクへ渡しました。お疲れさまでした'); await pg.close(); await c.close()
        c = await ctx({'tritask_inbox': BOX}); pg = await tsuzuki(c, 'TriForm.html?case=TG-1', 'TriGate.html', '用意のしかたが、まだ無い書類があります'); await pg.close(); await c.close()
        c = await ctx(); pg = await tsuzuki(c, 'TriForm.html', 'TriGate.html', '届いている案件は、まだありません'); await pg.close(); await c.close()
        # ===== 基本情報シート（入力の順番だけ）
        c = await ctx(); pg = await open_(c, 'TriSheet.html'); await aisatsu(pg, '登録の順番をご案内したいと思います。', '基本情報シート'); await msg(pg, '「自社の情報」か'); await shot(pg, 'series_trisheet_1.png')
        await pg.check('input[name=orgRole][value=self]'); await msg(pg, '「ご利用の契約」を選んでください'); await pg.select_option('#plan', 'G'); await msg(pg, '「法人名」から入れてください'); await shot(pg, 'series_trisheet_2.png')
        await pg.fill('#r_法人名 input', CO); await pg.wait_for_timeout(1500); assert '「法人名」から' in await pg.evaluate(MSG), '法人名を打っている途中で案内が変わっています'
        await pg.click('#cnt'); await pg.keyboard.press('Tab'); await pg.evaluate('document.activeElement && document.activeElement.blur()'); await msg(pg, '上から順に入れてください')
        y = await pg.evaluate('window.scrollY'); await pg.wait_for_timeout(1500); assert y == await pg.evaluate('window.scrollY'), '入力中に画面が勝手に動いています'
        await pg.click('#chk'); await msg(pg, '必須の欄が空いています'); await pg.evaluate("document.getElementById('res').textContent = '空欄 3 件：試験'"); await msg(pg, 'まだ空いている欄があります'); await pg.close()
        pg = await c.new_page(); await pg.goto(base() + 'version.json'); await pg.evaluate("localStorage.removeItem('tribanso_trisheet_day')"); await pg.close()
        pg = await tsuzuki(c, 'TriSheet.html?mode=update', 'TriReward.html', '見直しです'); await pg.check('#chgOps input >> nth=0'); await msg(pg, '下に、直す欄が出ました'); await pg.click('#btnOk'); await msg(pg, '見直しが済みました'); await pg.close(); await c.close()
        # ===== 受給計画書：確かめていない端末では出ない → 判断 → 保存 → 印刷
        c = await ctx({'triplan_last': PLAN}); pg = await open_(c, 'TriPlan.html'); await pg.wait_for_timeout(5000); assert not await pg.query_selector('#tgNavi') and not await pg.is_visible('#tgBanso'), '確かめていない端末で出ています'; await pg.close(); await c.close()
        c = await ctx({'triplan_last': PLAN, 'trisight_open_trigate': '1'}); pg = await open_(c, 'TriPlan.html'); await pg.evaluate("window.showDirectoryPicker = undefined; delete window.showDirectoryPicker"); await aisatsu(pg, '計画書の見方をご案内したいと思います。', '受給計画書'); await msg(pg, '制度ごとに、「進める」'); await shot(pg, 'series_triplan_1.png')
        await pg.click('#out .dtb >> nth=1'); await pg.wait_for_timeout(1200); assert not await pg.query_selector('#out .tgGlow'), '簡易詳細を読んでいる間に、画面を動かしています'; await pg.click('#out .dtb.on')
        for v in ('go', 'stop'): await pg.wait_for_selector('#out td.dec button.go.tgGlow', timeout=6000); await pg.evaluate("v => document.querySelector('#out td.dec button.go.tgGlow').parentNode.querySelector('[data-v=\"' + v + '\"]').click()", v)
        await msg(pg, 'すべての制度のご判断が入りました'); await shot(pg, 'series_triplan_2.png')
        await pg.emulate_media(media='print'); assert await pg.evaluate("() => getComputedStyle(document.getElementById('tgBanso')).display === 'none' && getComputedStyle(document.body).paddingBottom === '0px' && [...document.querySelectorAll('.tgArrow')].every(a => getComputedStyle(a).display === 'none')"), '印刷に案内が出ています'
        await pg.emulate_media(media='screen'); await pg.evaluate("document.getElementById('msg').textContent = '試験で保存しました'"); await msg(pg, '「印刷する」を押してください')
        await pg.set_viewport_size({'width': 390, 'height': 780}); await pg.wait_for_timeout(600)
        assert await pg.evaluate("() => [...document.querySelectorAll('#tgBanso, #tgBansoKao, #tgBanso button')].every(e => { const r = e.getBoundingClientRect(); return !r.width || (r.left >= 0 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1); })"), 'iPhoneの幅で帯がはみ出しています'
        await pg.close(); await c.close()
        # ===== トライリワード：ひと回り。中の画面から戻ってきたとき・埋め込みでは出ない
        c = await ctx(); pg = await open_(c, 'TriReward.html'); await aisatsu(pg, '使う順番をご案内したいと思います。', 'トライリワード'); ts = []; await msg(pg, '「はじめに」から')
        for i in range(6):
            await pg.wait_for_timeout(500); ts.append(await pg.evaluate(MSG)); 
            if i == 0: await shot(pg, 'series_trireward_1.png')
            n = await pg.query_selector('#tgBansoNext [data-bs="wnext"]')
            if not n: break
            await n.click()
        t = ' '.join(ts); assert '「はじめに」から' in ts[0] and '「年に1回」' in t and '「高齢版」' in t and '「按分・配分」' in t and 'ご案内は以上です' in ts[-1], 'ひと回りの案内が違います：' + t
        await pg.close(); await c.close()
        c = await ctx(); pg = await open_(c, 'TriReward.html', 'TriReward_youken.html'); await pg.wait_for_timeout(5000); assert not await pg.query_selector('#tgNavi') and not await pg.is_visible('#tgBanso'), '戻ってきたのに案内が出ています'
        await pg.evaluate("() => { document.body.innerHTML = '<iframe src=\"TriReward.html\" style=\"width:900px;height:600px\"></iframe>'; }"); await pg.wait_for_timeout(5000)
        assert not await pg.frames[1].query_selector('#tgNavi') and not await pg.frames[1].is_visible('#tgBanso'), '埋め込みで案内が出ています'
        await pg.close(); await c.close()
        k = ' '.join(koe); assert koe and CO not in k and AN not in k and PLAN['宛先']['会社名'] not in k and PLAN['制度'][0]['名称'] not in k, '声に、会社か案件の名前が入っています'
        assert not errs, '画面の中で誤りが出ました：' + ' ／ '.join(errs)
    finally:
        await b.close()

if __name__ == '__main__':
    sys.exit(run(test, navi=True, tsuzuki=False))
