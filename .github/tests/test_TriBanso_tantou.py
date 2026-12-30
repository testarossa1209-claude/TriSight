# -*- coding: utf-8 -*-
"""ナビゲーターの担当（2026-12-30 9:04・宏史さんの指示）の試験
トライサイトはあずさ、トライゲイトはなぎさ、トライタイムはつかさ、その他はすべてあずさ。仕事は同じで、名前・絵・声・質問の相手だけが替わる
① 自己紹介・名乗り・帯の名前と絵が担当のもの。ほかの2人の名前が、画面の文字にも声にも出ない
② 声は担当の声で頼む。あずさの録音は、あずさのときだけ鳴らす
③ 質問と返事の窓は、担当の秘書に聞く。クロードへは利用者の言葉から始まる形で渡す
④ トライゲイトの画面（隠れている所も含む）に「あずさ」が残っていない。絵のファイルが3つとも開ける"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO
NA = {'azusa': 'あずさ', 'nagisa': 'なぎさ', 'tsukasa': 'つかさ'}; KOE = {'azusa': 'Sulafat', 'nagisa': 'Achernar', 'tsukasa': 'Zephyr'}
GAMEN = [('TriSight_v5.html', 'azusa'), ('TriGate.html', 'nagisa'), ('TriTime.html', 'tsukasa'), ('TriTask.html', 'azusa')]
MSG = "document.getElementById('tgBansoMsg').innerText"

async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required']); errs = []; koe = []; ai = []
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
    async def gate(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    async def tts(r):
        q = json.loads(r.request.post_data or '{}') if r.request.method != 'OPTIONS' else {}
        if q: koe.append(q)
        await r.fulfill(status=200, content_type='audio/wav', headers=H, body=q.get('text', ''))
    async def ans(r):
        if r.request.method == 'OPTIONS': await r.fulfill(status=200, headers=H); return
        q = json.loads(r.request.post_data or '{}'); ai.append((r.request.url.split('/api/')[1].split('?')[0], q))
        t = json.dumps({'区分': '雑談', '行き先': 'なし', '返事': 'そうですね。'}, ensure_ascii=False) if '次のJSONだけ' in json.dumps(q, ensure_ascii=False) else '答えです。'
        await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'choices': [{'message': {'content': t}}], 'content': [{'type': 'text', 'text': t}]}))
    async def rec(r): koe.append({'voice': '録音', 'text': r.request.url}); await r.fulfill(status=200, content_type='audio/wav', body='録音' * 40)
    try:
        for f, k in GAMEN:
            koe.clear(); ai.clear(); na = NA[k]; hoka = [x for x in NA.values() if x != na]
            c = await b.new_context(viewport={'width': 1300, 'height': 900}, service_workers='block')
            await c.route('**/api/*', gate); await c.route('**/api/tts*', tts); await c.route('**/api/openai*', ans); await c.route('**/api/anthropic*', ans); await c.route('**/azusa_aisatsu.wav', rec)
            await c.add_init_script(FAKE_AUDIO); pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(f + '：' + str(e)))
            await pg.goto(base() + f); await pg.wait_for_timeout(1000)
            if await pg.query_selector('#ogGo'): await pg.click('#ogGo')
            # ① 自己紹介
            await pg.wait_for_selector('#tgNavi', timeout=25000); t = await pg.inner_text('#tgNavi')
            assert 'ナビゲーターの' + na + 'です' in t and 'ナビゲーター　' + na in t and not any(x in t for x in hoka), f + ' の自己紹介が違います：' + t
            bg = await pg.evaluate("getComputedStyle(document.querySelector('#tgNavi .tgKao')).backgroundImage"); assert k + '.png' in bg, f + ' の絵が違います：' + bg
            if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(600); await pg.screenshot(path=os.path.join(SHOTS, 'tantou_%s_1.png' % f[:-5]))
            # ③ 返事の窓（呼び名を断って、いつものご挨拶へ → もう一度開いて返事をする）
            await pg.wait_for_selector('#tgYbNo', timeout=15000); await pg.click('#tgYbNo'); await pg.wait_for_timeout(800)
            await pg.evaluate("() => { TriBanso.end(); TriBanso.hello(function(){}); }"); await pg.wait_for_selector('#tgHjT', timeout=8000)
            await pg.fill('#tgHjT', '寒いですね'); await pg.click('#tgHjS'); await pg.wait_for_function("() => /そうですね/.test(document.getElementById('tgNaviMsg').innerText)", timeout=9000)
            url, q = ai[-1]; assert url == ('anthropic' if k == 'nagisa' else 'openai'), f + ' の返事の相手が違います：' + url
            if k == 'nagisa': assert q['messages'][0]['role'] == 'user' and q['messages'][-1]['content'] == '寒いですね' and q['messages'][1]['role'] == 'assistant', q['messages']
            # ① 名乗りと帯
            await pg.evaluate("() => { TriBanso.end(); TriBanso.tour([{ key: 'x', when: () => true, el: () => document.body.firstElementChild, text: '「開く」を押してください。' }], { hello: false }); }")
            await pg.wait_for_timeout(800); t = await pg.inner_text('#tgBanso'); assert na in t and na + 'に聞く（声で聞けます）' in t and not any(x in t for x in hoka), f + ' の帯が違います：' + t
            assert k + '.png' in await pg.evaluate("getComputedStyle(document.querySelector('#tgBansoKao .tgKao')).backgroundImage") and await pg.evaluate("document.querySelector('#tgBansoKao .tgKao').getAttribute('aria-label')") == na
            if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, 'tantou_%s_2.png' % f[:-5]))
            # ③ 質問
            if f == 'TriGate.html':
                assert await pg.inner_text('#tgAzBtn') == '🙋 なぎさに聞く'; ai.clear(); await pg.click('#tgAzBtn'); await pg.fill('#tgAzIn', '次は？'); await pg.click('#tgAzBox .tgazSend')
                await pg.wait_for_function("() => /なぎさ　答えです。/.test(document.getElementById('tgAzLog').innerText)", timeout=9000)
                assert ai[-1][0] == 'anthropic' and '秘書「なぎさ」' in ai[-1][1]['system'], '質問の相手が違います'
                if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, 'tantou_TriGate_3.png'))
                # ④ 画面の文字（隠れている所も）
                n = await pg.evaluate("() => { const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), o = []; while(w.nextNode()){ const e = w.currentNode.parentElement; if(e && !/^(SCRIPT|STYLE)$/.test(e.tagName) && !e.closest('#tvPanel') && /あずさ/.test(w.currentNode.textContent)) o.push(w.currentNode.textContent.trim().slice(0, 80)); } return o; }")
                assert not n, 'トライゲイトの画面に「あずさ」が残っています：' + str(n)
            else:
                await pg.evaluate("() => { document.querySelector('#tgBansoKao').click(); }"); await pg.wait_for_timeout(500)
            # ② 声
            vs = set(x['voice'] for x in koe); assert KOE[k] in vs and vs <= {KOE[k], '録音'} and ('録音' in vs) == (k == 'azusa'), f + ' の声が違います：' + str(vs)
            if k != 'azusa': assert any('ナビゲーターの' + na + 'です' in x['text'] for x in koe), '自己紹介の声に名前がありません'
            assert not any(y in x['text'] for x in koe for y in hoka), f + ' の声に、ほかの担当の名前が入っています'
            await c.close()
        # 名乗り（画面の文のまま）
        c = await b.new_context(viewport={'width': 1300, 'height': 900}, service_workers='block'); await c.route('**/api/*', gate); await c.add_init_script(FAKE_AUDIO); pg = await c.new_page(); await pg.goto(base() + 'TriGate.html')
        assert await pg.evaluate("Promise.all(['azusa', 'nagisa', 'tsukasa'].map(k => new Promise(r => { const i = new Image(); i.onload = () => r(i.naturalWidth); i.onerror = () => r(0); i.src = k + '.png'; })))") == [1254, 1254, 1254], '絵が開けません'
        assert not errs, '画面の中で誤り：' + str(errs[:3])
    finally:
        await b.close()

if __name__ == '__main__':
    sys.exit(run(test, navi=True, tsuzuki=False, yobina=False))
