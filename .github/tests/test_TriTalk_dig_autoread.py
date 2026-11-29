# -*- coding: utf-8 -*-
"""トライトーク 2026-11-30-04 の試験（11/30 08:00 宏史さんの至急の指摘「発掘が終わっても、あずさが結果を読み上げない」の再発防止）
① 声が出せるとき：発掘が終わったら、ボタンを押さなくても、あずさが件数と上の3件を読み上げる。大きな文字の欄は出さない。
   読み上げた後は「🔊 もう一度読み上げる」が出る
② 声が出せないとき（音が再生できない）：無音で終わらず、発掘の画面の上に件数と上の3件を大きく文字で出す"""
import sys, os, io, json, wave, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT

STUB = """<!doctype html><meta charset="utf-8"><script>
var q = new URLSearchParams(location.search), ch = new BroadcastChannel('tritalk_dig');
if(q.get('talkdig')){
  ch.postMessage({ id: q.get('talkid'), stage: 'open' });
  setTimeout(function(){ ch.postMessage({ id: q.get('talkid'), kw: q.get('talkdig'), ok: true, n: 2, all: 5, src: q.get('talksrc') || '', area: '東京都',
    titles: ['事故防止対策支援推進事業（社内安全教育）', 'ユニバーサルデザインタクシー導入支援'] }); }, 300);
}
</script>"""

def silent_wav():
    b = io.BytesIO(); w = wave.open(b, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(b'\\x00\\x00' * 2400); w.close()
    return b.getvalue()

async def test(p):
    s = Screen(); mode = {'good': True}; WAV = silent_wav()
    async def tt(route):
        await route.fulfill(status=200, content_type='audio/wav' if mode['good'] else 'audio/mpeg', body=WAV if mode['good'] else b'', headers={'x-tts-route': 'vertex'})
    async def ai(route):
        body = {'content': [{'type': 'text', 'text': '普通の答えです'}]} if 'anthropic' in route.request.url else {'choices': [{'message': {'content': '普通の答えです'}}]}
        await route.fulfill(status=200, content_type='application/json', body=json.dumps(body, ensure_ascii=False))
    async def gate(route):
        await route.fulfill(status=200, content_type='text/html', body=STUB)
    pg = await s.open(p, 'TriTalk.html')
    await pg.route('**/api/tts*', tt); await pg.route('**/api/anthropic*', ai); await pg.route('**/api/openai*', ai)
    await pg.route('**/TriGate.html*', gate)
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT); H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    await pg.goto('http://127.0.0.1:%d/TriTalk.html' % srv.server_address[1]); await pg.wait_for_timeout(1200)
    if await pg.query_selector('#ogGo'):
        await pg.click('#ogGo'); await pg.wait_for_timeout(2000)
    async def last_azusa():
        return await pg.evaluate("(function(){ var a = document.querySelectorAll('#log .ai'); return a.length ? a[a.length-1].innerText : ''; })()")
    async def dig():
        await pg.evaluate("void TriTalk._handle('東京の国交省発出補助金を発掘して', true)")
        for _ in range(80):
            await pg.wait_for_timeout(250)
            if await pg.evaluate("document.getElementById('digRead').classList.contains('on')"): return
    try:
        await pg.uncheck('#chimeOn')
        # ① 声が出せるとき
        await dig()
        la = await last_azusa()
        assert '見つかりました' in la and '2件' in la and '社内安全教育' in la, '①あずさが結果を読み上げていません：' + la
        assert not await pg.evaluate("document.getElementById('digBig').classList.contains('on')"), '①声が出せたのに大きな文字の欄が出ています'
        assert 'もう一度読み上げる' in await pg.inner_text('#digRead'), '①「もう一度読み上げる」が出ません'
        assert '結果をお伝えしました' in await pg.inner_text('#st'), '①読み上げ後の知らせが違います：' + await pg.inner_text('#st')
        await pg.click('#digPaneClose')
        # ② 声が出せないとき
        mode['good'] = False
        await dig()
        assert await pg.evaluate("document.getElementById('digBig').classList.contains('on')"), '②声が出せないのに、大きな文字の欄が出ません'
        big = await pg.inner_text('#digBig')
        assert '2件' in big and '社内安全教育' in big and 'ユニバーサルデザインタクシー' in big, '②大きな文字の欄に件数と上の制度名が出ません：' + big
        assert '声を出せませんでした' in await pg.inner_text('#st'), '②声が出せなかった知らせが出ません'
        await s.shot('#digPane', 'TriTalk_dig_autoread.png')
        assert not s.errs, '画面の中で誤り：' + ' / '.join(s.errs[:3])
    finally:
        await s.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
