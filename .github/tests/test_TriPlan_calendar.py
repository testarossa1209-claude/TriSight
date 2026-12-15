# -*- coding: utf-8 -*-
"""受給計画書の「いつまでに何をするか（カレンダー）」のページ（2026-12-14・宏史さんの要求）の試験
・「進める」が1件も無いときは、カレンダーのページは出ない
・「進める」にすると、時系列のページの次に、工程のある月から締切の月まで1か月1ページで出る（月曜はじまりの7列）
・日の枠に【御社】【当社】【締切】の札が、制度名とやることの文字で置かれる。入金の見込みは載らない
・受け渡し箱のカードに公募要領から作った日ごとの工程（tt_steps）があれば、それを使う（月単位の時系列は使わない）
・1日の札は2件まで（3件以上は、5週までの月で2件・6週の月で1件と「ほか○件」）。印刷（A4横）でも1か月が1ページの中に収まる（6週の月も）
・2026-12-15：同じ制度・同じ日の必要書類（kind が doc）は札1枚「必要書類をそろえる（○点）」にまとまる
・画面の中で誤りが出ない
試験の会社・制度は架空。"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS
from test_TriPlan_kessai import load

PLAN = {
  "様式": "受給計画データ", "計画番号": "TEST-CAL", "作成日": "2026-12-14",
  "宛先": {"会社名": "架空運輸株式会社", "代表者": "代表取締役 架空 太郎 様"},
  "前提": ["試験用"], "当社の受け持ち": "試験", "当社が受け持たないこと": "試験",
  "制度": [
    {"id": "a", "名称": "架空の助成金A", "発出元": "架空省", "使い道": "試験", "締切": "2027-03-31",
     "ご準備いただくこと": ["賃金台帳（直近6か月）"],
     "時系列": [{"時期": "2027-01-15", "内容": "就業規則のご確認"}, {"時期": "2027-03-20", "内容": "申請書の作成と提出"},
               {"時期": "2027-03-31", "内容": "締切"}, {"時期": "2027-07", "内容": "入金", "入金": True}]},
    {"id": "b", "名称": "架空の補助金B", "発出元": "架空庁", "使い道": "試験", "締切": "2027-02-26",
     "ご準備いただくこと": [], "時系列": [{"時期": "2027-02", "内容": "月単位の書類のご準備"}]}
  ],
  "確認待ち": [], "見送り": [], "約束ごと": ["試験"]
}
YR = [{"id": "y1", "title": "GビズIDプライムを取得する", "who": "御社", "due": "2027-01-20", "est": False, "kind": "plan"}] + \
     [{"id": "y%d" % i, "title": "架空の作業%d" % i, "who": "御社", "due": "2027-02-10", "est": False, "kind": "plan"} for i in range(2, 7)] + \
     [{"id": "z%d" % i, "title": "架空の書類%d" % i, "who": "御社", "due": "2027-02-03", "est": False, "kind": "doc"} for i in range(1, 4)] + \
     [{"id": "y7", "title": "交付申請書を作成する", "who": "当社", "due": "2027-02-19", "est": False, "kind": "plan"}]
CARD_B = {"id": "TP-TEST-CAL-b", "source_product": "TriGate®", "source_detail": "受給計画書（TriPlan）", "auth_code": "TEST", "company_name": "架空運輸株式会社",
          "program_name": "架空の補助金B", "deadlines": ["2027-02-26"], "reverse_tasks": [], "status": "未着手", "tt_steps": YR, "tt_source": "youryou"}
TITLE = '補助金・助成金 受給計画書　いつまでに何をするか（カレンダー）'

async def cal(pg):
    return await pg.evaluate("""[].filter.call(document.querySelectorAll('#out section.page'), function(e){ return e.dataset.title === %s; }).map(function(e){
      var c = {}; e.querySelectorAll('table.cal td').forEach(function(td){ var dn = td.querySelector('.dn'); if(dn) c[dn.textContent] = td.innerText; });
      return { m:e.querySelector('h2').textContent, head:e.querySelector('table.cal tr').innerText, c:c };
    })""" % json.dumps(TITLE, ensure_ascii=False))

async def fits(pg):
    # 紙の下端の約1cmの余裕（受給計画書のページ割りと同じ物差し：上から 210-18-10mm）の中に、カレンダーと注記が収まっているか
    return await pg.evaluate("""(function(){ var MM = 96 / 25.4, LIM = (210 - 18 - 10) * MM, ng = [];
      [].forEach.call(document.querySelectorAll('#out section.page'), function(e){ if(e.dataset.title !== %s) return;
        var last = e.querySelector('.ft').previousElementSibling, h = last.getBoundingClientRect().bottom - e.getBoundingClientRect().top;
        if(h > LIM) ng.push(e.querySelector('h2').textContent + '：' + Math.round(h / MM) + 'mm'); });
      return ng; })()""" % json.dumps(TITLE, ensure_ascii=False))

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriPlan.html', w=1300, h=1000)
    try:
        await pg.evaluate("['triplan_last','tritask_inbox','tg_kessai','triplan_decisions','tritime_mgmt'].forEach(function(k){ localStorage.removeItem(k); })")
        await load(pg, PLAN)
        assert not await cal(pg), '「進める」が無いのに、カレンダーのページが出ています'
        await pg.click('button[data-id="a"][data-v="go"]'); await pg.wait_for_timeout(400)
        c = await cal(pg)
        assert [x['m'] for x in c] == ['2027年1月', '2027年2月', '2027年3月'], '工程のある月から締切の月までのページになっていません：%s' % [x['m'] for x in c]
        assert c[0]['head'].replace('\t', '').replace('\n', '').startswith('月火水木金土日'), '月曜はじまりの7列になっていません：' + c[0]['head']
        titles = await pg.eval_on_selector_all('#out section.page', 'els => els.map(e => e.dataset.title)')
        i = titles.index(TITLE)
        assert titles[i - 1] == '補助金・助成金 受給計画書　時系列', 'カレンダーのページが時系列の次にありません：%s' % titles
        assert '【御社】架空の助成金A：就業規則のご確認' in c[0]['c']['15'], '1月15日の枠に御社の札がありません：%s' % c[0]['c'].get('15')
        assert '【当社】架空の助成金A：申請書の作成と提出' in c[2]['c']['20'] and '【締切】架空の助成金A：申請締切' in c[2]['c']['31'], '3月の当社の札・締切の札：%s / %s' % (c[2]['c'].get('20'), c[2]['c'].get('31'))
        assert '【御社】架空の助成金A：賃金台帳（直近6か月）' in c[2]['c']['17'], '書類の札（書類をそろえ終える日）がありません：%s' % c[2]['c'].get('17')
        alltxt = json.dumps(c, ensure_ascii=False)
        assert '入金' not in alltxt, 'カレンダーに入金の見込みが載っています'
        # 公募要領から作った日ごとの工程があるカードは、それを使う
        await pg.evaluate("(c) => localStorage.setItem('tritask_inbox', JSON.stringify(JSON.parse(localStorage.getItem('tritask_inbox') || '[]').concat([c])))", CARD_B)
        await pg.click('button[data-id="b"][data-v="go"]'); await pg.wait_for_timeout(400)
        c = await cal(pg)
        assert [x['m'] for x in c] == ['2027年1月', '2027年2月', '2027年3月'], '月の並びが変わっています：%s' % [x['m'] for x in c]
        assert '【御社】架空の補助金B：GビズIDプライムを取得する' in c[0]['c']['20'], '公募要領から作った工程が使われていません：%s' % c[0]['c'].get('20')
        assert '月単位の書類のご準備' not in json.dumps(c, ensure_ascii=False), '公募要領から作った工程があるのに、月単位の時系列が載っています'
        d10 = c[1]['c']['10']
        assert d10.count('【御社】') == 2 and 'ほか3件' in d10, '1日に5件あるとき（5週までの月）は2件と「ほか3件」のはず：' + d10
        # 2026-12-15：同じ制度・同じ日の必要書類（kind が doc）は札1枚「必要書類をそろえる（○点）」にまとまる
        d03 = c[1]['c']['3']
        assert d03.count('【御社】') == 1 and '【御社】架空の補助金B：必要書類をそろえる（3点）' in d03 and 'ほか' not in d03, '同じ日の必要書類3件が札1枚にまとまっていません：' + d03
        assert '【当社】架空の補助金B：交付申請書を作成する' in c[1]['c']['19'] and '【締切】架空の補助金B：申請締切' in c[1]['c']['26'], '2月の当社の札・締切の札：%s / %s' % (c[1]['c'].get('19'), c[1]['c'].get('26'))
        ng = await fits(pg)
        assert not ng, '画面で、カレンダーが紙の1ページに収まっていません：%s' % ng
        await pg.emulate_media(media='print'); await pg.wait_for_timeout(300)
        ng = await fits(pg)
        assert not ng, '印刷の見た目で、カレンダーが紙の1ページに収まっていません：%s' % ng
        await pg.emulate_media(media='screen')
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True)
            r = await pg.evaluate("""(function(){ var e = [].filter.call(document.querySelectorAll('#out section.page'), function(x){ return x.dataset.title === %s; })[1];
              e.scrollIntoView({ block:'start' }); var b = e.getBoundingClientRect(); return { x:b.left, y:b.top, width:b.width, height:Math.min(b.height, innerHeight - b.top) }; })()""" % json.dumps(TITLE, ensure_ascii=False))
            await pg.screenshot(path=os.path.join(SHOTS, 'TriPlan_calendar.png'), clip=r)
        # 6週にわたる月（2027年8月）に札が多くても、1ページに収まる
        P6 = json.loads(json.dumps(PLAN)); P6['制度'][0]['締切'] = '2027-08-31'
        P6['制度'][0]['時系列'] = [{"時期": "2027-08-%02d" % n, "内容": "架空の工程%d" % n} for n in (2, 9, 16, 23, 30)] * 4
        await pg.evaluate("['triplan_last','tritask_inbox','tg_kessai','triplan_decisions'].forEach(function(k){ localStorage.removeItem(k); })")
        await load(pg, P6); await pg.click('button[data-id="a"][data-v="go"]'); await pg.wait_for_timeout(400)
        c = await cal(pg)
        assert c[-1]['m'] == '2027年8月' and 'ほか3件' in c[-1]['c']['30'], '6週の月の札の出方：%s' % c[-1]['c'].get('30')
        await pg.emulate_media(media='print'); await pg.wait_for_timeout(300)
        ng = await fits(pg)
        assert not ng, '印刷の見た目で、6週の月のカレンダーが紙の1ページに収まっていません：%s' % ng
        assert not s.errs, '受給計画書の画面の中で誤り：%s' % s.errs
    finally:
        await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
