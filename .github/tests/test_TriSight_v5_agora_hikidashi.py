# -*- coding: utf-8 -*-
"""トライサイト本体 2026-12-24-02（TriAgora.js 1.8.1）の試験：アゴラの引き出し「確認する議題」
（宏史さんの指摘 2026-12-24「報告が何度もテロップで出る」「でかすぎて作業画面にかぶる」「確認するべき議題一覧の引き出しを付けて」）
① 読んでいない報告が3件あっても、大きな知らせは出ない。小さな札「アゴラ　未読3」だけが「秘書と話す」の上に出て、ほかのボタンに重ならない
② 札を押すと引き出しが開いて3件並ぶ。1件押すと引き出しが閉じて中身が読め、その分は「判断待ち」に移る
③ 開き直しても残りは引き出しに残る。アゴラの上の段「確認する議題（○）」からも開け、閉じられる
④ 新しい報告が届くと数が増える　⑤ iPhoneの知らせは1つの報告につき1回だけ　⑥ やり残しが無くなれば札は消え、引き出しは「確認するものはありません」"""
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
    ev = pg.evaluate; chip = lambda: pg.inner_text('#agLeft')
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
        assert await pg.locator('#agReport').count() == 0 and await chip() == 'アゴラ　未読3', '①' + await chip()
        a, b = await pg.locator('#agLeft').bounding_box(), await pg.locator('#tkOpen').bounding_box()
        assert a['height'] < 40 and a['width'] < 260 and a['y'] + a['height'] <= b['y'], '①札が大きいか、ボタンに重なっています：%s %s' % (a, b)
        await shot('hikidashi_1.png'); await pg.click('#agLeft'); await pg.wait_for_timeout(200)
        assert await pg.locator('#agDraw .ag-item').count() == 3, '②引き出しに3件並んでいません'
        await shot('hikidashi_2.png'); await pg.click('#agDraw .ag-item >> nth=0'); await pg.wait_for_timeout(300)
        assert not await pg.is_visible('#agDraw') and '進める。' in await pg.inner_text('#agLog'), '②報告が読めません'
        assert await pg.inner_text('#agTodo') == '確認する議題（3）' and await chip() == 'アゴラ　未読2・判断待ち1', '②数が違います：' + await chip()
        await back(); await opn(); assert await chip() == 'アゴラ　未読2・判断待ち1', '③開き直したら消えました'
        await pg.click('#agLeft')
        await pg.click('#agDraw button:has-text("引き出しを閉じる")'); assert not await pg.is_visible('#agDraw')
        await pg.click('#agTodo'); assert '判断待ち' in await pg.inner_text('#agDraw'), '③上の段から開けません'; await pg.click('#agDraw button:has-text("引き出しを閉じる")'); await pg.click('#tkClose')
        await put(['repb1']); await back(); assert '未読3' in await chip(), '④増えていません：' + await chip()
        await put(['repc1']); await opn(); ring = lambda: ev("(window.__ops||[]).filter(function(x){return x==='ring';}).length")
        assert await ring() == 1, '⑤新しい報告で1回鳴っていません'
        await back(); assert await ring() == 1, '⑤戻るたびに鳴らしています'
        await opn(); assert await ring() == 0, '⑤開き直すたびに鳴らしています'
        await ev("TriAgora.all().forEach(function(r){ r.seen=true; r.zeus={v:'use',at:1}; localStorage.setItem('trisight_agora_r_'+r.id, JSON.stringify(r)); })"); await opn()
        assert await pg.locator('#agLeft').count() == 0, '⑥やり残しが無いのに札が出ています'
        await pg.click('#tkOpen'); await pg.fill('#tkText', 'アゴラの記録を見せて'); await pg.click('#tkSend'); await pg.wait_for_timeout(500); await pg.click('#agTodo')
        assert '確認するものはありません' in await pg.inner_text('#agDraw'), '⑥空の引き出し'
        assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
    finally:
        await s.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
