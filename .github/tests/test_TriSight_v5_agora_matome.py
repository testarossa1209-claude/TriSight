# -*- coding: utf-8 -*-
"""トライサイト本体 2026-12-24-03（TriAgora.js 1.8.2）の試験：同じ議題は引き出しに1件だけ
（宏史さんの指摘 2026-12-24「未読の3つは同じ議題。無駄でしょ。一つでいいよ」）
① 同じ議題の報告が3件＋別の議題1件 → 札は「未読2」、引き出しは2件。出るのは一番新しい回
② 新しい回を読むと古い回の「●」も外れる。記録は3件とも残り、中身も読める　③ 判断待ちも1件に数える
④ 一番新しい回が途中で止まっていて、前に終わった回があれば、終わった方を出す"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT, SHOTS
from test_TriSight_v5_agora import INIT, UNLOCK

def rec(i, at, topic, state='done'):
    return {'id': i, 'at': at, 'end': at, 'mode': 'back', 'who': ['azusa', 'nagisa'], 'obs': '', 'topic': topic, 'src': [], 'sum': '総意\n中身' + i + '。\n根拠\n試験。\n割れた点\n無し。', 'third': '試験の意見', 'state': state, 'seen': False, 'log': [{'k': 'azusa', 'r': 1, 't': '意見', 'at': at}]}

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriSight_v5.html'); await pg.add_init_script(INIT)
    async def tt(route): await route.fulfill(status=200, content_type='audio/mpeg', body=b'')
    await pg.route('**/api/tts*', tt)
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT)); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start(); ev = pg.evaluate
    async def opn():
        await pg.goto('http://127.0.0.1:%d/TriSight_v5.html' % srv.server_address[1]); await pg.wait_for_timeout(1000); await ev(UNLOCK); await pg.wait_for_timeout(1500)
    async def put(rs):
        await ev("(rs)=>{Object.keys(localStorage).forEach(k=>{if(k.indexOf('trisight_agora_r_')===0)localStorage.removeItem(k);}); rs.forEach(r=>localStorage.setItem('trisight_agora_r_'+r.id,JSON.stringify(r)));}", rs); await opn()
    try:
        await opn(); await ev("localStorage.setItem('__relay','lap')"); await put([rec('old1', 1000, '夜勤の負担を減らす案'), rec('old2', 2000, '夜勤の負担を減らす案。'), rec('new3', 3000, '夜勤の負担を、減らす案'), rec('oth4', 1500, '研修の進め方')])
        assert await pg.inner_text('#agLeft') == 'アゴラ　未読2', '①' + await pg.inner_text('#agLeft')
        await pg.click('#agLeft'); t = await pg.inner_text('#agDraw'); assert await pg.locator('#agDraw .ag-item').count() == 2 and '前の2回' in t, '①' + t
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'matome_1.png'))
        await pg.click('#agDraw .ag-item >> nth=0'); await pg.wait_for_timeout(300); assert '中身new3' in await pg.inner_text('#agLog'), '①一番新しい回が出ていません'
        assert await ev("['old1','old2','new3','oth4'].map(function(i){return TriAgora.load(i).seen;})") == [True, True, True, False], '②「●」'
        assert await pg.inner_text('#agLeft', timeout=2000) == 'アゴラ　未読1・判断待ち1', '③' + await pg.inner_text('#agLeft')
        await pg.click('#agBar button:has-text("報告と記録")'); assert await pg.locator('#agLog .ag-item').count() == 4, '②記録が減っています'
        await put([rec('done1', 1000, '送迎の組み方'), rec('fail2', 2000, '送迎の組み方', 'fail')])
        await pg.click('#agLeft'); assert await pg.locator('#agDraw .ag-item').count() == 1; await pg.click('#agDraw .ag-item >> nth=0'); await pg.wait_for_timeout(300)
        assert '中身done1' in await pg.inner_text('#agLog'), '④'
        assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
    finally:
        await s.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
