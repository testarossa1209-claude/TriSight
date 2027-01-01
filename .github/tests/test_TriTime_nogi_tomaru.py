# -*- coding: utf-8 -*-
"""野木画面で「予定」を押すと止まる・ボタンが帯の裏に隠れる（2027-01-01・宏史さんの指摘 17:19「フリーズしています」17:22「野木画面ですが、スケジュール表や予定などのボタンが押せない」）
架空の職員・利用者・週間予定と、消した予定の控えをたくさん入れて確かめる。
① 「予定」を押して描き終わるまで0.5秒以内（直す前は同じ記録で約1.1秒。宏史さんの実際の記録では4.7秒）
② 部署ごとの売上の表が出て、使う部署の選択は変わらない
③ 開いた直後・案内の帯が出ている間も、「野木画面」「スケジュール表」「予定」「助成金」「名簿・設定」と「目次」のつまみが、帯に隠れず押せる
④ ナビの受け止めが、文字では「はい、わかりました。」、声では「はい、聞き取りました。」"""
import sys, os, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO
H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, GET, OPTIONS'}
SEED = """(()=>{ if(localStorage.getItem('shikomi')) return; localStorage.setItem('shikomi','1'); localStorage.setItem('trisight_open_tritime','1');
const S=[{id:'n1',name:'見本 一郎',emp:'常勤',job:'代表社員',dept:'経営企画事務職',mgr:true,upd:1}];
for(let i=0;i<31;i++) S.push({id:'k'+i,name:'架空 '+i+'子',emp:i<4?'常勤':'非常勤',job:'看護師（正看）',dept:i<20?'訪問看護部':'訪問介護部',mgr:i==0,upd:1,holOff:i<3});
const P=[],W=[]; for(let i=0;i<29;i++) P.push({no:'2020-12-看-'+String(1000+i),name:'架空 '+i+'郎',area:'東町'+(i%7),status:'利用中',ins:'介護保険',freq:'週'+(1+i%3)+'回',upd:1});
for(let i=0;i<48;i++) W.push({id:'w'+i,dow:String(1+i%5),time:('0'+(9+i%8)).slice(-2)+':'+(i%2?'30':'00'),min:30,no:P[i%29].no,staffId:'k'+(i%3),withId:i%4?'':'k5',upd:1});
for(let i=0;i<1373;i++) W.push({id:'x'+i,dow:'1',time:'09:00',min:30,no:P[i%29].no,staffId:'k1',withId:'',upd:1,srv:1,del:true});
localStorage.setItem('tritime_staff',JSON.stringify(S)); localStorage.setItem('tritime_patients',JSON.stringify(P)); localStorage.setItem('tritime_weekly',JSON.stringify(W));
localStorage.setItem('tritime_zreg','1'); localStorage.setItem('tritime_device',JSON.stringify({share:true,me:'n1'})); localStorage.setItem('tritime_mkey','TESTKEY'); localStorage.setItem('tritime_dept','office'); sessionStorage.setItem('tritime_okey','TESTKEY'); })();"""
OSU = "k => { const b = document.querySelector('#tabs [data-tab=' + k + ']'), t = performance.now(); b.click(); return performance.now() - t; }"
KAKURE = """() => [...document.querySelectorAll('#tabs button'), ...document.querySelectorAll('.sideTabs .ssTab')].filter(b => b.getClientRects().length).map(b => { const r = b.getBoundingClientRect(), e = document.elementFromPoint(r.left + r.width / 2, r.top + Math.min(r.height / 2, 20)); return [b.textContent.trim(), b === e || b.contains(e)]; }).filter(x => !x[1]).map(x => x[0])"""
async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required'])
    for w, h in ((1920, 945), (1300, 800)):
        c = await b.new_context(service_workers='block', viewport={'width': w, 'height': h}); koe = []
        async def api(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
        async def tts(r):
            if r.request.method != 'OPTIONS': koe.append(json.loads(r.request.post_data or '{}').get('text', ''))
            await r.fulfill(status=200, content_type='audio/wav', headers=H, body='x' * 60)
        await c.route('**/api/**', api); await c.route('**/api/tts*', tts); await c.add_init_script(FAKE_AUDIO + SEED)
        pg = await c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.dismiss()))
        await pg.goto(base() + 'TriTime.html'); await pg.wait_for_timeout(1500)
        if await pg.query_selector('#ogGo'): await pg.click('#ogGo'); await pg.wait_for_timeout(1500)
        await pg.wait_for_selector('#tgNaviGo', timeout=20000); await pg.wait_for_timeout(1200)
        assert await pg.evaluate("!!document.getElementById('zeusBar')"), '野木画面になっていません'
        x = await pg.evaluate(KAKURE); assert not x, '開いた直後に、帯の裏に隠れて押せません：%s' % x
        if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, 'nogi_tomaru_hiraita_%d.png' % w))
        await pg.click('#tgNaviGo'); await pg.wait_for_timeout(2500)
        for k in ('mysch', 'plan', 'nogi', 'josei', 'setup', 'plan'):
            await pg.evaluate("document.getElementById('tabs').scrollIntoView({ block: 'start' })"); await pg.wait_for_timeout(150)
            x = await pg.evaluate(KAKURE); assert not x, '案内の帯が出ている時に、隠れて押せません：%s' % x
            await pg.click('#tabs [data-tab=%s]' % k, timeout=3000); await pg.wait_for_timeout(300)
            assert await pg.evaluate("document.querySelector('section.tab.on').id") == 'tab-' + k, '押しても画面が替わりません：' + k
        hyo = await pg.inner_text('#sumBody'); ms = min([await pg.evaluate(OSU, 'plan') for _ in range(3)]); print('「予定」を描く時間：%d ミリ秒' % ms)
        assert ms < 500, '「予定」を押すと %.1f 秒止まります' % (ms / 1000)
        assert '訪問看護部' in hyo and await pg.evaluate("localStorage.getItem('tritime_dept')") == 'office', '部署ごとの表が出ないか、使う部署が替わっています'
        # ④ 受け止めの言葉
        await pg.evaluate("() => { TriSecretaries.ask = () => new Promise(r => setTimeout(() => r('確かめました。'), 300)); window.TriVoice.listen = o => { window.__l = o; }; }")
        await pg.evaluate("document.getElementById('tgBansoKao').click()"); await pg.wait_for_selector('#tgKiku', timeout=5000); await pg.wait_for_timeout(500)
        await pg.evaluate("document.querySelector('#tgKiku input').value = '予定を見たい'"); await pg.evaluate("document.querySelector('#tgKiku [data-k=send]').click()"); await pg.wait_for_timeout(1500)
        await pg.evaluate("document.querySelector('#tgKiku [data-k=mic]').click()"); await pg.wait_for_timeout(500); await pg.evaluate("window.__l.onText('明日の予定は')"); await pg.wait_for_timeout(1500)
        assert any('わかりました' in t for t in koe) and any('聞き取りました' in t for t in koe) and 'はい。' not in koe, '受け止めの言葉が違います：%s' % koe
        assert not errs, '画面の中で誤りが出ました：%s' % errs
        await c.close()
    await b.close()
if __name__ == '__main__': sys.exit(run(test, navi=True))
