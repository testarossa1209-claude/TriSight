# -*- coding: utf-8 -*-
"""TriTalk.html（トライトーク・12/2全タク役員会）の声の会話＝会議室向けの聞き取り（TriVoiceEngine v2.6 の room）の動かす試験。2026-11-30 なぎさ作成
マイクの音の大きさは試験の側で時間ごとに決めて流す（実際の音は使わない）。文字起こし・返答・声は試験の側で答える。
① 押してすぐ話し始めても、声として拾って送る（最初の0.5秒が声でも基準が上がったままにならない）
② 他の方の声・空調が続く部屋でも、本人が話し終えれば数秒で送る（最長まで待たない）
③ 咳・物音など短い音（0.3秒未満）だけの録音は、文字起こしに送らない
④ 同じ言い回しのくり返し（雑音の文字化け）は、秘書へ送らない
⑤ 野木への助け舟（宏史さんの決定）：声はあったのに聞き取れなかったら、聞き返さずに「宏史さん、お願いします」と言い、
   その後に聞こえた声は聞き取れなくても、東京都・国交省・タクシーの自動発掘（11/30に神奈川から変更）を始める
⑥ 声の質問には「聞き返し・確認をしない」決まりが秘書へ渡り、秘書が助け舟を出したら、次に聞こえた声で自動発掘を始める
⑦ 文字起こしが失敗したら、理由を画面に残し、ボタンが「話しかける」に戻る（黙って止まらない）
⑧ 画面の中で誤りが起きない
2026-11-30-07（宏史さんの決定「実演は聞き取りボタンと依頼終了ボタンで行う」）から：「🎙 話しかける」を押したら黙っても区切らず、
同じ場所の「✅ 依頼終了」を押した時点で送る。試験も、話したあとに「✅ 依頼終了」を押す形にした。
⑨ 「✅ 依頼終了」を押すまでは、長く黙っても送らない"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT

STUB = """<!doctype html><meta charset="utf-8"><script>
if(new URLSearchParams(location.search).get('talkdig')){   /* 2026-11-30：トライトークが裏で先に開くトライゲイト（探さない）は数えない */
var q = new URLSearchParams(location.search), ch = new BroadcastChannel('tritalk_dig');
localStorage.setItem('__dig_got', JSON.stringify({ kw: q.get('talkdig'), pref: q.get('talkpref') || '', src: q.get('talksrc') || '', ind: q.get('talkind') || '' }));
setTimeout(function(){ ch.postMessage({ id: q.get('talkid'), kw: q.get('talkdig'), ok: true, n: 1, all: 1, src: q.get('talksrc') || '', titles: ['試験の制度'] }); }, 300);
}
</script>"""

FAKE_MIC = """
(function(){
  window.__lvl = function(){ return 0.005; }; window.__t0 = performance.now();
  AnalyserNode.prototype.getFloatTimeDomainData = function(buf){
    var a = window.__lvl(performance.now() - window.__t0);
    for(var i = 0; i < buf.length; i++) buf[i] = (i % 2 ? a : -a);
  };
  var md = navigator.mediaDevices || {};
  md.getUserMedia = function(){
    window.__t0 = performance.now();
    var ctx = new (window.AudioContext || window.webkitAudioContext)();
    return Promise.resolve(ctx.createMediaStreamDestination().stream);
  };
  try{ Object.defineProperty(navigator, 'mediaDevices', { value: md, configurable: true }); }catch(e){}
})();
"""

async def test(p):
    s = Screen(); stt = []; ai = []; bodies = []; STT_TEXT = ['なぎさ、今日の予定の立て方を教えて']; STT_FAIL = [False]; REPLY = ['試験の答えです']
    async def tr(route):
        stt.append(1)
        if STT_FAIL[0]:
            await route.fulfill(status=500, content_type='application/json', body=json.dumps({'error': '試験の失敗'}, ensure_ascii=False)); return
        await route.fulfill(status=200, content_type='application/json', body=json.dumps({'text': STT_TEXT[0]}, ensure_ascii=False))
    async def ans(route):
        ai.append(1); bodies.append(route.request.post_data or '')
        body = {'content': [{'type': 'text', 'text': REPLY[0]}]} if 'anthropic' in route.request.url else {'choices': [{'message': {'content': REPLY[0]}}]}
        await route.fulfill(status=200, content_type='application/json', body=json.dumps(body, ensure_ascii=False))
    async def tts(route):
        await route.fulfill(status=200, content_type='audio/mpeg', body=b'', headers={'x-tts-route': 'vertex'})
    pg = await s.open(p, 'TriTalk.html')
    await pg.add_init_script(FAKE_MIC)
    await pg.route('**/api/transcribe*', tr); await pg.route('**/api/anthropic*', ans)
    await pg.route('**/api/openai*', ans); await pg.route('**/api/tts*', tts)
    async def gate(route):
        await route.fulfill(status=200, content_type='text/html; charset=utf-8', body=STUB)
    await pg.route('**/TriGate.html*', gate)
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT); H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    await pg.goto('http://127.0.0.1:%d/TriTalk.html' % srv.server_address[1]); await pg.wait_for_timeout(1200)
    if await pg.query_selector('#ogGo'):
        await pg.click('#ogGo'); await pg.wait_for_timeout(2000)

    async def talk(lvl_js, wait_ms, speak_ms=3000):
        await pg.evaluate('window.__lvl = ' + lvl_js)
        await pg.click('#talk'); await pg.wait_for_timeout(speak_ms)
        assert '依頼終了' in await pg.inner_text('#talk'), '聞いている間、ボタンが「✅ 依頼終了」になりません'
        await pg.click('#talk'); await pg.wait_for_timeout(max(500, wait_ms - speak_ms))

    async def stop():
        await pg.click('#stopAll'); await pg.wait_for_timeout(300)

    try:
        # ① 押してすぐ話し始め（最初から2.5秒間ずっと声）、そのあと静か
        n0 = len(stt)
        await talk('function(t){ return t < 2500 ? 0.2 : 0.005; }', 6000)
        assert len(stt) > n0, '押してすぐ話し始めると、声を拾わず送っていません：' + await pg.inner_text('#st') + ' / ' + await pg.inner_text('#talk') + ' / ' + ' '.join(s.errs)
        await pg.wait_for_timeout(1500)
        assert ai, '文字にした質問が秘書へ渡っていません'
        assert '試験の答えです' in await pg.inner_text('#log'), '秘書の答えが画面に出ません'
        assert '【声で受けた質問です】' in bodies[-1] and '宏史さん、お願いします' in bodies[-1], '声の質問に「聞き返さない・助け舟」の決まりが渡っていません'
        await stop()

        # ② 空調・他の方の声（0.03〜0.08で揺れる）が続く中で、本人が1.5秒話す → 数秒で送る
        n0 = len(stt)
        await talk('function(t){ var bg = 0.03 + 0.05 * Math.abs(Math.sin(t / 37)); return (t > 1000 && t < 2500) ? 0.3 : bg; }', 7000)
        assert len(stt) > n0, '周りの声が続く部屋で、話し終えても送りません（区切りが来ていません）'
        await stop()

        # ③ 静かな部屋で咳（0.28秒）だけ
        n0 = len(stt)
        await talk('function(t){ return (t > 1000 && t < 1280) ? 0.3 : 0.005; }', 4500)
        assert len(stt) == n0, '咳だけの短い音を文字起こしに送っています'
        await stop()

        async def dig_got():
            return json.loads(await pg.evaluate("localStorage.getItem('__dig_got')") or 'null')
        # ④⑤ くり返しの文字化け → 秘書へ送らず、あずさが宏史さんへ助け舟 → 次の声（これも崩れた文）で自動発掘
        await pg.evaluate("localStorage.removeItem('__dig_got')")
        STT_TEXT[0] = 'あのあのあのあのあの'; a0 = len(ai)
        await talk('function(t){ return (t > 800 && t < 2300) ? 0.2 : 0.005; }', 9000)
        assert len(ai) == a0, 'くり返しの文字化けを秘書へ送っています'
        assert '宏史さん、お願いします' in await pg.inner_text('#log'), '聞き取れなかったのに、宏史さんへ助け舟を出していません'
        assert '何とおっしゃいましたか' not in await pg.inner_text('#log'), '聞き返しています'
        # 助け舟のあとは聞き取りが続いている（ボタンは「✅ 依頼終了」）。話して「✅ 依頼終了」を押す
        for _ in range(20):
            if '依頼終了' in await pg.inner_text('#talk'): break
            await pg.wait_for_timeout(300)
        await pg.wait_for_timeout(3000); await pg.click('#talk'); await pg.wait_for_timeout(3000)
        g = await dig_got()
        assert g and g['pref'] == '東京都' and g['src'] == 'mlit', '助け舟のあとの声で、東京都・国交省の自動発掘が始まりません：' + str(g)
        await pg.click('#stopAll'); await pg.wait_for_timeout(500)

        # ⑥ 秘書が「宏史さん、お願いします」と答えた → 次に聞こえた声（普通の文）で自動発掘
        await pg.evaluate("localStorage.removeItem('__dig_got')")
        STT_TEXT[0] = '野生の帆立が花を咲かせる'; REPLY[0] = 'すみません、うまく聞き取れませんでした。宏史さん、お願いします。'
        await talk('function(t){ return (t > 800 && t < 2300) ? 0.2 : 0.005; }', 6000)
        # 秘書が助け舟を出したら聞き取りは止まる（ボタン方式）。もう一度「話しかける」→話す→「依頼終了」で自動発掘
        await talk('function(t){ return (t > 800 && t < 2300) ? 0.2 : 0.005; }', 5000)
        g = await dig_got()
        assert g and g['pref'] == '東京都' and g['src'] == 'mlit', '秘書が助け舟を出したあとの声で、自動発掘が始まりません：' + str(g)
        await pg.click('#stopAll'); await pg.wait_for_timeout(500)
        REPLY[0] = '試験の答えです'

        # ⑦ 文字起こしの失敗 → 理由が残り、ボタンが戻る
        STT_FAIL[0] = True
        await talk('function(t){ return (t > 800 && t < 2300) ? 0.2 : 0.005; }', 5500)
        st = await pg.inner_text('#st')
        assert '文字起こし失敗' in st and '話しかける' in st, '文字起こしの失敗の理由が画面に残りません：' + st
        assert '話しかける' in await pg.inner_text('#talk'), '失敗のあと、ボタンが「話しかける」に戻りません'

        # ⑨ 話して長く黙っても（8秒）、「✅ 依頼終了」を押すまでは送らない → 押したら、その間の全部を送る
        STT_FAIL[0] = False; STT_TEXT[0] = '東京の国交省発出の補助金を探して'
        await pg.evaluate("localStorage.removeItem('__dig_got')")
        await pg.evaluate('window.__lvl = function(t){ return ((t > 500 && t < 1500) || (t > 3500 && t < 4500)) ? 0.2 : 0.005; }')
        n0 = len(stt)
        await pg.click('#talk'); await pg.wait_for_timeout(9000)
        await s.shot('body', 'TriTalk_irai_shuryo.png')
        # 2026-12-25：黙った所で先に文字にし始める（早くするため）が、押すまでは秘書にも発掘にも渡さない。先に頼むのは3回まで
        assert '依頼終了' in await pg.inner_text('#talk') and not await dig_got() and '補助金を探して' not in await pg.inner_text('#log'), '「✅ 依頼終了」を押す前に、黙ったところで区切って渡しています'
        assert len(stt) - n0 <= 3, '先に文字にするのを頼みすぎています：%d回' % (len(stt) - n0)
        await pg.click('#talk'); await pg.wait_for_timeout(3000)
        assert len(stt) > n0, '「✅ 依頼終了」を押しても送りません'
        g = await dig_got()
        assert g and g['pref'] == '東京都' and g['src'] == 'mlit', '依頼終了で送った頼みで、東京都・国交省の発掘が始まりません：' + str(g)
        await stop()

        # ⑧
        assert not s.errs, '画面の中で誤りが起きています：' + ' / '.join(s.errs)
        await s.shot('body', 'TriTalk_room_voice.png')
    finally:
        await s.close()

async def yobikata(p):
    """2026-12-25（宏史さんの指示）：「野木さん」ではなく「宏史さん」と呼ぶ。声では「ひろし」と読む"""
    from tt_helper import Screen
    s = Screen(); pg = await s.open(p, 'TriTalk.html'); sent = []
    async def tts(route): sent.append(json.loads(route.request.post_data)); await route.fulfill(status=500, content_type='application/json', body='{"error":"試験"}')
    await pg.route('**/api/tts*', tts)
    try:
        for k in ('azusa', 'nagisa', 'tsukasa'):
            assert '「宏史さん」と呼ぶ。「野木さん」とは呼ばない' in await pg.evaluate("k => TriSecretaries.sysPrompt(k)", k), '呼び方の決まりが秘書に渡りません'
        await pg.evaluate("TriVoice.synth('宏史さん、お願いします。', TriSecretaries.SEC.azusa.voice).catch(function(){})"); await pg.wait_for_timeout(300)
        assert sent and sent[-1]['text'] == 'ひろしさん、お願いします。', '声の読みが違います：%s' % sent
    finally:
        await s.close()

async def zenbu(p):
    await test(p); await yobikata(p)

if __name__ == '__main__':
    sys.exit(run(zenbu))
