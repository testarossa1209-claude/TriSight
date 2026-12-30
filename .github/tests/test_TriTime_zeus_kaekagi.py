# -*- coding: utf-8 -*-
"""ゼウスキーを確かめる・変える（2026-12-24・宏史さんの承認）の試験。中継は、本物と同じ決まり（upd の新しい方を残す）の入れ物で代わりをする
・確かめる：正しい言葉は「合っています」、違う言葉は「違います」。違っても、端末が覚えた鍵は消えない
・変える：前の言葉を入れずに変えられる。評価（二重の鍵）と端末の登録が、新しい鍵で開ける。前の言葉では開けない
・途中で通信が切れても記録は残り、新しい言葉で開き直すと続きが済む
・開けない記録が1件でもあれば、何も書かずに止まる
・もう1台（覚えた鍵が古い端末）は、新しい言葉を一度入れれば開ける
・野木画面を閉じるとカードは消える。画面の中で誤りが出ない"""
import sys, os, json, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS, ROOT

DB, CTL = {}, {'fail_after': None, 'pushes': 0}
OLD, NEW, NEW2 = 'mae-no-kotoba-1', 'atarashii-kotoba-2', 'sanbanme-no-kotoba-3'

async def gate(route):
    try: b = json.loads(route.request.post_data or '{}')
    except Exception: b = {}
    p = b.get('payload') or {}; op = p.get('op'); out = {'ok': True, 'portal': True, 'items': [], 'records': [], 'now': 1}
    if b.get('task') == 'tritime' and op == 'push':
        own = [i for i in p['items'] if i['col'] == 'mgmt' and i['id'] != '_zl']
        if own:
            CTL['pushes'] += 1
            if CTL['fail_after'] is not None and CTL['pushes'] > CTL['fail_after']: await route.abort(); return
        for i in p['items']:
            k = i['col'] + '|' + i['id']; o = DB.get(k)
            if o and (o['data'].get('upd') or 0) > (i['data'].get('upd') or 0): continue
            DB[k] = {'col': i['col'], 'id': i['id'], 'data': dict(i['data'], srv=1)}
    if b.get('task') == 'tritime' and op == 'pull':
        out['items'] = [v for v in DB.values() if v['col'] in (p.get('cols') or [])]
    await route.fulfill(status=200, content_type='application/json', body=json.dumps(out))

BASE = ("localStorage.setItem('tritime_device', JSON.stringify({share:true, me:''}));localStorage.setItem('tritime_dept','office');"
        "localStorage.setItem('tritime_mkey','AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=');")

ANCHOR = '/* 開いている間の使用中の印の付け直し（1分ごと） */'

async def page(route):
    """試験のときだけ、画面の中の働きを呼べる口（__e）を差し込んで開く。製品のファイルは変えない"""
    h = open(os.path.join(ROOT, 'TriTime.html'), encoding='utf-8').read(); assert h.count(ANCHOR) == 1
    await route.fulfill(status=200, content_type='text/html; charset=utf-8', body=h.replace(ANCHOR, 'window.__e = function(c){ return eval(c); };' + ANCHOR))

def ev(pg, code):
    return pg.evaluate("c => __e(c)", code)

async def start(p):
    s = Screen(); pg = await s.open(p, 'TriTime.html', w=1300)
    await pg.route('**/TriTime.html', page)
    await pg.unroute('**/api/gate*'); await pg.route('**/api/gate*', gate)
    await pg.add_init_script(BASE + 'window.confirm=function(){return true;};'); await pg.reload(); await pg.wait_for_timeout(2000)
    if await pg.is_visible('#ogGo'): await pg.click('#ogGo'); await pg.wait_for_timeout(2000)
    return s, pg

async def opn(pg, ph, name):
    return await ev(pg, "zOpen(%s,%s).then(()=>'ok', e=>e.message)" % (json.dumps(ph), json.dumps(name)))

async def seen(pg):
    """手元と中継の両方から、評価の中身と端末の登録を今の鍵で読む"""
    return await ev(pg, """(async () => { const it = await zPullMgmt(), k = await loadOKey(), o = {};
      o.local = (await evBoxGet('own:evr_test') || {}).v; o.dev = (await zDevList(it, k)).map(d => d.name).join();
      try{ const d = JSON.parse(await decStr(k, zPick(it, 'own:evr_test').data.enc)); o.remote = JSON.parse(await decStr(k, d.box)).v; }catch(e){ o.remote = 'NG'; }
      try{ o.plan = JSON.parse(await decStr(k, zPick(it, 'own:ngtest').data.enc)).v; }catch(e){ o.plan = 'NG'; } return o; })()""")

async def chk(pg, w):
    await pg.evaluate("document.querySelector('#tabs [data-tab=setup]').click()")
    await pg.fill('#zk_try', w); await pg.click('#zk_check')
    await pg.wait_for_function("/合って|違い|ません/.test(document.getElementById('zk_cmsg').textContent)"); return await pg.inner_text('#zk_cmsg')

async def chg(pg, a, b=None):
    await pg.evaluate("document.getElementById('zk_msg').textContent=''")
    await pg.fill('#zk_new', a); await pg.fill('#zk_new2', b or a); await pg.click('#zk_change')
    await pg.wait_for_function("(t => t && !/掛け直しています/.test(t))(document.getElementById('zk_msg').textContent)", timeout=60000); return await pg.inner_text('#zk_msg')

GOOD = {'local': 'hyouka', 'remote': 'hyouka', 'plan': 'yotei'}

async def test(p):
    s, pg = await start(p)
    assert await opn(pg, OLD, 'PC1') == 'ok', '最初の登録ができません'
    await ev(pg, """(async () => { await evBoxPut('own:evr_test', {v:'hyouka'}); const a = live('mgmt'); a.push({id:'own:ngtest', v:'yotei'}); saveCol('mgmt', a); for(let i=0;i<30&&syncing;i++) await new Promise(r=>setTimeout(r,100)); await syncNow(); })()""")
    g = await seen(pg); assert g == dict(GOOD, dev='PC1'), '下ごしらえの記録が読めません：' + str(g)
    # 確かめる
    saved = await pg.evaluate("localStorage.getItem('tritime_zkey')")
    assert '合っています' in await chk(pg, OLD), '正しい言葉が合いません'
    assert '違います' in await chk(pg, 'chigau-kotoba'), '違う言葉が通りました'
    assert saved and await pg.evaluate("localStorage.getItem('tritime_zkey')") == saved, '確かめただけで、覚えた鍵が変わりました'
    # 入れ違い・短い言葉は書かない
    snap = json.dumps(DB['mgmt|_ochk'])
    assert '違います' in await chg(pg, NEW, NEW + 'x') and '8文字以上' in await chg(pg, 'abc')
    # 開けない記録があれば何も書かない
    good = DB['mgmt|own:ngtest']; DB['mgmt|own:ngtest'] = dict(good, data=dict(good['data'], enc='AAAAAAAAAAAAAAAA.AAAAAAAAAAAAAAAAAAAAAAAAAAAA'))
    assert '1 件あるため、変えていません' in await chg(pg, NEW), '開けない記録があるのに止まりません'
    assert json.dumps(DB['mgmt|_ochk']) == snap, '止まったのに鍵が書き換わりました'
    DB['mgmt|own:ngtest'] = good
    # 変える
    m = await chg(pg, NEW); assert '新しいゼウスキーに変えました' in m, '変えられません：' + m
    g = await seen(pg); assert g == dict(GOOD, dev='PC1'), '変えた後に記録が読めません：' + str(g)
    assert '違います' in await chk(pg, OLD) and '合っています' in await chk(pg, NEW)
    if SHOTS:
        await s.shot('#cardZeusKey', 'TriTime_zeus_kaekagi.png')
    await ev(pg, "zClose(false)"); await pg.wait_for_timeout(400)
    assert not await pg.query_selector('#cardZeusKey'), '野木画面を閉じてもカードが残っています'
    # 途中で切れる：確かめ用だけ届き、記録が届かない
    assert await ev(pg, "zOpen('','',zSaved()).then(()=>'ok',e=>e.message)") == 'ok', '覚えた新しい鍵で開けません'
    await pg.evaluate("document.querySelector('#tabs [data-tab=setup]').click()"); await pg.wait_for_timeout(1500)
    CTL.update(fail_after=1, pushes=0); m = await chg(pg, NEW2); CTL['fail_after'] = None
    assert '途中で止まりました' in m, '途中で切れたのに知らせが違います：' + m
    await ev(pg, "zClose(false)"); await pg.wait_for_timeout(400)
    assert await ev(pg, "zOpen('','',zSaved()).then(()=>'ok',e=>e.message)") == 'ok', '切れた後に開き直せません'
    g = await seen(pg); assert g == dict(GOOD, dev='PC1'), '続きが済んでいません：' + str(g)
    await ev(pg, "zClose(false)"); await pg.wait_for_timeout(400)
    assert not s.errs, '画面の中で誤り：' + str(s.errs[:3]); await s.close()
    # もう1台：前の言葉では開けず、新しい言葉で開ける
    s, pg = await start(p)
    assert 'ゼウスキーが違います' in await opn(pg, OLD, 'PC2') and 'ゼウスキーが違います' in await opn(pg, NEW, 'PC2'), '前の言葉で開けてしまいます'
    assert await opn(pg, NEW2, 'PC2') == 'ok', 'もう1台が新しい言葉で開けません'
    g = await seen(pg); assert g == dict(GOOD, dev='PC1,PC2'), 'もう1台で記録が読めません：' + str(g)
    assert not s.errs, '画面の中で誤り：' + str(s.errs[:3]); await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
