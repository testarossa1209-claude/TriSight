# -*- coding: utf-8 -*-
"""夜の巡回（.github/scripts/junkai.py）の知らせの出し方の試験（2026-12-25）
・異常があれば Issue を1つ作る。次の夜も同じ中身なら書き足さない。中身が変わったら1回だけ書き足す
・すべて直ったら閉じる。異常が無く、開いた知らせも無い夜は、何も書かない"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import junkai as J

def main():
    calls, st = [], {'open': [], 'c': []}
    def gh(m, p, d=None):
        calls.append(m)
        if m == 'GET': return st['open'] if '/issues?' in p else st['c']
        if m == 'PATCH': st['open'] = []; return {'ok': 1}
        if p == '/issues': st['open'] = [{'number': 9, 'title': d['title'], 'body': d['body']}]
        else: st['c'].append(d)
        return {'ok': 1}
    J.S.gh = gh
    a, b, none = [('試験', ['x.py：あ']), ('版', [])], [('試験', ['x.py：あ', 'y.py：い'])], [('試験', [])]
    assert J.report(a, '') and st['open'] and J.OWNER in st['open'][0]['body'], '知らせが作られません'
    assert J.report(a, '') and not st['c'], '同じ中身を書き足しました'
    assert J.report(b, '') and len(st['c']) == 1, '中身が変わったのに書き足しません'
    assert J.report(b, '') and len(st['c']) == 1, '同じ中身を二度書き足しました'
    assert J.report(none, '') and not st['open'], '直ったのに閉じません'
    calls.clear(); assert J.report(none, '') and calls == ['GET'], '異常が無い夜に何か書きました'

if __name__ == '__main__':
    try: main(); print('OK'); sys.exit(0)
    except AssertionError as e: print('NG：' + str(e)); sys.exit(1)
