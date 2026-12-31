# -*- coding: utf-8 -*-
"""トライタイムを開いたときのナビゲーター（あずさの自己紹介）と、ひと回りの案内の試験（2026-12-29-01）
① 使う人を選ぶ画面が出ている間は待ち、閉じてから自己紹介が出る。終わると、部署 → 予定 → … と出ている画面を順に紹介し、続けていま開いている画面を案内する（画面ごとの案内は test_TriTime_annai.py が見る）
② 職員の端末に出ていないボタン（仮スケジュール表）は案内しない
③ あずさの絵を押すと質問の窓が開き、聞き取りが始まる。あずさに渡すのは「使い方」とタブの名前だけ（利用者の名前は渡さない）
④ 同じ日にもう一度開いても出る。「案内なしで使う」を押した日は、もう出ない
⑤ iPhoneの幅でも、帯と絵が画面からはみ出さない"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS
from test_TriTime_mokuji import SEED
MSG = "document.getElementById('tgBansoMsg').innerText"
async def shot(pg, f):
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(700); await pg.screenshot(path=os.path.join(SHOTS, f))

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriTime.html', w=1300, h=850)
    try:
        await pg.evaluate(SEED); await pg.evaluate("() => { const e = JSON.parse(localStorage.getItem('tritime_events') || '[]'), me = JSON.parse(localStorage.getItem('tritime_device') || '{}').me; e.push({ id: 'sho', type: 'shoshin', staffId: me, v: 'ok', n: 30, date: '2026-12-01', upd: Date.now() }); localStorage.setItem('tritime_events', JSON.stringify(e)); }")   # 初心者ナビを終えた人（初心者は test_TriTime_shoshin.py）
        await pg.evaluate("localStorage.setItem('tritime_banso_koe','0'); localStorage.setItem('tritime_login_test','1'); localStorage.removeItem('tribanso_tritime_iranai')")
        await pg.reload(); await pg.wait_for_selector('#ttLogin', timeout=15000); await pg.wait_for_timeout(3000)
        assert not await pg.query_selector('#tgNavi'), '使う人を選ぶ画面の上に、ナビゲーターの画面が重なっています'
        await pg.click('#lgLater') if await pg.query_selector('#lgLater') else await pg.click('#lgOpen')
        await pg.wait_for_selector('#tgNavi', timeout=15000)
        nv = await pg.inner_text('#tgNavi'); assert 'ナビゲーターのつかさです' in nv and '不必要' not in nv, '自己紹介の画面が違います：' + nv
        await pg.wait_for_selector('#tgYbNo', timeout=9000); nv = await pg.inner_text('#tgNavi'); assert 'とお呼びしてよいですか' in nv, '自己紹介のあと、呼び名を確かめていません：' + nv
        await shot(pg, 'navi_tritime_1.png'); await pg.click('#tgYbNo')
        await pg.wait_for_function("() => /^こちらは、訪問・勤務スケジュール管理システム、トライタイムです。.*つかさがナビゲートします.*「ナビはいらない」/.test(" + MSG + ")", timeout=12000)
        await pg.wait_for_function("() => /使う部署/.test(" + MSG + ")", timeout=15000)
        assert not await pg.query_selector('#tgNavi'), '自己紹介の画面が残っています'
        seen = []
        for _ in range(30):
            seen.append(await pg.evaluate(MSG))
            if len(seen) == 2: await shot(pg, 'navi_tritime_2.png')
            if 'ご紹介は以上です' in seen[-1]: break
            await pg.evaluate("document.querySelector('#tgBansoNext [data-tta=tsugi]').click()"); await pg.wait_for_timeout(300)
        t = ' '.join(seen)
        assert '「予定」' in t and '「キャンセル受付」' in t and '「使い方」' in t and 'ご紹介は以上です' in seen[-1], 'ひと回りの案内が違います：' + t
        assert '仮スケジュール表' not in t, '職員の端末に出ていない「仮スケジュール表」を案内しています'
        await pg.evaluate("""() => { window.__sys = ''; window.TriVoice = window.TriVoice || {}; window.TriVoice.listen = function(o){ window.__lis = o; };
          window.TriSecretaries = { SEC: { tsukasa: { voice: {} } }, ask: function(k, h, o){ window.__sys = k + JSON.stringify(h) + o.extra; return Promise.resolve('つかさ：「キャンセル受付」を押してください。'); } }; }""")
        await pg.click('#tgBansoKao'); await pg.wait_for_function("() => !!window.__lis", timeout=8000)
        await pg.evaluate("() => window.__lis.onText('キャンセルはどこで入れますか')")
        await pg.wait_for_function("() => /「キャンセル受付」を押してください/.test(document.getElementById('tgKikuLog').innerText)", timeout=8000)
        await shot(pg, 'navi_tritime_3.png')
        sy = await pg.evaluate("window.__sys")
        assert sy.startswith('tsukasa') and '【使い方】' in sy and '登録の順番' in sy and '試験 太郎' not in sy and '9001' not in sy, 'あずさに渡す中身が違います：' + str(['【使い方】' in sy, '登録の順番' in sy, '試験 太郎' in sy, '9001' in sy]) + sy[:300]
        assert await pg.evaluate("() => { const a = document.getElementById('tgKiku').getBoundingClientRect(), b = document.getElementById('tgBansoKao').getBoundingClientRect(); return a.top >= 0 && a.left >= b.right; }"), '質問の窓が絵に重なっています'
        await pg.click('#tgKiku [data-k="x"]')
        await pg.set_viewport_size({'width': 390, 'height': 780}); await pg.wait_for_timeout(500); await shot(pg, 'navi_tritime_4.png')
        assert await pg.evaluate("() => [...document.querySelectorAll('#tgBanso, #tgBansoKao, #tgBanso button')].every(e => { const r = e.getBoundingClientRect(); return !r.width || (r.left >= 0 && r.right <= 390 && r.bottom <= 780); })"), 'iPhoneの幅で帯がはみ出しています'
        await pg.evaluate("localStorage.removeItem('tritime_login_test')")
        await pg.set_viewport_size({'width': 1300, 'height': 850}); await pg.reload()
        await pg.wait_for_selector('#tgNavi', timeout=15000); await shot(pg, 'navi_tritime_5.png')
        await pg.click('#tgNaviNo'); await pg.reload(); await pg.wait_for_timeout(5000)
        assert not await pg.query_selector('#tgNavi') and not await pg.is_visible('#tgBanso'), '「案内なしで使う」を押した日に、また出ています'
        assert not s.errs, '画面の中で誤りが出ました：' + s.errs[0]
    finally:
        await s.close()

if __name__ == '__main__':
    sys.exit(run(test, navi=True))
