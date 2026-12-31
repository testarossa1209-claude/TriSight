# -*- coding: utf-8 -*-
"""基本情報シートの職員名簿：入職日・正社員にする予定日・人事の記録（2026-12-31・宏史さんの指示「労働条件通知書のPDF入力欄もつけてください」）
① 期間の計算が、トライタイムの式と同じ日付になる ② 名簿の行に出る・保存される・トライゲイトへ渡す物に混ざらない
③ 人事の記録は鍵がかかり、端末の保存・送る物・控えに平文が無い ④ 書類は、押すまで送らず、押すまで入らない。違う値は上書きしない
⑤ 2台目の端末へ鍵のかかったまま届いて開ける。日付の欄を知らない版から届いても、日付が消えない ⑥ iPhoneの幅で、はみ出さない ⑦ 合言葉を変えても、全員分がなくならない
職員・書類は、すべて架空。"""
import sys, os, re, json, base64
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, ROOT, SHOTS
AI, KANE, MEMO = 'shiken-aikotoba-1', '234567', 'ひみつの覚え書き'
YOMI = {'items': {'join': {'v': '2026-04-01', 'q': '雇入年月日 令和8年4月1日'}, 'emp': {'v': '常勤・正社員以外', 'q': '契約社員'}, 'kubun': {'v': '期間の定めあり', 'q': '期間の定めあり'},
    'from': {'v': '2026-04-01', 'q': '令和8年4月1日〜令和9年3月31日'}, 'to': {'v': '2027-03-31', 'q': '令和8年4月1日〜令和9年3月31日'}, 'hours': {'v': '9:00〜18:00 休憩60分', 'q': '始業9時 終業18時'},
    'week': {'v': '40', 'q': ''}, 'shaho': {'v': '令和8年', 'q': '社会保険 令和8年'}, 'koyo': {'v': '', 'q': ''}, 'close': {'v': '0', 'q': '末日締め'}, 'payM': {'v': '1', 'q': '翌月'}, 'payD': {'v': '25', 'q': '翌月25日払い'},
    'wage': {'from': '', 'kind': '月給', 'base': '210,000', 'teate': '15000', 'uchi': '資格手当15,000円', 'q': '基本給 月額210,000円 1234-5678-9012'}}}
def pdf():
    s = b'BT /F1 18 Tf 40 700 Td (SHIKEN) Tj ET'
    return b'%%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 400 800]/Contents 4 0 R>>endobj\n4 0 obj<</Length %d>>stream\n%s\nendstream endobj\ntrailer<</Root 1 0 R>>' % (len(s), s)
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')
async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox']); H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*'}
    SHELF, okuri, ai_okuri, errs = {}, [], [], []; tokei = [1]
    async def gate(r):   # 中継の代わり。push / pull を本物と同じ決まりでまねる
        if r.request.method == 'OPTIONS': return await r.fulfill(status=200, headers=H)
        j = json.loads(r.request.post_data or '{}'); q = j.get('payload') or {}; okuri.append(r.request.post_data)
        out = {'portal': True, 'ok': True, 'items': [], 'records': []}
        if q.get('op') == 'push':
            for it in q['items']:
                k = it['id']; assert len(k) <= 80 and len(json.dumps(it['data'], ensure_ascii=False)) < 200000
                if k in SHELF and SHELF[k]['upd'] > it['data']['upd']: continue
                tokei[0] += 1; SHELF[k] = dict(it['data'], srv=tokei[0])
            out['now'] = tokei[0]
        if q.get('op') == 'pull': out['now'] = tokei[0]; out['items'] = [{'col': 'sheet', 'id': k, 'data': v} for k, v in SHELF.items() if v['srv'] > (q.get('since') or 0)]
        await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps(out, ensure_ascii=False))
    async def ai(r):
        if r.request.method == 'OPTIONS': return await r.fulfill(status=200, headers=H)
        ai_okuri.append(json.loads(r.request.post_data)); await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'content': [{'type': 'text', 'text': json.dumps(YOMI, ensure_ascii=False)}]}))
    async def hiraku(w=1200, kyoyu=True):
        c = await b.new_context(viewport={'width': w, 'height': 860}, service_workers='block')
        await c.route('**/api/*', gate); await c.route('**/api/anthropic*', ai)
        await c.add_init_script("if(!localStorage.getItem('x')){ localStorage.setItem('x','1'); localStorage.setItem('trisight_access_code','TEST'); localStorage.setItem('tribanso_yobina','{\"_\":{\"no\":1}}'); localStorage.setItem('tribanso_trisheet_day', new Date().toDateString()); localStorage.setItem('trisheet_share','%s'); }" % ('1' if kyoyu else '0'))
        pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: okuri.append(m.text)); pg.tou = []; pg.kotae = True
        async def dlg(d): pg.tou.append(d.message); await (d.accept() if pg.kotae else d.dismiss())
        pg.on('dialog', dlg); await pg.goto(base() + 'TriSheet.html'); await pg.wait_for_timeout(700)
        if await pg.query_selector('#ogGo'): await pg.click('#ogGo'); await pg.wait_for_function("document.documentElement.className.indexOf('openLocked') < 0")
        await pg.wait_for_timeout(700); return c, pg
    async def msg(pg, t): await pg.wait_for_function("t => { const m = document.querySelector('#jinBox .msg'); return m && m.innerText.indexOf(t) >= 0; }", arg=t, timeout=15000)
    c, pg = await hiraku()

    # ① 2026-12-31-05 までのトライタイムの式で出した 2880通りの答えの指紋（sha256）と、同じになるか
    r = await pg.evaluate("""async () => { const Y = TriCareerUp.ymd, L = [], f = o => ['six','st','end6','pay1','pay2','planBy'].map(k => o[k] ? Y(o[k]) : '').concat([o.w1 ? Y(o.w1.from) + Y(o.w1.to) + Y(o.w2.from) + Y(o.w2.to) : '', !!o.mid, !!o.early]).join('|');
      for(const join of ['', '2026-04-01', '2026-08-31', '2027-02-28']) for(const conv of ['', '2026-10-01', '2026-10-16', '2027-01-31', '2028-02-29', '2027-08-31']) for(const close of [0, 10, 15, 20, 25]) for(const payM of [0, 1, 2]) for(const payD of [0, 10, 25, 30]) for(const pay6 of ['', '2027-05-25']) L.push(f(TriCareerUp.calc({ join, conv, pay6 }, { close, payM, payD })));
      return [L.length, [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(L.join('\\n'))))].map(x => x.toString(16).padStart(2, '0')).join('')]; }""")
    assert r == [2880, '5536b4cb54a66ac3e253b7dfdcd7dd35177c2281eed13c533edc240350b5ed52'], '① 前のトライタイムの日付と違います：' + str(r)

    # ② 名簿の行
    await pg.evaluate("document.querySelector('input[name=orgRole][value=self]').click(); const p = document.getElementById('plan'); p.value = 'S'; p.dispatchEvent(new Event('change')); val['法人名'] = '試験の会社'; draw()")
    await pg.click('#roAdd'); await pg.fill('#roTbl [data-rf=name]', '試験 花子'); await pg.fill('#roTbl [data-rf=join]', '2026-04-01')
    assert await pg.inner_text('#roTbl [data-rocu]') == '', '② 予定日の無い人に時期が出ています'
    await pg.fill('#roTbl [data-rf=conv]', '2026-10-01'); s = await pg.inner_text('#roTbl [data-rocu]')
    assert '2026/10/1' in s and '2026/9/30' in s and '締め日と支給日」を入れると' in s, '② ' + s
    for k, v in (('close', '0'), ('payM', '1'), ('payD', '25')): await pg.select_option('#roPay [data-rp=%s]' % k, v)
    s = await pg.inner_text('#roTbl [data-rocu]'); assert '2026/10/1〜2027/3/31' in s and '2027/4/26〜2027/6/25' in s, '② ' + s
    if SHOTS: await (await pg.query_selector('#roTbl')).screenshot(path=os.path.join(SHOTS, 'meibo.png'))
    kaki = await pg.evaluate('currentJSON()'); assert '2026-10-01' not in kaki and '試験 花子' not in kaki and '給与の締め' not in kaki, '② 会社の書き出しに名簿が混ざっています'

    # ③ 合言葉と記録
    await pg.click('[data-rojin]'); assert '二度と開けません' in await pg.inner_text('#jinBox')
    await pg.fill('#jinP1', 'mijikai'); await pg.click('#jinBox .go'); await msg(pg, '8文字以上')
    await pg.fill('#jinP1', AI); await pg.fill('#jinP2', AI + 'x'); await pg.click('#jinBox .go'); await msg(pg, '違っています')
    await pg.fill('#jinP2', AI); await pg.click('#jinBox .go'); await msg(pg, '合言葉を決めました')
    await pg.click('[data-j=wadd]'); await pg.fill('[data-w=from]', '2026-04-01'); await pg.fill('[data-w=base]', KANE); await pg.fill('[data-d=memo]', '番号 １２３４ ５６７８ ９０１２'); await pg.click('[data-j=hozon]'); await msg(pg, 'マイナンバー')
    await pg.fill('[data-d=memo]', MEMO); await pg.click('[data-j=hozon]'); await msg(pg, '鍵をかけて保存しました')
    await pg.click('[data-j=tashika]'); await pg.fill('#jinP3', 'chigau-aikotoba'); await pg.click('[data-j=tashika2]'); await pg.wait_for_function("document.getElementById('jinTm').innerText.indexOf('違います') === 0")
    await pg.fill('#jinP3', AI); await pg.click('[data-j=tashika2]'); await pg.wait_for_function("document.getElementById('jinTm').innerText === '合っています。'")
    await pg.click('[data-j=shimeru]'); await msg(pg, '鍵を閉めました'); assert MEMO not in await pg.content(), '③ 鍵を閉めた後も中身が画面に残っています'
    await pg.fill('#jinP1', 'chigau-aikotoba'); await pg.click('#jinBox .go'); await msg(pg, '合言葉が違います')
    await pg.fill('#jinP1', AI); await pg.click('#jinBox .go'); await pg.wait_for_selector('[data-w=base]'); assert await pg.input_value('[data-w=base]') == KANE and await pg.input_value('[data-d=memo]') == MEMO

    # ④ 書類。選んだだけでは送らない。違う値は「いまのまま」が初め
    await pg.set_input_files('#jinFile', {'name': '架空_通知書.pdf', 'mimeType': 'application/pdf', 'buffer': pdf()}); await pg.wait_for_selector('[data-j=okuru]'); s = await pg.inner_text('#jinYomi')
    assert '外部のAI提供元へ送ります' in s and '残しません' in s and not ai_okuri, '④ 押す前に送っています'
    await pg.click('[data-j=okuru]'); await pg.wait_for_selector('[data-j=ireru]'); x = ai_okuri[0]['messages'][0]['content'][0]; assert x['type'] == 'document' and base64.b64decode(x['source']['data']) == pdf()
    s = await pg.inner_text('#jinYomi'); assert '雇入年月日 令和8年4月1日' in s and '1234-5678' not in s and '読み取れなかった所' in s and '1週間の所定労働時間' in s.split('読み取れなかった所')[1] and '社会保険' in s.split('読み取れなかった所')[1], '④ ' + s
    if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, 'yomitori.png'))
    assert '期間の定めあり' not in str(await pg.evaluate("document.querySelector('[data-d=kubun]').value")), '④ 押す前に入っています'
    await pg.click('[data-j=ireru]'); await msg(pg, '名簿の画面に入れました')
    assert await pg.evaluate("[...document.querySelectorAll('[data-d]')].map(e => e.value).slice(0, 4).join('/')") == '期間の定めあり/2026-04-01/2027-03-31/9:00〜18:00 休憩60分'
    assert await pg.input_value('[data-w=base]') == KANE and await pg.locator('[data-wi]').count() == 1, '④ 違う賃金を、選ばないのに上書きしています'
    assert await pg.evaluate("roList()[0].emp + roList()[0].join") == '常勤・正社員以外2026-04-01'
    await pg.set_input_files('#jinFile', {'name': '写真.png', 'mimeType': 'image/png', 'buffer': PNG}); await pg.click('[data-j=okuru]'); await pg.wait_for_selector('[data-j=ireru]'); assert ai_okuri[1]['messages'][0]['content'][0]['type'] == 'image'
    await pg.click('#jinYomi input[type=radio][value="1"]'); await pg.click('[data-j=ireru]'); await msg(pg, '保存しました'); assert await pg.input_value('[data-w=base]') == '210000' and await pg.input_value('[data-w=uchi]') == '資格手当15,000円'
    await pg.click('[data-j=tojiru]')
    await pg.click('[data-rodel]'); assert '外せません' in pg.tou[-1] and await pg.locator('#roTbl .ro').count() == 1, '記録のある人を外せてしまいます'
    await pg.evaluate("TriSheetSync.syncNow(false)"); await pg.wait_for_timeout(2500)
    ls = await pg.evaluate("JSON.stringify(Object.assign({}, localStorage)) + JSON.stringify(Object.assign({}, sessionStorage))"); al = ls + '\n'.join(okuri) + json.dumps(SHELF, ensure_ascii=False)
    for w in (KANE, '210000', '資格手当', MEMO, AI, 'shiken-aikotoba', '休憩60分'): assert w not in al, '③ 平文が、端末の保存か送る物に混ざっています：' + w
    jin = [k for k in SHELF if k.startswith('jin:')]; assert len(jin) == 1 and [k for k in SHELF if k.startswith('jink:')], '⑤ 記録が共有されていません：' + str(list(SHELF))
    assert 'trisheet_jinji' not in await pg.evaluate("localStorage.getItem('trisight_office_master_v1')")

    # ⑤ 2台目の端末（iPhoneの幅）。鍵のかかったまま届いて、同じ合言葉で開ける
    c2, p2 = await hiraku(390); await p2.evaluate("TriSheetSync.syncNow(false)"); await p2.reload(); await p2.wait_for_timeout(1500); r = await p2.evaluate("[document.querySelector('[data-rojin]').textContent, document.querySelector('[data-rocu]').textContent]"); assert '（あり）' in r[0] and '2027/6/25' in r[1], '⑤ 開いた直後の行：' + str(r); await p2.evaluate("document.getElementById('btnAll').click()"); await p2.wait_for_selector('[data-rojin]'); assert '（あり）' in await p2.inner_text('[data-rojin]')
    await p2.click('[data-rojin]'); assert '二度と開けません' not in await p2.inner_text('#jinBox'); await p2.fill('#jinP1', AI); await p2.click('#jinBox .go'); await p2.wait_for_selector('[data-w=base]'); assert await p2.input_value('[data-w=base]') == '210000'
    haba = "() => { const d = document.getElementById('jinBox'), r = d.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && d.scrollWidth <= d.clientWidth + 1; }"
    assert await p2.evaluate(haba), '⑥ iPhoneの幅で、はみ出しています'
    if SHOTS: await p2.wait_for_timeout(700); await p2.screenshot(path=os.path.join(SHOTS, 'iphone.png'))
    # 日付の欄を知らない古い版が、職種だけ直して送った
    k = [x for x in SHELF if x.startswith('org:')][0]; o = json.loads(json.dumps(SHELF[k])); ro = o['org']['sheet']['val']['職員名簿'][0]; ro.pop('join'); ro.pop('conv'); ro['job'] = '事務局'; o['org']['sheet']['val'].pop('給与の締めと支給')
    o['upd'] += 60000; tokei[0] += 1; o['srv'] = tokei[0]; SHELF[k] = o
    await p2.evaluate("TriSheetSync.syncNow(false)"); r = await p2.evaluate("(() => { const v = loadDoc().orgs[0].sheet.val; return [v['職員名簿'][0], v['給与の締めと支給']]; })()")
    assert r[0]['job'] == '事務局' and r[0]['join'] == '2026-04-01' and r[0]['conv'] == '2026-10-01' and r[1]['payD'] == '25', '⑤ 古い版から届いて、日付が消えました：' + str(r)
    # 人が空にした日付は、写し戻さない
    o = json.loads(json.dumps(SHELF[k])); o['org']['sheet']['val']['職員名簿'][0].update(join='2026-04-01', conv=''); o['upd'] += 60000; tokei[0] += 1; o['srv'] = tokei[0]; SHELF[k] = o
    await p2.evaluate("TriSheetSync.syncNow(false)"); assert await p2.evaluate("loadDoc().orgs[0].sheet.val['職員名簿'][0].conv") == '', '⑤ 消した日付が戻っています'
    # ⑦ 合言葉を変える。別の合言葉の記録・途中で切れた共有・古い鍵のまま届いた記録があっても、新しい合言葉で全部開ける
    NEW = 'atarashii-aikotoba-2'
    await p2.reload(); await p2.wait_for_timeout(1500); await p2.evaluate("document.getElementById('btnAll').click()"); await p2.wait_for_selector('[data-rojin]')
    async def akeru(q, ai, i=0):
        await q.locator('[data-rojin]').nth(i).click()
        if await q.query_selector('#jinP1'): await q.fill('#jinP1', ai); await q.click('#jinBox .go')
    await akeru(p2, AI); await p2.wait_for_selector('[data-w=base]')
    mukashi = json.loads(json.dumps(SHELF))
    async def kaeru(q, a, n, n2=None):
        if not await q.query_selector('#jinP4'): await q.click('[data-j=kaeru]')
        await q.fill('#jinP4', a); await q.fill('#jinP5', n); await q.fill('#jinP6', n2 or n); await q.click('[data-j=kaeru2]')
    async def tm(q, t): await q.wait_for_function("t => { const m = document.getElementById('jinTm'); return m && m.innerText.indexOf(t) >= 0; }", arg=t, timeout=20000)
    await p2.fill('[data-d=memo]', MEMO + '2'); await p2.click('[data-j=kaeru]'); await msg(p2, '先に「保存する」'); await p2.click('[data-j=hozon]'); await msg(p2, '鍵をかけて保存しました')
    await kaeru(p2, AI, 'mijikai'); await tm(p2, '8文字以上'); await kaeru(p2, AI, NEW, NEW + 'x'); await tm(p2, '2つで違っています'); await kaeru(p2, 'chigau-aikotoba', NEW); await tm(p2, 'いまの合言葉が違います')
    assert await p2.evaluate("Object.values(JSON.parse(localStorage.getItem('trisheet_jinji')).orgs)[0].ks") and len([k for k in SHELF if k.startswith('jink:')]) == 1, '⑦ 違う合言葉なのに鍵が増えました'
    if SHOTS: await p2.wait_for_timeout(300); await p2.screenshot(path=os.path.join(SHOTS, 'aikotoba.png'))
    okuri_n = len(okuri); await kaeru(p2, AI, NEW); await msg(p2, '1人分の鍵をかけ直し'); assert '紙に書いて' in await p2.inner_text('#jinBox .msg') and await p2.input_value('[data-w=base]') == '210000' and await p2.input_value('[data-d=memo]') == MEMO + '2'
    await p2.evaluate("TriSheetSync.syncNow(false)"); await p2.wait_for_timeout(2500)
    jun = [q['payload']['items'][0] for q in [json.loads(x) for x in okuri[okuri_n:] if x.startswith('{') and '"push"' in x] if q.get('payload', {}).get('items') and q['payload']['items'][0]['id'].startswith('jin')]
    kata = ['消す' if (x['data']['x'].get('del')) else ('鍵' if x['id'].startswith('jink:') else '記録') for x in jun]; assert kata == ['鍵', '記録', '消す'], '⑦ 送る順が違います：' + str(kata)
    # 1台目（前の鍵の版が残る端末）は、前の合言葉では開けず、新しい合言葉で開ける
    await pg.evaluate("TriSheetSync.syncNow(false)"); await pg.wait_for_timeout(800); await pg.click('[data-rojin]'); await msg(pg, '合言葉が変わりました')
    await pg.fill('#jinP1', AI); await pg.click('#jinBox .go'); await msg(pg, '新しい方を入れてください'); await pg.fill('#jinP1', NEW); await pg.click('#jinBox .go'); await pg.wait_for_selector('[data-w=base]'); assert await pg.input_value('[data-d=memo]') == MEMO + '2'; await pg.click('[data-j=tojiru]')
    # 途中で切れた：新しい鍵だけが届き、記録は前の鍵のまま。新しい合言葉でも、前の合言葉でも開ける
    zenbu = json.loads(json.dumps(SHELF)); atara = [x['id'] for x in jun if x['id'].startswith('jink:') and not x['data']['x'].get('del')][0]
    for ai in (NEW, AI):
        SHELF.clear(); SHELF.update(json.loads(json.dumps(mukashi))); SHELF[atara] = json.loads(json.dumps(zenbu[atara]))
        c3, p3 = await hiraku(); await p3.evaluate("TriSheetSync.syncNow(false)"); await p3.reload(); await p3.wait_for_timeout(1500); await p3.evaluate("document.getElementById('btnAll').click()"); await p3.wait_for_selector('[data-rojin]')
        await akeru(p3, ai); await p3.wait_for_selector('[data-w=base]', timeout=15000); assert await p3.input_value('[data-w=base]') == '210000', '⑦ 途中で切れると開けません：' + ai
        await c3.close()
    # 前の鍵のまま直された新しい記録が、後から届いた：新しい合言葉で開け、中身は新しい方が残る
    SHELF.clear(); SHELF.update(zenbu); rid = [x for x in SHELF if x.startswith('jin:')][0]; m = json.loads(json.dumps(mukashi[rid])); m['x']['upd'] = m['upd'] = zenbu[rid]['x']['upd'] + 5000; tokei[0] += 1; m['srv'] = tokei[0]; SHELF[rid] = m
    c4, p4 = await hiraku(); await p4.evaluate("TriSheetSync.syncNow(false)"); await p4.reload(); await p4.wait_for_timeout(1500); await p4.evaluate("document.getElementById('btnAll').click()"); await p4.wait_for_selector('[data-rojin]')
    await akeru(p4, NEW); await p4.wait_for_selector('[data-w=base]', timeout=15000); assert await p4.input_value('[data-d=memo]') == MEMO, '⑦ 前の鍵で後から届いた記録が開けません'
    r = await p4.evaluate("(() => { const o = Object.values(JSON.parse(localStorage.getItem('trisheet_jinji')).orgs)[0], x = Object.values(o.recs)[0]; return [!o.ks[x.k].del, x.upd]; })()"); assert r == [True, m['upd'] + 1], '⑦ 前の鍵のまま残っています：' + str(r)
    al = await p4.evaluate("JSON.stringify(Object.assign({}, localStorage))") + '\n'.join(okuri) + json.dumps(SHELF, ensure_ascii=False)
    for w in (AI, NEW, 'atarashii-aikotoba', MEMO, '資格手当'): assert w not in al, '⑦ 平文が混ざっています：' + w
    await c4.close(); await pg.evaluate("TriSheetSync.syncNow(false)"); await p2.evaluate("TriSheetSync.syncNow(false)"); await p2.wait_for_timeout(500)
    # 消すと、もう1台からも消える
    await p2.click('[data-j=kesu]'); await msg(p2, '消しました'); await p2.evaluate("TriSheetSync.syncNow(false)"); await pg.evaluate("TriSheetSync.syncNow(false)"); await pg.wait_for_function("document.querySelector('[data-rojin]').innerText === '人事の記録'")
    assert SHELF[jin[0]]['x']['c'] == ''
    assert not errs, '画面の中で誤り ' + ' ／ '.join(errs[:3])
    await b.close()
if __name__ == '__main__': sys.exit(run(test))
