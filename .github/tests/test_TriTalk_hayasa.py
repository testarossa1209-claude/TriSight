# -*- coding: utf-8 -*-
"""トライトークの返事の速さ（2026-12-25・宏史さん「前から比べると遅い」）の試験。偽の中継に決まった遅れ（文字1.5秒・答え0.8秒・声0.6秒）を付けて測る
・2026-12-25-04：本番の画面では、先に文字にし始める仕組みを切ってある（録音は webm でなく、これまでの形で1回だけ送る）。下の試験は、仕組みを入れた場合の動きを見る
・話し終わりから答えの声が出るまでが、先に文字にし始める仕組みを切ったときより短い（話の区切りで送る道／「✅ 依頼終了」で送る道）
・「はい。」の声は聞き取りの間に出来ていて、最初の返事から使われる
・いったん黙ってから続きを話したら、先に文字にした分は使わず、全部を文字にした物を渡す（話が途中で切れない）
・先の分が失敗したら、同じモデルで全部を頼み直す
・返事の速さは管理用の端末にだけ出る。画面の中で誤りが出ない"""
import sys, os, json, asyncio, io, wave
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT, SHOTS
from test_TriTalk_room_voice import FAKE_MIC

def wav():
    b = io.BytesIO(); w = wave.open(b, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b'\0\0' * 1600); w.close(); return b.getvalue()
WAV = wav(); D_STT, D_AI, D_TTS = 1.5, 0.8, 0.6
PLAY = "(function(){ window.__pl = []; var p = HTMLMediaElement.prototype.play; HTMLMediaElement.prototype.play = function(){ window.__pl.push(performance.now() - window.__t0); return p.apply(this, arguments); }; })();"

async def go(p, fast, manual, lvl, end, press=0, texts=None, kind='管理', fail_first=False, shot=''):
    """話し終わり（end ミリ秒）から、答えの声が鳴り始めるまでのミリ秒などを返す"""
    s = Screen(); stt = []; texts = texts or ['今日の予定の立て方を教えて']
    pg = await s.open(p, 'TriTalk.html', w=1300)
    async def page(route):
        h = open(os.path.join(ROOT, 'TriTalk.html'), encoding='utf-8').read()
        assert h.count('early: false') == 2 and h.count('    warmUp();\n') == 1
        if fast == 'honban': pass
        elif fast: h = h.replace('early: false', 'early: true')
        else: h = h.replace('    warmUp();\n', '')
        if not manual:
            assert h.count('manual = !isEn();') == 1; h = h.replace('manual = !isEn();', 'manual = false;')
        await route.fulfill(status=200, content_type='text/html; charset=utf-8', body=h)
    async def tr(route):
        n = len(stt); raw = route.request.post_data_buffer or b''; stt.append(len(raw)); MIME.append(raw[:600]); await asyncio.sleep(D_STT)
        try:
            if fail_first and n == 0: await route.fulfill(status=500, content_type='application/json', body='{"error":"x"}')
            else: await route.fulfill(status=200, content_type='application/json', body=json.dumps({'text': texts[min(n, len(texts) - 1)]}))
        except Exception: pass   # 捨てられた頼み
    async def ans(route):
        if route.request.method == 'OPTIONS': await route.fulfill(status=200); return
        await asyncio.sleep(D_AI); t = '試験の答えです。'
        await route.fulfill(status=200, content_type='application/json', body=json.dumps({'content': [{'type': 'text', 'text': t}], 'choices': [{'message': {'content': t}}]}))
    async def tts(route): await asyncio.sleep(D_TTS); await route.fulfill(status=200, content_type='audio/wav', body=WAV, headers={'x-tts-route': 'vertex', 'Access-Control-Expose-Headers': 'x-tts-route'})
    async def gate(route): await route.fulfill(status=200, content_type='application/json', body=json.dumps({'portal': True, 'ok': True, 'dev': {'kind': kind}}))
    await pg.route('**/TriTalk.html', page); await pg.route('**/api/transcribe*', tr); await pg.route('**/api/gate*', gate)
    await pg.route('**/api/openai*', ans); await pg.route('**/api/anthropic*', ans); await pg.route('**/api/tts*', tts)
    await pg.add_init_script(FAKE_MIC + PLAY)
    try:
        await pg.goto(pg.url.split('#')[0]); await pg.wait_for_timeout(1500)
        if await pg.query_selector('#ogGo'): await pg.click('#ogGo'); await pg.wait_for_timeout(1500)
        await pg.evaluate('window.__lvl = ' + lvl); await pg.click('#talk')
        if manual: await pg.wait_for_function('performance.now() - window.__t0 > %d && document.getElementById("talk").textContent.indexOf("依頼終了") >= 0' % press); await pg.click('#talk')
        await pg.wait_for_function('window.__pl.length >= 2', timeout=20000); await pg.wait_for_timeout(600)
        pl = await pg.evaluate('window.__pl')
        r = {'hai': pl[0] - end, 'voice': pl[1] - end, 'stt': len(stt), 'log': await pg.inner_text('#log'), 'spd': await pg.inner_text('#spd')}
        if shot: await s.shot('.foot', shot)
        assert not s.errs, '画面の中で誤り：' + str(s.errs[:3])
        return r
    finally:
        await s.close()

MIME = []
ONE = 'function(t){ return (t > 800 && t < 2300) ? 0.2 : 0.005; }'

async def test(p):
    r = await go(p, 'honban', True, ONE, 2300, 3800)   # 本番の画面のまま
    assert r['stt'] == 1 and b'audio/webm' not in MIME[-1] and b'audio/mp4' in MIME[-1], '本番の画面の録り方が、これまでの形ではありません：%s' % MIME[-1][:300]
    for nm, man, press, least in (('話の区切りで送る', False, 0, 700), ('「依頼終了」で送る（話し終わりの1.5秒後に押す）', True, 3800, 600)):
        a = await go(p, False, man, ONE, 2300, press); b = await go(p, True, man, ONE, 2300, press, shot='' if man else 'TriTalk_hayasa.png')
        print('%s：答えの声まで 前 %.1f秒 → 後 %.1f秒／「はい。」まで 前 %.1f秒 → 後 %.1f秒　文字にする頼み %d回→%d回　%s' % (nm, a['voice'] / 1000, b['voice'] / 1000, a['hai'] / 1000, b['hai'] / 1000, a['stt'], b['stt'], b['spd']))
        assert b['voice'] < a['voice'] - least, '速くなっていません：%s → %s' % (a['voice'], b['voice'])
        assert b['stt'] == 1, '黙ったまま送ったのに、文字にする頼みが増えています：%d回' % b['stt']
        assert '返事の速さ' in b['spd'] and '合計' in b['spd'], '管理用の端末に速さが出ません：' + b['spd']
    # いったん黙ってから続き → 先の分は捨てる
    two = 'function(t){ return ((t > 800 && t < 1800) || (t > 2900 && t < 3900)) ? 0.2 : 0.005; }'
    r = await go(p, True, True, two, 3900, 4200, texts=['前半だけ', '前半と後半の全部'], kind='利用')
    assert '前半と後半の全部' in r['log'] and '前半だけ' not in r['log'], '続けて話したのに、途中までの文字を渡しています：' + r['log'][:200]
    assert r['spd'] == '', '利用の端末に速さが出ています：' + r['spd']
    # 小さな声の続き（本人の大きな声の35%より小さい）も聞き逃さない
    low = 'function(t){ return (t > 800 && t < 1800) ? 0.3 : (t > 2900 && t < 3500) ? 0.05 : 0.005; }'
    r = await go(p, True, True, low, 3500, 3900, texts=['前半だけ', '小さな声までの全部'])
    assert '小さな声までの全部' in r['log'], '小さな声の続きを捨てています：' + r['log'][:200]
    # 先の分が失敗 → 全部を頼み直す
    r = await go(p, True, False, ONE, 2300, texts=['', '頼み直した文字'], fail_first=True)
    assert '頼み直した文字' in r['log'] and r['stt'] == 2, '先の分が失敗したとき、頼み直していません：' + r['log'][:200]

if __name__ == '__main__':
    sys.exit(run(test))
