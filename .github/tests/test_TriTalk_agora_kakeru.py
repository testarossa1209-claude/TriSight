# -*- coding: utf-8 -*-
"""トライトークの「アゴラに掛ける」（2026-12-25・宏史さんの決定）の試験。中継は試験の側で答える
① 本体の契約の印がある端末にだけボタンが出る。4つ目の札「みんな」は無い
② 押すと、直近の問いと秘書の答えが議題の下書きとして本体のアゴラの欄に入る。3人が席に着いている。住所（URL）に中身は出ず、受け取った中身は端末から消える
③ 会議は勝手に始まらない（AIを呼ばない）。「送る」を押すと始まり、3人が順に答える
④ 会話が空なら、欄が空のままアゴラが開く
⑤ 「アゴラに掛けて」でも同じ。「アゴラに掛けたらどうなりますか」はふつうの問い、発掘の頼みは発掘が先
⑥ 「みんな、〜」は、これまでどおり3人が順に答える
⑦ 印の名前は「残りの2人も意見を出す」。画面の中で誤りが出ない"""
import sys, os, json, threading, http.server, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT, SHOTS

def serve():
    """画面どうしの受け渡し（localStorage）を確かめるため、本番と同じく http で開く"""
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    v = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT)); v.daemon_threads = True
    threading.Thread(target=v.serve_forever, daemon=True).start(); return 'http://127.0.0.1:%d/TriTalk.html' % v.server_address[1]
URL = serve()

async def prep(p, ok=True):
    s = Screen(); s.ai = []
    pg = await s.open(p, 'TriTalk.html', w=1300); ctx = pg.context
    async def ans(route):
        if route.request.method == 'POST': s.ai.append(route.request.post_data or '')
        t = '試験の答えです。'
        await route.fulfill(status=200, content_type='application/json', body=json.dumps({'content': [{'type': 'text', 'text': t}], 'choices': [{'message': {'content': t}}]}))
    async def tts(route): await route.fulfill(status=500, content_type='application/json', body='{"error":"x"}')
    async def gate(route): await route.fulfill(status=200, content_type='application/json', body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    for t in (ctx,):
        await t.route('**/api/openai*', ans); await t.route('**/api/anthropic*', ans); await t.route('**/api/tts*', tts); await t.route('**/api/gate*', gate)
    await ctx.add_init_script("localStorage.setItem('trisight_access_code','TEST');localStorage.setItem('trisight_open_trisight%s','1');" % ('' if ok else '_x'))
    ctx.on('page', lambda q: q.on('pageerror', lambda e: s.errs.append(str(e))))
    await pg.goto(URL); await pg.wait_for_timeout(1500)
    if await pg.query_selector('#ogGo'): await pg.click('#ogGo'); await pg.wait_for_timeout(1500)
    return s, pg

async def say(pg, t, ms=1500):
    await pg.fill('#txt', t); await pg.click('#send'); await pg.wait_for_timeout(ms)

async def kakeru(pg, act):
    async with pg.context.expect_page(timeout=15000) as w: await act()
    q = await w.value; url0 = q.url; await q.wait_for_function("document.getElementById('tkTitle') && document.getElementById('tkTitle').textContent === 'アゴラ'", timeout=20000); await q.wait_for_timeout(700)
    return q, url0

async def test(p):
    # ① 契約の印が無い
    s, pg = await prep(p, False)
    assert not await pg.query_selector('#agoraGo') and not await pg.query_selector('#sec_all'), '本体の契約が無いのに「アゴラに掛ける」が出ています'
    await say(pg, 'アゴラに掛けて'); assert len(s.ai) == 1, '契約が無いとき、ふつうの問いとして答えていません'
    await s.close()
    # ①⑦
    s, pg = await prep(p); top = await pg.inner_text('#secs')
    assert 'アゴラに掛ける' in top and 'みんな' not in top, '札の並びが違います：' + top
    assert '残りの2人も意見を出す' in await pg.inner_text('.tools') and 'ほかの秘書' not in await pg.inner_text('body'), '印の名前が替わっていません'
    # ④ 空のまま
    q, _ = await kakeru(pg, lambda: pg.click('#agoraGo'))
    # 2026-12-30：アゴラへ掛けて開いたときは、あずさの挨拶の画面を出さない（「送る」がふさがれていた）
    await q.wait_for_timeout(1500); assert not await q.evaluate("!!(document.getElementById('tgNavi') && document.getElementById('tgNavi').getClientRects().length)"), 'アゴラの上に、あずさの挨拶が重なっています'
    assert await q.input_value('#tkText') == '' and not s.ai, '会話が空なのに何か入っています'
    await q.close()
    # ②③
    await say(pg, 'なぎさ、来年の人材確保の進め方を考えて'); n = len(s.ai); assert n == 1
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'agora_kakeru_1.png'))
    q, url0 = await kakeru(pg, lambda: pg.click('#agoraGo')); v = await q.input_value('#tkText')
    assert v.startswith('議題：') and '来年の人材確保の進め方を考えて' in v and 'なぎさ：試験の答えです。' in v, '議題の下書きが違います：' + v
    assert '人材' not in url0 + q.url and '%E4%BA%BA' not in url0 + q.url and '#agora' not in q.url, '住所に中身が出ています：' + url0
    assert await q.evaluate("localStorage.getItem('tritalk_to_agora')") is None, '受け取った中身が端末に残っています'
    # 2026-12-25-02：使う人の席（#agMe）が並んだので、秘書の席だけを数える。使う人も席に着いている（送ると一緒に話す会議になる）
    assert await q.evaluate("document.querySelectorAll('#agBar .ag-seat.on:not(#agMe)').length") == 3, '3人が席に着いていません'
    assert await q.evaluate("document.getElementById('agMe').classList.contains('on')"), '使う人が席に着いていません'
    await q.wait_for_timeout(1500); assert len(s.ai) == n, '送っていないのに会議が始まりました'
    if SHOTS: await q.screenshot(path=os.path.join(SHOTS, 'agora_kakeru_2.png'))
    await q.click('#tkSend')
    for _ in range(40):
        if len(s.ai) >= n + 3: break
        await q.wait_for_timeout(250)
    assert len(s.ai) >= n + 3, '「送る」を押しても3人が答えません：%d' % (len(s.ai) - n)
    await q.close()
    # ⑤
    n = len(s.ai); q, _ = await kakeru(pg, lambda: say(pg, 'これ、アゴラに掛けて。', 300)); v = await q.input_value('#tkText')
    assert '来年の人材確保' in v and 'アゴラに掛けて' not in v and len(s.ai) == n, '「アゴラに掛けて」の動きが違います：' + v
    await q.close()
    k = len(pg.context.pages); await say(pg, 'アゴラに掛けたらどうなりますか'); assert len(s.ai) == n + 1 and len(pg.context.pages) == k, 'ふつうの問いなのにアゴラを開きました'
    # ⑥
    n = len(s.ai); await say(pg, 'みんな、どう思いますか', 3000)
    assert len(s.ai) == n + 3 and await pg.evaluate("document.querySelectorAll('.sec.on').length") == 3, '「みんな」の動きが変わりました：%d' % (len(s.ai) - n)
    assert not s.errs, '画面の中で誤り：' + str(s.errs[:3])
    await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
