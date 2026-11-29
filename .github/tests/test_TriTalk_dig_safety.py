# -*- coding: utf-8 -*-
"""TriTalk.html の声の発掘（12/2全タク役員会の実演・2026-11-29）の動かす試験。
トライゲイトは試験の側で差し替え（受け取った語・地域・出所を記録し、国交省1件を含む結果を返す）。
① 「神奈川の国交省発出補助金を発掘して」（指名なし）で発掘が始まり、地域＝神奈川県・出所＝国交省で開き、あずさが件数と上の3件を答える
② 「掘って」「調べて」でも始まる
③ 合言葉「のぎです、自動発掘開始」（崩れた聞き取り）で、東京都（11/30に神奈川から変更）・国交省・タクシーの発掘が始まる
④ キーボードの Ctrl＋Shift＋G で③と同じ発掘が始まる（画面に案内は出ない）
⑤ 発掘の頼みでない文は発掘しない
⑥ 応答ストップ：発掘の最中・答えを作っている最中・読み上げの最中に押すと止まり、答えを出さない。会話の記録と発掘の画面は残る
⑦ 発掘の結果が、その後の会話で秘書への材料として渡る
⑧ 画面の中で誤りが起きない"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT

STUB = """<!doctype html><meta charset="utf-8"><script>
if(new URLSearchParams(location.search).get('talkdig')){   /* 2026-11-30：トライトークが裏で先に開くトライゲイト（探さない）は数えない */
var q = new URLSearchParams(location.search), ch = new BroadcastChannel('tritalk_dig');
var got = { kw: q.get('talkdig'), pref: q.get('talkpref') || '', src: q.get('talksrc') || '', city: q.get('talkcity') || '', ind: q.get('talkind') || '' };
localStorage.setItem('__dig_got', JSON.stringify(got));
var rows = [{ id: 'jg-1', title: 'Jグランツの制度A' }, { id: 'mlit-r8-jiko-kyoiku', title: '事故防止対策支援推進事業（社内安全教育）' }, { id: 'mlit-r8-asv', title: '先進安全自動車の導入支援' }];
if (got.src === 'mlit') rows = rows.filter(function(r){ return r.id.indexOf('mlit-') === 0; });
setTimeout(function(){ ch.postMessage({ id: q.get('talkid'), kw: got.kw, ok: true, n: rows.length, all: 3, src: got.src, titles: rows.map(function(r){ return r.title; }) }); }, +(localStorage.getItem('__dig_delay') || 300));
}
</script>"""

async def test(p):
    s = Screen(); tts = []; slow = {'ai': 0, 'tts': 0}; asked = []
    import asyncio
    async def tt(route):
        tts.append(1)
        if slow['tts']: await asyncio.sleep(slow['tts'])
        await route.fulfill(status=200, content_type='audio/mpeg', body=b'', headers={'x-tts-route': 'vertex'})
    async def ai(route):
        asked.append(route.request.post_data or '')
        if slow['ai']: await asyncio.sleep(slow['ai'])
        body = {'content': [{'type': 'text', 'text': '普通の答えです'}]} if 'anthropic' in route.request.url else {'choices': [{'message': {'content': '普通の答えです'}}]}
        await route.fulfill(status=200, content_type='application/json', body=json.dumps(body, ensure_ascii=False))
    async def gate(route):
        if slow.get('gate'): await asyncio.sleep(slow['gate'])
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
    async def wait_done(key=False):
        # 結果が出たら「🔊 結果を読み上げる」（質問受付時間のあと、押したら読む）。key=True のときはキーボードの Ctrl＋Shift＋Y
        for _ in range(40):
            await pg.wait_for_timeout(250)
            if await pg.evaluate("document.getElementById('digRead').classList.contains('on')"):
                assert '見つかりました' not in await last_azusa(), '押す前に結果を読み上げています'
                if key: await pg.keyboard.press('Control+Shift+Y')
                else: await pg.click('#digRead')
                break
        for _ in range(20):
            await pg.wait_for_timeout(250)
            if '見つかりました' in await last_azusa() or '見つかりませんでした' in await last_azusa(): return
    try:
        await pg.uncheck('#chimeOn')
        # ①（指名なし。いま選ばれている秘書をつかさにしておく）
        await pg.click('#sec_tsukasa')
        await pg.evaluate("localStorage.removeItem('__dig_got')")
        await pg.evaluate("void TriTalk._handle('神奈川の国交省発出補助金を発掘して')"); await wait_done()
        g = await got(); a = await last_azusa()
        assert g and g['pref'] == '神奈川県' and g['src'] == 'mlit', '①地域・出所が渡りません：' + str(g)
        assert '質問受付時間' in await pg.inner_text('#log'), '①始めに質問受付時間と言っていません'
        assert 'あずさ' in a and '国土交通省の制度で' in a and '2件' in a and '社内安全教育' in a, '①あずさの答えが違います：' + a
        await pg.click('#digPaneClose')
        # ①の2（2026-11-30・12/2当日のセリフ）「東京の国交省発出補助金を発掘して」＝東京都・国土交通省・タクシー（業種は端末の会社から）
        await pg.evaluate("""localStorage.setItem('trisight_dig_company', JSON.stringify({'会社': {'名称': '見本交通株式会社', '本店所在地_都道府県': '東京都', '本店所在地_市区町村': '大田区'}, '機械足切り条件': {'業種': '一般乗用旅客自動車運送事業（タクシー）'}}))""")
        await pg.evaluate("localStorage.removeItem('__dig_got')")
        await pg.evaluate("void TriTalk._handle('東京の国交省発出補助金を発掘して', true)"); await wait_done()
        g = await got(); lg = await pg.inner_text('#log')
        assert g and g['pref'] == '東京都' and g['src'] == 'mlit' and g['ind'] == 'タクシー' and g['city'] == '', '①の2 当日のセリフで東京都・国交省・タクシーになりません：' + str(g)
        assert '東京都の国土交通省発出のタクシー事業者向けの' in lg, '①の2 あずさの始めの言葉に条件が出ません'
        await pg.click('#digPaneClose')
        # ②
        for w in ('神奈川の国交省発出補助金を掘って', '神奈川の国交省の補助金を調べて'):
            await pg.evaluate("localStorage.removeItem('__dig_got')")
            await pg.evaluate("void TriTalk._handle(%s)" % json.dumps(w, ensure_ascii=False)); await wait_done()
            g = await got(); assert g and g['src'] == 'mlit', '②発掘が始まりません：' + w
            await pg.click('#digPaneClose')
        # ②の2 話した市・業種（相模原・タクシー）が渡る
        await pg.evaluate("localStorage.removeItem('__dig_got')")
        await pg.evaluate("void TriTalk._handle('相模原市のタクシー会社が使える国交省の補助金を調べて')"); await wait_done()
        g = await got()
        assert g and g['pref'] == '神奈川県' and g['city'] == '相模原市' and g['ind'] == 'タクシー' and g['src'] == 'mlit', '②の2 話した市・業種が渡りません：' + str(g)
        await pg.click('#digPaneClose')
        # ③
        await pg.evaluate("localStorage.removeItem('__dig_got')")
        await pg.evaluate("void TriTalk._handle('のぎです、自動発掘開始')"); await wait_done()
        g = await got(); a = await last_azusa()
        assert g and g['kw'] == 'タクシー' and g['pref'] == '東京都' and g['src'] == 'mlit' and g['ind'] == 'タクシー', '③合言葉で発掘が始まりません：' + str(g)
        assert '東京都・国土交通省発出・タクシー事業者向けの補助金' in a, '③あずさの答えが違います：' + a
        await pg.click('#digPaneClose')
        # ④
        await pg.evaluate("localStorage.removeItem('__dig_got')")
        await pg.click('#log'); await pg.keyboard.press('Control+Shift+G'); await wait_done(key=True)
        g = await got(); a = await last_azusa()
        assert g and g['kw'] == 'タクシー' and g['src'] == 'mlit', '④キーボードで発掘が始まりません：' + str(g)
        assert '見つかりました' in a, '④あずさの答えが出ません：' + a
        body = await pg.inner_text('body')
        assert 'Ctrl' not in body and 'Shift' not in body, '④キーの案内が画面に出ています'
        await pg.click('#digPaneClose')
        # ⑤
        await pg.evaluate("localStorage.removeItem('__dig_got')")
        await pg.evaluate("void TriTalk._handle('今日はいい天気ですね')"); await pg.wait_for_timeout(1200)
        assert not await got(), '⑤発掘の頼みでない文で発掘しました'
        # ⑦ 発掘の結果が材料として渡る（直前の発掘＝キーボードの分）
        await pg.evaluate("void TriTalk._handle('さっきの結果をもう一度教えて')"); await pg.wait_for_timeout(1500)
        assert asked and 'トライゲイトの発掘結果' in asked[-1] and '取り消したり' in asked[-1], '⑦発掘の結果が秘書に渡っていません'
        n0 = await pg.evaluate("document.querySelectorAll('#log .ai').length")
        # ⑥-1 答えを作っている最中
        slow['ai'] = 3
        await pg.evaluate("void TriTalk._handle('来年の目標を考えたい')"); await pg.wait_for_timeout(700)
        await pg.click('#stopAll'); await pg.wait_for_timeout(3500)
        n1 = await pg.evaluate("document.querySelectorAll('#log .ai').length")
        assert n1 == n0, '⑥-1止めたのに答えが出ました'
        assert '応答を止めました' in await pg.inner_text('#st'), '⑥-1止めた知らせが出ません'
        slow['ai'] = 0
        # ⑥-2 読み上げの最中
        slow['tts'] = 3
        await pg.evaluate("void TriTalk._handle('今日の予定は')"); await pg.wait_for_timeout(1000)
        await pg.click('#stopAll'); await pg.wait_for_timeout(500)
        assert '応答を止めました' in await pg.inner_text('#st'), '⑥-2読み上げ中に止まりません'
        assert not await pg.evaluate("document.getElementById('send').disabled"), '⑥-2止めた後に送れません'
        slow['tts'] = 0; await pg.wait_for_timeout(3000)
        # ⑥-3 発掘の最中
        slow['gate'] = 4
        f0 = (await pg.inner_text('#log')).count('見つかりました')
        await pg.evaluate("void TriTalk._handle('神奈川の国交省発出補助金を発掘して')")
        await pg.wait_for_timeout(1500)
        await pg.click('#stopAll'); await pg.wait_for_timeout(4000)
        f1 = (await pg.inner_text('#log')).count('見つかりました')
        assert f1 == f0, '⑥-3止めたのに結果を読み上げました'
        assert await pg.evaluate("document.getElementById('digPane').classList.contains('on')"), '⑥-3発掘の画面が消えました'
        assert not await pg.evaluate("document.getElementById('talk').classList.contains('on')"), '⑥-3聞き取りが止まっていません'
        slow['gate'] = 0
        # 押し直せば再開できる
        await pg.click('#digPaneClose'); await pg.fill('#txt', 'もう一度お願いします'); await pg.click('#send'); await pg.wait_for_timeout(1500)
        lg = await pg.inner_text('#log'); assert lg.rstrip().endswith('普通の答えです'), '止めた後に会話を再開できません'
        # ⑧
        assert not s.errs, '画面の中で誤りが起きました：' + ' / '.join(s.errs)
    finally:
        await s.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
