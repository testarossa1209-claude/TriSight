# -*- coding: utf-8 -*-
"""トライタイム 2026-12-14-01：部署の切り替えの速さ（宏史さん「経営企画から看護部が特におそい」）。
直す前は、職員14人・利用者90人の試験用の記録で、経営企画事務職→訪問看護部が16〜20秒かかっていた（手元で計測）。
・同じ記録で、経営企画事務職→訪問看護部の切り替えが5秒以内に終わる
・画面の中で誤りが出ない（架空の職員・利用者だけを使う）"""
import os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run
NS = 14; NP = 90
SEED="""(function(){ var t=Date.now(), ST=[], P=[], W=[], jobs=['看護師（正看）','理学療法士'];
 for(var i=0;i<%d;i++) ST.push({id:'s'+i,name:'職員'+i,emp:i<8?'常勤':'非常勤',job:jobs[i%%2],dept:'訪問看護部',off:['0','6'],upd:t});
 ST.push({id:'o1',name:'事務 一',emp:'常勤',job:'事務局',dept:'経営企画事務職',off:['0','6'],upd:t});
 var n=0; for(var j=0;j<%d;j++){ var no='2010-01-看-'+(9000+j); var d1=String(1+j%%5), d2=String(1+(j+2)%%5);
  P.push({no:no,name:'試験 '+j,area:['東町','西町','南町'][j%%3],status:'利用中',ins:'介護保険',freq:'週2回',wDays:[d1,d2],upd:t});
  [d1,d2].forEach(function(d){ W.push({id:'w'+(n++),dow:d,time:(9+(j%%7))+':00',min:60,no:no,staffId:'s'+(j%%%d),upd:t}); }); }
 localStorage.setItem('tritime_staff',JSON.stringify(ST)); localStorage.setItem('tritime_patients',JSON.stringify(P));
 localStorage.setItem('tritime_weekly',JSON.stringify(W)); localStorage.setItem('tritime_events','[]');
 localStorage.setItem('tritime_settings',JSON.stringify({work:{}})); localStorage.setItem('tritime_dept','office'); })()""" % (NS,NP,NS)
async def test(p):
    s = Screen(); pg = await s.open(p, 'TriTime.html', w=1300, h=1000)
    try:
        await pg.evaluate(SEED); await pg.reload(); await pg.wait_for_timeout(3000)
        if await pg.query_selector('#ogGo'):
            await pg.click('#ogGo'); await pg.wait_for_timeout(1000)
        t0 = time.time()
        await pg.locator('#deptBar button', has_text='訪問看護部').first.click()
        await pg.evaluate("new Promise(r => requestAnimationFrame(() => setTimeout(r, 0)))")
        dt = time.time() - t0
        assert dt < 5, '経営企画事務職→訪問看護部の切り替えに %.1f 秒かかりました' % dt
        assert '試験 ' in await pg.inner_text('#tab-plan'), '切り替えた後の予定に利用者が出ません'
        assert not s.errs, '画面の中で誤りが出ました：%s' % s.errs
    finally:
        await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
