# -*- coding: utf-8 -*-
"""トライサイト本体 2026-12-24-02（TriAgora.js 1.7.1）の試験：アゴラの報告の知らせ（テロップ）
（宏史さんの指摘 2026-12-24「報告が何度もテロップで出る」「報告を読むを押しても消えない。邪魔で読めない」）
① 読んでいない報告が3件あるとき、「報告を読む」を押すと知らせが消え、一覧が見える。1件開いても、ほかの分の知らせは戻ってこない
② 画面を裏にして戻る・離席から戻って触る・開き直す、のどれでも二度と出ない。読んでいない報告は一覧に「●」で残る
③ 「あとで」でも同じ　④ 新しい報告が届いたら、その分だけ出る　⑤ 押さずに開き直したときは出るが、声は1つの報告につき1回だけ"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT, SHOTS
from test_TriSight_v5_agora import INIT, UNLOCK
CLOCK = "(function(){var n=Date.now; window.__skip=0; Date.now=function(){return n.call(Date)+window.__skip;};})();"

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriSight_v5.html'); await pg.add_init_script(INIT); await pg.add_init_script(CLOCK)
    async def tt(route): await route.fulfill(status=200, content_type='audio/mpeg', body=b'')
    await pg.route('**/api/tts*', tt)
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT)); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ev = pg.evaluate; telop = pg.locator('#agReport')
    async def opn():
        await pg.goto('http://127.0.0.1:%d/TriSight_v5.html' % srv.server_address[1]); await pg.wait_for_timeout(1000); await ev(UNLOCK); await pg.wait_for_timeout(1500)
    async def shot(n):
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, n))
    async def put(ids):   # 中継を通してラップトップへ届いた形で、報告を置く
        rs = [{'id': i, 'at': 1, 'end': 2, 'mode': 'back', 'who': ['azusa', 'nagisa'], 'obs': '', 'topic': '試験の議題' + i, 'src': [], 'sum': '総意\n進める。\n根拠\n試験。\n割れた点\n無し。', 'third': '試験の意見', 'state': 'done',
               'log': [{'k': 'azusa', 'r': 1, 't': '試験の意見です。', 'at': 1}]} for i in ids]
        await ev("(rs)=>{localStorage.setItem('__relay','lap'); localStorage.setItem('__box', JSON.stringify(rs));}", rs)
    async def back():     # 裏にして戻る＋1分以上離れてから触る
        await ev("window.__skip += 120000; document.dispatchEvent(new Event('visibilitychange'))"); await pg.wait_for_timeout(500)
        await ev("window.__skip += 120000"); await pg.mouse.move(300, 300); await pg.mouse.move(320, 320); await pg.wait_for_timeout(500)
    try:
        await opn(); await put(['repa1', 'repa2', 'repa3']); await opn()
        assert await telop.count() == 1, '報告の知らせが出ていません'
        await shot('telop_1.png')
        await pg.click('#agReport button:has-text("報告を読む")'); await pg.wait_for_timeout(300)
        assert await telop.count() == 0, '①「報告を読む」を押しても知らせが消えません'
        t = await pg.inner_text('#agLog'); assert t.count('●') == 3, '①一覧に3件が「●」で出ていません：' + t[:200]
        await pg.click('#agLog .ag-item >> nth=0'); await pg.wait_for_timeout(300)
        assert await telop.count() == 0 and '進める。' in await pg.inner_text('#agLog'), '①1件開いたら、ほかの分の知らせが戻ってきました'
        await shot('telop_2.png')
        await back(); assert await telop.count() == 0, '②戻ったら、また出ました'
        await opn(); await back(); assert await telop.count() == 0, '②開き直したら、また出ました'
        assert await ev("TriAgora.all().filter(function(r){return !r.seen;}).length") == 2, '②読んでいない報告の「●」が消えています'
        await put(['repb1']); await back()
        assert await telop.count() == 1 and '議題repb1' in await telop.inner_text() and '議題repa' not in await telop.inner_text(), '④新しい報告だけが出ていません'
        await pg.click('#agReport button:has-text("あとで")'); await back(); await opn()
        assert await telop.count() == 0, '③「あとで」のあと、また出ました'
        await put(['repc1']); await opn(); await pg.mouse.click(5, 5); await pg.wait_for_timeout(500)
        ring = lambda: ev("(window.__ops||[]).filter(function(x){return x==='ring';}).length")
        assert await telop.count() == 1 and await ring() == 1, '⑤最初の知らせ'
        await back(); assert await telop.count() == 1 and await ring() == 1, '⑤戻るたびにiPhoneを鳴らしています'
        await opn(); assert await telop.count() == 1 and await ring() == 0, '⑤開き直すたびにiPhoneを鳴らしています'
        assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
    finally:
        await s.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
