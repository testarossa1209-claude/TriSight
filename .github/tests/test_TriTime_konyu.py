# -*- coding: utf-8 -*-
"""購入の記録（2026-12-31・宏史さんの指示 12:07）の試験。買い物・店・番号は全部架空
① 野木画面だけに「購入の記録」が出る。職員の画面には出ない
② 話した（書いた）言葉が欄に分かれ、押すまで残らない。言わなかった欄は空で、表に「不明」と出る。続けて話すと、言った欄だけが替わる
③ カードの番号のような並びは、送らない・残さない。電話番号と普通の注文番号は止めない
④ 届く予定の日を過ぎた物は一番上に赤で出る。届く予定は、予定表に📦だけで出て、届いた印で消える
⑤ 絞り込み・合計・直す・消す・CSV。書類は、押すまで送らず、押すまで入らない
⑥ 外へ出す物に買い物が入らない。出ている全部のボタンに説明がある。iPhoneの幅ではみ出さない
⑦ 野木画面のボタンの並びの「版の一覧」で、全システムの版の表が出て、閉じられる。職員の画面には出ない（17:56 の指摘）"""
import sys, os, json, datetime
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, SHOTS
from test_TriTime_kaisha import hiraku, hai, MGMT, T, d
KO = "(" + MGMT % 'own:konyu' + ".items || [])"

async def test(p):
    s, pg = await hiraku(p, False)
    assert not await pg.is_visible('#koTab') and not await pg.is_visible('#koPanel') and '購入の記録' not in await pg.evaluate("document.body.innerText"), '職員の画面に購入の記録が出ています'
    assert not await pg.query_selector('#ng_ver'), '職員の画面に、野木画面の版のボタンが出ています'
    await s.close()

    s, pg = await hiraku(p, True); await hai(pg)
    okuri, kotae = [], {}
    async def ai(r):
        if r.request.method != 'OPTIONS': okuri.append(json.loads(r.request.post_data))
        await r.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*'}, body=json.dumps({'content': [{'type': 'text', 'text': json.dumps(kotae)}]}))
    await pg.context.route('**/api/anthropic*', ai)
    async def hanasu(t, k):
        kotae.clear(); kotae.update(k); await pg.fill('#ko_text', t); await pg.click('#ko_wake'); await pg.wait_for_timeout(500)
    r = await pg.evaluate("[...document.querySelectorAll('.sideTabs .ssTab')].filter(e => e.offsetParent).map(e => e.getBoundingClientRect()).map(q => [q.top, q.bottom])")
    assert max(x[1] for x in r) <= 900 and all(r[i][1] <= r[i + 1][0] + 1 for i in range(len(r) - 1)), 'つまみが重なるか、はみ出しています：' + str(r)
    # ⑦ 版の一覧
    moto = await pg.evaluate("document.querySelector('#tabs button.on').dataset.tab"); await pg.evaluate("document.querySelector('#tabs [data-tab=nogi]').click()"); await pg.wait_for_timeout(400); await pg.click('#ng_ver'); await pg.wait_for_timeout(900)
    t = await pg.inner_text('#tvPop'); vj = json.load(open(os.path.join(os.path.dirname(__file__), '..', '..', 'version.json'), encoding='utf-8')); assert 'トライゲイト' in t and '基本情報シート' in t and vj['tritime'] in t, '版の表が出ません：' + t[:200]
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'nogi_ver_hyou.png'))
    await pg.click('#tvClose'); await pg.wait_for_timeout(200); assert not await pg.is_visible('#tvPop')
    if SHOTS: await pg.evaluate("scrollTo(0,0)"); await pg.wait_for_timeout(500); await pg.screenshot(path=os.path.join(SHOTS, 'nogi_ver.png'))
    await pg.evaluate("t => document.querySelector('#tabs [data-tab=' + t + ']').click()", moto); await pg.wait_for_timeout(300)
    await pg.click('#koTab'); await pg.wait_for_timeout(400)
    # ② 言葉 → 欄 → 残す
    await hanasu('見本商店で毛がにを2杯、1万2千円、楽天カード、届くのは%s' % d(3), {'name': '毛がに', 'qty': '2杯', 'price': '12,000', 'shop': '見本商店', 'pay': '楽天カード', 'due': d(3), 'pt': 'abc', 'rc': '要るかも'})
    assert await pg.evaluate(KO + ".length") == 0, '押す前に残っています'
    v = lambda k: pg.input_value('#ko_' + k)
    assert [await v(k) for k in ('name', 'price', 'pay', 'due', 'pt', 'rc', 'day')] == ['毛がに', '12000', '楽天カード', d(3), '', '', ''], '欄の分け方が違います'
    await hanasu('金額は1万5千円', {'price': '15000', 'due': d(9)})
    assert [await v('price'), await v('due'), await v('name')] == ['15000', d(3), '毛がに'] and '12000 → 15000' in await pg.inner_text('#ko_msg'), '言った欄だけが替わりません'
    await pg.click('#ko_save'); await pg.wait_for_timeout(300)
    x = (await pg.evaluate(KO))[0]; assert x['price'] == '15000' and x['day'] == '', str(x)
    t = await pg.inner_text('#ko_hyou'); assert '毛がに' in t and '15,000円' in t and '不明' in t and '請求はまだ確かめていません' in t, '表：' + t
    # 話す：右下のマイクの言葉も、開いている間は欄へ
    kotae.clear(); kotae.update({'name': '架空の箱'}); m = await pg.evaluate("window.ttKoe('架空の箱を買った')"); await pg.wait_for_timeout(500); assert '購入の記録' in m and await v('name') == '架空の箱', '右下のマイクの言葉が欄に入りません'
    await pg.click('#ko_cancel')
    # ③ 番号
    n = len(okuri); await hanasu('カードは4111 1111 1111 1111で払った', {}); assert len(okuri) == n and 'カードの番号' in await pg.inner_text('#ko_msg'), 'カードの番号のまま送っています'
    await pg.click('#ko_te'); await pg.fill('#ko_name', '架空の茶葉')
    for w in ('4111111111111111', '４１１１-１１１１-１１１１-１１１１', '3782 822463 10005'):
        await pg.fill('#ko_memo', w); await pg.click('#ko_save'); await pg.wait_for_timeout(150); assert await pg.evaluate(KO + ".length") == 1 and 'メモ' in await pg.inner_text('#ko_msg'), 'カードの番号が残ります：' + w
    await pg.fill('#ko_memo', ''); await pg.fill('#ko_tel', '03-0000-0000'); await pg.fill('#ko_no', '250-1234567-1234567'); await pg.fill('#ko_url', 'shop.example.com')
    await pg.fill('#ko_day', d(-10)); await pg.fill('#ko_price', '3000'); await pg.select_option('#ko_pay', '現金'); await pg.select_option('#ko_rc', '要る・まだ'); await pg.select_option('#ko_ku', 'ノア'); await pg.fill('#ko_due', d(-2))
    await pg.click('#ko_save'); await pg.wait_for_timeout(300); assert await pg.evaluate(KO + ".length") == 2, '残せません：' + await pg.inner_text('#ko_msg')
    # ④ 過ぎた物・📦
    g = await pg.inner_text('#koSugi'); assert '届く予定の日を過ぎています（1件）' in g and '架空の茶葉' in g and '03-0000-0000' in g and '毛がに' not in g, '過ぎた物：' + g
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'konyu.png'))
    # ⑤ 絞り込み・合計・CSV
    for k, w in (('rc', '架空の茶葉'), ('bill', '毛がに')):
        await pg.select_option('#ko_shibo', k); await pg.wait_for_timeout(150); t = await pg.inner_text('#ko_hyou'); assert w in t and ('毛がに' in t) != ('架空の茶葉' in t), '絞り込み%s：%s' % (k, t)
    await pg.select_option('#ko_shibo', ''); await pg.click('#ko_goukei > summary'); t = await pg.inner_text('#ko_kei'); assert '15,000円' in t and '3,000円' in t and '楽天カード' in t and 'ノア' in t and '不明' in t, '合計：' + t
    async with pg.expect_download() as dl: await pg.click('#ko_csv')
    c = open(await (await dl.value).path(), encoding='utf-8-sig').read(); assert '買った日' in c.split('\n')[0] and '毛がに' in c and '250-1234567-1234567' in c, 'CSV：' + c
    # 書類
    n = len(okuri); kotae.clear(); kotae.update({'name': {'v': '架空の急須', 'q': '急須 1点'}, 'price': {'v': '4800', 'q': '合計 4,800円'}, 'shop': {'v': '見本陶器', 'q': ''}, 'no': {'v': '4111 1111 1111 1111', 'q': 'カード'}})
    await pg.set_input_files('#ko_file', {'name': 'mihon.pdf', 'mimeType': 'application/pdf', 'buffer': b'%PDF-1.4 mihon'}); await pg.wait_for_timeout(200)
    assert len(okuri) == n and '外部のAI' in await pg.inner_text('#ko_yomi'), '選んだだけで送っているか、断りがありません'
    await pg.click('#ko_okuru'); await pg.wait_for_timeout(600); t = await pg.inner_text('#ko_yomi')
    assert okuri[-1]['messages'][0]['content'][0]['type'] == 'document' and '架空の急須' in t and '4,800円' in t and '見本陶器' not in t and '4111' not in t and await pg.evaluate(KO + ".length") == 2, '読み取り：' + t
    await pg.click('#ko_ireru'); await pg.wait_for_timeout(200); assert await v('name') == '架空の急須' and await pg.evaluate(KO + ".length") == 2; await pg.click('#ko_cancel')
    assert 'mihon' not in await pg.evaluate("JSON.stringify(localStorage)"), '書類が端末に残っています'
    # 控えのファイルに入らない
    async with pg.expect_download() as dl: await pg.evaluate("document.getElementById('bk_out').click()")
    c = open(await (await dl.value).path(), encoding='utf-8').read(); assert '"mgmt"' in c and '毛がに' not in c and 'own:konyu' not in c, '控えに購入の記録が入っています'
    # 直す・消す
    q = '#ko_hyou tr:has-text("%s") ' % '毛がに'
    await pg.click(q + '[data-koed]'); await pg.fill('#ko_shop', '見本水産'); await pg.click('#ko_save'); await pg.wait_for_timeout(250); assert '見本水産' in await pg.inner_text('#ko_hyou') and await pg.evaluate(KO + ".length") == 2
    # 説明・案内・iPhone
    await pg.click('#ko_te'); await pg.evaluate("document.querySelectorAll('#koPanel details').forEach(e => { e.open = true; })"); await pg.wait_for_timeout(200)
    N = await pg.evaluate("TriTimeAnnai.ichiran(1).concat(TriTimeAnnai.ichiran(2)).filter(x => !x.t || !x.doko).map(x => x.n + '＠' + x.doko)"); assert not N, '説明の無いボタン：' + str(N)
    w = await pg.evaluate("TriTimeAnnai.watasu()"); assert '毛がに' not in w and '見本水産' not in w and '購入の記録の「消す」' in w, 'つかさに渡す文に、買った物が入っているか、説明がありません'
    assert await pg.evaluate("TriTimeAnnai.ima()") == 'ko' and len(await pg.evaluate("TriTimeAnnai.narabi('ko')")) >= 5, '購入の記録の案内がありません'
    await pg.set_viewport_size({'width': 390, 'height': 800}); await pg.wait_for_timeout(400)
    o = await pg.evaluate("[document.getElementById('koBody').scrollWidth - document.getElementById('koBody').clientWidth, [...document.querySelectorAll('#koPanel button, #koPanel select, #koPanel input')].filter(e => e.offsetParent).filter(e => { const q = e.getBoundingClientRect(); return q.left < -1 || q.right > innerWidth + 1; }).map(e => e.id || e.textContent), [...document.querySelectorAll('#koBody *')].filter(e => e.offsetParent && e.getBoundingClientRect().right > innerWidth + 1).slice(0, 4).map(e => e.outerHTML.slice(0, 90))]")
    assert o[0] <= 1 and not o[1], 'iPhoneの幅ではみ出しています：' + str(o)
    await pg.click('#ko_cancel'); await pg.evaluate("document.querySelectorAll('#koPanel details').forEach(e => { e.open = false; }); document.getElementById('koBody').scrollTop = 0"); await pg.wait_for_timeout(200)
    if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, 'konyu_iphone.png'))
    await pg.set_viewport_size({'width': 1300, 'height': 900}); await pg.click('#koClose'); await pg.wait_for_timeout(300)
    # ④ 予定表の📦 ⑥ 外へ出す物
    x = T + datetime.timedelta(days=3)
    if x.month != T.month: await pg.click('#np_next'); await pg.wait_for_timeout(300)
    h = '#np_cal [data-kohako="%s"]' % d(3); assert await pg.query_selector(h) and '毛がに' not in await pg.inner_text('#np_cal'), '予定表に📦だけが出ていません'
    await pg.evaluate("window.__url = ''; window.open = u => { window.__url += u; return null; }"); await pg.click('#np_shLine'); u = await pg.evaluate("decodeURIComponent(window.__url)"); assert '野木の予定' in u and '毛がに' not in u and '📦' not in u, 'LINEの文に買った物が入っています'
    src = await pg.evaluate("document.documentElement.innerHTML")
    for f in ('npMonthItems', 'npMonthText', 'npIcs', 'npItemText'):
        i = src.index('function ' + f + '('); assert 'ko' not in src[i:src.index('\nfunction ', i + 10)], f + ' が購入の記録を読んでいます'
    for m in ('hi', 'shuu'):
        await pg.evaluate("m => { document.getElementById('my_pick').value = '%s'; document.getElementById('my_pick').dispatchEvent(new Event('change')); document.querySelector('.myKiri [data-mymode=' + m + ']').click(); }" % d(3), m); await pg.wait_for_timeout(250)
        assert await pg.query_selector('#my_list [data-kohako="%s"]' % d(3)) and '毛がに' not in await pg.inner_text('#my_list'), '「私の予定」の%sに📦がありません' % m
    await pg.click(h); await pg.wait_for_timeout(200); assert '毛がに' in await pg.inner_text('#kcPop'); await pg.click('[data-kopgot]'); await pg.wait_for_timeout(300)
    assert not await pg.query_selector(h) and not await pg.query_selector('#kcPop') and (await pg.evaluate(KO + ".filter(x => x.name === '毛がに')[0].got")) == T.isoformat(), '届いた印で📦が消えません'
    await pg.click('#koTab'); await pg.wait_for_timeout(300); await pg.click('#koSugi [data-kogot]'); await pg.wait_for_timeout(200); assert not (await pg.inner_text('#koSugi')).strip(), '届いた物が上に残っています'
    await pg.click('#ko_hyou tr:has-text("架空の茶葉") [data-kodel]'); await pg.wait_for_timeout(200); assert await pg.evaluate(KO + ".length") == 1 and '戻せません' in await pg.evaluate("window.__cf"), '消えません'
    assert not s.errs, '画面の中で誤り：' + str(s.errs[:3])
    await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
