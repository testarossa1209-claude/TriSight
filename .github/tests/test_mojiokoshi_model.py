# -*- coding: utf-8 -*-
"""2026-12-24 の試験（文字起こしのモデルを、提供終了になる whisper-1 から後継へ）
偽のマイクで録音して送り、/api/transcribe へ gpt-transcribe と languages[]=ja だけが届くこと（旧来の language は送らない）、
返った text が画面の受け口に渡ることを確かめる。実際のOpenAIへは送らない"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, ROOT

async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream'])
    try:
        pg = await (await b.new_context()).new_page(); got = []
        async def page(route): await route.fulfill(status=200, content_type='text/html', body='<body></body>')
        async def stt(route):
            got.append(route.request.post_data_buffer); await route.fulfill(status=200, content_type='application/json', body=json.dumps({'text': '助成金の相談です', 'languages': [{'code': 'ja'}]}))
        await pg.route('https://localhost/', page); await pg.route('**/api/transcribe*', stt)
        await pg.goto('https://localhost/'); await pg.evaluate("localStorage.setItem('trisight_access_code','TEST')")
        await pg.add_script_tag(path=os.path.join(ROOT, 'TriVoiceEngine.js'))
        await pg.evaluate("window.R=[]; TriVoice.listen({ sttPrompt:'助成金、神奈川', relay:'https://localhost', onText:function(t){ R.push(t); } })")
        await pg.wait_for_timeout(4000); await pg.evaluate("TriVoice.endListen()"); await pg.wait_for_timeout(1000)
        assert got, '文字起こしへ送られていません'
        t = got[0].decode('utf-8', 'ignore')
        assert 'name="model"\r\n\r\ngpt-transcribe' in t and 'name="languages[]"\r\n\r\nja' in t, '後継のモデルか言語の渡し方が違います'
        assert 'name="language"' not in t and 'name="prompt"' in t, '旧来の language が残っているか、語のヒントが抜けています'
        assert await pg.evaluate('R') == ['助成金の相談です'], '文字が画面へ渡っていません：%s' % await pg.evaluate('R')
    finally:
        await b.close()

if __name__ == '__main__':
    sys.exit(run(test))
