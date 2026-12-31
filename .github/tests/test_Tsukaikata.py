# -*- coding: utf-8 -*-
"""ナビの「❓ 使い方」（2026-12-31・宏史さんの指示「ナビゲーターがちゃんとすべてのボタンについての説明をしないとナビとはいえない」）
① 見えている押せるもの全部に説明があること。無ければ落とす（例外は下の REIGAI だけ）
② 説明にあるのに、画面のどこにも無いボタンを落とす（見えた状態で確かめ、開ききれない状態のものは、画面の作りの中に名前と要素があるかで確かめる）
③ 一覧から押すと、その場所が光り、声と文字で説明する。iPhoneの幅390ではみ出さない
使い方：python3 -B test_Tsukaikata.py [画面の名前 …]（無ければ、表のある画面を全部）"""
import sys, os, re, json, base64
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, ROOT, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO
from test_TriPlan_kessai import PLAN
import test_TriGate_web_shinsei as WS
# 説明を求めないもの（名前と理由）
REIGAI = {
    '#openGate *': '認証コードの入口。確かめるまでナビも出ない',
    '#tgNavi *': 'ご挨拶の画面。出ている間はナビが声で案内している',
    '#kbMapModal': '業界マップの窓の外の暗い所。押すと閉じることは「閉じる」の説明に書いてある',
    '#tgTk *, #tgTkB, .tgTkD': '使い方の一覧そのもの',
}
KIJI = json.dumps([{"id": "TG-1", "program_name": "試験の制度", "company_name": "試験の会社", "source_product": "TriGate®", "status": "未着手", "source_text": "要領", "triform_applied": True,
    "required_documents": [{"name": "就業規則"}, {"name": "見たことのない書類"}], "reverse_tasks": [{"action": "要領を読む", "due_text": "早期"}, {"action": "申請書を出す", "due_text": "締切"}], "deadlines": ["2027-03-31"]},
    {"id": "TG-2", "program_name": "分ける前の制度", "company_name": "試験の会社", "source_product": "TriGate®", "status": "未着手", "source_text": "要領", "required_documents": [], "reverse_tasks": []},
    {"id": "TG-3", "program_name": "終わった制度", "company_name": "試験の会社", "source_product": "TriGate®", "status": "完了", "triform_applied": True, "required_documents": [], "reverse_tasks": []}], ensure_ascii=False)
OSU = "q => { const k = q.split(' =~ '); const e = [...document.querySelectorAll(k[0])].filter(x => x.getClientRects().length && (!k[1] || x.innerText.indexOf(k[1]) >= 0))[0]; if(!e) throw new Error('見つかりません：' + q); e.click(); }"
# 画面ごとの状態：[(状態の名前, [操作…])]。操作は、文字＝押す、JS: で始まるもの＝動かす
GAMEN = {
    'TriTask': ('TriTask.html', {'tritask_inbox': KIJI}, [('開いた所', []), ('分解待ちの案件', ['#grantList .gitem =~ 分ける前']), ('工程', ['#ttPendingBox button', '#grantList .gitem =~ 試験の制度']), ('完走', ['#steps .step:nth-child(1) .num', '#steps .step:nth-child(2) .num']), ('一覧の窓', ['#tsBoard .tsbHit'])]),
    'TriForm': ('TriForm.html', {'tritask_inbox': KIJI}, [('開いた所', []), ('案件', ['#gList > .gitem =~ 試験の制度']), ('確かめる点', ['#critBtn']), ('済んだ工程', ['#tList > button =~ 工程処理情報']), ('完了済み', ['#gList > .gitem =~ 完了済み']), ('渡した後', ['#factOverride', '#applyBtn']), ('型', ['#patternBtn']), ('型を作る', ['#addPatternBtn'])]),
    'TriSheet': ('TriSheet.html', {}, [('開いた所', []), ('契約を選ぶ', ["JS:document.querySelector('input[name=orgRole][value=self]').click(); const p = document.getElementById('plan'); p.value = 'S'; p.dispatchEvent(new Event('change')); document.getElementById('useRew').click()"]), ('見本', ['#smpS']), ('全部開く', ["JS:for(let i = 0; i < 12; i++){ const s = [...document.querySelectorAll('#form [data-sec]')].filter(x => x.innerText.indexOf('▶') >= 0)[0]; if(!s) break; s.click(); }", '#addOfc']), ('兼務', ['#roAdd', '#roTbl summary']),
        ('人事の記録：合言葉', ["JS:(() => { const e = document.querySelector('#roTbl .ro:last-child [data-rf=name]'); e.value = '試験 花子'; e.dispatchEvent(new Event('input', { bubbles: true })); })()", '#roTbl .ro:last-child [data-rojin]']),
        ('人事の記録：中身', ["JS:(() => { document.getElementById('jinP1').value = document.getElementById('jinP2').value = 'shiken-aikotoba'; document.querySelector('#jinBox .go').click(); return new Promise(r => setTimeout(r, 1500)); })()", '#jinBox [data-j=wadd]', '#jinBox [data-j=hozon]', '#jinBox [data-j=tashika]']),
        ('人事の記録：合言葉を変える', ['#jinBox [data-j=kaeru]']),
        ('人事の記録：閉じた後', ['#jinBox [data-j=shimeru]']), ('更新', ['#jinBox [data-j=tojiru]', '#btnUpd'])]),
    'TriPlan': ('TriPlan.html', {'triplan_last': json.dumps(PLAN, ensure_ascii=False), 'trisight_open_trigate': '1'}, [('開いた所', []), ('判断', ['#out td.dec [data-v="go"]', '#out .dtb'])]),
    'TriReward': ('TriReward.html', {}, [('開いた所', [])]),
    'TriGate': ('TriGate.html', {'tritask_inbox': KIJI.replace('試験の会社', WS.COMPANY['会社']['名称']), 'trisight_portal_ok': '1', 'trisight_open_tritask': '1', 'trisight_dig_company': json.dumps(WS.COMPANY, ensure_ascii=False)}, [('開いた所', []), ('目的と探し方', ['#digTeikyou', '#digShinchi', 'input[name=tgSrc][value=both]', 'input[name=tgWho][value=many]']), ('実績を入れる枠', ['#rcAddBtn']), ('獲得スケジュール', ['#tgSchTab']), ('決めた後', ['#tgSch [data-ks="go"]']), ('申請の素', ['#tgSchClose', '#tgMotoTab', '#tgMoto [data-act="sample"]']), ('その他の機能', ['#tgMotoClose', '#tgYzTab']), ('質問の窓', ['#tgYzClose', '#tgAzBtn']), ('いまの状況', ['#tgAzBox .x', '#tsBoard .tsbHd']), ('一覧の窓', ['#tsBoard .tsbHit']), ('制度の詳細', ['body > div:not([id]) button =~ 閉じる', "JS:document.getElementById('digOut').innerHTML = '<table><tbody><tr data-id=\"mlit-webtest\"><td>試験の補助金</td><td></td><td></td><td></td><td><button class=\"rbtn\" data-act=\"detail\">詳細</button></td></tr></tbody></table>'", '#digOut [data-act="detail"]']), ('申請書を作る', ['#digOut .digdetail button =~ どうやって使うか', '#digOut [data-act="appform"]', 'MATSU:#digOut .tsAppGo']), ('Web申請の一覧', ['#digOut .tsAppGo', 'MATSU:#digOut .tsAppWebPrint']), ('申請書をすぐ出す', ['#tgSuguBtn'])]),
    'TriSight': ('TriSight_v5.html', {}, [('はじめの画面', []), ('依頼の窓', ['#tsAskPicks button']), ('起案', ['#tsAskBox .x', '.launch-btn']), ('起案基礎情報', ['#kbToggleBtn']), ('業界マップ', ['.kb-mapbtn =~ 業界マップ']), ('資料と出力', ['#kbMapModal .kb-mapbtn', '#kbToggleBtn', '#kianMado details:not(.mkW) > summary', '#referenceToggleBtn', '[onclick="toggleOptions()"]', "JS:tsHandoff('x','A','N','あずさ','なぎさ'); document.getElementById('sesakuBtn').style.display = ''"]), ('欄の確かめ', ['.tknB']), ('秘書と話す', ['#tkOpen']), ('アゴラ', ['#agEnter']), ('報告と記録', ['#agBar .ag-btn =~ 報告と記録']), ('確認する議題', ['#agTodo'])]),
}
MIRU = """rei => { const T = window.TriTsukai, nai = [], ari = {}, W = innerWidth; const S = 'button,a[href],summary,select,[role=button],[onclick],input[type=file],input[type=checkbox],input[type=radio],input[type=button],input[type=submit]';
  const mie = T.mieru(); mie.forEach(v => ari[v.x.n + '｜' + v.x.doko] = 1);
  const deru = e => { if(!e.getClientRects().length || (e.checkVisibility && !e.checkVisibility()) || getComputedStyle(e).visibility === 'hidden') return false; const r = e.getBoundingClientRect(); let f = e; while(f && f !== document.body && getComputedStyle(f).position !== 'fixed') f = f.parentElement; return !(f && f !== document.body && (r.right <= 1 || r.left >= W - 1)); };
  document.querySelectorAll('body *').forEach(e => { const osu = e.matches(S), yubi = !osu && getComputedStyle(e).cursor === 'pointer' && getComputedStyle(e.parentElement).cursor !== 'pointer' && !e.closest(S.replace(/,select.*/, ''));
    if(!(osu || yubi) || !deru(e) || e.matches(rei)) return;
    const oya = e.closest('label'); if(T.dare(e) || (oya && T.dare(oya)) || (e.tagName === 'LABEL' && e.control && T.dare(e.control))) return;
    if(yubi && [...e.querySelectorAll(S)].some(x => T.dare(x))) return;
    nai.push(e.tagName + '#' + e.id + '.' + e.className + '「' + (e.innerText || e.value || '').trim().slice(0, 30) + '」'); });
  /* 名前が、画面の文字と合っているか */
  const chigau = mie.filter(v => !v.x.kata && !v.x.matome).filter(v => { const t = (v.e.innerText || v.e.value || '').replace(/\\s+/g, ''); return ![v.x.n].concat(v.x.b || []).some(n => t.indexOf(n.replace(/\\s+/g, '')) >= 0); }).map(v => v.x.n + '←→' + v.e.innerText);
  return { nai, ari: Object.keys(ari), chigau }; }"""

async def test(p):
    who = [x for x in sys.argv[1:]] or [k for k in GAMEN if os.path.exists(os.path.join(ROOT, 'TriTsukai_%s.js' % k))]
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required']); dame = []
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
    async def gate(r):
        q = json.loads(r.request.post_data or '{}') if r.request.method != 'OPTIONS' else {}; t = q.get('task'); u = q.get('url', '')
        o = {'portal': True, 'ok': True, 'items': [], 'records': []}
        if t in ('app_plan', 'app_web'): o = dict(WS.META, text=json.dumps(WS.PLAN if t == 'app_plan' else WS.WEB, ensure_ascii=False))
        elif '/api/mlit' in r.request.url: o = {'result': [WS.DETAIL]}
        elif '/api/fetchdoc' in r.request.url: o = {'base64': base64.b64encode(WS.make_pdf() if u.endswith('.pdf') else WS.PAGES[WS.MODE['page']].encode('utf-8')).decode(), 'name': u.split('/')[-1]}
        await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps(o, ensure_ascii=False))
    async def tts(r): await r.fulfill(status=200, content_type='audio/wav', headers=H, body=(json.loads(r.request.post_data or '{}').get('text', '') if r.request.method != 'OPTIONS' else '') + ' ' * 60)
    async def ai(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'content': [{'type': 'text', 'text': json.dumps({'items': [{'q': '確かめる点', 'basis': '第1条', 'found': True}, {'q': '分解ステップ1 は要るか', 'basis': '', 'found': False}], 'steps': [{'i': 0, 'kind': 'human'}, {'i': 1, 'kind': 'human'}], 'note': ''}, ensure_ascii=False)}]}))
    for k in who:
        f, seed, joutai = GAMEN[k]; errs, mita = [], set()
        c = await b.new_context(viewport={'width': 1300, 'height': 900}, service_workers='block')
        await c.route('**/api/*', gate); await c.route('**/api/tts*', tts); await c.route('**/api/anthropic*', ai)
        seed = dict(seed, trisight_access_code='TEST', tribanso_yobina='{"_":{"no":1}}', **{'tribanso_%s_day' % x: '%DAY%' for x in ('tritask', 'triform', 'trisheet', 'triplan', 'trireward')})
        await c.add_init_script(FAKE_AUDIO + "try{ const S = %s; for(const k in S) if(localStorage.getItem(k) === null) localStorage.setItem(k, S[k].replace('%%DAY%%', new Date().toDateString())); }catch(_){} new MutationObserver(() => { const b = document.getElementById('tgNaviNo'); if(b) b.click(); }).observe(document, { childList: true, subtree: true });" % json.dumps(seed, ensure_ascii=False))
        pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
        await pg.goto(base() + f); await pg.wait_for_timeout(1200)
        if await pg.query_selector('#ogGo'): await pg.click('#ogGo')
        await pg.wait_for_selector('#tgTkB:not([hidden])', timeout=20000)   # 案内を切っていても「使い方」だけは開ける
        for na, sousa in joutai:
            for s in sousa:
                if s.startswith('MATSU:'): await pg.wait_for_selector(s[6:], timeout=20000); continue
                await pg.evaluate(s[3:] if s.startswith('JS:') else '([f, q]) => (eval(f))(q)', None if s.startswith('JS:') else [OSU, s]); await pg.wait_for_timeout(500)
            await pg.wait_for_timeout(900)
            r = await pg.evaluate(MIRU, ','.join(REIGAI)); mita |= set(r['ari'])
            dame += ['%s（%s）：説明の無いボタン %s' % (k, na, x) for x in r['nai']] + ['%s（%s）：名前が画面と違う %s' % (k, na, x) for x in r['chigau']]
        # ② 見えなかった説明は、画面の作りの中にあるか
        src = ''.join(open(os.path.join(ROOT, x), encoding='utf-8').read() for x in [f, 'TriVersions.js', 'TriVoiceEngine.js', 'TriBanso.js'] + [y for y in re.findall(r'<script src="([\w.]+\.js)', open(os.path.join(ROOT, f), encoding='utf-8').read()) if not y.startswith(('TriTsukai', 'pdf.', 'FileSaver')) and os.path.exists(os.path.join(ROOT, y))])
        hyou = await pg.evaluate("TriTsukai.hyou().map(x => ({ n: x.n, b: x.b || [], d: x.doko, el: typeof x.el === 'string' ? x.el : '', k: !!(x.kata || x.matome) }))")
        for x in [x for x in hyou if x['n'] + '｜' + x['d'] not in mita]:
            css, _, moji = x['el'].partition(' =~ ')
            for t in re.findall(r'[#.]([A-Za-z][\w-]*)|\[([a-z-]+)', css):
                if (t[0] or t[1]) not in src: dame.append('%s：「%s」の探し方 %s が、画面の作りにありません' % (k, x['n'], t[0] or t[1]))
            if not x['k'] and not any(w in src for w in (moji.split('|') if moji else [x['n']] + x['b'])): dame.append('%s：「%s」という名前が、画面の作りにありません' % (k, x['n']))
        print('%s：説明 %d件（画面で見えたもの %d件）' % (k, len(hyou), len(mita)))
        # ③ iPhoneの幅で、一覧から押すと光って話す
        await pg.close(); pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept()); await pg.set_viewport_size({'width': 390, 'height': 800})
        await pg.goto(base() + f); await pg.wait_for_timeout(1000)
        if await pg.query_selector('#ogGo'): await pg.click('#ogGo')
        await pg.wait_for_selector('#tgTkB:not([hidden])', timeout=20000); await pg.click('#tgTkB'); await pg.wait_for_selector('#tgTk .ls button')
        haba = "() => { const r = document.getElementById('tgTk').getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight + 1; }"
        assert await pg.evaluate(haba), k + '：iPhoneの幅で、一覧がはみ出しています'
        if SHOTS and k in ('TriSight', 'TriGate'): await pg.screenshot(path=os.path.join(SHOTS, 'tsukai_%s_1.png' % k))
        n = await pg.evaluate("() => { const v = TriTsukai.mieru().findIndex(v => !v.e.closest('#tgBanso')); window.__v = TriTsukai.mieru()[v].e; return v; }")
        await pg.evaluate("window.__koe.log.length = 0"); await pg.click('#tgTk .ls [data-tk="%d"]' % n); await pg.wait_for_timeout(1800)
        r = await pg.evaluate("() => { const e = window.__v, q = e.getBoundingClientRect(), t = document.getElementById('tgTk').getBoundingClientRect(); return { hikaru: e.classList.contains('tgGlow'), kasanari: q.left < t.right && q.right > t.left && q.top < t.bottom && q.bottom > t.top, bun: document.querySelector('#tgTk .tx').innerText, koe: window.__koe.log.map(x => x.t || x).join(''), max: window.__koe.max }; }")
        assert r['hikaru'] and not r['kasanari'], k + '：押した場所が光らないか、説明の窓に隠れています：' + str(r)
        assert len(r['bun']) > 15 and 'にあります' in str(r['koe']), k + '：説明を話していません：' + str(r)
        assert await pg.evaluate(haba), k + '：iPhoneの幅で、説明がはみ出しています'
        if SHOTS and k in ('TriSight', 'TriGate'): await pg.screenshot(path=os.path.join(SHOTS, 'tsukai_%s_2.png' % k))
        await pg.click('#tgTk [data-tk="x"]'); assert not await pg.query_selector('.tgGlow'), k + '：閉じた後も光が残っています'
        if errs: dame.append(k + '：画面の中で誤り ' + ' ／ '.join(errs[:3]))
        await c.close()
    await b.close()
    assert not dame, '\n  ' + '\n  '.join(dame)
if __name__ == '__main__': sys.exit(run(test, navi=True))
