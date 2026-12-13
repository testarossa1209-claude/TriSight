# -*- coding: utf-8 -*-
"""数値解析ロボ 2026-12-13-01：全システムの数字の窓口（保管庫）と照合（宏史さんの決定 2026-12-13）。
架空の会社・部署の数字だけを使う（本物の情報は使わない）。
・トライタイムが受け取り口に置いた売上資料を、開いたときに受け取り、保管庫に出所付きで入れる
・受け取った文章を本体のベース資料へ渡す（trisight_parser_output と、出所 _src に「数値解析ロボ」）
・トライタイムの「数字を書き出す」のファイルも、ファイルの選択で受け取れる
・照合：月次推移の累計の不一致／部署の実績が会社の売上高を上回る／前と値が違う、の3つが画面に出る
・画面の中で誤りが出ない"""
import os, sys, json, tempfile
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run
NAME = 'TriSight_NumericParser_v3.html'

TT = {'app': 'TriTime', 'kind': 'salesReport', 'dept': '試験部', 'made': '2026-12-13T10:00', 'hidden': True,
      'text': '■トライタイム 月次の売上資料（試験）', 'months': {
          '2026-10': {'month': '2026-10', 'goal': 1000000, 'sModel': 900000, 'sPlan': 800000, 'sFc': 850000, 'sAct': 700000, 'actDone': 5},
          '2026-11': {'month': '2026-11', 'live': True, 'goal': 0, 'sModel': 1, 'sPlan': 1, 'sFc': 1, 'sAct': 0, 'actDone': 0}}}

async def test(p):
    s = Screen(); pg = await s.open(p, NAME)
    try:
        # PDFの読み取り部品（外部）は、この試験では使わないので空の代わりを返す
        await pg.route('**/pdf.min.js', lambda r: r.fulfill(status=200, content_type='application/javascript', body='window.pdfjsLib={GlobalWorkerOptions:{}};'))
        await pg.reload(); await pg.wait_for_timeout(800); s.errs.clear()
        await pg.evaluate("localStorage.removeItem('trisight_numhub_v1')")
        # 架空の会社の月次推移（10月の売上高 50万・累計の欄が合わない）を保管庫へ
        await pg.evaluate("""TriNumHub.add({app:'NumericParser',kind:'monthlyPL',src:'月次推移PDF（試験）',company:'試験株式会社',scope:'会社全体',text:'x',
          items:[{metric:'売上高',month:'2026-9',value:400000},{metric:'売上高',month:'2026-10',value:500000}],
          sums:[{metric:'売上高計',total:999999,sum:900000}]})""")
        # トライタイムが受け取り口に置いた状態で開き直す
        await pg.evaluate("localStorage.setItem('trisight_numhub_inbox', JSON.stringify({at:Date.now(), data:%s}))" % json.dumps(TT, ensure_ascii=False))
        await pg.reload(); await pg.wait_for_timeout(1200)
        hub = await pg.evaluate("TriNumHub.all()")
        assert len(hub) == 2, '受け取り口の売上資料が保管庫に入りませんでした：%d件' % len(hub)
        tt = hub[1]
        assert tt['src'] == 'トライタイム（月次の売上資料）' and tt['scope'] == '試験部' and tt['at'], '出所・部署・日時が付いていません：%r' % tt
        assert tt['company'] == '試験株式会社' and tt['companyGuess'], '会社名が保管庫の決算の会社から当てはまりませんでした'
        assert any(x['metric'] == '売上（実績）' and x['month'] == '2026-10' and x['value'] == 700000 for x in tt['items']), '実績の売上が入っていません'
        assert not any(x['metric'] == '売上（実績）' and x['month'] == '2026-11' for x in tt['items']), '看護記録の無い月の実績が入っています'
        assert await pg.evaluate("localStorage.getItem('trisight_numhub_inbox')") is None, '受け取り口が空になっていません'
        out = await pg.evaluate("localStorage.getItem('trisight_parser_output')")
        src = await pg.evaluate("localStorage.getItem('trisight_parser_output_src')")
        assert out and out.startswith('■トライタイム') and '数値解析ロボ' in (src or ''), '本体への受け渡しが入っていません：%r' % src
        assert '部署＞会社' in out, '本体へ渡す文章に照合の指摘が付いていません'
        chk = await pg.inner_text('#hubCheck')
        for k in ('合計の不一致', '部署＞会社'):
            assert k in chk, '照合の「%s」が画面に出ません：%s' % (k, chk)
        # ファイルで同じ部署の数字を受け取る（10月の実績が変わった）→ 値の変化
        TT2 = json.loads(json.dumps(TT)); TT2['months']['2026-10']['sAct'] = 650000
        d = tempfile.mkdtemp(); f = os.path.join(d, 'TriTime_uriage_test.json')
        open(f, 'w', encoding='utf-8').write(json.dumps(TT2, ensure_ascii=False))
        await pg.set_input_files('#fileInput', f); await pg.wait_for_timeout(600)
        assert len(await pg.evaluate("TriNumHub.all()")) == 3, 'ファイルの売上資料が保管庫に入りませんでした'
        chk = await pg.inner_text('#hubCheck')
        assert '値の変化' in chk, '前と違う値が「値の変化」として出ません：%s' % chk
        assert '2026-11' not in chk, '保存前の計算の月が照合に出ています'
        await s.shot('#hubSection', 'numrobo_hub.png')
        assert not s.errs, '画面の中で誤りが出ました：%s' % s.errs
    finally:
        await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
