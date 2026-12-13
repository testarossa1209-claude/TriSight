# -*- coding: utf-8 -*-
"""トライタイム 2026-12-13-01：月次の売上資料の「数値解析ロボへ送る」（宏史さんの決定 2026-12-13：数字が親機に入る口は数値解析ロボの1本）。
架空の数字だけを使う。
・ボタンの名前が「数値解析ロボへ送る」になり、「親機トライサイトへ送る」は無い
・押すと、数値解析ロボの受け取り口（trisight_numhub_inbox）に部署の月ごとの数字が置かれ、数値解析ロボの画面を開く
・親機への直接の受け渡し（trisight_parser_output）には書かない。職員ごとの数字（名前）は受け取り口に入れない
・画面の中で誤りが出ない"""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run
NAME = 'TriTime.html'
SEED = open(os.path.join(os.path.dirname(__file__), 'test_TriTime_mokuhyo_nokori.py'), encoding='utf-8').read().split('SEED = """')[1].split('"""')[0]

async def test(p):
    s = Screen(); pg = await s.open(p, NAME, w=1300, h=1000)
    try:
        await pg.evaluate(SEED); await pg.reload(); await pg.wait_for_timeout(2000)
        await pg.evaluate("document.querySelector('#tabs button[data-tab=model]').click()"); await pg.wait_for_timeout(600)
        await pg.fill('#md_goal', '10000000'); await pg.click('#md_save'); await pg.wait_for_timeout(600)
        t = await pg.inner_text('#cardSr')
        assert '数値解析ロボへ送る' in t and '親機トライサイトへ送る' not in t, 'ボタンの名前が直っていません'
        await pg.evaluate("""localStorage.removeItem('trisight_parser_output');
          window.__opened=[]; window.open=function(u,n){ window.__opened.push(u); return null; };""")
        await pg.evaluate("document.getElementById('sr_send').click()"); await pg.wait_for_timeout(500)
        box = await pg.evaluate("localStorage.getItem('trisight_numhub_inbox')")
        assert box, '数値解析ロボの受け取り口に置かれていません：' + await pg.inner_text('#sr_msg')
        d = json.loads(box)['data']
        ms = list(d['months'].values())
        assert d['app'] == 'TriTime' and d['kind'] == 'salesReport' and d['text'] and ms, '置いた中身が違います：%r' % d
        assert ms[-1]['live'] and ms[-1]['goal'] == 10000000 and ms[-1]['sModel'] > 0, '月ごとの数字が入っていません：%r' % ms
        assert '看護 一子' not in box, '職員の名前が受け取り口に入っています'
        assert await pg.evaluate("localStorage.getItem('trisight_parser_output')") is None, '親機へ直接書いています'
        op = await pg.evaluate("window.__opened")
        assert any('TriSight_NumericParser_v3.html' in (u or '') for u in op), '数値解析ロボの画面を開いていません：%r' % op
        await s.shot('#cardSr', 'tritime_numrobo_send.png')
        assert not s.errs, '画面の中で誤りが出ました：%s' % s.errs
    finally:
        await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
