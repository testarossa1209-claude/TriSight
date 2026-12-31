# -*- coding: utf-8 -*-
"""「トライタイムを閉じる」（2026-12-31 21:08・宏史さんの指示）の試験
① 記録を送ってから、中身を隠した「おしまい」の画面になる。予定・お名前・声・共有が残らない。「もう一度使う」で開き直せる
② 送れない時は、知らせて閉じない。「もう一度送る」「送らずに閉じる」「閉じるのをやめる」を選べ、記録は消えない
③ 書きかけがあれば先に聞く。「戻って保存する」でその欄へ戻る。保存した後・探す欄に打っただけでは聞かない
④ 共用の端末は、次の人が名前を選び直す　⑤ iPad・iPhoneの幅ではみ出さない"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, SHOTS
from test_TriTime_annai import hiraku
H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, GET, OPTIONS'}
BOX = "(document.getElementById('ttCloseBox') || {}).innerText || ''"
async def shot(pg, f):
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(300); await pg.screenshot(path=os.path.join(SHOTS, f))
async def osu(pg, t): await pg.click('#ttCloseBox button:has-text("%s")' % t)
async def test(p):
    b, pg = await hiraku(p, 'shokuin', 820, 1180); okuri = []; dame = [False]
    async def gate(r):
        d = json.loads(r.request.post_data or '{}') if r.request.method == 'POST' else {}; o = (d.get('payload') or {}).get('op', '')
        okuri.append((o, d))
        if dame[0] and o in ('push', 'pull'): await r.fulfill(status=500, content_type='application/json', headers=H, body='{"error":"試験の失敗"}'); return
        await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': [], 'now': 1}))
    await pg.context.route('**/api/gate*', gate)
    # この端末に、まだ送っていない職員の記録を1つ置く（鍵の要らない種類）
    OKU = "() => { const a = JSON.parse(localStorage.getItem('tritime_staff')); const s = JSON.parse(localStorage.getItem('tritime_sync') || '{}'); s.dirty = { staff: { [a[0].id]: 1 } }; localStorage.setItem('tritime_sync', JSON.stringify(s)); }"
    assert await pg.evaluate("() => { const r = document.getElementById('ttClose').getBoundingClientRect(); return [r.left + 4, r.right - 4].every(x => document.elementFromPoint(x, (r.top + r.bottom) / 2).id === 'ttClose'); }"), '閉じるボタンが、引き出しのつまみに隠れています'
    await shot(pg, 'tojiru_botan.png')
    # ③
    await pg.fill('#kpFind', '試験') if await pg.is_visible('#kpFind') else None
    await pg.click('#tabs button[data-tab=req]') if await pg.is_visible('#tabs button[data-tab=req]') else await pg.click('#tabs button[data-tab=intake]')
    await pg.type('#c_words', '気分が乗らない'); await pg.click('#tabs button[data-tab=plan]'); await pg.click('#ttClose')
    assert 'まだ保存していない所があります' in await pg.evaluate(BOX); await shot(pg, 'tojiru_kakikake.png'); await osu(pg, '戻って保存する')
    assert await pg.is_visible('#c_words') and await pg.evaluate("document.activeElement.id") == 'c_words'
    pg.on('dialog', lambda d: None); await pg.click('#c_save'); await pg.wait_for_timeout(300); await pg.click('#ttClose'); assert 'まだ保存していない所' in await pg.evaluate(BOX), '保存できていないのに、保存したとみなしています'
    await osu(pg, '戻って保存する'); await pg.click('#c_clear'); await pg.wait_for_timeout(200)
    # ②
    dame[0] = True; await pg.evaluate(OKU); await pg.click('#ttClose'); await pg.wait_for_function("() => /まだ送れていません/.test(" + BOX + ")", timeout=9000); await shot(pg, 'tojiru_okurenai.png')
    await osu(pg, '閉じるのをやめる'); assert not await pg.query_selector('#ttCloseBox') and 'owari' not in pg.url
    await pg.click('#ttClose'); await pg.wait_for_function("() => /まだ送れていません/.test(" + BOX + ")", timeout=9000); await osu(pg, '送らずに閉じる'); await pg.wait_for_selector('#ttOwari', timeout=9000)
    assert '次に開いて' in await pg.inner_text('#ttOwari') and await pg.evaluate("Object.keys(JSON.parse(localStorage.getItem('tritime_sync')).dirty.staff).length") == 1, '送れていない記録が消えています'
    # ① 開き直す → 送って閉じる
    dame[0] = False; await pg.click('#ttMouichido'); await pg.wait_for_selector('#ttClose', timeout=15000); await pg.wait_for_timeout(1500); await pg.evaluate(OKU); okuri.clear(); await pg.click('#ttClose')
    await pg.wait_for_selector('#ttOwari', timeout=12000); t = await pg.evaluate("document.body.innerText"); assert '送りました' in t and '試験 太郎' not in t and '見本' not in t and any(o == 'push' for o, _ in okuri), t
    assert not await pg.query_selector('#tabs, #tgBanso, #tgNavi') and await pg.evaluate("typeof TriBanso + typeof ttMe") == 'undefinedundefined', '裏でトライタイムが動いています'
    okuri.clear(); await pg.wait_for_timeout(3000); assert not okuri, '閉じた後も中継へつないでいます'; await shot(pg, 'tojiru_owari.png')
    for w, h in ((390, 844), (1180, 820)): await pg.set_viewport_size({'width': w, 'height': h}); assert await pg.evaluate("document.documentElement.scrollWidth <= innerWidth && document.getElementById('ttMouichido').getBoundingClientRect().bottom <= innerHeight"), w
    # ④
    await pg.evaluate("() => { localStorage.setItem('tritime_device', JSON.stringify({ share: true, me: '__shared' })); const d = new Date(); localStorage.setItem('tritime_shared_user', JSON.stringify({ id: 'k2', date: d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2) })); }")
    await pg.set_viewport_size({'width': 390, 'height': 844}); await pg.click('#ttMouichido'); await pg.wait_for_selector('#ttClose', timeout=15000); await pg.wait_for_timeout(1500)
    r = await pg.evaluate("() => { const r = document.getElementById('ttClose').getBoundingClientRect(); return [r.left >= 0, r.right <= innerWidth]; }"); assert all(r), r
    await pg.evaluate("document.getElementById('ttClose').click()"); await pg.wait_for_selector('#ttOwari', timeout=12000); assert await pg.evaluate("localStorage.getItem('tritime_shared_user')") is None, '前の人の名前が残っています'
    assert not pg.errs, pg.errs[:3]; await b.close()
if __name__ == '__main__':
    sys.exit(run(test, navi=True))
