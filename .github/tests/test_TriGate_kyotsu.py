# -*- coding: utf-8 -*-
"""申請の素の「会社の共通書類」「補助金ごとの期限」「書類のフォルダ」の試験（2026-12-10・宏史さんの決定）
・見本（久富交通株式会社）を入れると、許可証の写し・通帳の写しは会社の共通書類として取得済み、会社謄本はまだ
・会社謄本を「そろった」にすると会社の共通の記録に取得日が入り、同じ会社の別の補助金の申請の素でも、会社謄本が「そろった」になる（聞き直さない）
・別の補助金に「発行から3か月以内」と申請予定日を書くと、その補助金だけ「取り直しが必要」になり、見本の補助金は「そろった」のまま
・取得日を新しい日付に書き換えると、取り直しが消え、前の取得日は「旧」として残る
・あずさに渡す読み取りに、取得日・期限・取り直しが入る
・書類のフォルダ：会社ごと・補助金ごとのフォルダに記録が置かれ、この端末の記録を消してもフォルダから戻る（別のPCで同じフォルダを選んだのと同じ）
・「写しを入れる」で、会社謄本の写しは会社の「共通書類」フォルダに入り、共通の記録に写しのファイル名が付く
フォルダは試し用のブラウザの中のフォルダ（OPFS）を使う。中継は試験の側で答える。"""
import sys, os, json, threading, http.server, socketserver, functools, datetime
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, ROOT, SHOTS

CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
CO = '久富交通株式会社（実演用ダミー）'
SAMPLE = '#tgMotoBody .it[data-id=moto_sample_hisadomi]'

async def test(p):
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    try:
        ctx = await b.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
        errs = []
        async def gate(route):
            if route.request.method == 'OPTIONS':
                await route.fulfill(status=200, headers=CORS, body=''); return
            await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
        await ctx.route('**/api/gate*', gate)
        await ctx.add_init_script("localStorage.setItem('trisight_access_code','TEST');localStorage.setItem('trisight_open_trigate','1');localStorage.setItem('trisight_open_trigate_code','TEST');window.prompt=()=>'TEST';")
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append('TriGate: ' + str(e)))
        await pg.goto('http://127.0.0.1:%d/TriGate.html' % port); await pg.wait_for_timeout(1500)
        if await pg.query_selector('#ogGo'):
            await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
        await pg.click('#tgMotoTab'); await pg.wait_for_timeout(400)
        await pg.click('#tgMotoBody [data-act=sample]'); await pg.wait_for_timeout(300)
        k = await pg.evaluate("window.tgMoto.kyotsu(%s)" % json.dumps(CO))
        assert k['docs'].get('kyoka', {}).get('取得日') and k['docs'].get('tsucho', {}).get('取得日'), '見本の許可証・通帳が会社の共通書類に入っていません：%r' % k
        assert 'tohon' not in k['docs'], '見本の会社謄本が最初から取得済みになっています'
        assert await pg.locator(SAMPLE + " tbody:has-text('許可証') .kyo").count() == 1, '許可証の行に会社の共通書類の欄が出ません'
        # 会社謄本を「そろった」に
        await pg.select_option(SAMPLE + " tr:has-text('履歴事項') select", 'そろった'); await pg.wait_for_timeout(300)
        k = await pg.evaluate("window.tgMoto.kyotsu(%s)" % json.dumps(CO))
        today = datetime.date.today().isoformat()
        assert k['docs'].get('tohon', {}).get('取得日') == today, '会社謄本の取得日が会社の共通の記録に入りません：%r' % k['docs'].get('tohon')
        # 同じ会社の別の補助金（Web申請の一覧から預ける）
        await pg.evaluate("localStorage.setItem('trisight_dig_company', JSON.stringify({'会社':{'名称':%s}}))" % json.dumps(CO))
        await pg.evaluate("window.tgMoto.fromWeb({title:'試験の補助金B', rows:[{'区分':'申請者','項目':'法人名','打ち込む内容':'久富交通株式会社'}], att:[{'書類':'履歴事項全部証明書','用意する人':'ご本人'},{'書類':'見積書','用意する人':'外部'}]})")
        await pg.click('#tgMotoClose'); await pg.click('#tgMotoTab'); await pg.wait_for_timeout(300)
        mb = await pg.evaluate("window.tgMoto.all().filter(function(m){return m.program==='試験の補助金B'})[0]")
        B = '#tgMotoBody .it[data-id=%s]' % mb['id']
        tb = [d for d in mb['docs'] if '履歴事項' in d['名前']][0]
        assert tb['状態'] == 'そろった', '別の補助金で、取得済みの会社謄本が「そろった」になりません（聞き直しになる）：%r' % tb
        # 別の補助金だけ期限切れにする
        later = (datetime.date.today() + datetime.timedelta(days=150)).isoformat()
        await pg.fill(B + " input[data-m=申請予定日]", later); await pg.wait_for_timeout(200)
        await pg.fill(B + " tbody:has-text('履歴事項') input[data-k=期限月]", '3'); await pg.wait_for_timeout(200)
        await pg.click(B + " tbody:has-text('履歴事項') input[data-k=期限出所]"); await pg.wait_for_timeout(200)
        await pg.keyboard.type('試験用の要領 3ページ'); await pg.keyboard.press('Tab'); await pg.wait_for_timeout(300)
        assert await pg.locator(B + " tr.ngrow:has-text('履歴事項') .ngst").count() == 1, '期限に合わない補助金で「取り直しが必要」が出ません'
        assert await pg.locator(SAMPLE + " tr:has-text('履歴事項') .ngst").count() == 0, '期限を書いていない見本の補助金まで取り直しになっています'
        a = await pg.evaluate("window.tgMoto.all()")
        st = {m['program']: [d['状態'] for d in m['docs'] if '履歴事項' in d['名前']][0] for m in a}
        assert st['試験の補助金B'] == '未着手' and st[[x for x in st if 'バリアフリー' in x][0]] == 'そろった', '取り直しの状態が申請の素の記録に写っていません：%r' % st
        s = await pg.evaluate('window.tgMoto.summary(window.tgMoto.all().filter(function(m){return m.program==="試験の補助金B"})[0])')
        assert '取り直しが必要' in s and '試験用の要領 3ページ' in s, 'あずさに渡す読み取りに期限と取り直しが入りません：%s' % s
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True); await pg.locator(B).screenshot(path=os.path.join(SHOTS, 'TriGate_kyotsu_torinaoshi.png'))
        # 取り直し：取得日を書き換える
        newd = (datetime.date.today() + datetime.timedelta(days=90)).isoformat()
        await pg.fill(B + " tbody:has-text('履歴事項') input[data-kk=取得日]", newd); await pg.press(B + " tbody:has-text('履歴事項') input[data-kk=取得日]", 'Tab'); await pg.wait_for_timeout(300)
        assert await pg.locator(B + " tr:has-text('履歴事項') .ngst").count() == 0, '取得日を書き換えても取り直しが消えません'
        k = await pg.evaluate("window.tgMoto.kyotsu(%s)" % json.dumps(CO))
        assert k['docs']['tohon']['取得日'] == newd and [x['取得日'] for x in k['docs']['tohon'].get('旧', [])] == [today], '前の取得日が「旧」として残りません：%r' % k['docs']['tohon']
        # 書類のフォルダ（試し用のブラウザの中のフォルダ）
        await pg.evaluate("(async function(){ var r = await navigator.storage.getDirectory(); await window.tgMoto.useFolder(r); })()"); await pg.wait_for_timeout(800)
        files = await pg.evaluate("""(async function(){ var r = await navigator.storage.getDirectory(), out = []; for await (var c of r.values()){ if(c.kind!=='directory') continue; for await (var s of c.values()){ if(s.kind!=='directory') continue; for await (var f of s.values()) out.push(c.name+'/'+s.name+'/'+f.name); } } return out.sort(); })()""")
        assert '久富交通株式会社_実演用ダミー/共通書類/共通書類の記録.json' in files and '久富交通株式会社_実演用ダミー/試験の補助金B/書類集めの記録.json' in files, '書類のフォルダに会社ごと・補助金ごとの記録が置かれません：%r' % files
        # 写しを入れる（会社謄本→共通書類フォルダ）
        assert await pg.locator(B + " tbody:has-text('履歴事項') [data-act=copy]").count() == 1, '「写しを入れる」が出ません'
        async with pg.expect_file_chooser() as fc:
            await pg.click(B + " tbody:has-text('履歴事項') [data-act=copy]")
        ch = await fc.value
        await ch.set_files(files=[{'name': '履歴事項全部証明書.pdf', 'mimeType': 'application/pdf', 'buffer': b'%PDF-1.4 test'}]); await pg.wait_for_timeout(800)
        k = await pg.evaluate("window.tgMoto.kyotsu(%s)" % json.dumps(CO))
        assert k['docs']['tohon'].get('ファイル名') == '履歴事項全部証明書.pdf', '写しのファイル名が会社の共通の記録に付きません：%r' % k['docs']['tohon']
        files = await pg.evaluate("""(async function(){ var r = await navigator.storage.getDirectory(), d = await (await r.getDirectoryHandle('久富交通株式会社_実演用ダミー')).getDirectoryHandle('共通書類'), out = []; for await (var f of d.values()) out.push(f.name); return out.sort(); })()""")
        assert '履歴事項全部証明書.pdf' in files, '会社謄本の写しが「共通書類」フォルダに入りません：%r' % files
        # 別のPCで同じフォルダを選んだのと同じ：この端末の記録を消して、フォルダから戻す
        await pg.wait_for_timeout(600)
        await pg.evaluate("localStorage.removeItem('tg_shinsei_moto'); localStorage.removeItem('tg_kyotsu_shorui');")
        await pg.evaluate("(async function(){ var r = await navigator.storage.getDirectory(); await window.tgMoto.useFolder(r); })()"); await pg.wait_for_timeout(800)
        a = await pg.evaluate("window.tgMoto.all().map(function(m){return m.program})")
        k = await pg.evaluate("window.tgMoto.kyotsu(%s)" % json.dumps(CO))
        assert '試験の補助金B' in a and k['docs'].get('tohon', {}).get('取得日') == newd, 'フォルダから記録が戻りません：%r %r' % (a, k)
        if SHOTS:
            await pg.screenshot(path=os.path.join(SHOTS, 'TriGate_kyotsu_folder.png'))
        # 2026-12-10-03：前の版で「そろった」にした共通書類（共通の記録が無いもの）は、共通の記録へ引き継ぐ
        await pg.evaluate("localStorage.setItem('tg_kyotsu_shorui','{}'); localStorage.setItem('tg_shinsei_moto', JSON.stringify([{id:'old1',company:'旧版の会社',program:'補助金X',docs:[{名前:'通帳の写し',種類:'書類',状態:'そろった'}],items:[]},{id:'old2',company:'旧版の会社',program:'補助金Y',docs:[{名前:'通帳の写し（振込先口座）',種類:'書類',状態:'未着手'}],items:[]}]));")
        await pg.evaluate("window.tgMoto.useFolder(null)"); await pg.wait_for_timeout(300)
        k = await pg.evaluate("window.tgMoto.kyotsu('旧版の会社')")
        y = await pg.evaluate("window.tgMoto.all().filter(function(m){return m.id==='old2'})[0].docs[0].状態")
        assert k['docs'].get('tsucho', {}).get('済') and y == 'そろった', '前の版で「そろった」にした書類が共通の記録へ引き継がれず、別の補助金で聞き直しになります：%r %r' % (k, y)
        s = await pg.evaluate("window.tgMoto.summary(window.tgMoto.all().filter(function(m){return m.id==='old2'})[0])")
        assert '取得済み（取得日は未記入）' in s, '取得日の無い引き継ぎが、あずさに伝わりません：%s' % s
        assert not errs, '画面の中で誤りが出ました：%r' % errs
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
