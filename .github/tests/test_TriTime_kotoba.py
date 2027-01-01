# -*- coding: utf-8 -*-
"""トライタイムの案内の「言語」ボタン（2027-01-02 8:34〜8:38・宏史さんの指示）の試験
① 誰が何語を話すかが TriSecretaries.js と同じ。使えるのは日本語と英語だけで、ほかは「準備中」
② 英語を選ぶと、ひと続きの案内の全部の文が「上に英語・下にもとの日本語」になり、声は英語だけ（訳の書き忘れがあれば落ちる）
③ 「日本語」で元に戻る。選んだ言語は開き直しても残る　④ 英文の中のボタンの名前が画面にある　⑤ 帯が画面からはみ出さない　⑥ 出るのは野木画面を登録した端末だけ（8:48 の指示）"""
import sys, os, re
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, SHOTS, ROOT
import test_TriTime_annai as A
from test_TriTime_annai import hiraku, osu, MSG, OBI
import test_TriTime_shoshin as S
SUB = "document.getElementById('tgBansoSub').innerText"
JA = re.compile('[ぁ-んァ-ヶ一-龠]')
async def shot(pg, f):
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(400); await pg.screenshot(path=os.path.join(SHOTS, f))
async def erabu(pg, k): await pg.click('#ttkBtn'); await pg.click('#ttkBox [data-ttk=%s]' % k)
async def test(p):
    src = open(os.path.join(ROOT, 'TriTime.html'), encoding='utf-8').read()
    # ⑥ 職員と管理者の端末には出ない。前に英語を選んだ跡が残っていても、日本語のまま
    for hito, aku in (('kanri', hiraku), ('n1', S.aku)):
        b, pg = await aku(p, hito); await pg.evaluate("localStorage.setItem('tritime_kotoba','en')")
        assert not await pg.query_selector('#ttkBtn') and JA.search(await pg.evaluate(MSG)), hito + 'の端末に「言語」が出ています'; await b.close()
    for hito, aku, w, h in (('office', hiraku, 1366, 768), ('office', hiraku, 390, 844)):
        b, pg = await aku(p, hito, w, h)
        assert await pg.evaluate("TriTimeKotoba.ima()") == 'ja' and JA.search(await pg.evaluate(MSG)), '初めから英語になっています'
        # ①
        await pg.evaluate("TriBanso.parts()")
        x = await pg.evaluate("() => TriTimeKotoba.HYO.map(h => { const S = TriSecretaries.SEC, k = Object.keys(S).find(a => S[a].name === h[3]); return [h[0], h[4], TriSecretaries.HANASU ? TriSecretaries.HANASU[k].includes(h[0]) : null]; })")
        if x[0][2] is None:
            sec = open(os.path.join(ROOT, 'TriSecretaries.js'), encoding='utf-8').read(); M = dict(re.findall(r"(\w+): \[((?:'\w+'(?:, )?)+)\]", sec[sec.index('var HANASU'):].split('\n')[0]))
            N = {'あずさ': 'azusa', 'なぎさ': 'nagisa', 'つかさ': 'tsukasa', 'えりさ': 'erisa'}
            for k, n in await pg.evaluate("TriTimeKotoba.HYO.map(h => [h[0], h[3]])"): assert "'%s'" % k in M[N[n]], '%s は %s を話せません' % (n, k)
        assert [a[0] for a in x if a[1]] == ['ja', 'en'] and len(x) == 9, x
        await pg.click('#ttkBtn'); assert await pg.is_visible('#ttkBox') and await pg.locator('#ttkBox button:disabled').count() == 7
        r = await pg.evaluate("() => { const q = document.getElementById('ttkBox').getBoundingClientRect(); return [q.left >= 0, q.right <= innerWidth + 1, q.bottom <= innerHeight]; }"); assert all(r), (hito, r)
        await shot(pg, 'kotoba_%d_mado.png' % w); await pg.evaluate("window.__koe.log = []"); await pg.click('#ttkBox [data-ttk=en]')
        await pg.wait_for_function("() => /^Welcome/.test(" + MSG + ")", timeout=5000); assert not await pg.is_visible('#ttkBox')
        # ②④
        L = []
        for _ in range(60):
            t, s = await pg.evaluate("[" + MSG + "," + SUB + "]"); L.append(t)
            k = await pg.evaluate("t => TriTimeKotoba.koe(t)", t)
            assert not JA.search(k) and 'undefined' not in t, '英語になっていない文：' + t
            assert JA.search(s) and '準備中' not in s, 'もとの日本語が出ていません：%s ／ %s' % (t, s)
            for n in re.findall(r'「([^」]+)」', t): assert '「%s」' % n in s, '英文と日本語で、名前が違います：%s ／ %s' % (t, s)
            o = await pg.evaluate(OBI); assert o[1] and o[2] and o[0] < 0.42, (hito, o, t)
            if len(L) in (1, 3): await shot(pg, 'kotoba_%d_%d.png' % (w, len(L)))
            if not await pg.query_selector('#tgBansoNext [data-tta=tsugi]') or t.startswith("That's the end"): break
            await osu(pg, 'tsugi'); await pg.wait_for_function("t => " + MSG + " !== t", arg=t, timeout=6000)
        K = await pg.evaluate("window.__koe.log"); print(hito, len(L), '文', '声', len(K), '｜', L[0][:60], '｜', L[-1][:50]); assert K and not [q for q in K if JA.search(q)], [q for q in K if JA.search(q)][:3]
        assert len(L) >= 10, L
        # ③
        await pg.evaluate("window.__koe.log = []"); await erabu(pg, 'ja'); await pg.wait_for_function("() => /[ぁ-ん]/.test(" + MSG + ")", timeout=5000)
        assert await pg.evaluate("document.getElementById('ttkBtn').textContent") == '🌐 言語'
        await erabu(pg, 'en'); assert await pg.evaluate("localStorage.getItem('tritime_kotoba')") == 'en'; assert not pg.errs, pg.errs[:3]; await b.close()
if __name__ == '__main__': sys.exit(run(test, navi=True))
