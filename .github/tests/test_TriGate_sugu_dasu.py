# -*- coding: utf-8 -*-
"""「申請書をすぐ出す」と「返還防止」（2026-12-30-02・TriGateSugu.js）の試験
① 押すと、いつもの画面のボタンが見えなくなり、会社を選ぶ画面から始まる（前の会社を選んだことにしない）。「いつもの画面に戻る」で戻る
② 制度は、事業に合うものだけが並ぶ。一覧が無い会社では「取れる制度を探す」から始まる
③ 制度の説明 → 3つの質問 → 食い違いと正しい中身・費用の重なりの知らせ。予定が「まだ」なら準備の案内（止めない）
④ 印を付けるまで印刷できない。印刷物に申請書と「電話調査の備え」が入る。答え・印・日時がカードに残る
⑤ 電話の練習で3つ答えられると「電話に答えられる」になる
⑥ 声に会社の名前が出ない。iPhoneの幅でもはみ出さない"""
import sys, os, json, base64
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO
from test_TriGate_appform import COMPANY, DETAIL, PAGE, PLAN, META, make_docx
CO = json.loads(json.dumps(COMPANY)); CO['会社']['名称'] = CO['会社']['法人名_正式名称'] = N = '青空試験交通株式会社'
CO2 = json.loads(json.dumps(CO)); CO2['会社']['名称'] = N2 = '緑川試験運送株式会社'
D = dict(DETAIL, title='試験の補助金')
D2 = dict(DETAIL, id='mlit-mae', title='前に出した補助金')
ROWS = [dict(D), {"id": "mlit-x", "title": "別の業種の補助金", "__offBiz": "事業外の可能性（申請できるのは貸切バスの事業者）"}]
SV = lambda n: {"company": n, "keyword": "", "status": "", "savedAt": "2026-12-29T01:00:00Z", "rows": ROWS}
MAE = {"id": "cm", "src_id": "mlit-mae", "program_name": "前に出した補助金", "company_name": N, "auth_code": "TEST",
       "tg_sugu": {"kaisha": N, "seido": "前に出した補助金", "dashita": "2026-12-01T01:00:00Z", "kotae": ["車を買う", "4月に車を1台"], "toi": []}}
ASK = []; MODE = {"yotei": "ある", "ten": "できた"}

def azusa(sys_, user):
    ASK.append(user)
    if '"取った後"' in sys_: return {"目的": "移動に困る方の足を確保するためのお金です", "使い道": "配車システムの導入費に使えます", "取った後": "使った費用の証拠を付けて実績報告を出します"}
    if '"重なり"' in sys_: return {"食い違い": [{"問": 3, "どこ": "報告は要らないと答えています", "正しい中身": "事業が終わったら実績報告を出します", "出所": "要領"}], "予定": MODE["yotei"], "準備": ["見積書を2社から取る"], "重なり": [{"制度": "前に出した補助金", "わけ": "同じ車の費用。事務局に確かめてください"}]}
    if '"聞かれそうなこと"' in sys_: return {"食い違い": [], "聞かれそうなこと": [{"問": "見積書は何社から取りましたか", "中身": "2社です"}]}
    return {"結果": [{"判定": "できた"}, {"判定": "できた"}, {"判定": MODE["ten"], "ひとこと": "申請額を先に言いましょう"}]}

async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required']); errs = []; docx = make_docx()
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
    def js(f):
        async def h(r):
            q = {}
            try: q = json.loads(r.request.post_data or '{}')
            except Exception: pass
            await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps(f(q), ensure_ascii=False))
        return h
    def gate(q):
        m = META
        if q.get('task') == 'app_plan': return dict(m, text=json.dumps(PLAN, ensure_ascii=False))
        if q.get('task') == 'app_fill': return dict(m, text=json.dumps({"fill": {f['id']: '1,000,000円' for f in q['payload']['fields'] if '補助金の額' in f['label']}, "human": ["見積書の番号"]}, ensure_ascii=False))
        return {'portal': True, 'ok': True, 'items': [], 'records': []}
    def doc(q):
        u = q.get('url', ''); d = PAGE.encode() if u.endswith('page.html') else docx if u.endswith('youshiki1.docx') else b''
        return {'base64': base64.b64encode(d).decode(), 'name': u.split('/')[-1]}
    def ai(q):
        m = q.get('messages', [])   # 2026-12-30-10：トライゲイトの担当はなぎさ（クロード＝anthropic の口）
        return {'content': [{'type': 'text', 'text': json.dumps(azusa(q.get('system', ''), m[-1]['content']), ensure_ascii=False)}]} if m else {}
    async def tts(r):
        q = json.loads(r.request.post_data or '{}') if r.request.method != 'OPTIONS' else {}
        await r.fulfill(status=200, content_type='audio/wav', headers=H, body=q.get('text', ''))
    LS = {'trisight_dig_company_lib': {N: CO, N2: CO2}, 'trisight_dig_company': CO, 'trisight_dig_saved': SV(N), 'tritask_inbox': [MAE]}
    seed = "window.print=()=>{window.__p=(window.__p||0)+1;};if(!localStorage.getItem('__s')){localStorage.setItem('__s','1');" + "".join("localStorage.setItem(%s,%s);" % (json.dumps(k), json.dumps(json.dumps(v, ensure_ascii=False))) for k, v in LS.items()) + "}"
    async def page(w, h):
        c = await b.new_context(viewport={'width': w, 'height': h}, service_workers='block')
        for u, f in [('gate', gate), ('mlit', lambda q: {'result': [D]}), ('fetchdoc', doc), ('anthropic', ai)]: await c.route('**/api/%s*' % u, js(f))
        await c.route('**/api/tts*', tts); await c.add_init_script(FAKE_AUDIO + seed)
        pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
        await pg.goto(base() + 'TriGate.html'); await pg.wait_for_timeout(1000)
        if await pg.query_selector('#ogGo'): await pg.click('#ogGo')
        await pg.wait_for_function("() => document.getElementById('digBtn') && !document.getElementById('digBtn').disabled", timeout=30000)
        return pg
    async def shot(pg, f):
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(500); await pg.screenshot(path=os.path.join(SHOTS, f))
    async def h2(pg, w): await pg.wait_for_function("w => { const h = document.querySelector('#tgSugu h2'); return h && h.innerText.indexOf(w) >= 0; }", arg=w, timeout=30000)
    async def fit(pg, w):
        x = await pg.evaluate("() => { const r = document.getElementById('tgSugu'); return [r.scrollWidth, r.clientWidth]; }"); assert x[0] <= x[1], w + '：横にはみ出しています' + str(x)
    async def kotae(pg, l):
        for i, t in enumerate(l):
            await pg.wait_for_function("i => document.querySelector('#tgSugu h2').innerText.indexOf('（' + i + '／3）') >= 0", arg=i + 1, timeout=8000)
            if t: await pg.fill('#tgSugu textarea.kotae', t); await pg.click('#tgSugu [data-g="next"]')
            else: await pg.click('#tgSugu [data-g="wakaran"]')
    S = '#tgSugu '
    try:
        pg = await page(1300, 900)
        if SHOTS: await shot(pg, 'sugu_0_iriguchi.png')
        # ①
        await pg.click('#tgSuguBtn'); await h2(pg, 'どの会社')
        assert not await pg.is_visible('#digBtn') and not await pg.is_visible('#tgAzBtn') and await pg.is_visible('#tgBanso'), 'いつもの画面のボタンが残っているか、あずさの帯が出ていません'
        assert await pg.evaluate("window.tsCompanyName()") == '', '前の会社を選んだことになっています'
        await pg.click(S + '.top [data-g="close"]'); assert await pg.is_visible('#digBtn') and not await pg.is_visible('#tgSugu'), 'いつもの画面に戻れません'
        await pg.click('#tgSuguBtn'); t = await pg.inner_text('#tgSugu'); assert N not in t and N2 not in t, '開いただけで、登録した会社の名前が並んでいます'
        await pg.fill('#tgsCo', '株式会社'); assert not await pg.query_selector(S + '[data-g="co"]'), '「株式会社」だけで、全部の会社が出ています'
        await pg.fill('#tgsCo', '緑川'); t = await pg.inner_text('#tgSugu'); assert N2 in t and N not in t, '名前の一部で、合う会社だけが出ていません'; await shot(pg, 'sugu_1_kaisha.png')
        # ② 一覧の無い会社：探すところから
        await pg.click(S + '[data-g="co"] >> text=' + N2); await h2(pg, '取れる制度を探します')
        await pg.evaluate("""sv => document.getElementById('digBtn').addEventListener('click', function(ev){ ev.stopImmediatePropagation(); const b = this; b.disabled = true; document.getElementById('digStatus').textContent = '探しています（試験）';
          setTimeout(() => { localStorage.setItem('trisight_dig_saved', JSON.stringify(sv)); window.tsDigRestore(); b.disabled = false; }, 1500); }, true)""", SV(N2))
        await pg.click(S + '[data-g="dig"]'); await h2(pg, '探しています'); await h2(pg, 'どの制度')
        assert await pg.locator(S + '[data-g="sd"]').count() == 1 and '別の業種' not in await pg.inner_text('#tgSugu'), '事業に合わない制度が出ています'
        # ③ 予定がまだのとき：断らずに準備の案内
        MODE['yotei'] = 'まだ'
        await pg.click(S + '[data-g="sd"]'); await h2(pg, 'どんなお金'); assert '配車システムの導入費' in await pg.inner_text('#tgSugu'); await shot(pg, 'sugu_2_setsumei.png')
        await pg.click(S + '[data-g="toi"]'); await shot(pg, 'sugu_3_shitsumon.png'); await kotae(pg, ['お客様のため', 'まだ決めていません', ''])
        await h2(pg, '準備から'); t = await pg.inner_text('#tgSugu'); assert '見積書を2社' in t and '申請書を先に作る' in t, '準備の案内か、先に進む道がありません'
        await pg.click(S + '.bd [data-g="close"]')
        # ③④ もう1社：食い違い・重なり・印刷
        MODE['yotei'] = 'ある'
        await pg.evaluate("sv => localStorage.setItem('trisight_dig_saved', JSON.stringify(sv))", SV(N))
        await pg.click('#tgSuguBtn'); await pg.fill('#tgsCo', '青空'); await pg.click(S + '[data-g="co"] >> text=' + N); await h2(pg, 'どの制度')
        t = await pg.inner_text('#tgsDashita'); assert '電話に、まだ' in t and '前に出した補助金' in t, '出した制度の一覧がありません：' + t
        await pg.click(S + '[data-g="sd"]'); await h2(pg, 'どんなお金'); await pg.click(S + '[data-g="toi"]'); await kotae(pg, ['お客様を待たせないため', '来年4月に配車システムを買う', '報告は要らない'])
        await h2(pg, 'あと少し'); t = await pg.inner_text('#tgSugu'); assert '実績報告を出します' in t and '費用が重なるかもしれません' in t, '食い違いか重なりの知らせがありません：' + t; await shot(pg, 'sugu_4_kekka.png')
        assert '前に出した補助金' in ASK[-1], '前に出した制度を、あずさに渡していません'
        await pg.click(S + '[data-g="app"]'); await h2(pg, '計画と金額'); await shot(pg, 'sugu_5_keikaku.png'); await pg.click(S + '.tsAppGo')
        await h2(pg, 'この1枚で'); t = await pg.inner_text('#tgsHyo'); assert '2,000,000円' in t and '1,000,000円' in t and '配車システムを導入し' in t, '確かめる1枚の中身が違います：' + t
        assert not await pg.evaluate("window.__p || 0") and await pg.is_disabled(S + '[data-g="print"]'), '確かめる前に印刷しています'
        await pg.check('#tgsKaku'); await shot(pg, 'sugu_6_kakunin.png'); await pg.click(S + '[data-g="print"]'); await h2(pg, 'あとは出すだけ')
        assert await pg.evaluate("window.__p") == 1, '印刷されていません'
        a = await pg.evaluate("document.getElementById('tgAppPrintArea').textContent"); assert '申請書一式の確認表' in a and '電話調査の備え' in a and '来年4月に配車システム' in a and '見積書は何社' in a, '印刷物の中身が足りません'
        d = await pg.evaluate("document.querySelector('#tgAppPrintArea .tgden').textContent"); assert '報告は要らない' not in d and '実績報告を出します' in d, '電話のそばに置く紙に、間違えた答えが載っています'
        hh = await pg.evaluate("() => { const x = document.querySelector('#tgAppPrintArea .tgden'); const d = document.createElement('div'); d.style.cssText = 'position:absolute;left:0;top:0;width:703px'; d.innerHTML = x.innerHTML; document.body.appendChild(d); document.getElementById('tgAppPrintArea').style.display = 'block'; const h = x.getBoundingClientRect().height; document.getElementById('tgAppPrintArea').style.display = ''; d.remove(); return h; }")
        assert hh < 1032 * 0.7, '「電話調査の備え」の下に余白が残っていません：' + str(hh)
        c = await pg.evaluate("() => JSON.parse(localStorage.getItem('tritask_inbox')).filter(x => x.src_id === 'mlit-apptest' && x.tg_sugu && x.tg_sugu.dashita)[0]")
        assert c and c['tg_sugu']['kaisha'] == N and len(c['tg_sugu']['kotae']) == 3 and c['tg_sugu']['kakunin_at'] and c['tg_sugu']['shinseisho']['shinsei'] == '1,000,000円', 'カードに記録がありません'
        if SHOTS:
            await pg.emulate_media(media='print'); await pg.evaluate("document.body.classList.add('tgAppPrinting')"); await (await pg.query_selector('#tgAppPrintArea .tgden')).screenshot(path=os.path.join(SHOTS, 'sugu_7_sonae.png')); await pg.evaluate("document.body.classList.remove('tgAppPrinting')"); await pg.emulate_media(media='screen')
        # ⑤
        MODE['ten'] = 'まだ'; await pg.click(S + '[data-g="renshu"]'); await pg.click(S + '[data-g="denwa"]'); await kotae(pg, ['a', 'b', 'c']); await h2(pg, 'もう一度')
        MODE['ten'] = 'できた'; await pg.click(S + '.go[data-g="renshu"]'); await pg.click(S + '[data-g="denwa"]'); await kotae(pg, ['a', 'b', 'c']); await h2(pg, '電話に答えられます')
        await pg.click(S + '.go[data-g="seido"]'); await h2(pg, 'どの制度'); t = await pg.inner_text('#tgsDashita'); assert '電話に答えられる' in t, '印が付いていません：' + t
        await pg.evaluate("document.getElementById('tgsDashita').scrollIntoView()"); await shot(pg, 'sugu_8_ichiran.png')
        v = ' '.join(await pg.evaluate("window.__koe.log")); assert N not in v and N2 not in v, '声に会社の名前が出ています'
        assert await pg.evaluate("window.__koe.max") == 1, '声が重なっています'
        await pg.context.close()
        # ⑥
        pg = await page(390, 800); await pg.click('#tgSuguBtn'); await fit(pg, '会社'); await pg.click(S + '[data-g="coall"]'); await pg.click(S + '[data-g="co"] >> text=' + N); await h2(pg, 'どの制度'); await fit(pg, '制度')
        await pg.click(S + '[data-g="sd"]'); await h2(pg, 'どんなお金'); await fit(pg, '説明'); await pg.click(S + '[data-g="toi"]'); await fit(pg, '質問'); await shot(pg, 'sugu_9_iphone.png'); await pg.context.close()
        assert not errs, '画面の中で誤りが出ました：' + errs[0]
    finally:
        await b.close()

if __name__ == '__main__':
    sys.exit(run(test, tsuzuki=False))
