# -*- coding: utf-8 -*-
"""声の発掘（TriGate.html?talkdig=...）で、話した条件のまま掘ることの試験
（2026-11-30・宏史さんの指摘「『声の頼みで探しています』と出ているのに、実際は『東京都大田区を調査』で進んでいる」の再発防止）
・企業基礎情報の所在地は東京都大田区にしておく
・押した直後（保管庫から最新を取り込む所）に、会社の読み込み直し（地域を所在地へ戻す処理）をわざと起こす
・それでも地域の欄が神奈川県のままで、発掘の進み具合の表示も書き換わらないこと
・上の帯に、実際の条件（地域＝神奈川県／発出元／業種＝タクシー）が出ること
2026-11-30-05（宏史さんの決定・11/30の決まりを改める）から：「国交省」と頼まれても、国土交通省の制度を先頭に出し、
10件に満たないときはほかに取れる制度も出すため、Jグランツ・厚生労働省・自治体の中継も呼ぶ。
時間のかかる自治体のウェブ検索はしない（台帳にある分を使う）。国土交通省へは、予算到達で受付を終えた制度も返すよう頼む"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, ROOT, SHOTS

async def test(p):
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    called = []; bodies = []
    try:
        ctx = await b.new_context(viewport={'width': 1600, 'height': 900}, service_workers='block')
        pg = await ctx.new_page()
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        hdr = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
        async def relay(route):
            u = route.request.url
            if route.request.method == 'POST':
                called.append(u.split('/api/')[-1].split('?')[0]); bodies.append((u.split('/api/')[-1].split('?')[0], route.request.post_data or ''))
            body = {'portal': True, 'ok': True, 'items': [], 'records': [], 'result': []}
            if u.split('?')[0].endswith('/api/mlit'):
                body['result'] = [{'id': 'mlit-test1', 'title': '試験用・ユニバーサルデザインタクシー導入支援', 'acceptance_end_datetime': '2027-03-31T00:00:00+09:00'}]
            await route.fulfill(status=200, content_type='application/json', headers=hdr, body=json.dumps(body, ensure_ascii=False))
        await pg.route('**/api/**', relay)
        comp = json.dumps({'会社': {'名称': '試験タクシー', '本店所在地_都道府県': '東京都', '本店所在地_市区町村': '大田区'},
                           '機械足切り条件': {'業種': 'タクシー', '対象地域': '東京都'}}, ensure_ascii=False)
        await pg.add_init_script("""
          localStorage.setItem('trisight_access_code','TEST');localStorage.setItem('trisight_open_trigate','1');localStorage.setItem('trisight_open_trigate_code','TEST');
          localStorage.setItem('trisight_dig_company', %s); localStorage.setItem('trisight_dig_company_name', '試験タクシー');
          window.prompt=()=>'TEST';
          window.__msgs = []; try{ var __bc = new BroadcastChannel('tritalk_dig'); }catch(e){}
          try{ var __bc2 = new BroadcastChannel('tritalk_dig'); __bc2.onmessage = function(ev){ window.__msgs.push(ev.data); }; }catch(e){}
          document.addEventListener('DOMContentLoaded', function(){
            var btn = document.getElementById('digBtn'); if(!btn) return;
            btn.addEventListener('click', function(){
              window.__clickPref = document.getElementById('digPref').value;
              var c = document.getElementById('digCity'); window.__clickCity = c && !c.disabled ? c.value : '';
              /* 実際の不具合と同じ順番：押した直後（保管庫から最新を取り込む所）で、会社の読み込み直しが地域を所在地へ戻しに来る */
              setTimeout(function(){
                var stb = (document.getElementById('digStatus') || {}).textContent || '';
                try{ if(window.tsDigResetForCompany) window.__resetSaid = window.tsDigResetForCompany(); }catch(e){ window.__resetErr = String(e); }
                window.__prefAfterReset = document.getElementById('digPref').value;
                window.__stKept = ((document.getElementById('digStatus') || {}).textContent || '') === stb;
              }, 50);
            }, true);
          });
        """ % json.dumps(comp))
        await pg.goto('http://127.0.0.1:%d/TriGate.html?talkdig=%s&talkid=1&talkpref=%s&talksrc=mlit&talkind=%s'
                      % (port, '%E3%82%BF%E3%82%AF%E3%82%B7%E3%83%BC', '%E7%A5%9E%E5%A5%88%E5%B7%9D%E7%9C%8C', '%E3%82%BF%E3%82%AF%E3%82%B7%E3%83%BC'))
        await pg.wait_for_function("window.__clickPref !== undefined", timeout=150000)
        await pg.wait_for_timeout(4000)
        assert any(m.get('stage') == 'open' for m in await pg.evaluate("window.__msgs")), '「開きました」の知らせが出ていません'
        st = await pg.evaluate("""({ click: window.__clickPref, city: window.__clickCity, after: window.__prefAfterReset,
            tag: (document.getElementById('digTalkTag') || {}).textContent || '',
            wait: (document.getElementById('digWaitPanel') || {}).textContent || '' })""")
        assert st['after'] == '神奈川県', '発掘中の会社の読み込み直しで、地域が神奈川県から変わりました：' + str(st['after'])
        assert await pg.evaluate("window.__stKept === true"), '発掘中の会社の読み込み直しで、発掘の進み具合の表示が書き換わりました'
        assert st['click'] == '神奈川県', '押した瞬間の地域が神奈川県ではありません：' + str(st['click'])
        assert '東京都' not in st['wait'] and '大田区' not in st['wait'], '調査中の表示に東京都大田区が出ています：' + st['wait']
        assert '地域＝神奈川県' in st['tag'] and '国土交通省の制度を先に' in st['tag'] and '業種＝タクシー' in st['tag'] and '会社＝試験タクシー' in st['tag'], '帯が実際の条件（会社・地域・発出元・業種）になっていません：' + st['tag']
        for need in ('mlit', 'jgrants', 'mhlw', 'pref'):
            assert need in called, '%s の中継を呼んでいません：%s' % (need, called)
        ml = [b for (k, b) in bodies if k == 'mlit']
        assert ml and '"acceptance":"0"' in ml[0], '国土交通省へ、予算到達で受付を終えた制度も返すよう頼んでいません：' + str(ml[:1])
        assert not any('dig_web' in b for (k, b) in bodies), '省庁を指定した頼みなのに、自治体のウェブ検索をしています'
        assert not errs, '画面の中で誤り：' + ' / '.join(errs[:3])
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'TriGate_talkdig_area.png'))
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
