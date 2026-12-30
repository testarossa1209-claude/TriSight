# -*- coding: utf-8 -*-
"""トライタイムのつかさが、職員をフルネームで呼ばない（2026-12-30-16・宏史さんの指摘 12:26）
① フルネームのまま覚えた呼び名は短く直り、「宏史さん」と呼ぶ  ② ほかの職員は名字、同じ名字がいるときはフルネーム（12:32 の指示）  ③ 読みを分けられないときは、もう一度聞く"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriTime.html', w=1300, h=850)
    try:
        r = await pg.evaluate("""() => {
          const up = Date.now(), J = JSON.stringify, L = [['a','野木　宏史'],['b','試験 太郎'],['c','山田 花子'],['d','山田 次郎'],['e','佐藤 三郎']].map(x => ({ id:x[0], name:x[1], emp:'常勤', job:'看護師（正看）', dept:'訪問看護部', upd:up })), out = {};
          localStorage.setItem('tritime_staff', J(L)); localStorage.setItem('tritime_dept', 'nurse');
          const go = (id, v) => { localStorage.setItem('tritime_device', J({ me:id, share:true })); localStorage.setItem('tribanso_yobina', J({ ['id:' + id]: v })); ttYobinaNaosu(); return [ttMe().name, JSON.parse(localStorage.getItem('tribanso_yobina'))['id:' + id] || null]; };
          out.b = go('b', { n:'試験 太郎', y:'しけん たろう' }); out.c = go('c', { n:'山田 花子', y:'やまだはなこ' }); out.e = go('e', { n:'佐藤 三郎', y:'さとうさぶろう' }); out.d = go('b', { n:'たろちゃん', y:'たろちゃん' }); out.a = go('a', { n:'野木　宏史', y:'のぎひろし' });
          return out; }""")
        assert r['a'] == ['宏史', {'n': '宏史', 'y': 'ひろし'}], str(r['a'])
        assert r['b'] == ['試験', {'n': '試験', 'y': 'しけん'}], str(r['b'])
        assert r['c'] == ['山田 花子', {'n': '山田 花子', 'y': 'やまだはなこ'}], str(r['c'])
        assert r['e'] == ['佐藤', None], str(r['e'])
        assert r['d'][1]['n'] == 'たろちゃん', '自分で決めた呼び名が変わっています'
        await pg.evaluate("() => TriBanso.hello(function(){})")
        await pg.wait_for_selector('#tgNavi', timeout=8000); t = await pg.inner_text('#tgNavi')
        assert '、宏史さん。トライタイムナビゲーターのつかさです' in t and '野木' not in t, '呼び方が違います：' + t
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(800); await pg.screenshot(path=os.path.join(SHOTS, 'yobina.png'))
        assert not s.errs, s.errs[0]
    finally:
        await s.close()

if __name__ == '__main__':
    sys.exit(run(test, navi=True))
