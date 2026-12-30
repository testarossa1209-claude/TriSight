# -*- coding: utf-8 -*-
"""ナビの付いた全画面で、声と答えの注文に製品の名前（?p=）が付いている（2026-12-30 11:30・宏史さんの指摘「トライタイムでは声すら出ていません」）
付いていないと中継が断り、声が出ない。中継を試験の側で答えるほかの試験では気づけないため、注文の住所そのものを見る"""
import sys, os, json, re, glob
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, ROOT
from test_TriGate_koe_junban import FAKE_AUDIO
SEI = {'tritime', 'trisight', 'trigate', 'tritask', 'triform', 'trisheet', 'trireward'}
async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required'])
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
    fs = [os.path.basename(f) for f in glob.glob(os.path.join(ROOT, '*.html')) if 'src="TriBanso.js' in open(f, encoding='utf-8').read()]
    assert len(fs) >= 8, fs
    try:
        for f in sorted(fs):
            c = await b.new_context(service_workers='block'); url = []
            async def any_(r):
                if r.request.method != 'OPTIONS': url.append(r.request.url)
                await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': [], 'content': [{'type': 'text', 'text': '答え'}], 'choices': [{'message': {'content': '答え'}}]}))
            await c.route('**/trisight-relay.vercel.app/api/**', any_); await c.add_init_script(FAKE_AUDIO)
            pg = await c.new_page(); await pg.goto(base() + f); await pg.wait_for_timeout(700)
            await pg.evaluate("async () => { await TriBanso.parts(); await TriVoice.synth('声です。', TriSecretaries.SEC.nagisa.voice).catch(() => {}); for(const k of ['azusa', 'nagisa', 'tsukasa']) await TriSecretaries.ask(k, [{ role: 'user', content: 'x' }], { fast: true }).catch(() => {}); }")
            for q in ('/api/tts', '/api/openai', '/api/anthropic'):
                u = [x for x in url if q in x]; assert u, f + '：' + q + ' を呼んでいません：' + str(url)
                for x in u: m = re.search(r'[?&]p=(\w+)', x); assert m and m.group(1) in SEI, f + '：製品の名前が付いていません：' + x
            await c.close()
    finally: await b.close()
if __name__ == '__main__':
    sys.exit(run(test))
