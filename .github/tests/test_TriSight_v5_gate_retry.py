# -*- coding: utf-8 -*-
"""トライサイト本体 2026-12-07-01 の試験（ノア月次報告書の作成で止まった件の再発防止）
① 関所の答えが読み取れない形で返っても、もう一度だけ問い合わせて、読めれば「定型文書の作成」で進む
② 新しく実行したとき、前の回のなぎさ・つかさの表示が残らない
③ つかさに、あずさの出力も渡る
④ 差し戻しの理由の欄が、見出し付きで画面に出る"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run

GOOD = json.dumps({"起案の種類": "定型文書の作成", "起案者": "試験の起案者", "問題の当事者": "試験の会社",
                   "問題との位置関係": "事実を得ている", "問題の見え方": "見えている", "立ち位置の根拠": "試験",
                   "立ち位置の自覚": "あり", "出口の書き方": "決着地点", "出口": "試験の報告書がそろうこと",
                   "判定": "進行", "理由": "試験"}, ensure_ascii=False)

async def test(p):
    s = Screen(); calls = {'gate': 0, 'tsukasa_body': ''}
    async def anth(route):
        b = json.loads(route.request.post_data or '{}')
        if '関所' in (b.get('system') or ''):
            calls['gate'] += 1
            txt = '形式の崩れた答え（JSONなし）' if calls['gate'] == 1 else GOOD
        else:
            txt = 'なぎさの試験の出力'
        await route.fulfill(status=200, content_type='application/json',
                            body=json.dumps({'content': [{'type': 'text', 'text': txt}], 'stop_reason': 'end_turn'}, ensure_ascii=False))
    async def oai(route):
        b = json.loads(route.request.post_data or '{}')
        sysm = (b.get('messages') or [{}])[0].get('content', '')
        user = ''.join(m.get('content', '') for m in b.get('messages', []) if m.get('role') == 'user')
        if '【なぎさの出力】' in user:
            calls['tsukasa_body'] = user; txt = 'つかさの試験の出力'
        else:
            txt = 'あずさの試験の出力（報告書本文）'
        await route.fulfill(status=200, content_type='application/json',
                            body=json.dumps({'choices': [{'message': {'content': txt}, 'finish_reason': 'stop'}]}, ensure_ascii=False))
    pg = await s.open(p, 'TriSight_v5.html')
    await pg.route('**/api/anthropic*', anth); await pg.route('**/api/openai*', oai)
    try:
        # 入口の鍵（認証コードの画面）は試験の側で外す（製品の画面は変えない）
        await pg.evaluate("(function(){var g=document.getElementById('openGate'); if(g) g.remove(); document.documentElement.className=document.documentElement.className.replace(/\\s*openLocked/g,'');})()")
        await pg.evaluate("startWorkflow()"); await pg.wait_for_timeout(500)
        await pg.evaluate("""(function(){
          document.getElementById('purpose').value='試験の会社の報告書がそろうこと';
          document.getElementById('situation').value='試験の起案者';
          document.getElementById('input').value='試験の報告書を作成してください。';
          var n=document.getElementById('outN'); n.textContent='前の回のなぎさの表示'; n.className='stage-output visible';
          var t=document.getElementById('outT'); t.textContent='前の回のつかさの表示'; t.className='stage-output visible';
          var sel=document.getElementById('kbSel'); if(sel){ sel.value=''; }
        })()""")
        await pg.click('#btn')
        # あずさの出力が出るまで待つ（関所2回＋あずさ）
        await pg.wait_for_selector('#stageA .ho-go', timeout=20000)
        # ② 前の回の表示が消えている
        n = await pg.evaluate("document.getElementById('outN').textContent")
        t = await pg.evaluate("document.getElementById('outT').textContent")
        assert '前の回' not in n and '前の回' not in t, '新しく実行したのに、前の回のなぎさ・つかさの表示が残っています'
        # ① 関所は2回目で読めて、定型文書の作成として進んだ
        assert calls['gate'] == 2, '関所への問い合わせが2回になっていません（%d回）' % calls['gate']
        g = await pg.evaluate("document.getElementById('outG').innerText")
        assert '読み取れませんでした' not in g and '定型文書' in g, '関所の結果が読み取れたものとして出ていません：' + g[:80]
        # ④ 差し戻しの理由の欄が見出し付きで見えている
        lab = await pg.evaluate("(function(){var i=document.querySelector('#stageA .ho-reason'); if(!i) return ''; var r=i.getBoundingClientRect(); return (i.parentElement.textContent||'')+'|'+(r.width>100&&r.height>15);})()")
        assert '差し戻す理由' in lab and lab.endswith('|true'), '差し戻しの理由の欄が見出し付きで見えていません：' + lab
        await s.shot('#stageA .handoff', 'TriSight_v5_gate_retry_handoff.png')
        await pg.click('#stageA .ho-go'); await pg.wait_for_selector('#stageN .ho-go', timeout=20000)
        await pg.click('#stageN .ho-go'); await pg.wait_for_selector('#stageT .ho-go', timeout=20000)
        # ③ つかさにあずさの出力が渡っている
        assert '【あずさの出力】' in calls['tsukasa_body'] and 'あずさの試験の出力' in calls['tsukasa_body'], 'つかさにあずさの出力が渡っていません'
        assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
    finally:
        await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
