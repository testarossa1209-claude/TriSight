# -*- coding: utf-8 -*-
"""Jグランツにつながらないときの新着探索（2026-12-30・宏史さんの画面で「取得エラー（500）」だけが出て、国交省・厚労省・自治体も探せなかった件）の試験
① Jグランツだけ500・通信の失敗・返事が無い：ほかの発出元の制度が出て、一番上に「つながりません」が出る。英語は出ない
② 前回のJグランツの制度は、控えから消えない（別に残し、畳んで出す）。続けてつながらなくても、開き直しても残る。次につながったら畳んだ欄は消える
③ 全部つながらない：エラーとして止まり、前の控えは残る ④ 401：これまでどおり止まる ⑤ 検査は止まり、検査の基準も上書きしない
⑥ Jグランツの制度の詳細を開いても固まらず、日本語の理由が出る ⑦ 読み上げの文・トライトークへの知らせにも入る"""
import sys, os, json, re, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
JG = [{'id': 'a0W5h00000JGTEST1', 'title': '試験用・設備の近代化事業', 'target_area_search': '全国', 'acceptance_end_datetime': '2027-03-31T00:00:00+09:00'},
      {'id': 'a0W5h00000JGTEST2', 'title': '試験用・人材の確保事業', 'target_area_search': '神奈川県', 'acceptance_end_datetime': '2027-03-31T00:00:00+09:00'}]
ML = [{'id': 'mlit-test1', 'title': '試験用・ユニバーサルデザインタクシー導入支援', 'target_area_search': '全国', 'acceptance_end_datetime': '2027-03-31T00:00:00+09:00'}]
_t = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../TriGate.html'), encoding='utf-8').read(); _x = _t[_t.index('TS_EXPECT'):][:1500]
EX = {k: re.search(v + r':\s*"([^"]+)"', _x).group(1) for k, v in (('relay_version', 'relay'), ('read_version', 'readV'), ('model', 'model'))}
NOW = 'Jグランツは、いまつながりません。Jグランツの制度は、この結果に入っていません。'

async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox']); errs = []; S = {'jg': 'ok', 'hoka': 'ok'}
    async def relay(r):
        if r.request.method == 'OPTIONS': await r.fulfill(status=200, headers=H); return
        k = r.request.url.split('/api/')[-1].split('?')[0]; res = []
        async def out(st, o): await r.fulfill(status=st, content_type='application/json', headers=H, body=json.dumps(o, ensure_ascii=False))
        if k == 'gate' and '"sift"' in (r.request.post_data or ''):
            n = len(json.loads(r.request.post_data)['payload']['items']); await out(200, dict(EX, sift=[{'pass': True, 'why': ''}] * n)); return
        if k == 'jgrants':
            if S['jg'] == '500': await out(500, {'error': 'リレーエラー: fetch failed'}); return
            if S['jg'] == '401': await out(401, {'error': 'unauthorized'}); return
            if S['jg'] == 'abort': await r.abort(); return
            if S['jg'] == 'wait': await asyncio.sleep(4); 
            res = JG
        if k in ('mlit', 'mhlw', 'pref'):
            if S['hoka'] == '500': await out(500, {'error': 'fetch failed'}); return
            if k == 'mlit': res = ML
        try: await out(200, {'portal': True, 'ok': True, 'items': [], 'records': [], 'result': res})
        except Exception: pass
    ctx = await b.new_context(viewport={'width': 1300, 'height': 950}, service_workers='block'); await ctx.route('**/api/**', relay)
    await ctx.add_init_script("localStorage.setItem('trisight_access_code','TEST');localStorage.setItem('trisight_open_trigate','1');localStorage.setItem('trisight_open_trigate_code','TEST');window.prompt=()=>'TEST';window.__tsJgLimitMs=2500;")
    async def open_(q=''):
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto(base() + 'TriGate.html' + q); await pg.wait_for_function("() => { const b = document.getElementById('digBtn'); return b && !b.disabled; }", timeout=30000); await pg.wait_for_timeout(1500); return pg
    async def dig(pg, btn='digBtn'):
        await pg.evaluate("id => { window.__koe = []; if(window.TriBanso) TriBanso.enqueue = t => { __koe.push(t); return Promise.resolve(); }; document.getElementById(id).click(); }", btn); await pg.wait_for_timeout(300)
        await pg.wait_for_function("() => !document.getElementById('digBtn').disabled", timeout=60000); await pg.wait_for_timeout(300)
        return await pg.inner_text('#digStatus'), await pg.evaluate("document.getElementById('digOut').innerText")
    sv = lambda pg: pg.evaluate("JSON.parse(localStorage.getItem('trisight_dig_saved') || 'null')")
    def eigo(t): assert not re.search(r'fetch|failed|relay|abort|Error|リレー', t, re.I), '英語か内部の言葉が出ています：' + t[:200]
    try:
        # つながる回
        pg = await open_(); st, o = await dig(pg)
        assert '近代化' in o and 'ユニバーサル' in o and 'つながりません' not in st + o, st + o
        snap = await pg.evaluate("localStorage.getItem('trisight_check_snap')"); assert snap
        # ①② 500 → 通信の失敗 → 返事が無い。続けても、前回のJグランツの制度は残る
        for how in ('500', 'abort', 'wait'):
            S['jg'] = how; st, o = await dig(pg); eigo(st + o)
            assert o.startswith(NOW) and NOW in st and 'ユニバーサル' in o and re.search(r'Jグランツ\s*つながりません', o), how + '：' + st + ' / ' + o[:300]
            assert '受付中 1 件' in st, how + '：件数が違います：' + st
            v = await sv(pg); assert v['jgDown'] and [r['id'] for r in v['rows']] == ['mlit-test1'] and sorted(r['id'] for r in v['jgKeep']['rows']) == sorted(r['id'] for r in JG), how + '：前回のJグランツの制度が控えから消えました：' + str(v)[:300]
            assert await pg.evaluate("document.querySelectorAll('.tgJgKeep tr[data-id]').length") == 2, how + '：前回の制度が畳んで出ていません'
            assert await pg.evaluate("localStorage.getItem('trisight_check_snap')") == snap, '抜けた結果が、検査の基準になっています'
        # ⑤ 検査は止まる
        await pg.evaluate("document.getElementById('digCheckBtn').click()"); await pg.wait_for_timeout(500); await pg.wait_for_function("() => !document.getElementById('digBtn').disabled", timeout=30000)
        assert '検査を止めました' in await pg.evaluate("document.getElementById('tsCheckBox').textContent"); await pg.wait_for_timeout(800)
        S['jg'] = '500'; st, o = await dig(pg)
        # ⑦ 読み上げ
        await pg.evaluate("() => { window.__koe = []; TriBanso.setVoice(true); TriBanso.enqueue = t => { __koe.push(t); return Promise.resolve(); }; window.tsDigSpeak([{ title: '試験' }]); }")
        k = await pg.evaluate('__koe'); assert k and 'Jグランツの制度は入っていません' in k[0], '読み上げに入っていません：' + str(k)
        # ⑥ 詳細
        await pg.evaluate("document.querySelector('.tgJgKeep').open = true"); await pg.click('.tgJgKeep button[data-act=detail]'); await pg.wait_for_selector('.tgJgKeep tr.digdetail', timeout=9000)
        d = await pg.inner_text('.tgJgKeep tr.digdetail'); assert 'Jグランツは、いまつながりません。' in d and await pg.inner_text('.tgJgKeep button[data-act=detail]') == '詳細', d; eigo(d)
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True); await pg.evaluate("document.getElementById('digStatus').scrollIntoView()"); await pg.wait_for_timeout(500); await pg.screenshot(path=os.path.join(SHOTS, 'jgrants_1.png'))
            await pg.evaluate("document.querySelector('.tgJgKeep').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(400); await pg.screenshot(path=os.path.join(SHOTS, 'jgrants_2.png'))
        # ③ 全部つながらない。前の控えは残る
        mae = await sv(pg); S['hoka'] = '500'; st, o = await dig(pg); eigo(st)
        assert st.startswith('取得エラー') and 'どこにもつながりませんでした' in st and not o.strip(), st + o
        now = await sv(pg); assert now['savedAt'] == mae['savedAt'] and now['jgKeep'], '止まった回に、控えが変わりました'
        # ④ 401
        S['hoka'] = 'ok'; S['jg'] = '401'; st, o = await dig(pg); assert '認証エラー（401）' in st and not o.strip(), st + o
        # 開き直しても、断りと前回の制度が出る
        await pg.close(); pg = await open_(); ow = await pg.evaluate("window.tsDigRestore && window.__tgHajimete ? (window.__tgHajimete = false, window.tsDigRestore()) : 0; document.getElementById('digOut').innerText")
        assert ow.startswith('この一覧を作ったとき、Jグランツにつながりませんでした。') and await pg.evaluate("document.querySelectorAll('.tgJgKeep tr[data-id]').length") == 2, ow[:300]
        # つながったら元に戻る
        S['jg'] = 'ok'; st, o = await dig(pg); v = await sv(pg); assert '近代化' in o and 'つながりません' not in st + o and not v['jgDown'] and v['jgKeep'] is None and not await pg.query_selector('.tgJgKeep'), o[:300]
        await pg.close()
        # ⑦ トライトークへの知らせ（会社あり）
        S['jg'] = '500'; comp = json.dumps({'会社': {'名称': '試験タクシー', '本店所在地_都道府県': '神奈川県'}, '機械足切り条件': {'業種': 'タクシー', '対象地域': '神奈川県'}}, ensure_ascii=False)
        await ctx.add_init_script("localStorage.setItem('trisight_dig_company', %s); localStorage.setItem('trisight_dig_company_name','試験タクシー'); window.__msgs = []; new BroadcastChannel('tritalk_dig').onmessage = e => __msgs.push(e.data);" % json.dumps(comp))
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); await pg.goto(base() + 'TriGate.html?talkdig=%E4%BA%8B%E6%A5%AD&talkid=9')
        await pg.wait_for_function("() => __msgs.some(m => 'ok' in m)", timeout=120000); m = [x for x in await pg.evaluate("__msgs") if 'ok' in x][0]; assert m['ok'] and m.get('jgDown') is True, str(m)
        assert 'Jグランツにつながらなかった' in open(os.path.join(os.path.dirname(__file__), '../../TriTalk.html'), encoding='utf-8').read()
        assert not errs, '画面の中で誤り：' + str(errs[:3])
    finally:
        await b.close()

if __name__ == '__main__':
    sys.exit(run(test))
