# -*- coding: utf-8 -*-
"""H&Nパトリオット 2026-12-13-01：数字の照合（6）。数値解析ロボの保管庫だけを見て、食い違いを出す（宏史さんの決定 2026-12-13）。
架空の会社・部署の数字だけを使う。
・保管庫が空のときは「まだ空」と出る
・食い違い（部署の実績＞会社の売上高）が数と中身で出て、「照合し直す」で読み直す
・判定規則（版R1）の表はそのまま出る
・画面の中で誤りが出ない"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run
NAME = 'HN_Patriot.html'

async def test(p):
    s = Screen(); pg = await s.open(p, NAME)
    try:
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
        o = await pg.inner_text('#numOut')
        assert '部署＞会社' in o and '試験部' in o, '食い違いの中身が出ません：%s' % o
        assert 'H' in await pg.inner_text('#ruleTbl') or await pg.inner_text('#ruleTbl'), '判定規則の表が出ません'
        assert '2026-12-13-01' in await pg.inner_text('footer'), '版が出ません'
        await s.shot('#numSec', 'patriot_numcheck.png')
        assert not s.errs, '画面の中で誤りが出ました：%s' % s.errs
    finally:
        await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
