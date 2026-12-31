# -*- coding: utf-8 -*-
"""トライタイムのキャリアアップの予定と、基本情報シートの職員名簿のつなぎ（2026-12-31-06・宏史さんの指示「入れるのは名簿の1回だけ」）。職員・会社は、すべて架空
① 名簿に予定日を入れた人が、自動で予定に出る。申請できる期間は、名簿の給与の締め日と支給日で出る
② 名簿が空の日付は、押した時だけ名簿へ写る ③ 食い違いは自動で替えず、並べて選ぶ ④ 段階・計画を出した日・賃金は消えない
⑤ 名簿から来た欄は直せず「名簿で直す」が出る。名簿にいない人は今までどおり ⑥ 名簿を直すと予定も変わり、予定日を空にすると予定から外れる
⑦ 名簿の無い端末・共有を止めた端末・古い名簿の端末でも、予定が変わらない ⑧ 人物情報表と会社予定の候補 ⑨ 出ているボタンに説明がある"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS
def ro(i, n, **k): return dict({'id': i, 'name': n, 'job': '介護福祉士', 'emp': '常勤・正社員以外', 'dept': '介護部', 'mgr': False}, **k)
RO = [ro('R1', '見本 花子'), ro('R2', '見本 次郎', join='2027-04-01', conv='2027-10-01'), ro('R3', '見本 三郎', join='2027-05-01', conv='2027-12-01'), ro('R4', '見本 四郎', join='2020-04-01')]
SHEET = {'version': 2, 'activeOrg': 'o1', 'orgs': [{'id': 'o1', 'corp': {'name': '架空の会社'}, 'sheet': {'val': {'法人名': '架空の会社', '職員名簿': RO, '給与の締めと支給': {'close': '0', 'payM': '2', 'payD': '29'}}}}]}
CU = [{'id': 'c1', 'sid': 's1', 'name': '', 'join': '2027-02-01', 'conv': '2027-09-01', 'st': '計画を提出した', 'plan': '2027-08-01', 'w0': ['200000'] * 6, 'w1': ['210000'] * 6, 'memo': '残す覚え'},
      {'id': 'c3', 'sid': 's3', 'name': '', 'join': '2027-05-01', 'conv': '2027-11-01', 'st': '計画中', 'w0': [], 'w1': []}, {'id': 'c9', 'sid': '', 'name': '名簿外 五郎', 'join': '2027-01-10', 'conv': '2027-08-01', 'st': '計画中', 'w0': [], 'w1': []}]
STAFF = [{'id': 'n1', 'name': '見本 一郎', 'emp': '常勤', 'job': '代表社員', 'dept': '経営企画事務職', 'mgr': True, 'upd': 1}] + [{'id': 's%d' % i, 'sheetId': 'R%d' % i, 'name': r['name'], 'emp': '常勤', 'job': '介護福祉士', 'dept': '介護部', 'upd': 1} for i, r in enumerate(RO, 1)]
def init(sheet, kyoyu='1', cu=CU, ato=''):
    J = lambda x: json.dumps(json.dumps(x, ensure_ascii=False), ensure_ascii=False)
    return ("if(!localStorage.getItem('shikomi')){localStorage.setItem('shikomi','1');localStorage.setItem('tritime_staff'," + J(STAFF) + ");localStorage.setItem('tritime_mgmt'," + J([{'id': 'josei', 'upd': 1, 'cu': cu}]) + ");"
        + ("localStorage.setItem('trisight_office_master_v1'," + J(sheet) + ");" if sheet else '') + "localStorage.setItem('trisheet_share','" + kyoyu + "');localStorage.setItem('tritime_device', JSON.stringify({share:true, me:'n1'}));localStorage.setItem('tritime_dept','office');" + ato + "}"
        "localStorage.setItem('tritime_zreg','1');localStorage.setItem('tritime_mkey','TESTKEY');sessionStorage.setItem('tritime_okey','TESTKEY');")
CUJ = "(JSON.parse(localStorage.getItem('tritime_mgmt')).filter(x => x.id === 'josei')[0].cu || [])"
ROJ = "JSON.parse(localStorage.getItem('trisight_office_master_v1')).orgs[0].sheet.val"
async def hiraku(p, *a, w=1200, **k):
    s = Screen(); pg = await s.open(p, 'TriTime.html', w=w); await pg.context.add_init_script(init(*a, **k)); await pg.reload(); await pg.wait_for_timeout(2500); await s.unlock()
    if await pg.query_selector('#lgLater') and await pg.is_visible('#lgLater'): await pg.click('#lgLater')
    await pg.evaluate("window.confirm = () => true; window.alert = t => { window.__al = t; }"); await pg.evaluate("document.querySelector('#tabs [data-tab=josei]').click()"); await pg.wait_for_timeout(600); return s, pg
async def hito(pg, i): return (await pg.evaluate("i => " + CUJ + ".filter(r => r.sid === i)", i) or [None])[0]
async def meibo(pg, rid, **k):   # 名簿の画面で直した後と同じ：中身を替えて、届いた時と同じ口を呼ぶ
    await pg.evaluate("([i, k]) => { const d = JSON.parse(localStorage.getItem('trisight_office_master_v1')); Object.assign(d.orgs[0].sheet.val['職員名簿'].filter(r => r.id === i)[0], k); localStorage.setItem('trisight_office_master_v1', JSON.stringify(d)); ttSheetPull({ silent: true }); ttJosei(); }", [rid, k]); await pg.wait_for_timeout(400)
async def test(p):
    s, pg = await hiraku(p, SHEET)
    # ① 自動で出る。翌々月29日払いで計算する（2027-10〜2028-03 の賃金 → 5/29 に支給 → 申請は 5/30〜7/29）
    t = await pg.inner_text('#jsCuList'); gyou = [x for x in t.split('\n') if '見本 次郎' in x]; assert gyou, '① 名簿の予定日の人が出ていません：' + t
    r = await hito(pg, 's2'); assert r['conv'] == '2027-10-01' and r['mk'] == {'join': '2027-04-01', 'conv': '2027-10-01'}, '① ' + str(r)
    assert '2028/5/30〜2028/7/29' in t.split('見本 次郎')[1][:400] and '翌々月29日払い' in await pg.text_content('#js_cfgMsg') and await pg.is_disabled('#js_payD'), '① 名簿の給与の日で計算していません：' + t.split('見本 次郎')[1][:400]
    assert not await hito(pg, 's4'), '① 予定日の無い人まで予定に出ています'
    # ② 押すまで名簿に書かない
    m = await pg.inner_text('#js_mei'); assert '見本 花子さんの入職日：2027/2/1' in m and '見本 花子さんの正社員にする日：2027/9/1' in m, '② ' + m
    assert not await pg.evaluate(ROJ + "['職員名簿'][0].join"), '② 押す前に名簿へ書いています'
    # ③ 食い違いは替えない
    assert '見本 三郎さんの正社員にする日' in m and '名簿の 2027/12/1 にする' in m and 'トライタイムの 2027/11/1 にする' in m and '入職日\n名簿' not in m and (await hito(pg, 's3'))['conv'] == '2027-11-01', '③ ' + m
    x = await pg.evaluate("TriTimeAnnai.ichiran(1).filter(x => !x.t || !x.doko).map(x => x.n)"); assert not x, '⑨ 説明の無いボタン：' + str(x)
    if SHOTS: await pg.evaluate("document.getElementById('js_mei').scrollIntoView({ block: 'center' })"); await pg.wait_for_timeout(500); await pg.screenshot(path=os.path.join(SHOTS, 'tsunagi.png'))
    await pg.click('#js_utsusu'); await pg.wait_for_function("document.getElementById('js_meiMsg').textContent.indexOf('名簿に入れました') >= 0"); r = await pg.evaluate(ROJ + "['職員名簿'][0]")
    assert r['join'] == '2027-02-01' and r['conv'] == '2027-09-01' and r['emp'] == '常勤・正社員以外', '② ' + str(r)
    await pg.click('[data-jsmei=ro]'); await pg.wait_for_timeout(300); assert (await hito(pg, 's3'))['conv'] == '2027-12-01' and not (await pg.inner_text('#js_mei')).strip(), '③ 名簿の方にそろいません'
    # ④ ほかの記録は残る
    r = await hito(pg, 's1'); assert r['st'] == '計画を提出した' and r['plan'] == '2027-08-01' and r['w1'] == ['210000'] * 6 and r['memo'] == '残す覚え', '④ ' + str(r)
    # ⑤ 欄
    await pg.click('[data-jsed=c1]'); assert await pg.is_disabled('#js_join') and await pg.is_disabled('#js_conv') and await pg.is_visible('#js_roGo') and await pg.input_value('#js_conv') == '2027-09-01', '⑤ 名簿の欄が直せてしまいます'
    await pg.select_option('#js_st', '正社員にした'); await pg.click('#js_save'); r = await hito(pg, 's1'); assert r['st'] == '正社員にした' and r['conv'] == '2027-09-01' and r['mk']['conv'] == '2027-09-01', '⑤ ' + str(r)
    await pg.click('[data-jsed=c9]'); assert await pg.is_enabled('#js_conv') and not await pg.is_visible('#js_roGo') and await pg.input_value('#js_conv') == '2027-08-01'; await pg.fill('#js_conv', '2027-08-16'); await pg.click('#js_save')
    assert '2027/8/16' in await pg.inner_text('#jsCuList'), '⑤ 名簿にいない人を直せません'
    n = await pg.evaluate(CUJ + ".length"); await pg.select_option('#js_staff', 's2'); await pg.wait_for_timeout(200); assert await pg.input_value('#js_id') == 'ro-R2'; await pg.click('#js_save'); assert await pg.evaluate(CUJ + ".length") == n, '⑤ 同じ人が二重になります'
    await pg.click('[data-jsdel=ro-R2]'); assert '空にしてください' in await pg.evaluate("window.__al") and await hito(pg, 's2'), '⑤ 名簿に予定日が残る人を消せてしまいます'
    # ⑥ 名簿を直すと変わる。予定日を空にすると、名簿だけで出ていた人は外れ、記録のある人は残る
    await meibo(pg, 'R2', conv='2028-01-01'); assert (await hito(pg, 's2'))['conv'] == '2028-01-01' and '2028/1/1' in await pg.inner_text('#jsCuList'), '⑥ 名簿を直しても変わりません'
    await meibo(pg, 'R2', conv=''); assert not await hito(pg, 's2'), '⑥ 予定日を空にしても残っています'
    await meibo(pg, 'R1', conv=''); r = await hito(pg, 's1'); assert r and r['conv'] == '' and r['plan'] == '2027-08-01' and r['w0'][0] == '200000', '⑥ ' + str(r); await meibo(pg, 'R1', conv='2027-09-01'); assert (await hito(pg, 's1'))['conv'] == '2027-09-01'
    cu = await pg.evaluate(CUJ)
    # ⑧ 会社予定の候補：押すまで入らず、残すまで残らない
    await pg.click('#kcTab'); await pg.evaluate("document.getElementById('kc_mBox').open = true"); assert '末日締め・翌々月29日払い' in await pg.inner_text('#kc_mRo') and await pg.input_value('#kc_m_noa_pay') == ''
    await pg.click('[data-kcro=noa]'); assert await pg.input_value('#kc_m_noa_pay') == '29' and await pg.input_value('#kc_m_noa_close') == '0' and await pg.input_value('#kc_m_tri_pay') == '' and '給与日' not in await pg.inner_text('#kcList'), '⑧ 候補の入り方が違います'
    x = await pg.evaluate("TriTimeAnnai.ichiran(1).filter(x => !x.t || !x.doko).map(x => x.n)"); assert not x, '⑨ 説明の無いボタン：' + str(x)
    await pg.click('#kcClose'); await pg.evaluate("document.querySelector('#tabs [data-tab=nogi]').click()"); await pg.wait_for_timeout(400); await pg.evaluate("document.querySelector('[data-ngv=people]').click()"); await pg.wait_for_timeout(300)
    t = await pg.inner_text('#tab-nogi'); assert '2020-04-01' in t and '名簿から' in t, '⑧ 人物情報表に名簿の入職日が出ません'
    assert not s.errs, '画面の中で誤り：' + ' ／ '.join(s.errs[:3]); await s.close()

    # ⑦ 名簿の無い端末・共有を止めた端末・古い名簿の端末
    furui = json.loads(json.dumps(SHEET)); furui['orgs'][0]['sheet']['val']['職員名簿'] = [ro('R1', '見本 花子'), ro('R2', '見本 次郎'), ro('R3', '見本 三郎', join='2027-05-01', conv='2027-11-01'), ro('R4', '見本 四郎')]
    for na, sh, ky in (('無い', None, '1'), ('共有を止めた', furui, '0'), ('古い名簿', furui, '1')):
        s, pg = await hiraku(p, sh, ky, cu=cu, w=390); await pg.evaluate("ttJosei()"); L = await pg.evaluate(CUJ)
        assert {r['id']: (r['join'], r['conv']) for r in L} == {r['id']: (r['join'], r['conv']) for r in cu}, '⑦ %s端末で予定が変わりました：%s' % (na, L)
        assert await pg.is_visible('#js_meiNashi') == (na != '古い名簿'); await pg.click('[data-jsed=c1]'); assert await pg.is_disabled('#js_conv') and await pg.input_value('#js_conv') == '2027-09-01'
        h = await pg.evaluate("[...document.querySelectorAll('#js_mei,#js_ro,#js_meiGo')].every(e => e.getBoundingClientRect().right <= innerWidth + 1)"); assert h, 'iPhoneの幅ではみ出しています'
        await s.close()
if __name__ == '__main__': sys.exit(run(test))
