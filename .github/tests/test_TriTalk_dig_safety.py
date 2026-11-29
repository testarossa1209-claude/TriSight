# -*- coding: utf-8 -*-
"""TriTalk.html の声の発掘（12/2全タク役員会の実演・2026-11-29）の動かす試験。
トライゲイトは試験の側で差し替え（受け取った語・地域・出所を記録し、国交省1件を含む結果を返す）。
① 「神奈川の国交省発出補助金を発掘して」（指名なし）で発掘が始まり、地域＝神奈川県・出所＝国交省で開き、あずさが件数と上の3件を答える
② 「掘って」「調べて」でも始まる
③ 合言葉「のぎです、自動発掘開始」（崩れた聞き取り）で、神奈川県・国交省・タクシーの発掘が始まる
④ キーボードの Ctrl＋Shift＋G で③と同じ発掘が始まる（画面に案内は出ない）
⑤ 発掘の頼みでない文は発掘しない
⑥ 画面の中で誤りが起きない"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT

STUB = """<!doctype html><meta charset="utf-8"><script>
var q = new URLSearchParams(location.search), ch = new BroadcastChannel('tritalk_dig');
var got = { kw: q.get('talkdig'), pref: q.get('talkpref') || '', src: q.get('talksrc') || '', city: q.get('talkcity') || '', ind: q.get('talkind') || '' };
localStorage.setItem('__dig_got', JSON.stringify(got));
var rows = [{ id: 'jg-1', title: 'Jグランツの制度A' }, { id: 'mlit-r8-jiko-kyoiku', title: '事故防止対策支援推進事業（社内安全教育）' }, { id: 'mlit-r8-asv', title: '先進安全自動車の導入支援' }];
if (got.src === 'mlit') rows = rows.filter(function(r){ return r.id.indexOf('mlit-') === 0; });
setTimeout(function(){ ch.postMessage({ id: q.get('talkid'), kw: got.kw, ok: true, n: rows.length, all: 3, src: got.src, titles: rows.map(function(r){ return r.title; }) }); }, 300);
</script>"""

async def test(p):
    s = Screen(); tts = []
    async def tt(route):
        tts.append(1); await route.fulfill(status=200, content_type='audio/mpeg', body=b'', headers={'x-tts-route': 'vertex'})
    async def ai(route):
        await route.fulfill(status=200, content_type='application/json', body=json.dumps({'content': [{'type': 'text', 'text': '普通の答えです'}]}, ensure_ascii=False))
    async def gate(route):
        await route.fulfill(status=200, content_type='text/html; charset=utf-8', body=STUB)
    pg = await s.open(p, 'TriTalk.html')
    await pg.route('**/api/tts*', tt); await pg.route('**/api/anthropic*', ai); await pg.route('**/api/openai*', ai)
    await pg.route('**/TriGate.html*', gate)
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT); H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    await pg.goto('http://127.0.0.1:%d/TriTalk.html' % srv.server_address[1]); await pg.wait_for_timeout(1200)
    if await pg.query_selector('#ogGo'):
        await pg.click('#ogGo'); await pg.wait_for_timeout(2000)
    async def got():
        return json.loads(await pg.evaluate("localStorage.getItem('__dig_got')") or 'null')
    async def last_azusa():
        return await pg.evaluate("(function(){ var a = document.querySelectorAll('#log .ai'); return a.length ? a[a.length-1].innerText : ''; })()")
    async def wait_done():
        for _ in range(40):
            await pg.wait_for_timeout(250)
            if '見つかりました' in await last_azusa() or '見つかりませんでした' in await last_azusa(): return
    try:
        await pg.uncheck('#chimeOn')
        # ①（指名なし。いま選ばれている秘書をつかさにしておく）
        await pg.click('#sec_tsukasa')
        await pg.evaluate("localStorage.removeItem('__dig_got')")
        await pg.evaluate("TriTalk._handle('神奈川の国交省発出補助金を発掘して')"); await wait_done()
        g = await got(); a = await last_azusa()
        assert g and g['pref'] == '神奈川県' and g['src'] == 'mlit', '①地域・出所が渡りません：' + str(g)
        assert 'あずさ' in a and '国土交通省の制度で' in a and '2件' in a and '社内安全教育' in a, '①あずさの答えが違います：' + a
        await pg.click('#digPaneClose')
        # ②
        for w in ('神奈川の国交省発出補助金を掘って', '神奈川の国交省の補助金を調べて'):
            await pg.evaluate("localStorage.removeItem('__dig_got')")
            await pg.evaluate("TriTalk._handle(%s)" % json.dumps(w, ensure_ascii=False)); await wait_done()
            g = await got(); assert g and g['src'] == 'mlit', '②発掘が始まりません：' + w
            await pg.click('#digPaneClose')
        # ②の2 話した市・業種（相模原・タクシー）が渡る
        await pg.evaluate("localStorage.removeItem('__dig_got')")
        await pg.evaluate("TriTalk._handle('相模原市のタクシー会社が使える国交省の補助金を調べて')"); await wait_done()
        g = await got()
        assert g and g['pref'] == '神奈川県' and g['city'] == '相模原市' and g['ind'] == 'タクシー' and g['src'] == 'mlit', '②の2 話した市・業種が渡りません：' + str(g)
        await pg.click('#digPaneClose')
        # ③
        await pg.evaluate("localStorage.removeItem('__dig_got')")
        await pg.evaluate("TriTalk._handle('のぎです、自動発掘開始')"); await wait_done()
        g = await got(); a = await last_azusa()
        assert g and g['kw'] == 'タクシー' and g['pref'] == '神奈川県' and g['src'] == 'mlit' and g['ind'] == 'タクシー', '③合言葉で発掘が始まりません：' + str(g)
        assert '神奈川県・国土交通省発出・タクシー事業者向けの補助金' in a, '③あずさの答えが違います：' + a
        await pg.click('#digPaneClose')
        # ④
        await pg.evaluate("localStorage.removeItem('__dig_got')")
        await pg.click('#log'); await pg.keyboard.press('Control+Shift+G'); await wait_done()
        g = await got(); a = await last_azusa()
        assert g and g['kw'] == 'タクシー' and g['src'] == 'mlit', '④キーボードで発掘が始まりません：' + str(g)
        assert '見つかりました' in a, '④あずさの答えが出ません：' + a
        body = await pg.inner_text('body')
        assert 'Ctrl' not in body and 'Shift' not in body, '④キーの案内が画面に出ています'
        await pg.click('#digPaneClose')
        # ⑤
        await pg.evaluate("localStorage.removeItem('__dig_got')")
        await pg.evaluate("TriTalk._handle('今日はいい天気ですね')"); await pg.wait_for_timeout(1200)
        assert not await got(), '⑤発掘の頼みでない文で発掘しました'
        # ⑥
        assert not s.errs, '画面の中で誤りが起きました：' + ' / '.join(s.errs)
    finally:
        await s.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
