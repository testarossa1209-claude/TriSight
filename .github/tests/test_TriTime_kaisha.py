# -*- coding: utf-8 -*-
"""会社予定（2026-12-31・宏史さんの指示 11:21）の試験。予定・会社・職員は全部架空
① 野木画面だけに「会社予定」のつまみが出る（野木専用の表示・スケジュール表でも残る）。ほかの職員の画面には、つまみも中身も出ない
② 手で入れる・くり返す・直す・消す・色を替える・済にする。期限を過ぎた赤は、いちばん上に残る
③ 毎月の給与まわりは、決めるまで出ない。休みの日は前の平日へ
④ 助成金・補助金の期限が元の日付から出て、元が変わると変わる。工程の「済」は、助成金の側と同じ印
⑤ 野木の予定には色の丸だけ。題名は出ない。押すと題名の窓、そこから引き出しへ。済にすると丸が消える
⑥ 外へ出す物（メール・LINE・印刷・iPhone）に、会社予定の題名が入らない
⑦ 出ている全部のボタンに説明がある。iPhoneの幅ではみ出さない"""
import sys, os, json, datetime
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS
T = datetime.date.today()
def d(n): return (T + datetime.timedelta(days=n)).isoformat()
def am(x, n):
    y, m = x.year + (x.month - 1 + n) // 12, (x.month - 1 + n) % 12 + 1
    return datetime.date(y, m, 1)
JOSEI = {'id': 'josei', 'upd': 1, 'cu': [{'id': 'c1', 'name': '見本 花子', 'join': d(-200), 'conv': d(12), 'st': '計画中'}],
         'etc': [{'id': 'e1', 'name': '架空の設備助成金', 'kind': '助成金', 'to': d(30), 'st': '準備中'}],
         'tg': [{'id': 'g1', 'name': '架空の物流補助金', 'company': '試験運輸株式会社', 'due': d(45), 'status': '未着手', 'steps': [{'id': 's1', 'title': '見積書をそろえる', 'who': '当社', 'due': d(3)}]}], 'tgKessai': {'g1': 'go'}}
def init(own):
    return ("if(!localStorage.getItem('shikomi')){localStorage.setItem('shikomi','1');"
        "localStorage.setItem('tritime_staff', JSON.stringify([{id:'n1', name:'見本 一郎', emp:'常勤', job:'代表社員', dept:'経営企画事務職', mgr:true, upd:1},{id:'k2', name:'見本 三子', emp:'常勤', job:'看護師（正看）', dept:'訪問看護部', upd:1}]));"
        "localStorage.setItem('tritime_mgmt', JSON.stringify([" + json.dumps(JOSEI, ensure_ascii=False) + "]));"
        "localStorage.setItem('tritime_device', JSON.stringify({share:true, me:'%s'}));localStorage.setItem('tritime_dept','%s');}" % (('n1', 'office') if own else ('k2', 'nurse'))
        + ("localStorage.setItem('tritime_zreg','1');localStorage.setItem('tritime_mkey','TESTKEY');sessionStorage.setItem('tritime_okey','TESTKEY');" if own else ''))
async def hiraku(p, own, w=1300, h=900):
    s = Screen(); pg = await s.open(p, 'TriTime.html', w=w, h=h)
    await pg.context.add_init_script(init(own)); await pg.reload(); await pg.wait_for_timeout(2500); await s.unlock()
    if await pg.query_selector('#lgLater') and await pg.is_visible('#lgLater'): await pg.click('#lgLater'); await pg.wait_for_timeout(300)
    return s, pg
async def hai(pg): await pg.evaluate("window.confirm = t => { window.__cf = t; return true; }")
MGMT = "(JSON.parse(localStorage.getItem('tritime_mgmt') || '[]').filter(x => x.id === '%s')[0] || {})"
async def ireru(pg, t, day, col='y', rep='', end=''):
    await pg.evaluate("document.getElementById('kc_new').open = true")
    await pg.fill('#kc_title', t); await pg.fill('#kc_date', day); await pg.fill('#kc_end', end); await pg.select_option('#kc_col', col); await pg.select_option('#kc_rep', rep)
    await pg.click('#kc_save'); await pg.wait_for_timeout(250)
def gyou(t): return '#kcList .kcRow:has-text("%s")' % t

async def test(p):
    s, pg = await hiraku(p, False)
    assert not await pg.is_visible('#kcTab') and not await pg.is_visible('#kcPanel') and not (await pg.inner_text('#kcCal')).strip() and '会社予定' not in await pg.evaluate("document.body.innerText"), '職員の画面に会社予定が出ています'
    await s.close()

    s, pg = await hiraku(p, True); await hai(pg)
    assert await pg.is_visible('#kcTab'), '野木画面に会社予定のつまみがありません'
    r = await pg.evaluate("[...document.querySelectorAll('.sideTabs .ssTab')].filter(e => e.offsetParent).map(e => e.getBoundingClientRect()).map(q => [q.top, q.bottom])")
    assert max(x[1] for x in r) <= 900 and all(r[i][1] <= r[i + 1][0] + 1 for i in range(len(r) - 1)), 'つまみが重なるか、はみ出しています：' + str(r)
    N = await pg.evaluate("TriTimeAnnai.ichiran(1).filter(x => x.n === '会社予定').map(x => x.t)"); assert N and N[0], '会社予定のつまみに、使い方の説明がありません'
    await pg.click('#kcTab'); await pg.wait_for_timeout(400)
    # ③ 決めるまで出ない
    t = await pg.inner_text('#kcBody'); assert '給与日' not in await pg.inner_text('#kcCal') and '給与の締め日' not in await pg.inner_text('#kcList'), '決めていない給与日が出ています'
    # ④ 助成金の期限
    L = await pg.inner_text('#kcList')
    for w in ('見積書をそろえる', 'キャリアアップ計画の提出期限', '正社員にする日（転換日）', '書類をそろえ終える', '締切', '架空の設備助成金', '架空の物流補助金', '見本 花子'): assert w in L, '助成金の期限が出ていません：%s／%s' % (w, L)
    iro = lambda t: pg.evaluate("t => [...document.querySelectorAll('#kcList .kcRow')].filter(r => r.innerText.includes(t))[0].querySelector('.kcD').className", t)
    assert await iro('キャリアアップ計画の提出期限') == 'kcD r' and await iro('正社員にする日（転換日）') == 'kcD b', '初めの色が違います'
    # ② 入れる・くり返す・期限切れ
    await ireru(pg, '架空の健康診断', d(5), 'g', end=d(6)); await ireru(pg, '架空の納付', d(-3), 'r'); await ireru(pg, '架空の会議', d(1), 'b', 'm'); await ireru(pg, '架空の連絡', d(5), 'y'); await ireru(pg, '架空の連絡その二', d(5), 'y')
    assert '架空の納付' in await pg.inner_text('#kcSugi') and '期限を過ぎて' in await pg.inner_text('#kcSugi'), '期限を過ぎた赤が、上に残っていません'
    await pg.click('#kcThis'); await pg.wait_for_timeout(200)
    n = await pg.locator(gyou('架空の会議')).count(); assert n >= 2, '毎月のくり返しが出ません：%d' % n
    await pg.select_option(gyou('架空の健康診断') + ' select', 'k'); await pg.wait_for_timeout(200); assert await iro('架空の健康診断') == 'kcD k', '色が替わりません'
    await pg.click(gyou('架空の健康診断') + ' [data-kcedit]'); await pg.fill('#kc_title', '架空の健診'); await pg.select_option('#kc_col', 'g'); await pg.click('#kc_save'); await pg.wait_for_timeout(250); await pg.click('#kcThis'); await pg.wait_for_timeout(200)
    assert '架空の健康診断' not in await pg.inner_text('#kcList') and await iro('架空の健診') == 'kcD g', '直した内容になりません'
    # ③ 毎月：来月の1日を決めの日にして、休みなら前の平日に動くか（休みの日の決め方は共通の部品と突き合わせる）
    await pg.evaluate("document.getElementById('kc_mBox').open = true")
    await pg.select_option('#kc_m_noa_pay', '1'); await pg.select_option('#kc_m_noa_send', '0'); await pg.click('#kc_mSave'); await pg.wait_for_timeout(250)
    exp = await pg.evaluate("""() => { const o = [], n = new Date(), y = x => x.getFullYear() + '-' + String(x.getMonth() + 1).padStart(2, '0') + '-' + String(x.getDate()).padStart(2, '0');
      for(let i = 1; i <= 2; i++) for(const [t, q] of [['給与日', new Date(n.getFullYear(), n.getMonth() + i, 1)], ['給与の送金手続きの日', new Date(n.getFullYear(), n.getMonth() + i + 1, 0)]]){ while(TriTimeCal.offDay(y(q))) q.setDate(q.getDate() - 1); o.push([t, y(q)]); } return o.filter(x => x[1] >= y(n)); }""")
    M = await pg.evaluate("[...document.querySelectorAll('#kcList [data-kcdone]')].map(b => [b.closest('.kcRow').querySelector('b').textContent.split('　')[1], b.dataset.d])")
    for x in exp: assert x in M, '毎月の日が違います：%s／%s' % (x, M)
    assert '給与の締め日' not in await pg.inner_text('#kcList') and 'トライサイト' not in await pg.inner_text('#kcList'), '決めていない物が出ています'
    # 印刷・外へ出す物・野木の予定
    await pg.click('#kcClose'); await pg.wait_for_timeout(300)
    x = T + datetime.timedelta(days=5)
    if x.month != T.month: await pg.click('#np_next'); await pg.wait_for_timeout(300)
    cal = await pg.inner_text('#np_cal'); assert '架空' not in cal and '給与' not in cal and '見積書' not in cal and not await pg.query_selector('#np_cal .npJs'), '野木の予定に、会社予定の題名が出ています：' + cal
    dot = '#np_cal [data-kcdot="%s"]' % d(5); a = await pg.get_attribute(dot, 'aria-label')
    assert '黄（通常の連絡）2件' in a and '緑（確認だけでよい）1件' in a and await pg.inner_text(dot + ' .kcD.y') == '2', '丸の色か数が違います：' + str(a)
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); await (await pg.query_selector('#np_cal')).screenshot(path=os.path.join(SHOTS, 'kaisha_maru.png'))
    await pg.evaluate("window.__mail = ''; window.__url = ''; window.open = (u) => { window.__url += u; return null; }")
    await pg.click('#np_shLine'); u = await pg.evaluate("decodeURIComponent(window.__url)"); assert '野木の予定' in u and '架空' not in u and '給与' not in u and '助成金' not in u, 'LINEの文に会社予定が入っています：' + u
    src = await pg.evaluate("document.documentElement.innerHTML")
    for f in ('npMonthItems', 'npMonthText', 'npIcs', 'npItemText'):
        i = src.index('function ' + f + '('); assert 'kc' not in src[i:src.index('\nfunction ', i + 10)] and 'jsEvents' not in src[i:src.index('\nfunction ', i + 10)], f + ' が会社予定を読んでいます'
    assert '"own:kaisha"' in json.dumps(await pg.evaluate("JSON.parse(localStorage.getItem('tritime_mgmt'))")) and '架空の健診' not in json.dumps(await pg.evaluate(MGMT % 'own:ngplan'), ensure_ascii=False), '野木の予定と分かれていません'
    # 丸 → 窓 → 引き出し
    await pg.click(dot); await pg.wait_for_timeout(200); w = await pg.inner_text('#kcPop'); assert '架空の健診' in w and '架空の連絡その二' in w and '通常の連絡' in w, '丸を押した窓：' + w
    await pg.click('#kcPopGo'); await pg.wait_for_timeout(400)
    assert await pg.evaluate("document.body.classList.contains('kcOpen')") and '架空の健診' in await pg.inner_text('#kcList') and '架空の会議' not in await pg.inner_text('#kcList'), '引き出しで、その日の分になりません'
    # 私の予定の1日・1週間
    for m in ('hi', 'shuu'):
        await pg.evaluate("m => { document.getElementById('my_pick').value = '%s'; document.getElementById('my_pick').dispatchEvent(new Event('change')); document.querySelector('.myKiri [data-mymode=' + m + ']').click(); }" % d(5), m); await pg.wait_for_timeout(250)
        assert await pg.query_selector('#my_list [data-kcdot="%s"]' % d(5)) and '架空' not in await pg.inner_text('#my_list'), '「私の予定」の%sに、丸だけが出ていません' % m
    # 済：手で入れた物
    for q in ('架空の健診', '架空の連絡その二'): await pg.click(gyou(q) + ' [data-kcdone]'); await pg.wait_for_timeout(200)
    a = await pg.get_attribute(dot, 'aria-label'); assert '緑' not in a and '黄（通常の連絡）1件' in a, '済にしても丸が残っています：' + a
    # 済：助成金の工程は、助成金の側と同じ印
    await pg.click('#kcAll'); await pg.wait_for_timeout(200); await pg.click(gyou('見積書をそろえる') + ' [data-kcdone]'); await pg.wait_for_timeout(300)
    assert '済にする基準' in await pg.evaluate("window.__cf") and await pg.evaluate("(" + MGMT % 'josei' + ".tgStep || {}).g1.s1.st") == 'done', '工程の済が、助成金の側に付きません'
    # 済の後に元の日付が変わると、済は外れて新しい日に出る
    q = gyou('架空の設備助成金') + ':has-text("締切") [data-kcdone]'; await pg.click(q); await pg.wait_for_timeout(200)
    assert await pg.evaluate("t => [...document.querySelectorAll('#kcList .kcRow.done')].some(r => r.innerText.includes(t))", '架空の設備助成金'), '締切が済になりません'
    if SHOTS: await pg.click('#kcThis'); await pg.wait_for_timeout(400); await pg.screenshot(path=os.path.join(SHOTS, 'kaisha_hikidashi.png'))
    await pg.click(gyou('架空の設備助成金') + ' [data-kcgo]'); await pg.wait_for_timeout(500)
    assert await pg.evaluate("document.getElementById('tab-josei').classList.contains('on')") and not await pg.evaluate("document.body.classList.contains('kcOpen')"), '元の画面へ移りません'
    await pg.click('[data-jeed="e1"]'); await pg.fill('#je_to', d(31)); await pg.click('#je_save'); await pg.wait_for_timeout(300)
    await pg.evaluate("document.getElementById('kcTab').click()"); await pg.wait_for_timeout(300)
    x = await pg.evaluate("[...document.querySelectorAll('#kcList .kcRow')].filter(r => r.innerText.includes('架空の設備助成金') && r.querySelector('b').textContent.endsWith('締切')).map(r => [r.querySelector('[data-kcdone]').dataset.d, r.classList.contains('done')])")
    assert x == [[d(31), False]], '元の日付を変えても、会社予定が変わりません：' + str(x)
    # 消す
    await pg.evaluate("[...document.querySelectorAll('#kcList .kcRow')].filter(r => r.innerText.includes('架空の会議'))[0].querySelector('[data-kcdel]').click()"); await pg.wait_for_timeout(250)
    assert '架空の会議' not in await pg.inner_text('#kcList') and '全部の回' in await pg.evaluate("window.__cf"), 'くり返しの予定が消えません'
    # ⑦ 説明・案内・iPhone
    await pg.evaluate("document.querySelectorAll('#kcPanel details').forEach(e => { e.open = true; })")
    N = await pg.evaluate("TriTimeAnnai.ichiran(1).concat(TriTimeAnnai.ichiran(2)).filter(x => !x.t || !x.doko).map(x => x.n + '＠' + x.doko)"); assert not N, '説明の無いボタン：' + str(N)
    w = await pg.evaluate("TriTimeAnnai.watasu()"); assert '架空' not in w and '会社予定の「消す」' in w, 'つかさに渡す文に、予定の題名が入っているか、説明がありません'
    assert await pg.evaluate("TriTimeAnnai.ima()") == 'kc' and len(await pg.evaluate("TriTimeAnnai.narabi('kc')")) >= 5, '会社予定の案内がありません'
    await pg.set_viewport_size({'width': 390, 'height': 800}); await pg.wait_for_timeout(400)
    o = await pg.evaluate("[document.getElementById('kcBody').scrollWidth - document.getElementById('kcBody').clientWidth, [...document.querySelectorAll('#kcPanel button, #kcPanel select, #kcPanel input')].filter(e => e.offsetParent).every(e => { const q = e.getBoundingClientRect(); return q.left >= -1 && q.right <= innerWidth + 1; })]")
    assert o[0] <= 1 and o[1], 'iPhoneの幅ではみ出しています：' + str(o)
    if SHOTS: await pg.evaluate("document.querySelectorAll('#kcPanel details').forEach(e => { e.open = false; }); document.getElementById('kcBody').scrollTop = 0"); await pg.wait_for_timeout(200); await pg.screenshot(path=os.path.join(SHOTS, 'kaisha_iphone.png'))
    await pg.set_viewport_size({'width': 1300, 'height': 900}); await pg.click('#kcClose'); await pg.wait_for_timeout(200)
    # ① スケジュール表・野木専用の表示でも、会社予定だけ残る
    for q in ('[data-tab=mysch]', '[data-tab=plan]'):
        await pg.evaluate("q => document.querySelector('#tabs ' + q).click()", q); await pg.wait_for_timeout(400)
        if q == '[data-tab=plan]': await pg.evaluate("document.getElementById('np_onlyBtn').click()"); await pg.wait_for_timeout(300)
        v = await pg.evaluate("[...document.querySelectorAll('.sideTabs .ssTab')].filter(e => e.offsetParent).map(e => e.id)"); assert v == ['kcTab', 'koTab'], q + ' で出ているつまみ：' + str(v)
        await pg.click('#kcTab'); await pg.wait_for_timeout(400); assert await pg.is_visible('#kcCal') and (await pg.evaluate("document.getElementById('kcPanel').getBoundingClientRect().right")) <= 1301, q + ' で引き出しが開きません'
        await pg.click('#kcClose'); await pg.wait_for_timeout(300)
    assert not s.errs, '画面の中で誤り：' + str(s.errs[:3])
    await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
