# -*- coding: utf-8 -*-
"""起案の伴走（TriKian.js・2026-12-30-16）の試験。あずさの返事は試験の側で決めて返す
① 目的：ひと言に対して1問ずつ聞き、文に仕上げる。「これでよい」を押すまで欄に入らない。言っていない数字は画面に出る
② 立ち位置：「立ち位置」という言葉で聞かない（返事に入っていたら、決めてある質問に替える）
③ 「まだ分からない」には、仮の答えを勧めるよう頼む。選択肢は押すだけで答えになる。決まらないことは文に残る。質問は5問まで（分からないの後の聞き直しは2回まで数えない）
⑦ インプットの話の中で目的を変えると決まったら、目的の欄に戻る
④ 返事が届かないときは、別のAIに切り替えずに知らせ、答えを消さない。もう一度頼める
⑤ 実行の前に、食い違いと足りない所が出る。直せる。「このまま進む」で実行へ進める（実行は止めない）
⑥ ナビ無しでも、欄のボタンから使える"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS
MSG = "document.getElementById('tgBansoMsg').innerText"
async def shot(pg, f):
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(700); await pg.screenshot(path=os.path.join(SHOTS, f))
def A(q='', rei=(), bun='', n=(), ok=False, era=(), mokuteki=False): return json.dumps({'質問': q, '選択肢': list(era), '目的を直す': mokuteki, '例': list(rei), '文案': bun, '分からないこと': list(n), '仕上がり': ok}, ensure_ascii=False)

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriSight_v5.html', w=1300, h=900); kotae = []; okutta = []
    async def ai(route):
        if route.request.method == 'OPTIONS': await route.fulfill(status=200, headers={'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*'}); return
        okutta.append(json.loads(route.request.post_data)); x = kotae.pop(0) if kotae else 500
        if x == 500: await route.fulfill(status=500, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body='{"error":"試験の失敗"}'); return
        await route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps({'choices': [{'message': {'content': x}}], 'content': [{'type': 'text', 'text': x}]}))
    async def q(w): await pg.wait_for_function("w => { const e = document.querySelector('#tkn .q'); return !!e && e.innerText.indexOf(w) >= 0; }", arg=w, timeout=8000)
    async def kotaeru(t): await pg.fill('#tknA', t); await pg.click('#tkn button:has-text("答える")')
    val = lambda k: pg.evaluate("k => document.getElementById(k).value", k)
    try:
        for v in ('openai', 'anthropic'): await pg.context.route('**/api/' + v + '*', ai)
        async def gate(route): await route.fulfill(status=200, content_type='application/json', body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
        await pg.context.route('**/api/gate*', gate)
        await pg.evaluate("localStorage.setItem('trisight_banso_koe','0')")
        await pg.reload(); await pg.wait_for_timeout(800); await s.unlock()
        await pg.click('#tgNaviGo', timeout=15000); await pg.wait_for_function("() => document.getElementById('tgNaviMsg').innerText === 'ご案内は、必要ですか？'", timeout=5000); await pg.click('#tgNaviGo')
        await pg.wait_for_selector('.launch-btn.tgGlow', timeout=8000); await pg.click('.launch-btn')
        # ① 目的
        await q('いちばん困っていること'); assert await pg.locator('.tkn').count() == 1, '窓がいくつも開いています'
        await pg.wait_for_selector('#tknA.tgGlow', timeout=5000); await shot(pg, 'kian_1.png')
        kotae += [A('いつごろから、何人くらい辞めていますか。', ['今年に入って3人', '去年から毎月1人'])]
        await kotaeru('職員がすぐ辞める'); await q('何人くらい'); await shot(pg, 'kian_2.png')
        assert '達成したい目的' in okutta[-1]['messages'][0]['content'] or '達成したい目的' in okutta[-1].get('system', ''), '欄の決まりが渡っていません'
        kotae += [A('どうなれば、終わったと言えますか。')]; await kotaeru('訪問看護で今年3人'); await q('終わったと言えますか')
        kotae += [500]; n = len(okutta); await kotaeru('一年間、誰も辞めないこと')
        await pg.wait_for_selector('#tkn button:has-text("もう一度頼む")', timeout=8000)
        assert len(okutta) == n + 1, '黙って別のAIに頼み直しています'; assert await pg.input_value('#tknA') == '一年間、誰も辞めないこと', '答えが消えました'
        await pg.wait_for_function("() => /もう一度頼む/.test(" + MSG + ")", timeout=5000)
        kotae += [A('', [], '訪問看護の部署で、今年3人が辞めている。2027年末まで1年間、誰も辞めない状態を達成とする。', ['誰が確かめるか'], True)]
        await pg.click('#tkn button:has-text("もう一度頼む")'); await q('合っていますか')
        assert await val('purpose') == '', '確かめる前に、欄に入っています'
        assert (await pg.inner_text('#tkn .ki')).endswith('：2027'), '言っていない数字の知らせが違います：' + await pg.inner_text('#tkn .ki')
        await shot(pg, 'kian_3.png')
        await pg.click('#tkn button:has-text("違う所がある")'); await q('どこが違いますか'); kotae += [A('', [], '直した目的。', ['誰が確かめるか'], True)]; await kotaeru('期限は決めていません'); await q('合っていますか')
        await pg.click('#tkn button:has-text("これでよい")'); assert await val('purpose') == '直した目的。\nまだ分からないこと：誰が確かめるか。', await val('purpose')
        # ② 立ち位置
        await q('どういう間柄'); assert '立ち位置' not in await pg.inner_text('#tkn'), '立ち位置という言葉で聞いています'
        kotae += [A('あなたの立ち位置はどこですか。')]; await kotaeru('社長です'); await q('ご自分の目で見たこと')
        assert '直した目的' in json.dumps(okutta[-1], ensure_ascii=False), '目的が渡っていません'
        # ③ 分からないとき・選択肢・問いの数
        SYS = lambda: json.dumps(okutta[-1], ensure_ascii=False)
        kotae += [A('お金はいくらまで。', era=['50万円まで', '100万円まで'])]; await kotaeru('会議で聞いた'); await q('お金はいくらまで')
        assert await pg.locator('#tkn .era button').count() == 2, '選択肢が出ていません'; await shot(pg, 'kian_5.png')
        kotae += [A('仮に50万円としませんか。', era=['仮に50万円として進める', '決めずに進める'])]; await pg.click('#tkn button:has-text("まだ分からない")'); await q('仮に50万円')
        assert '仮の答えを1つ勧める質問をして' in SYS(), '仮の答えを勧めるよう頼んでいません'; await shot(pg, 'kian_6.png')
        kotae += [A('もう一つ。')]; await pg.click('#tkn .era button >> nth=0'); await q('もう一つ')
        assert '仮に50万円として進める' in SYS() and '仮の答えを1つ勧める質問をして' not in SYS(), '選んだ答えが渡っていません'
        kotae += [A('さらに。')]; await kotaeru('勤務は変えられる'); await q('さらに')
        kotae += [A('まだ聞きます。', [], '会社の社長。勤務は変えられる。50万円まで（仮）。')]; await kotaeru('ほかは無い'); await q('合っていますか')
        assert not await pg.query_selector('#tkn .ki'), '選んだ数字を、言っていない数字として出しています'
        await pg.click('#tkn button:has-text("これでよい")')
        await q('何を考えてほしい'); kotae += [A(mokuteki=True), A('新しい目的を聞きます。')]; await kotaeru('目的は利用者を増やすことに変える'); await q('新しい目的を聞きます')
        assert '前の目的は、もう使いません' in SYS() and await val('purpose') != '', '目的の欄に戻っていません'
        kotae += [A('', [], '利用者が増えている。', [], True)]; await kotaeru('利用者を増やす'); await q('合っていますか'); await pg.click('#tkn button:has-text("これでよい")')
        await q('何を考えてほしい'); kotae += [A('', [], '辞めない施策を考えてほしい。', [], True)]; await kotaeru('辞めない施策')
        # ⑤ 実行の前
        await q('合っていますか')
        K = lambda a, b: json.dumps({'食い違い': a, '足りない所': b, '分からないまま進む所': ['誰が確かめるか']}, ensure_ascii=False)
        kotae += [K([{'欄': '目的', '内容': '目的に期限がありません。', '質問': 'いつまでの話ですか。'}], [{'欄': '立ち位置', '内容': '見聞きした事実がありません。', '質問': 'あなたの立ち位置は。'}])]
        await pg.click('#tkn button:has-text("これでよい")'); await q('ご覧ください'); await pg.wait_for_selector('#tkn button.go.tgGlow', timeout=5000); await shot(pg, 'kian_4.png')
        await pg.click('#tkn button:has-text("「達成したい目的」を直す")'); await q('いつまでの話'); kotae += [A('', [], '来年9月までに誰も辞めない。', [], True)]; await kotaeru('来年9月'); await q('合っていますか')
        kotae += [K([], [])]; await pg.click('#tkn button:has-text("これでよい")'); await q('見つかりませんでした')
        await pg.click('#tkn button:has-text("このまま進む")'); await pg.wait_for_selector('#btn.tgGlow', timeout=5000)
        assert await pg.is_enabled('#btn') and not await pg.query_selector('#tkn'), '実行へ進めません'
        assert not kotae, '使われなかった返事があります'
        # ⑥ ナビ無し
        await pg.click('#tgBansoSet'); await pg.click('#tgBansoEnd'); await pg.fill('#purpose', '書いてある目的'); kotae += [A('誰が決めますか。')]
        await pg.click('[data-kian="purpose"]'); await q('誰が決めますか'); assert '書いてある目的' in json.dumps(okutta[-1], ensure_ascii=False), '書いてある文を土台にしていません'
        await pg.click('#tkn button:has-text("自分で書く")'); assert await val('purpose') == '書いてある目的'
        assert await pg.evaluate("TriKian.tashita('二十三人と一緒に3年で5割', '23人、三年')") == ['5'], '数字の拾い方が違います'
        assert not s.errs, '画面の中で誤りが出ました：' + s.errs[0]
    finally:
        await s.close()

if __name__ == '__main__':
    sys.exit(run(test, navi=True))
