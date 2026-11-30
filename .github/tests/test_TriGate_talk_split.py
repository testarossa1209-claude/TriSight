# -*- coding: utf-8 -*-
"""トライゲイト 2026-11-30-05 の試験（宏史さんの改修依頼・12/2全タク役員会の実演用）
① 省庁（国交省）を指定した回：国交省発出の制度を先頭に、10件に満たないときは、ほかの発出元の制度のうち
   事業外・地域外の可能性の印が無いものを「そのほかに取れる制度（厚労省・東京都・Jグランツ）」として分けて続ける
② 国交省発出の制度が10件以上なら、ほかの発出元の制度は出さない
③ 予算到達で今年度の受付を終えた国交省の制度は外さず、受付期間の終わりの欄に「受付終了」と理由を出す
④ 一覧の表示崩れ：受付期間の終わりの長い説明文は欄の中で折り返し（欄の幅は上限内）、案件名は1行に十数文字並ぶ幅を取り、
   右端の「詳細」ボタンが画面の中に見える（画面の幅 1280・1024 の両方）
⑤ 国土交通省の中継へは、予算到達で終えた制度も含めて返すよう頼む（acceptance＝0）"""
import sys, os, json, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT, SHOTS

LONG = '交付申請の締切（研修の受講期間が2026年12月26日〜2027年1月29日の場合）。先着順で、予算に達した時点で受付が終わることがあります'

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriGate.html')
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT); H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        await pg.goto('http://127.0.0.1:%d/TriGate.html' % srv.server_address[1])
        await pg.wait_for_function("typeof window.tsTalkSplit === 'function' && typeof window.tsEndCell === 'function'", timeout=30000)
        await pg.wait_for_timeout(2500)
        s.errs.clear()
        r = await pg.evaluate("""(function(){
          var only = { label: '国土交通省', short: '国交省', prefix: 'mlit-' };
          var mk = function(id, x){ return Object.assign({ id: id, title: id }, x || {}); };
          var a = [ mk('mlit-unko', { ts_closed_note: '予算上限に達し受付終了' }), mk('abc123'), mk('mlit-karo', { ts_closed_note: '予算上限に達し受付終了' }),
                    mk('mhlw-1'), mk('mlit-kyoiku'), mk('pref-tokyo-1'), mk('mlit-kenko', { ts_closed_note: '予算上限に達し受付終了' }),
                    mk('web-x', { __offBiz: '地域外の可能性（大田区の制度）' }), mk('mlit-asv') ];
          var r1 = tsTalkSplit(a, only, '東京都');
          var b = []; for(var i = 0; i < 10; i++) b.push(mk('mlit-' + i)); b.push(mk('mhlw-1'));
          var r2 = tsTalkSplit(b, only, '東京都');
          return { p: r1.prim.map(function(x){ return x.id; }), o: r1.oth.map(function(x){ return x.id; }), cut: r1.cut, pl: r1.primLabel, ol: r1.othLabel,
                   g: r1.prim[0].__tsGrp + '/' + r1.oth[0].__tsGrp, full2: r2.full, o2: r2.oth.length };
        })()""")
        assert r['p'] == ['mlit-unko', 'mlit-karo', 'mlit-kyoiku', 'mlit-kenko', 'mlit-asv'], '①国交省発出の制度が5件そろっていません：' + str(r['p'])
        assert r['o'] == ['abc123', 'mhlw-1', 'pref-tokyo-1'], '①そのほかに取れる制度が違います：' + str(r['o'])
        assert r['cut'] == 1, '①地域外の可能性の印が付いた制度を外していません'
        assert r['pl'] == '国交省発出の制度', '①見出し：' + r['pl']
        assert r['ol'] == 'そのほかに取れる制度（Jグランツ・厚労省・東京都）', '①見出し：' + r['ol']
        assert r['g'] == 'main/other', '①見出しの印'
        assert r['full2'] and r['o2'] == 0, '②国交省発出が10件以上でも、ほかの制度を出しています'

        # ③④ 一覧の表を、実際の画面の一覧と同じ欄の作りで描いて確かめる
        async def table(width):
            await pg.set_viewport_size({'width': width, 'height': 900})
            return await pg.evaluate("""(function(LONG){
              var fy = function(n){ return (n == null || n === '') ? '—' : '¥' + Number(n).toLocaleString('ja-JP'); };
              var fd = function(iso){ if(!iso) return '—'; var d = new Date(iso); return d.getFullYear() + '/' + String(d.getMonth()+1).padStart(2,'0') + '/' + String(d.getDate()).padStart(2,'0'); };
              var rows = [
                { id: 'mlit-kyoiku', title: '令和8年度 事故防止対策支援推進事業（社内安全教育の実施に対する支援）', subsidy_max_limit: 1000000, subsidy_rate: '1/3', acceptance_end_datetime: '2026-12-25T17:00:00+09:00', ts_end_note: LONG, target_area_search: '全国' },
                { id: 'mlit-unko', title: '令和8年度 事故防止対策支援推進事業（運行管理の高度化に対する支援）', subsidy_max_limit: 800000, subsidy_rate: '1/3', acceptance_end_datetime: null, ts_closed_note: '令和8年度は予算上限に達し、受付を終えました', target_area_search: '全国' },
                { id: 'mlit-dx', title: '令和8年度 バリアフリー化設備等整備事業', subsidy_max_limit: null, subsidy_rate: '福祉タクシー（UDタクシー含む）1/3 ／ ノンステップバス等 1/4 又は通常車両との差額の1/2の少ない額', acceptance_end_datetime: '2027-01-29T17:00:00+09:00', target_area_search: '全国' } ];
              var h = '<table class="digtbl"><thead><tr><th>案件名</th><th>上限額</th><th>受付期間の終わり</th><th>対象地域</th><th></th></tr></thead><tbody>';
              rows.forEach(function(it){
                h += '<tr><td>' + it.title + tsSrcBadge(it.id) + '</td><td class="am">' + tsAmountCell(it, fy) + '</td><td class="dl">' + tsEndCell(it, fd)
                  + (it.ts_closed_note ? '<div style="color:var(--fix);font-size:11.5px">受付終了</div>' : '') + '</td><td class="ar">' + it.target_area_search
                  + '</td><td><button class="dbtn" data-act="detail">詳細</button></td></tr>';
              });
              var out = document.getElementById('digOut'); out.style.display = ''; out.innerHTML = h + '</tbody></table>';
              var p = out; while(p){ if(p.style && getComputedStyle(p).display === 'none') p.style.setProperty('display', 'block', 'important'); p = p.parentElement; }
              out.scrollIntoView();
              var tr = out.querySelectorAll('tbody tr'), r0 = tr[0].children, b = tr[0].querySelector('button.dbtn').getBoundingClientRect();
              var fs = parseFloat(getComputedStyle(r0[0]).fontSize);
              var chain = []; var q = out; while(q){ var cs = getComputedStyle(q); chain.push((q.id || q.className || q.tagName) + ':' + cs.display + '/' + cs.visibility + '/' + Math.round(q.getBoundingClientRect().width)); q = q.parentElement; }
              return { chain: chain.join(' < '), name: r0[0].getBoundingClientRect().width, fs: fs, dl: r0[2].getBoundingClientRect().width,
                       btnR: b.right, vw: document.documentElement.clientWidth, sw: document.documentElement.scrollWidth,
                       endTxt: tr[1].children[2].innerText, endTxt0: r0[2].innerText };
            })(%s)""" % json.dumps(LONG, ensure_ascii=False))
        for w in (1280, 1024):
            t = await table(w)
            assert t['name'] >= t['fs'] * 13, '④（幅%d）案件名の欄が狭すぎます：%.0fpx（文字%.1fpx）' % (w, t['name'], t['fs']) + t['chain']
            assert t['dl'] <= t['fs'] * 13.5, '④（幅%d）受付期間の終わりの欄が広がっています：%.0fpx' % (w, t['dl'])
            assert t['btnR'] <= t['vw'], '④（幅%d）詳細ボタンが画面の外に出ています：右端%.0f／画面%d' % (w, t['btnR'], t['vw'])
            assert '2026/12/25' in t['endTxt0'] and '交付申請の締切' in t['endTxt0'], '④長い説明文が消えています'
            if SHOTS and w == 1280:
                await pg.evaluate("document.querySelectorAll('body *').forEach(function(x){ var c = getComputedStyle(x); if(c.position === 'fixed' && !x.closest('#digOut')) x.style.setProperty('display','none','important'); })")
                await s.shot('#digOut', 'TriGate_talk_split.png')
        assert '受付終了' in t['endTxt'] and '予算上限' in t['endTxt'], '③予算到達で受付を終えた制度の理由が出ていません：' + t['endTxt']

        # ⑤ 国土交通省の中継への頼み方（画面の中の発掘の処理に書かれていること）
        src = open(os.path.join(ROOT, 'TriGate.html'), encoding='utf-8').read()
        assert 'src.label === "国土交通省" ? { acceptance: "0" }' in src, '⑤国土交通省の中継へ、受付を終えた制度も返すよう頼んでいません'
        assert '!(it && it.ts_closed_note));' not in src, '③予算到達で受付を終えた制度を一覧から外す処理が残っています'
        assert not s.errs, '画面の中で誤り：' + ' / '.join(s.errs[:3])
    finally:
        await s.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
