# -*- coding: utf-8 -*-
"""トライトークの「録音だけ」（2026-12-28 宏史さんの決定）の試験。マイクは試験の側で鳴らす音、文字起こしと返答は試験の側で答える。区切りは3分→2秒に縮めて見る
① 録音中は秘書が答えない（文字起こし・返答の頼みが1回も飛ばない・「話しかける」は押せない・文字で送っても止まる）
② 終えると「会話の記録」に入り、開き直しても残る。区切りの1つ1つが、単独で鳴らせる音になっている
③ 文字にする：1か所が失敗しても残りは文字になり、やり直しは失敗した所だけ送る。長い会話に「いいね」が入っていても捨てない
④ 秘書に相談する：録音の文字が秘書へ渡る。ふつうの新しい会話には渡らない
⑤ 録音の途中で画面が閉じても、そこまでの声が残る ⑥ 音が入っていないと知らせる ⑦ 消すは2回押して消える ⑧ 幅の狭い画面でもボタンがはみ出さない。画面の中で誤りが起きない"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS

MIC = """navigator.mediaDevices.getUserMedia = function(){ var c = window.__mc = new AudioContext(), o = c.createOscillator(), g = window.__g = c.createGain(), d = c.createMediaStreamDestination();
  o.frequency.value = 300; g.gain.value = 0.3; o.connect(g); g.connect(d); o.start(); return Promise.resolve(d.stream); };"""
LONG = 'この案はいいねという話になり、' + '次の会議までに田中さんが見積もりを取ることに決まりました。' * 3

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriTalk.html', w=1300); stt = []; ai = []; FAIL = [2]
    async def tr(route):
        stt.append(len(route.request.post_data_buffer or b'')); n = len(stt)
        if n in FAIL: await route.fulfill(status=500, content_type='application/json', body='{"error":"x"}')
        else: await route.fulfill(status=200, content_type='application/json', body=json.dumps({'text': LONG}))
    async def ans(route):
        ai.append(route.request.post_data or ''); t = '要点は見積もりです。'
        await route.fulfill(status=200, content_type='application/json', body=json.dumps({'content': [{'type': 'text', 'text': t}], 'choices': [{'message': {'content': t}}]}))
    async def tts(route): await route.fulfill(status=200, content_type='audio/mpeg', body=b'', headers={'x-tts-route': 'vertex'})
    await pg.route('**/api/transcribe*', tr); await pg.route('**/api/openai*', ans); await pg.route('**/api/anthropic*', ans); await pg.route('**/api/tts*', tts)
    await pg.add_init_script(MIC)
    async def again():
        await pg.goto(pg.url.split('#')[0]); await pg.wait_for_timeout(800); await s.unlock(); await pg.evaluate('TriTalkRec._seg(2000, 500)')
    async def shot(n):
        if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, n))
    await again()
    # ①
    await pg.click('#recGo'); await pg.wait_for_selector('#recBar.on')
    assert await pg.is_disabled('#talk'), '録音中なのに「話しかける」が押せる'
    await pg.fill('#txt', 'こんにちは'); await pg.click('#send'); assert '録音中' in await pg.inner_text('#st'), '録音中に送れてしまう'
    await pg.wait_for_timeout(5200); await shot('rec_1_rokuonchu.png')
    assert await pg.evaluate("document.getElementById('recLv').offsetWidth") > 5, '声の大きさが動いていない'
    assert await pg.inner_text('#recGo') == '⏹ 録音を終える'
    await pg.click('#recGo'); await pg.wait_for_function("document.getElementById('st').textContent.indexOf('保存しました') >= 0")
    assert not stt and not ai, '録音中に秘書か文字起こしへ頼みが飛んだ'
    assert not await pg.is_disabled('#talk'), '終えたのに「話しかける」が押せない'
    # ②
    await again(); await pg.click('.gkTab[data-k=log]'); await pg.wait_for_selector('.recItem')
    segs = await pg.evaluate("""new Promise(function(ok){ var q = indexedDB.open('tritalk_rec_v1'); q.onsuccess = function(){ var t = q.result.transaction(['recs','parts']), r = t.objectStore('recs').getAll(), k = t.objectStore('parts').getAllKeys(), v = t.objectStore('parts').getAll();
      t.oncomplete = async function(){ var R = r.result[0], out = []; for(var i = 0; i < R.segs.length; i++){ var b = new Blob(v.result.filter(function(_, j){ return +k.result[j].split('/')[1] === i; }), { type: R.mime });
        var c = new AudioContext(), a = null; try{ a = await c.decodeAudioData(await b.arrayBuffer()); }catch(e){} out.push([R.segs[i].ms, a ? Math.round(a.duration * 1000) : -1]); } ok(out); }; }; })""")
    n = len(segs); assert n >= 2, '区切られていない：%s' % segs
    assert all(d > 0 and abs(d - ms) < 700 for ms, d in segs), '区切りが単独で鳴らない・長さが合わない：%s' % segs
    assert sum(d for _, d in segs) >= 4800, '声が途切れている：%s' % segs
    await pg.click('[data-a=play]'); await pg.wait_for_selector('.recAu audio')
    await pg.wait_for_function("document.querySelector('.recItem select').value === '1'", timeout=8000)   # 次の区切りへ続けて鳴る
    # ③
    await pg.click('[data-a=text]'); await pg.wait_for_selector('button:has-text("残りを文字にする")')
    assert len(stt) == n and max(stt) < 4000000
    await pg.wait_for_function("document.querySelector('[data-a=text]') && !document.querySelector('[data-a=text]').disabled")
    await pg.click('[data-a=text]'); await pg.wait_for_function("!document.querySelector('[data-a=text]')")
    assert len(stt) == n + 1, 'やり直しで、済んだ所まで送った：%d' % len(stt)
    assert (await pg.inner_text('.recTx')).count('いいね') == n, '会話の文字が捨てられた'
    await shot('rec_2_ichiran.png')
    # ④
    await pg.click('[data-a=ask]'); await pg.wait_for_function("document.getElementById('txt').value.indexOf('決まったこと') >= 0"); await shot('rec_3_soudan.png')
    await pg.click('#send'); await pg.wait_for_function("document.querySelector('#log .ai')")
    assert any('見積もりを取ることに決まりました' in x for x in ai), '録音の文字が秘書へ渡っていない'
    await pg.wait_for_function("!document.getElementById('send').disabled"); ai.clear()
    await pg.click('#newConv'); await pg.fill('#txt', '今日の段取りを相談したい'); await pg.click('#send'); await pg.wait_for_function("document.querySelector('#log .ai')")
    assert ai and not any('見積もりを取ることに' in x for x in ai), '関係のない会話に録音の中身が渡った'
    await pg.wait_for_function("!document.getElementById('send').disabled")
    # ⑥ → ⑤
    await pg.evaluate('TriTalkRec._silent(1000)'); await pg.click('#recGo'); await pg.wait_for_selector('#recBar.on'); await pg.wait_for_timeout(1500)
    assert not await pg.query_selector('#recBar.ng'), '音があるのに知らせが出た'
    await pg.evaluate('window.__g.gain.value = 0'); await pg.wait_for_selector('#recBar.ng', timeout=5000); await shot('rec_4_oto_nashi.png')
    await pg.evaluate("window.addEventListener('beforeunload', function(e){ e.stopImmediatePropagation(); }, true)")
    url = pg.url.split('#')[0]; pg2 = await pg.context.new_page(); await pg.close(run_before_unload=False)
    s.pg = pg = pg2; pg.on('pageerror', lambda e: s.errs.append(str(e)))
    async def gate(route): await route.fulfill(status=200, content_type='application/json', body='{"portal":true,"ok":true,"items":[],"records":[]}')
    await pg.route('**/api/gate*', gate); await pg.set_viewport_size({'width': 390, 'height': 760})
    await pg.add_init_script(MIC + "localStorage.setItem('trisight_access_code','TEST');window.prompt=()=>'TEST';var __n=Date.now;Date.now=function(){return __n()+120000;};")
    await pg.goto(url); await pg.wait_for_timeout(800); await s.unlock()
    # ⑧
    over = await pg.evaluate("[].filter.call(document.querySelectorAll('.bottom .btn'), function(b){ var r = b.getBoundingClientRect(); return r.width && (r.right > innerWidth - 40 || r.left < 0); }).map(function(b){ return b.id; })")
    await shot('rec_5_iphone.png'); assert not over, '狭い画面でボタンがはみ出す：%s' % over
    await pg.click('.gkTab[data-k=log]'); await pg.wait_for_selector('.recItem')
    assert await pg.locator('.recItem').count() == 2 and '途中で画面が閉じた' in await pg.locator('.recItem').first.inner_text(), '途中で閉じた録音が残っていない'
    await shot('rec_6_iphone_ichiran.png')
    # ⑦
    d = pg.locator('.recItem').first.locator('[data-a=del]'); await d.click(); assert await pg.locator('.recItem').count() == 2
    await d.click(); await pg.wait_for_function("document.querySelectorAll('.recItem').length === 1")
    assert not s.errs, '画面の中で誤り：' + str(s.errs[:3])
    await s.close()

if __name__ == '__main__': sys.exit(run(test))
