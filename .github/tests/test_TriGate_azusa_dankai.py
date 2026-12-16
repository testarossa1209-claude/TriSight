# -*- coding: utf-8 -*-
"""トライゲイトのあずさの段階の案内の試験（2026-12-16-05・宏史さんの指摘「この辺の面倒なところでなぜ、あずさがだまってんの？」）
・予定表の見積りが届いたら、伴走の帯に「次へ：申請書を作る」が出て、押すとこの制度の詳細を開いて緑の「申請書を作る」が光る
・「申請書を作る」の計画書作成窓（「この内容で…一覧を作る」のボタン）が出たら、左下の「あずさに聞く」の窓を閉じていても、伴走の帯と声で案内し、そのボタンが光る
・Web申請の一覧ができたら、「申請の素として預ける」が光り、帯と声で案内する。同じ段階では1回だけ"""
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
localStorage.setItem('trisight_access_code','TEST');localStorage.setItem('tg_azusa_voice','1');window.prompt=()=>'TEST';
}catch(_){}
"""


async def test(p):
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    errs = []; asks = []
    try:
        ctx = await b.new_context(viewport={'width': 1300, 'height': 900}, service_workers='block')
        pg = await ctx.new_page()
        pg.on('pageerror', lambda e: errs.append(str(e)))
        CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS', 'Access-Control-Expose-Headers': '*'}
        async def gate(route):
            if route.request.method == 'OPTIONS':
                await route.fulfill(status=200, headers=CORS, body=''); return
            raw = route.request.post_data or ''
            if '計画書作成窓が出ました' in raw: asks.append(raw)
            await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': [], 'text': '計画書作成窓では、当てはまる計画にチェックを入れ、「この内容で申請書類とWeb申請の一覧を作る」を押してください。'}, ensure_ascii=False))
        async def tts(route):
            if route.request.method == 'OPTIONS':
                await route.fulfill(status=200, headers=CORS, body=''); return
            q = json.loads(route.request.post_data or '{}')
            await route.fulfill(status=200, content_type='audio/wav', headers=CORS, body=q.get('text', ''))
        await ctx.route('**/api/gate*', gate)
        await ctx.route('**/api/tts*', tts)
        await ctx.route('**/api/anthropic*', gate)
        await ctx.add_init_script(FAKE_AUDIO)
        await pg.goto('http://127.0.0.1:%d/TriGate.html' % port); await pg.wait_for_timeout(1500)
        if await pg.query_selector('#ogGo'):
            await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
        assert await pg.is_hidden('#tgAzBox'), '試験の前提：あずさに聞くの窓は閉じているはず'
        await pg.evaluate("window.__koe.log = []")
        # 予定表の見積りの後：帯に「次へ：申請書を作る」→ 押すと、この制度の詳細の「申請書を作る」が光る
        await pg.evaluate("""() => { const o = document.getElementById('digOut'); o.style.display = 'block';
          o.innerHTML = '<table><tbody><tr data-id="t-plan"><td>試験の補助金</td><td></td></tr><tr class="digdetail"><td colspan="2"><button class="rbtn" data-act="appform" style="display:none">申請書を作る</button><div class="tsAppBox"></div></td></tr></tbody></table>';
          o.querySelector('[data-act="appform"]').addEventListener('click', function(ev){ ev.stopPropagation(); });
          var res; window.__nsP = new Promise(function(r){ res = r; }); window.__nsRes = res;
          window.tgNissu.pending = function(){ return window.__nsP; }; window.tgNissu.state = function(){ return {}; };
          window.tgBanso.start({ cardId:'c-plan', srcId:'t-plan', name:'試験の補助金', box:null });
          window.tgBanso.onRead({ program_name:'試験の補助金', deadlines:[], reverse_tasks:[], required_documents:[] });
          window.__nsRes({ msg:'今期に間に合う見込みです。' }); }""")
        await pg.wait_for_selector('#tgBansoNext [data-bs="app"]', timeout=10000)
        await pg.evaluate("() => { document.querySelector('#digOut [data-act=\"appform\"]').style.display = ''; }")
        await pg.click('#tgBansoNext [data-bs="app"]')
        await pg.wait_for_function("() => { const b = document.querySelector('#digOut [data-act=\"appform\"]'); return b && b.classList.contains('tgGlow'); }", timeout=10000)
        assert '申請書を作る' in await pg.inner_text('#tgBansoMsg'), '帯に「申請書を作る」の案内が出ていません'
        # 計画書作成窓が出た → 窓を開かずに、帯と声で案内し「この内容で…一覧を作る」が光る
        await pg.evaluate("() => { document.querySelector('#digOut .tsAppBox').innerHTML = '<label><input type=\"checkbox\"> 計画A</label><button type=\"button\" class=\"rbtn tsAppGo\">この内容でWeb申請の一覧を作る</button>'; }")
        await pg.wait_for_function("() => document.querySelector('#digOut .tsAppGo').classList.contains('tgGlow')", timeout=10000)
        assert '計画書作成窓が出ました' in await pg.inner_text('#tgBansoMsg'), '計画書作成窓の案内が帯に出ていません'
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'keikaku_annai.png'))
        await pg.wait_for_function("() => window.__koe.log.some(t => /計画書作成窓が出ました/.test(t))", timeout=10000)
        assert await pg.is_hidden('#tgAzBox'), '窓を開かずに案内するはずが、あずさに聞くの窓が開いています'
        # 一覧ができた → 「申請の素として預ける」が光る
        await pg.evaluate("() => { document.querySelector('#digOut .tsAppBox').innerHTML = '<div class=\"tsAppRes\"><button class=\"rbtn tsAppWebSave\">一覧を保存する</button><button class=\"rbtn tsAppMoto\">申請の素として預ける</button></div>'; }")
        await pg.wait_for_function("() => document.querySelector('#digOut .tsAppMoto').classList.contains('tgGlow')", timeout=10000)
        assert '申請の素として預ける' in await pg.inner_text('#tgBansoMsg'), '一覧ができた後の案内が帯に出ていません'
        n = len([t for t in await pg.evaluate("window.__koe.log") if '一覧ができました' in t])
        await pg.evaluate("() => { document.querySelector('#digOut .tsAppBox').appendChild(document.createElement('div')); }")
        await pg.wait_for_timeout(2500)
        n2 = len([t for t in await pg.evaluate("window.__koe.log") if '一覧ができました' in t])
        assert n2 == n, '同じ段階で、2回案内しています'
        assert not asks, '窓を閉じているのに、窓のあずさに聞いています'
        assert not errs, '画面の中で誤りが出ました：' + errs[0]
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
