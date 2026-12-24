# -*- coding: utf-8 -*-
"""H&Nパトリオット 2026-12-13-01：数字の照合（6）。数値解析ロボの保管庫だけを見て、食い違いを出す（宏史さんの決定 2026-12-13）。
架空の会社・部署の数字だけを使う。
・保管庫が空のときは「まだ空」と出る
・食い違い（部署の実績＞会社の売上高）が数と中身で出て、「照合し直す」で読み直す
・判定規則（版R1）の表はそのまま出る
・2026-12-14-01：保管庫は会社 → 部署など → 出所に分けて出し、指摘はその会社の欄の中に出る（数値解析ロボと同じ表示・ボタンは無し）
・画面の中で誤りが出ない"""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT
NAME = 'HN_Patriot.html'

async def test(p):
    s = Screen(); pg = await s.open(p, NAME)
    try:
        # 認証コードの関門を通り終わる（関門は通ったあと画面を開き直す）のを待ってから書き込む
        await pg.wait_for_function("localStorage.getItem('trisight_open_trisight') === '1'", timeout=20000)
        await pg.wait_for_load_state('load'); await pg.wait_for_timeout(500)
        await pg.evaluate("localStorage.removeItem('trisight_numhub_v1')")
        await pg.click('#numRe'); await pg.wait_for_timeout(200)
        assert 'まだ空' in await pg.inner_text('#numOut'), '空の保管庫で「まだ空」と出ません'
        await pg.evaluate("""TriNumHub.add({app:'NumericParser',kind:'monthlyPL',src:'月次推移PDF（試験）',company:'試験株式会社',scope:'会社全体',text:'x',
          items:[{metric:'売上高',month:'2026-10',value:500000}],sums:[]});
          TriNumHub.add({app:'TriTime',kind:'deptSales',src:'トライタイム（月次の売上資料）',company:'試験株式会社',scope:'試験部',text:'y',
          items:[{metric:'売上（実績）',month:'2026-10',value:700000}]})""")
        await pg.click('#numRe'); await pg.wait_for_timeout(200)
        assert await pg.inner_text('#nN') == '2', '保管中の記録の数が違います'
        assert await pg.inner_text('#nNg') == '1', '食い違いの数が違います'
        o = await pg.inner_text('#numTbl')
        assert '部署＞会社' in o and '試験部' in o, '食い違いの中身が出ません：%s' % o
        assert 'H' in await pg.inner_text('#ruleTbl') or await pg.inner_text('#ruleTbl'), '判定規則の表が出ません'
        assert await pg.locator('#numTbl .nh-co').count() == 1 and await pg.locator('#numTbl .nh-sc').all_inner_texts() == ['会社全体', '試験部'], '会社・部署の分け方で出ません'
        assert await pg.locator('#numTbl button').count() == 0, 'パトリオットの表に操作のボタンが出ています'
        assert json.load(open(os.path.join(ROOT, 'version.json'), encoding='utf-8'))['patriot'] in await pg.inner_text('footer'), '版が出ません'   # 2026-12-25：版の番号を書き込んでいたため、版が上がるたびに落ちていた
        await s.shot('#numSec', 'patriot_numcheck_bunrui.png')
        assert not s.errs, '画面の中で誤りが出ました：%s' % s.errs
    finally:
        await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
