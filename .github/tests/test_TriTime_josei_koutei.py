# -*- coding: utf-8 -*-
"""受給計画書の工程をトライタイムの月の予定に載せ、あずさが点検する仕組み（2026-12-14・宏史さんの指示）の試験
・受給計画書で「進める」を押すと、時系列とご準備いただくことが工程（tt_steps）として受け渡し箱に入る
  （入金の行と締切そのものの行は入らない／月までの時期は月末／御社の作業は「書類をそろえ終える日」より後にしない／ご準備の書類は書類をそろえ終える日）
・トライタイム（経営企画事務職・管理者）：期限を過ぎた工程は、いちばん上の「やり残しのチェック」に出るだけで、下書きは作らない
・期限の5日前以内の御社の工程は「ご準備のお願い」の下書きになる。「送った」を押すと消える
・「届いていない」を押した工程だけ、遅れの下書きができる。「届いている」→「確かめて済にする」で、やり残しから消える
・トライゲイトの獲得スケジュールの引き出しの上に、やり残しの件数が出る
・画面の中で誤りが出ない
試験の会社・制度は架空。"""
import sys, os, json, datetime, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT, SHOTS
from test_TriPlan_kessai import load

T = datetime.date.today()
def d(n): return (T + datetime.timedelta(days=n)).isoformat()

PLAN = {
  "様式": "受給計画データ", "計画番号": "TEST-KT", "作成日": d(0),
  "宛先": {"会社名": "試験運輸株式会社", "代表者": "代表取締役 試験 太郎 様"},
  "前提": ["試験用"], "当社の受け持ち": "試験", "当社が受け持たないこと": "試験",
  "制度": [
    {"id": "a", "名称": "試験の助成金A", "発出元": "厚生労働省", "使い道": "試験", "締切": "2027-03-31",
     "ご準備いただくこと": ["賃金台帳（直近6か月）", "出勤簿"],
     "時系列": [{"時期": "2027-01-15", "内容": "就業規則のご確認"}, {"時期": "2027-03", "内容": "必要書類のご準備"},
               {"時期": "2027-03-20", "内容": "申請書の作成と提出"}, {"時期": "2027-03-31", "内容": "締切"},
               {"時期": "2027-07", "内容": "入金", "入金": True}]}
  ],
  "確認待ち": [], "見送り": [], "約束ごと": ["試験"]
}

STEPS = [
  {"id": "t1", "title": "就業規則のご確認", "who": "御社", "due": d(-3), "est": False, "kind": "plan"},
  {"id": "t2", "title": "申請書の作成", "who": "当社", "due": d(-1), "est": False, "kind": "plan"},
  {"id": "d3", "title": "賃金台帳（直近6か月）", "who": "御社", "due": d(3), "est": False, "kind": "doc"},
  {"id": "d4", "title": "出勤簿", "who": "御社", "due": d(20), "est": False, "kind": "doc"},
]
CARD = {"id": "TP-TEST-KT-a", "source_product": "TriGate®", "auth_code": "TEST", "company_name": "試験運輸株式会社",
        "program_name": "試験の助成金A", "deadlines": [d(40)], "reverse_tasks": [], "status": "未着手", "tt_steps": STEPS}
SEED = """(function(){
  localStorage.setItem('tritask_inbox', %s); localStorage.setItem('tg_kessai', JSON.stringify({'TP-TEST-KT-a':'go'}));
  localStorage.setItem('tritime_staff', '[]'); localStorage.setItem('tritime_patients', '[]'); localStorage.setItem('tritime_weekly', '[]');
  localStorage.setItem('tritime_events', '[]'); localStorage.setItem('tritime_settings', JSON.stringify({ work:{} }));
  localStorage.setItem('tritime_device', JSON.stringify({ share:false })); localStorage.setItem('tritime_dept', 'office');
})()""" % json.dumps(json.dumps([CARD], ensure_ascii=False), ensure_ascii=False)

async def txt(pg, sel): return await pg.evaluate("(document.querySelector(%r)||{}).innerText||''" % sel)
async def shown(pg, sel): return await pg.evaluate("(function(e){ return !!e && e.style.display !== 'none'; })(document.querySelector(%r))" % sel)

async def test(p):
    # 1. 受給計画書
    s = Screen(); pg = await s.open(p, 'TriPlan.html')
    try:
        await pg.evaluate("['triplan_last','tritask_inbox','tg_kessai','triplan_decisions','tritime_mgmt'].forEach(function(k){ localStorage.removeItem(k); })")
        await load(pg, PLAN)
        await pg.click('button[data-id="a"][data-v="go"]'); await pg.wait_for_timeout(300)
        inbox = json.loads(await pg.evaluate("localStorage.getItem('tritask_inbox')") or '[]')
        st = {x['title']: x for x in inbox[0].get('tt_steps', [])}
        assert set(st) == {'就業規則のご確認', '必要書類のご準備', '申請書の作成と提出', '賃金台帳（直近6か月）', '出勤簿'}, '工程の中身が合いません（入金・締切の行は入らないはず）：%s' % list(st)
        assert st['就業規則のご確認']['who'] == '御社' and st['就業規則のご確認']['due'] == '2027-01-15', '日付まである御社の工程：%s' % st['就業規則のご確認']
        assert st['必要書類のご準備']['due'] == '2027-03-17', '月までの御社の工程は書類をそろえ終える日（締切の14日前）より後にしないはず：%s' % st['必要書類のご準備']
        assert st['申請書の作成と提出']['who'] == '当社' and st['申請書の作成と提出']['due'] == '2027-03-20', '当社の工程：%s' % st['申請書の作成と提出']
        assert st['出勤簿']['who'] == '御社' and st['出勤簿']['due'] == '2027-03-17', 'ご準備の書類の期限：%s' % st['出勤簿']
        assert not s.errs, '受給計画書の画面の中で誤り：%s' % s.errs
    finally:
        await s.close()
    # 2. トライタイム
    s = Screen(); pg = await s.open(p, 'TriTime.html', w=1300, h=1000)
    try:
        # 準備の書き込みは、開き直す前に入れる（開き直す直前の書き込みが試験用のブラウザで見えなくなることがあるため。#305の申請に書いた現象）
        # 準備は受け渡し箱・決裁の印・名簿などだけで、工程の状態（tritime_mgmt）は入れないので、開き直しても試験の途中の状態は消えない
        await pg.context.add_init_script("if(!sessionStorage.getItem('seeded')){ sessionStorage.setItem('seeded','1');" + SEED + "; }")
        await pg.reload(); await pg.wait_for_timeout(2500)
        for _ in range(20):
            if await shown(pg, '#cardJsTodo'): break
            await pg.wait_for_timeout(300)
        assert await shown(pg, '#cardJsTodo'), 'やり残しのチェックが出ていません'
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'TriTime_yarinokoshi.png'), full_page=False)
        t = await txt(pg, '#jsTodo')
        assert 'やり残しのチェックがあります（2件）' in t and '就業規則のご確認' in t and '申請書の作成' in t, 'やり残しの中身が合いません：' + t
        az = await txt(pg, '#jsAz')
        assert '【ご準備のお願い】試験の助成金A' in await pg.evaluate("[].map.call(document.querySelectorAll('#jsAz input.jsSubj'), function(e){ return e.value; }).join('/')"), '5日前以内の書類の、ご準備のお願いの下書きが出ていません'
        assert '遅れ' not in az and '黄信号' not in az, '「届いていない」を押す前に、遅れ・黄信号の下書きが出ています'
        assert '作り終え、御社に内容を確かめていただいたら' in t, '当社の作る工程（申請書の作成）に、作る工程の済の基準が出ていません'
        if SHOTS:
            el = await pg.query_selector('#cardJsAz'); await el.screenshot(path=os.path.join(SHOTS, 'TriTime_azusa.png'))
        body = await pg.evaluate("document.querySelector('#jsAz textarea').value")
        assert '賃金台帳（直近6か月）' in body and '出勤簿' not in body and '開発責任者' in body, 'ご準備のお願いの本文：' + body
        # 手で直した文面は、描き直しても消えない（30秒ごとの同期で描き直されるため）
        await pg.fill('#jsAzB0', body + '\n追記の試験'); await pg.evaluate("document.activeElement.blur()")
        await pg.evaluate("document.querySelector('#tabs button[data-tab=plan]').click()"); await pg.wait_for_timeout(500)
        assert '追記の試験' in await pg.evaluate("document.querySelector('#jsAz textarea').value"), '手で直した下書きの文面が、描き直しで消えました'
        await pg.click('[data-jssent="0"]'); await pg.wait_for_timeout(500)
        assert not await shown(pg, '#cardJsAz'), '「送った」を押しても下書きが消えません'
        await pg.click('[data-jsst="miss"]'); await pg.wait_for_timeout(500)
        t = await txt(pg, '#jsTodo'); az = await txt(pg, '#jsAz')
        assert 'やり残しのチェックがあります（1件）' in t and '「届いていない」と答えた工程' in t, '「届いていない」を押した後のやり残し：' + t
        assert '遅れ' in az, '「届いていない」を押しても、遅れの下書きができません：' + az
        await pg.click('[data-jsk="TP-TEST-KT-a|t2"]'); await pg.wait_for_timeout(500)
        await pg.click('[data-jsst="done"][data-jsk="TP-TEST-KT-a|t1"]'); await pg.wait_for_timeout(500)
        assert not await shown(pg, '#cardJsTodo'), '全部済にしても、やり残しのチェックが消えません'
        assert not await shown(pg, '#cardJsAz'), '届いた工程を済にしても、遅れの下書きが残っています'
        # 1か月カレンダー（野木画面の経営企画部ページ）に、工程と締切の札が重なって出る。試験では野木画面の鍵を使わず、カレンダーの枠を出して「今月」を押す
        await pg.evaluate("document.getElementById('cardNgPlan').style.display=''; document.getElementById('np_this').click()"); await pg.wait_for_timeout(600)
        cal = await pg.evaluate("[].map.call(document.querySelectorAll('#np_cal .npJs'), function(e){ return e.innerText; }).join('/')")
        assert '【御社】就業規則のご確認' in cal and '済' in cal, 'カレンダーに工程の札（済の印つき）が出ません：' + cal
        if SHOTS:
            el = await pg.query_selector('#np_cal'); await el.screenshot(path=os.path.join(SHOTS, 'TriTime_calendar.png'))
        assert not s.errs, 'トライタイムの画面の中で誤り：%s' % s.errs
    finally:
        await s.close()
    # 3. トライゲイトの引き出し（トライゲイトは file:// で開くと本番へ飛ぶ作りのため、手元の http で開く。開き方は test_TriGate_sch_close.py と同じ）
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    try:
        ctx = await b.new_context(viewport={'width': 1600, 'height': 900}, service_workers='block')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        async def gate(route):
            await route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
        await pg.route('**/api/gate*', gate)
        await pg.add_init_script("localStorage.setItem('trisight_access_code','TEST');localStorage.setItem('trisight_open_trigate','1');localStorage.setItem('trisight_open_trigate_code','TEST');window.prompt=()=>'TEST';" + SEED + ";")
        await pg.goto('http://127.0.0.1:%d/TriGate.html' % port); await pg.wait_for_timeout(1500)
        if await pg.query_selector('#ogGo'):
            await pg.click('#ogGo'); await pg.wait_for_timeout(2500)
        await pg.click('#tgSchTab', force=True); await pg.wait_for_timeout(600)
        t = await txt(pg, '#tgSchBody')
        assert 'やり残しのチェックがあります（2件）' in t, 'トライゲイトの引き出しに、やり残しの件数が出ません：' + t[:300]
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'TriGate_yarinokoshi.png'))
        assert not errs, 'トライゲイトの画面の中で誤り：%s' % errs
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
