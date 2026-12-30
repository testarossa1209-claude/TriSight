# -*- coding: utf-8 -*-
"""トライゲイトのあずさの声の順番待ちの試験（2026-12-16-01・宏史さんの指摘「声がかぶる」）
・発掘の読み上げの声を作っている途中で「この補助金を取る」（伴走の開始）が来ても、声は重ならず、押した順に1つずつ流れる
・伴走を始めても、前の声（発掘の読み上げ）は止めずに最後まで流す
・「読み上げを止める」で、鳴っている声も待っている声もまとめて取り消す
・（2026-12-16-02）公募要領を読み取った後の見積り（予定表づくり）の間、下の1行に経過の秒数を出し、あずさが今していること・よもやま話を順に話す。
  見積りが届いたら話をやめ、見積りの結果を伝える
声を作る中継（/api/tts）は試験の側で答え、少し遅らせる。音を鳴らす部品（Audio）は試験の側の偽物にして、同時に鳴った数を数える。"""
import sys, os, json, threading, http.server, socketserver, functools, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, ROOT, SHOTS

FAKE_AUDIO = r"""
try{
window.__koe = { log: [], now: 0, max: 0 };
window.Audio = function(src){
  var a = this; a.src = src; a.onended = null; a.onerror = null; a._t = null; a._on = false;
  a.play = function(){
    var k = window.__koe, i = k.log.length; k.log.push('?');
    fetch(a.src).then(function(r){ return r.text(); }).then(function(t){ k.log[i] = t; });
    a._on = true; k.now++; if(k.now > k.max) k.max = k.now;
    a._t = setTimeout(function(){ if(!a._on) return; a._on = false; k.now--; if(a.onended) a.onended(); }, 700);
    return Promise.resolve();
  };
  a.pause = function(){ if(a._on){ a._on = false; window.__koe.now--; clearTimeout(a._t); } };
};
localStorage.setItem('trisight_access_code','TEST');window.prompt=()=>'TEST';
}catch(_){}
"""

async def test(p):
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    errs = []
    try:
        ctx = await b.new_context(viewport={'width': 1300, 'height': 900}, service_workers='block')
        pg = await ctx.new_page()
        pg.on('pageerror', lambda e: errs.append(str(e)))
        CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS', 'Access-Control-Expose-Headers': '*'}
        async def gate(route):
            if route.request.method == 'OPTIONS':
                await route.fulfill(status=200, headers=CORS, body=''); return
            await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
        async def tts(route):
            if route.request.method == 'OPTIONS':
                await route.fulfill(status=200, headers=CORS, body=''); return
            q = json.loads(route.request.post_data or '{}')
            # 発掘の読み上げの声は作るのに時間がかかる（この間に伴走の案内が来る＝重なっていた場面）
            await asyncio.sleep(1.2 if '発掘が終わりました' in q.get('text', '') else 0.2)
            await route.fulfill(status=200, content_type='audio/wav', headers=CORS, body=q.get('text', ''))
        await ctx.route('**/api/gate*', gate)
        await ctx.route('**/api/tts*', tts)
        await ctx.add_init_script(FAKE_AUDIO)
        await pg.goto('http://127.0.0.1:%d/TriGate.html' % port); await pg.wait_for_timeout(1500)
        if await pg.query_selector('#ogGo'):
            await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
        await pg.evaluate("localStorage.setItem('tg_yomiage','1')")
        rows = [{"id": "t1", "title": "試験の補助金1"}, {"id": "t2", "title": "試験の補助金2"}]
        # 2026-12-29-01：開いた時からの伴走の声は、この試験では見ない（test_TriGate_hiraku_bansou.py が見る）。帯を閉じておく
        await pg.evaluate("() => { window.TriBanso.end(); window.__koe && (window.__koe.log = []); }")
        # ① 発掘の読み上げ → すぐに伴走の開始（「この補助金を取る」を押したときと同じ入口）
        await pg.evaluate("rows => window.tsDigSpeak(rows)", rows)
        await pg.wait_for_timeout(100)
        await pg.evaluate("() => window.tgBanso.start({ cardId:'c1', srcId:'t1', name:'試験の補助金1', box:null })")
        await pg.wait_for_function("() => window.__koe.log.length >= 2 && window.__koe.now === 0 && window.__koe.log.indexOf('?') < 0", timeout=15000)
        k = await pg.evaluate("window.__koe")
        assert k['max'] == 1, '声が重なっています（同時に%d本）' % k['max']
        assert '発掘が終わりました' in k['log'][0] and '公募要領' in k['log'][1], '押した順に流れていません：' + json.dumps(k['log'], ensure_ascii=False)[:300]
        assert await pg.is_hidden('#digSpeakStop'), '声が終わったのに「読み上げを止める」が残っています'
        # ② 「読み上げを止める」で、鳴っている声も待っている声も取り消す
        await pg.evaluate("window.__koe.log = []; window.__koe.max = 0")
        await pg.evaluate("rows => window.tsDigSpeak(rows)", rows)
        await pg.evaluate("() => { window.tsAzusaSay('待っている声です。'); }")
        assert await pg.is_visible('#digSpeakStop'), '声を待っている間に「読み上げを止める」が出ていません'
        await pg.click('#digSpeakStop')
        await pg.wait_for_timeout(2500)
        k = await pg.evaluate("window.__koe")
        assert not k['log'] and k['now'] == 0, '止めたのに声が流れました：' + json.dumps(k['log'], ensure_ascii=False)[:200]
        # ③ 止めた後も、次の声はふつうに流れる
        await pg.evaluate("() => { window.tsAzusaSay('止めた後の声です。'); }")
        await pg.wait_for_function("() => window.__koe.log.length === 1 && window.__koe.log[0] !== '?' && window.__koe.now === 0", timeout=10000)
        assert '止めた後の声' in (await pg.evaluate("window.__koe.log[0]")), '止めた後の声が流れていません'
        # 2026-12-16-10（宏史さんの指摘 22:06「申請のそと言っています」）：声にする前に「申請の素」を「申請のもと」に置き換える
        await pg.evaluate("window.__koe.log = []")
        await pg.evaluate("() => { window.tsAzusaSay('申請の素に預けました。'); }")
        await pg.wait_for_function("() => window.__koe.log.length === 1 && window.__koe.log[0] !== '?' && window.__koe.now === 0", timeout=10000)
        assert (await pg.evaluate("window.__koe.log[0]")) == '申請のもとに預けました。', '「申請の素」の読み方が直っていません'
        # ④ 伴走の「閉じる」で、待っている声ごと止める
        await pg.evaluate("window.__koe.log = []")
        await pg.evaluate("rows => window.tsDigSpeak(rows)", rows)
        await pg.evaluate("() => window.tgBanso.start({ cardId:'c2', srcId:'t2', name:'試験の補助金2', box:null })")
        await pg.click('#tgBansoSet'); await pg.click('#tgBansoEnd')
        await pg.wait_for_timeout(2500)
        k = await pg.evaluate("window.__koe")
        assert not k['log'] and k['now'] == 0, '伴走を閉じたのに声が流れました：' + json.dumps(k['log'], ensure_ascii=False)[:200]
        # ⑥（2026-12-16-04）声が鳴っている最中に止めても、その後の声が出なくならない（直す前は、鳴っている声を止めると列が詰まり、以後あずさの声が一切出なかった）
        await pg.evaluate("window.__koe.log = []")
        await pg.evaluate("() => { window.tsAzusaSay('鳴っている最中の声です。'); }")
        await pg.wait_for_function("() => window.__koe.now === 1", timeout=10000)
        await pg.click('#digSpeakStop')
        await pg.evaluate("() => { window.tsAzusaSay('止めた後にまた出す声です。'); }")
        await pg.wait_for_function("() => window.__koe.log.some(t => /止めた後にまた出す声/.test(t))", timeout=10000)
        # 伴走の「閉じる」で鳴っている声を止めた後も同じ
        await pg.evaluate("window.__koe.log = []")
        await pg.evaluate("() => window.tgBanso.start({ cardId:'c9', srcId:'t9', name:'試験の補助金9', box:null })")
        await pg.wait_for_function("() => window.__koe.now === 1", timeout=10000)
        await pg.click('#tgBansoSet'); await pg.click('#tgBansoEnd')
        await pg.evaluate("rows => window.tsDigSpeak(rows)", rows)
        await pg.wait_for_function("() => window.__koe.log.some(t => /発掘が終わりました/.test(t))", timeout=10000)
        await pg.wait_for_function("() => window.__koe.now === 0", timeout=10000)
        # ⑤ 見積りの間は黙らない（経過の秒数・今していること・よもやま話）。届いたらやめる
        await pg.evaluate("window.__koe.log = []")
        await pg.evaluate("""() => {
          var res; window.__nsP = new Promise(function(r){ res = r; }); window.__nsRes = res;
          window.tgNissu.pending = function(){ return window.__nsP; };
          window.tgNissu.state = function(){ return {}; };
          window.tgBanso.start({ cardId:'c3', srcId:'t3', name:'試験の補助金3', box:null });
          window.tgBanso.onRead({ program_name:'試験の補助金3', deadlines:[], reverse_tasks:[], required_documents:[] });
        }""")
        await pg.wait_for_timeout(2500)
        sub1 = await pg.inner_text('#tgBansoSub')
        assert '見積っています' in sub1 and '秒）' in sub1, '見積りの間の1行に経過の秒数が出ていません：' + sub1
        await pg.wait_for_function("() => /公募要領の本文を読み直して/.test(document.getElementById('tgBansoMsg').innerText)", timeout=20000)
        await pg.wait_for_function("() => /締切の日から逆算して/.test(document.getElementById('tgBansoMsg').innerText)", timeout=20000)
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'mitsumori_chuu.png'))
        sub2 = await pg.inner_text('#tgBansoSub')
        assert sub2 != sub1, '経過の秒数が進んでいません'
        await pg.wait_for_timeout(1500)
        said = ' '.join(await pg.evaluate("window.__koe.log"))
        assert '読み取りが終わりました' in said and '公募要領の本文を読み直して' in said and '締切の日から逆算して' in said, '見積りの間の話が声で流れていません：' + said[:300]
        assert (await pg.evaluate("window.__koe.max")) == 1, '見積りの間の話で声が重なりました'
        await pg.evaluate("() => window.__nsRes({ msg:'今期に間に合う見込みです。' })")
        await pg.wait_for_function("() => /今期に間に合う見込みです/.test(document.getElementById('tgBansoMsg').innerText)", timeout=10000)
        await pg.wait_for_timeout(12000)
        m = await pg.inner_text('#tgBansoMsg')
        assert '今期に間に合う見込みです' in m, '見積りが届いた後も話が続いています：' + m
        assert await pg.is_hidden('#tgBansoSub'), '見積りが届いた後も経過の秒数が出ています'
        assert await pg.is_visible('#tgBansoNext [data-bs="cal"]'), '見積りが届いた後に「カレンダーで見る」が出ていません'
        assert not errs, '画面の中で誤りが出ました：' + errs[0]
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
