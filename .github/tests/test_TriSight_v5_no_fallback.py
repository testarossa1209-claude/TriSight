# -*- coding: utf-8 -*-
"""トライサイト本体 2026-12-20-01 の試験（新しいモデルが失敗したとき、前のモデルへ黙って切り替えない）
① あずさ・つかさの口（tsCallOpenAI）・なぎさの口（tsCallAnthropic）とも、新しいモデル（primary）が失敗したら
   前のモデル（fallback）を呼ばずに止まり、どのモデルで失敗したか・中継の理由・「自動の切り替えは行いません」が文面に入る
② 空の答えのときも同じく止まる
③ 成功したときは primary の答えを返し、「使用中のAI」の行に primary が出る
④ 認証コードが合わない（401）ときの扱いは今までどおり
⑤ ワークフロー実行で失敗したとき、利用者に出る知らせ（alert）に上の文面が出る
AI連携オプション（TriSight_v5_auto.html）も同じ作りのため、test_TriSight_v5_auto_no_fallback.py からこの試験を呼ぶ"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run

async def check(p, screen):
    s = Screen(); seen = []; mode = {'v': 'fail'}
    async def handler(route):
        b = json.loads(route.request.post_data or '{}'); seen.append(b.get('model'))
        m = mode['v']
        if m == 'fail':
            await route.fulfill(status=500, content_type='application/json', body=json.dumps({'error': {'message': '試験の失敗'}}, ensure_ascii=False))
        elif m == 'auth':
            await route.fulfill(status=401, content_type='application/json', body='{}')
        elif m == 'empty':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'choices': [{'message': {'content': ''}}], 'content': []}))
        else:
            await route.fulfill(status=200, content_type='application/json', body=json.dumps(
                {'choices': [{'message': {'content': '試験の答え'}, 'finish_reason': 'stop'}],
                 'content': [{'type': 'text', 'text': '試験の答え'}], 'stop_reason': 'end_turn'}, ensure_ascii=False))
    pg = await s.open(p, screen)
    await pg.route('**/api/anthropic*', handler); await pg.route('**/api/openai*', handler)
    try:
        await pg.evaluate("(function(){var g=document.getElementById('openGate'); if(g) g.remove(); document.documentElement.className=document.documentElement.className.replace(/\\s*openLocked/g,'');})()")
        prim = await pg.evaluate("({a: TS_MODELS.azusa.primary, n: TS_MODELS.nagisa.primary, af: TS_MODELS.azusa.fallback, nf: TS_MODELS.nagisa.fallback})")
        calls = {
            'azusa': ("tsCallOpenAI('azusa', [{role:'system',content:'s'},{role:'user',content:'u'}], 'あずさエラー: ')", prim['a'], prim['af']),
            'nagisa': ("tsCallAnthropic('nagisa', 's', 'u')", prim['n'], prim['nf']),
        }
        for role, (expr, pm, fb) in calls.items():
            for m in ('fail', 'empty'):
                mode['v'] = m; seen.clear()
                msg = await pg.evaluate("(async function(){ try{ await " + expr + "; return 'NOERR'; }catch(e){ return String(e.message); } })()")
                assert msg != 'NOERR', '%s：%s のとき止まっていません' % (role, m)
                assert seen == [pm], '%s：%s のとき primary だけを1回呼ぶはずが %s を呼びました（fallback=%s）' % (role, m, seen, fb)
                assert pm in msg and '自動の切り替えは行いません' in msg and 'もう一度実行してください' in msg, '%s：文面が足りません：%s' % (role, msg)
                assert ('試験の失敗' if m == 'fail' else '空の答え') in msg, '%s：中継の理由が文面に入っていません：%s' % (role, msg)
            mode['v'] = 'ok'; seen.clear()
            got = await pg.evaluate("(async function(){ return await " + expr + "; })()")
            assert got == '試験の答え' and seen == [pm], '%s：成功時に primary の答えを返していません：%s %s' % (role, got, seen)
            mode['v'] = 'auth'; seen.clear()
            msg = await pg.evaluate("(async function(){ try{ await " + expr + "; return 'NOERR'; }catch(e){ return String(e.message); } })()")
            assert '認証コードが合いません' in msg and seen == [pm], '%s：401 の扱いが変わっています：%s %s' % (role, msg, seen)
            await pg.evaluate("localStorage.setItem('trisight_access_code','TEST')")
        line = await pg.evaluate("document.getElementById('modelLine') ? document.getElementById('modelLine').textContent : ''")
        assert prim['a'] in line and prim['n'] in line and '前のモデルで実行' not in line, '「使用中のAI」の行が違います：' + line
        # ⑤ ワークフロー実行で失敗したとき、利用者に出る知らせ
        mode['v'] = 'fail'; s.dialogs.clear()
        await pg.evaluate("startWorkflow()"); await pg.wait_for_timeout(500)
        await pg.evaluate("""(function(){
          document.getElementById('purpose').value='試験の会社の報告書がそろうこと';
          document.getElementById('situation').value='試験の起案者';
          document.getElementById('input').value='試験の報告書を作成してください。';
          var sel=document.getElementById('kbSel'); if(sel){ sel.value=''; }
        })()""")
        await pg.click('#btn'); await pg.wait_for_timeout(3000)
        hit = [d for d in s.dialogs if '自動の切り替えは行いません' in d]
        assert hit and prim['n'] in hit[0], 'ワークフロー実行の失敗で、知らせに文面が出ていません：' + ' / '.join(s.dialogs)
        print(screen + ' の知らせ：' + hit[0])
        assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
    finally:
        await s.close()

async def test(p):
    await check(p, 'TriSight_v5.html')

if __name__ == '__main__':
    sys.exit(run(test))
