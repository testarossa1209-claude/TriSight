# -*- coding: utf-8 -*-
"""TriTalk.html 2026-12-23-01（開き直したら空から・会話の記録は消えない）の試験。中継は試験の側で答える。
① 前の版で残っていた会話（35件）があっても、開くと空。会話は1件も失われず、新しい順に出て、押すと全文が出る
② 話して開き直すと空。いまの会話が記録の先頭に入る。何も話さずに開き直しても、空の記録は増えない
③ 2つ開いて別々に話しても、互いの会話が消えない
④ 端末の保存領域がいっぱいのときは、いちばん古い会話から外し、画面で知らせる。画面の中で誤りが起きない"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT

async def test(p):
    s = Screen(); calls = []; tts = []; PASS_WHO = []; errs = []
    async def ai(route):
        b = json.loads(route.request.post_data or '{}'); calls.append(b)
        sysm = b.get('system') or (b.get('messages') or [{}])[0].get('content', '')
        who = 'あずさ' if '「あずさ」' in sysm else ('なぎさ' if '「なぎさ」' in sysm else 'つかさ')
        txt = 'パス' if (who in PASS_WHO and 'はこのように考えます' in json.dumps(b, ensure_ascii=False)) else who + 'の答えです'
        if 'anthropic' in route.request.url:
            body = {'content': [{'type': 'text', 'text': txt}]}
        else:
            body = {'choices': [{'message': {'content': txt}}]}
        await route.fulfill(status=200, content_type='application/json', body=json.dumps(body, ensure_ascii=False))
    async def tt(route):
        tts.append(1); await route.fulfill(status=200, content_type='audio/mpeg', body=b'', headers={'x-tts-route': 'vertex'})
    pg = await s.open(p, 'TriTalk.html')
    await pg.route('**/api/openai*', ai); await pg.route('**/api/anthropic*', ai); await pg.route('**/api/tts*', tt)
    # 保存（localStorage）を確かめるため、file:// ではなく手元の http で開く
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT); H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    await pg.goto('http://127.0.0.1:%d/TriTalk.html' % srv.server_address[1]); await pg.wait_for_timeout(1200)
    async def opn(g):
        await g.goto('http://127.0.0.1:%d/TriTalk.html' % srv.server_address[1]); await g.wait_for_timeout(1500)
        if await g.query_selector('#ogGo'): await g.click('#ogGo'); await g.wait_for_timeout(2000)
    async def say(g, x): await g.fill('#txt', x); await g.click('#send'); await g.wait_for_timeout(1000)
    async def ids(): return [c['id'] for c in json.loads(await pg.evaluate("localStorage.getItem('tritalk_convs_v1')"))['convs']]
    try:
        # ①
        await pg.evaluate("""localStorage.setItem('tritalk_convs_v1', JSON.stringify({ convs: Array.from({ length: 35 }, function(_, i){ var n = 35 - i, at = Date.now() - (i + 1) * 86400000; return { id: 'k' + n, at: at, title: '前の話' + n, items: [{ w: 'me', t: '前の話' + n, at: at }, { w: 'azusa', t: '前の答え' + n + 'の全文', at: at }] }; }) }))""")
        await opn(pg); t = await pg.inner_text('#log'); assert '話したい秘書を上から選んで' in t and '前の話' not in t, '開いたとき空になっていません：' + t[:200]
        await pg.click('.gkTab[data-k="log"]'); await pg.wait_for_timeout(400); it = await pg.query_selector_all('#logList .logItem')
        assert len(it) == 35 and '前の話35' in await it[0].inner_text() and '保存庫' in await pg.inner_text('#gk_log'), '前の会話が記録にそろっていません：%d' % len(it)
        await s.shot('body', 'tritalk_hozonko_2.png'); await it[34].click(); await pg.wait_for_timeout(300); assert '前の答え1の全文' in await pg.inner_text('#log'), '古い会話の全文が出ません'
        # ②
        await opn(pg); await say(pg, '今日の段取りを相談したい'); assert len(await ids()) == 36, '30件を超えると古い会話が消えています'
        await opn(pg); assert '今日の段取り' not in await pg.inner_text('#log'); await s.shot('body', 'tritalk_hozonko_1.png'); await opn(pg)
        await pg.click('.gkTab[data-k="log"]'); await pg.wait_for_timeout(400); it = await pg.query_selector_all('#logList .logItem')
        assert len(it) == 36 and '今日の段取りを相談したい' in await it[0].inner_text(), '話した会話が先頭にないか、空の記録が増えています：%d' % len(it)
        await pg.click('#gk_log .gkClose')
        # ③
        g2 = await pg.context.new_page(); await g2.route('**/api/openai*', ai); await g2.route('**/api/anthropic*', ai); await g2.route('**/api/tts*', tt); await opn(g2)
        await say(pg, '一つ目の窓の話'); await say(g2, '二つ目の窓の話'); await say(pg, '一つ目の窓の続き')
        d = await pg.evaluate("localStorage.getItem('tritalk_convs_v1')"); assert all(x in d for x in ['一つ目の窓の話', '二つ目の窓の話', '一つ目の窓の続き']) and len(await ids()) == 38, '2つ開くと会話が消えます'
        await g2.close()
        # ④
        await opn(pg); await pg.evaluate("""(function(){ var o = Storage.prototype.setItem; Storage.prototype.setItem = function(k, v){ if(k === 'tritalk_convs_v1' && JSON.parse(v).convs.length > 37) throw new Error('full'); return o.call(this, k, v); }; window.__st = []; new MutationObserver(function(){ window.__st.push(document.getElementById('st').textContent); }).observe(document.getElementById('st'), { childList: true, characterData: true, subtree: true }); })()""")
        await say(pg, 'いっぱいのときの話'); a = await ids(); d = await pg.evaluate("localStorage.getItem('tritalk_convs_v1')")
        assert 'いっぱいのときの話' in d and 'k1' not in a and 'k3' in a and any('いちばん古い会話を' in x for x in await pg.evaluate('window.__st')), 'いっぱいのときの扱いが違います：' + str(a[-3:])
        assert not s.errs, '画面の中で誤り：' + ' / '.join(s.errs)
        print('開き直しで空・記録は消えない・2つ開いても残る・いっぱいのときの知らせ を確認')
    finally:
        await s.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
