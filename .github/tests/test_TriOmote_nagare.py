# -*- coding: utf-8 -*-
"""表の施策づくり（試作）TriOmote.html の試験（2026-12-31）。中継は試験の側で答える（段の決まりは中継の lib/omoteDan.js）
① ひと言→聞き返し→確かめの質問→比べ読み。比べ終わるまで、作り手の名前を出さない。問題の当たり外れを先に聞く
② 貼ったキャッチボールの案も、伏せて並ぶ。選ぶと作り手と合否が出て、記録に残る
③ 材料が足りないときは、解決策を出さず「1つだけ確かめて」と返す
④ 途中で止まったら理由が出て、済んだ所の続きから進む。読み込み直しても残る
⑤ AIの答えの中のタグは働かない。iPhoneの幅ではみ出さない"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
J = lambda o: json.dumps(o, ensure_ascii=False)
KATA = ['一手', '理由', 'だめなときの次の手', '誰が', 'いつまでに', '費用', '人手', 'やめる条件', '当たりの見分け方']
an = lambda t: dict({k: k + 'の中身' for k in KATA}, **{'一手': t, '根拠の見つからない数字': []})
IT = {'p1': '紹介元へ会社案内を1枚届ける', 'p2': '受けられる曜日を紹介元へ伝える', 'p3': '断った件数を社長が聞き取る', 'z': '紹介してくれた方へ、その後の様子を電話で一言伝える'}
KM = {'kekka': '決まった', 'naze': '', 'mondai': '紹介した後どうなったかが、紹介元に届いていない', 'deguchi': '前に紹介してくれた所から、また紹介が来る', 'konkyo': ['紹介が来ない'], 'iki': 'アゴラ', 'ko': '', 'riyu': '', 'hoka': '', 'kawaru': '', 'mieru': [], 'mienai': [], 'itte': {'miru': '', 'wake': []}, 'toi': []}

async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox']); errs = []; fail = {'s': 1}; mie = [False]; sent = []
    def tsugi(d):
        z = lambda k: k in d
        if not z('q1'): return {'ai': ['q1']}
        if not z('a1'): return {'kiku': 'a1', 'toi': [{'q': '最近、紹介の依頼を断ったことはありますか。', 'rei': ['ある', 'ない']}, {'q': '前に紹介してくれた所へ、その後の様子を伝えていますか。', 'rei': ['伝えている', '伝えていない']}]}
        for l in (['m1', 'm2', 'm3'], ['c1']):
            m = [k for k in l if not z(k)]
            if m: return {'ai': m}
        if not z('h1'): return {'kiku': 'h1', 'toi': [{'q': '前に紹介してくれた所から、最近、電話はありましたか。', 'rei': ['あった', '無かった']}]}
        if not z('d1'): return {'ai': ['d1']}
        if mie[0]: return {'fin': '見えない'}
        for l in (['s'], ['p1', 'p2', 'p3'], ['g.t1'], ['g.s1'], ['z']):
            m = [k for k in l if not z(k)]
            if m: return dict({'ai': m}, **({'fuda': '争点を選ぶ'} if m[0][:2] == 'g.' else {}))
        return {'fin': '解決策'}
    async def gate(r):
        if r.request.method == 'OPTIONS': await r.fulfill(status=200, headers=H); return
        q = json.loads(r.request.post_data or '{}'); pl = q.get('payload') or {}
        ok = lambda o: r.fulfill(status=200, content_type='application/json', headers=H, body=J(dict({'ok': True}, **o)))
        if q.get('task') != 'omote': await ok({}); return
        ki = [{'m': 'x', 'i': 100, 'o': 50}]; sent.append(pl)
        if pl.get('op') == 'katachi': await ok({'x': an('挨拶回りの回数を増やす'), 'kiroku': ki}); return
        d = {x['s']: x['t'] for x in pl['done']}; st = pl.get('step')
        km = dict(KM, **({'kekka': '見えない', 'riyu': '何がうまくいかないのかが、まだ分かりません。', 'itte': {'miru': '今週、いちばん手が止まった場面を1つ思い出す', 'wake': [{'a': '人が足りない場面', 'i': '仕事の回し方'}]}} if mie[0] else {}))
        if st:
            assert st in tsugi(d).get('ai', []), '頼んではいけない段を頼んでいます：' + st
            if fail.get(st): fail[st] -= 1; await r.fulfill(status=502, content_type='application/json', headers=H, body=J({'error': '試験の失敗'})); return
            x = an(IT[st]) if st in IT else {'割れている': True, '質問': '前に紹介してくれた所から、最近、電話はありましたか。', '急ぎ': {}} if st == 'c1' else {'事実': [{'内容': '<img src=x onerror="window.__ng=1">調べた中身', 'ページ名': '試験の省', 'url': 'https://example.go.jp/a', '時点': '2026年'}], '捨てた数': 1, '見つからなかった問い': []} if st == 's' else {}
            t = 'アゴラの発言' if st[:2] == 'g.' else J(x); d[st] = t; await ok({'step': {'s': st, 't': t}, 'next': tsugi(d), 'kimari': km if 'd1' in d else None, 'kiroku': ki}); return
        await ok({'next': tsugi(d), 'kimari': km if 'd1' in d else None})
    async def shot(pg, f):
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, f), full_page=True)
    async def hiraku(w=1100):
        c = await b.new_context(viewport={'width': w, 'height': 900}, service_workers='block'); await c.route('**/api/**', gate); await c.add_init_script("localStorage.setItem('trisight_access_code','TEST')")
        pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); await pg.goto(base() + 'TriOmote.html'); return pg
    async def osu(pg, t): await pg.click('button:text-is("%s")' % t, timeout=8000)
    haba = "document.documentElement.scrollWidth <= window.innerWidth"
    try:
        pg = await hiraku(); await osu(pg, '紹介が来ない'); await shot(pg, 'omote_1.png'); await osu(pg, 'この内容で相談する')
        await osu(pg, 'ない'); await shot(pg, 'omote_2.png'); await osu(pg, '伝えていない'); await osu(pg, '無かった')
        await pg.wait_for_selector('text=途中で止まりました：試験の失敗'); await pg.reload(); await pg.wait_for_selector('text=前の試しが途中です'); await osu(pg, 'もう一度頼む')
        await pg.wait_for_selector('text=問題を、正しく言い当てていますか'); t = await pg.inner_text('body')
        assert KM['mondai'] in t and '試験の省' in t and '検索の結果に無いページ' in t and not any(x in t for x in IT.values()), '問題の確かめより先に、案が見えています'
        assert not await pg.evaluate('window.__ng') and '<img src=x' in t, 'AIの答えの中のタグが働いています'
        await shot(pg, 'omote_3.png'); await osu(pg, 'はい'); await pg.fill('textarea', 'キャッチボールの案の文'); await osu(pg, '比べ読みを始める'); await pg.wait_for_selector('[data-an=E]')
        t = await pg.inner_text('main'); assert all(x in t for x in IT.values()) and '挨拶回りの回数を増やす' in t and not any(x in t for x in ('あずさ', 'なぎさ', 'つかさ', 'アゴラ', 'キャッチボール')), '選ぶ前に、作り手が分かります'
        await shot(pg, 'omote_4.png'); await pg.click('[data-an]:has-text("%s") button' % IT['z']); await pg.wait_for_selector('text=合格：アゴラで協議した案が選ばれました。')
        t = await pg.inner_text('main'); assert 'いまのキャッチボールの案' in t and 'なぎさの単独案' in t; await shot(pg, 'omote_5.png')
        k = await pg.evaluate("JSON.parse(localStorage.getItem('triomote_kiroku'))"); assert len(k) == 1 and k[0]['atari'] == '当たり' and k[0]['ware'] is True and k[0]['era'] == 'アゴラで協議した案' and k[0]['kai'] == 13, k
        await osu(pg, '別の困りごとを試す'); mie[0] = True; await osu(pg, '材料が足りない話'); await osu(pg, 'この内容で相談する'); await osu(pg, '分からない'); await osu(pg, '分からない'); await osu(pg, '分からない')
        await pg.wait_for_selector('text=解決策の前に、1つだけ確かめてください'); t = await pg.inner_text('main'); assert '今週、いちばん手が止まった場面' in t and '一手' not in t and not any(x in t for x in IT.values()); await shot(pg, 'omote_6.png')
        await pg.set_viewport_size({'width': 390, 'height': 800}); assert await pg.evaluate(haba), 'iPhoneの幅ではみ出しています'
        assert not errs, errs
    finally:
        await b.close()

if __name__ == '__main__':
    sys.exit(run(test))
