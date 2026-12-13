# -*- coding: utf-8 -*-
"""本体 2026-12-13-01：数字が本体に入る口は数値解析ロボの1本（宏史さんの決定 2026-12-13）。
・「トライタイムの売上資料を読み込む」の口が無い（本体・AI連携オプションとも）
・数値解析ロボが置いた受け渡し（出所付き）は、従来どおりベース資料欄に入り、出所の名前が出る
・画面の中で誤りが出ない"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run

async def test(p):
    for name in ('TriSight_v5.html', 'TriSight_v5_auto.html'):
        s = Screen(); pg = await s.open(p, name)
        try:
            html = await pg.content()
            assert 'トライタイムの売上資料を読み込む' not in html and 'trTimeImport' not in html, name + ' に読み込みの口が残っています'
            await pg.evaluate("""localStorage.setItem('trisight_parser_output','■試験の数字');
              localStorage.setItem('trisight_parser_output_src','数値解析ロボ（トライタイム（月次の売上資料））');
              localStorage.setItem('trisight_parser_output_at', String(Date.now())); tsApplyParserOutput();""")
            await pg.wait_for_timeout(200)
            assert await pg.input_value('#referenceInput') == '■試験の数字', name + ' のベース資料欄に入りません'
            assert '数値解析ロボ' in await pg.inner_text('#referenceToggleBtn'), name + ' に出所の名前が出ません'
            assert not s.errs, name + ' の画面の中で誤りが出ました：%s' % s.errs
        finally:
            await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
