# -*- coding: utf-8 -*-
"""トライサイト本体 2026-12-24-04（TriAgora.js 1.9）の試験：アゴラで話したことを起案の材料にする・最後に起案者へ再提案する
（宏史さんの決定 2026-12-24「情報として利用するかどうかはトライサイトが決める」「最終的に起案者に再提案（AIの総意）として出す」）
① 気軽な話の途中でも「起案の材料にする」で本体のベース資料に入る。前から書いてあった資料は残る。話す前に押しても何も入らない
② 同じ会話をもう一度入れたら入れ替わる（二重にならない）　③ まとめのある会議からも入る。第三者の指摘も渡る。別の会議は後ろに足される
④ 材料があるときだけ、関所・あずさ・なぎさ・つかさに扱いの決まりが渡る。無いときは1字も足さない　⑤ 「利用する・却下する・再考させる」の欄は出ない"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT, SHOTS
from test_TriSight_v5_agora import INIT, UNLOCK
from test_TriSight_v5_gate_retry import GOOD

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriSight_v5.html'); await pg.add_init_script(INIT); ev = pg.evaluate
    async def tt(route): await route.fulfill(status=200, content_type='audio/mpeg', body=b'')
    await pg.route('**/api/tts*', tt)
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT)); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ref = lambda: ev("document.getElementById('referenceInput').value")
    async def shot(n):
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, n))
    async def say(t):
        await pg.fill('#tkText', t); await pg.click('#tkSend'); await pg.wait_for_timeout(1000)
    async def flow():   # 本体を最後まで回し、4か所へ渡った指示を返す
        await ev("(g)=>{ window.__sys=[]; var of=window.fetch; window.fetch=function(u,o){ var s=String((u&&u.url)||u); if(/api\\/(anthropic|openai)/.test(s)){ var b=JSON.parse(o.body), a=/anthropic/.test(s), y=a?b.system:b.messages[0].content; window.__sys.push(y); var t=y.indexOf('TriSight®の関所です')>=0?g:'試験の出力'; return Promise.resolve(new Response(JSON.stringify(a?{content:[{type:'text',text:t}],stop_reason:'end_turn'}:{choices:[{message:{content:t},finish_reason:'stop'}]}),{status:200,headers:{'Content-Type':'application/json'}})); } return of.apply(this,arguments); }; }", GOOD)
        await ev("(function(){document.getElementById('purpose').value='目的';document.getElementById('situation').value='立ち位置';document.getElementById('input').value='試験の報告書を作成してください。';})()")
        await pg.click('#btn')
        for x in 'ANT': await pg.wait_for_selector('#stage%s .ho-go' % x, timeout=20000); await pg.click('#stage%s .ho-go' % x)
        await pg.wait_for_timeout(300); return await ev("window.__sys")
    try:
        await pg.goto('http://127.0.0.1:%d/TriSight_v5.html' % srv.server_address[1]); await pg.wait_for_timeout(1200); await ev(UNLOCK)
        await ev("document.getElementById('referenceInput').value='前からの資料'")
        await pg.click('#tkOpen'); await say('あずさ、アゴラで話そ')
        await pg.click('#agBar button:has-text("起案の材料にする")'); assert await ref() == '前からの資料' and 'まだありません' in await pg.inner_text('#tkStatus'), '①話す前に入っています'
        await say('夜勤の負担が気になっている'); await pg.click('#agBar button:has-text("起案の材料にする")'); await pg.wait_for_timeout(300)
        t = await ref(); assert t.startswith('前からの資料\n\n【アゴラで話したこと（参考情報）】') and '夜勤の負担が気になっている' in t and '事実ではありません' in t and t.endswith('ここまで】'), '①' + t
        assert await pg.is_visible('#referenceInput') and not await pg.is_visible('#tkPanel') and any('ベース資料' in d for d in s.dialogs), '①本体の欄が見えていません'
        await shot('zairyo_1.png')
        await pg.click('#tkOpen'); await say('人を増やすのは難しい'); await pg.click('#agBar button:has-text("起案の材料にする")'); await pg.wait_for_timeout(300)
        t = await ref(); assert t.count('会議の印：') == 1 and '人を増やすのは難しい' in t and t.startswith('前からの資料'), '②二重に入っています：' + t
        # ③⑤
        await pg.click('#tkOpen'); await pg.click('#agBar button:has-text("まとめる")'); await pg.wait_for_timeout(1500)
        L = await pg.inner_text('#agLog'); assert '上申中' not in L and '却下する' not in L and await pg.locator('.ag-zeus').count() == 0, '⑤判断の欄が出ています'
        await pg.locator('.ag-mat').scroll_into_view_if_needed(); await shot('zairyo_2.png')
        await pg.click('.ag-mat button'); await pg.wait_for_timeout(300); t = await ref(); assert '〔AIのまとめ〕' in t and '第三者の印' in t and '〔起案者が話したこと〕' in t and t.count('会議の印：') == 1, '③' + t
        # ④
        y = await flow(); assert len(y) == 4 and all('【アゴラで話したことの扱い】' in x for x in y), '④扱いの決まりが渡っていません：%s' % [x[:40] for x in y]
        assert '■ アゴラの情報の扱い' in y[1] and '■ アゴラの情報の点検' in y[2] and '■ 起案者への再提案（AIの総意）' in y[3] and '意見が割れた点' in y[3], '④'
        await ev("document.getElementById('referenceInput').value='ふつうの資料'")
        y = await flow(); assert len(y) == 4 and not any('アゴラ' in x for x in y), '④材料が無いのに足しています'
        assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
    finally:
        await s.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
