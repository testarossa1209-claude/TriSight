# -*- coding: utf-8 -*-
"""トライサイト本体 2026-12-07-04 の試験（起案基礎情報の段の作り直し）
TriSight_v5.html と TriSight_v5_auto.html の両方で確かめる。
① 起案基礎情報の欄がまばら（経営陣・現場職員の言葉なし、出口なし）でも、段は「問題の洗い出し」になる
② 状態欄に「答えるまで解決提案には進みません」が出ない。★はQ4・Q6・Q12の3つだけ
③ あずさに洗い出しの指示が渡り、知識の段階（Q9）で書き方を変える指示・五里霧中の指示が渡らない
④ なぎさに「出口の候補は候補のまま扱う」指示が渡る
⑤ 参考の欄（AIによる確認）に、旧い段の進め方の文（そろったときの姿・もう一度実行）が出ず、あずさにも渡らない
⑥ 起案基礎情報を使わないときも、起案者が「外から見ている」ことを理由に止めず、問題の洗い出しで進む"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run

GATE = json.dumps({"起案の種類": "課題の解決", "起案者": "試験のコンサル会社", "問題の当事者": "試験の介護会社",
                   "問題との位置関係": "外から見ている", "問題の見え方": "見えていない", "立ち位置の根拠": "試験",
                   "立ち位置の自覚": "あり", "出口の書き方": "行為", "出口": "",
                   "判定": "確認へ", "理由": "試験"}, ensure_ascii=False)

SHEET = {"試験の介護会社": {"answers": {
    "q3": "試験の介護会社", "q4": "顧問契約先", "q6": "P 医療、福祉",
    "q9": "E 知識なし", "q12": ["当事者の資料を見た"]}, "saved": "2026-12-07 09:00", "history": []}}

async def one(p, name, use_kb=True):
    s = Screen(); got = {'azusa': '', 'azusa_in': '', 'nagisa': ''}
    async def anth(route):
        b = json.loads(route.request.post_data or '{}')
        sysm = b.get('system') or ''
        if isinstance(sysm, list): sysm = ''.join(x.get('text', '') for x in sysm)
        if '関所' in sysm and 'なぎさです' not in sysm:
            txt = GATE
        else:
            if 'なぎさです' in sysm: got['nagisa'] = sysm
            txt = 'なぎさ・つかさの試験の出力'
        await route.fulfill(status=200, content_type='application/json',
                            body=json.dumps({'content': [{'type': 'text', 'text': txt}], 'stop_reason': 'end_turn'}, ensure_ascii=False))
    async def oai(route):
        b = json.loads(route.request.post_data or '{}')
        sysm = (b.get('messages') or [{}])[0].get('content', '')
        if 'あずさです' in sysm:
            got['azusa'] = sysm
            got['azusa_in'] = ''.join(m.get('content', '') for m in b.get('messages', []) if m.get('role') == 'user')
        txt = 'なぎさ・つかさの試験の出力' if 'なぎさです' in sysm else 'あずさの試験の出力'
        await route.fulfill(status=200, content_type='application/json',
                            body=json.dumps({'choices': [{'message': {'content': txt}, 'finish_reason': 'stop'}]}, ensure_ascii=False))
    pg = await s.open(p, name)
    await pg.route('**/api/anthropic*', anth); await pg.route('**/api/openai*', oai)
    try:
        await pg.evaluate("(function(){var g=document.getElementById('openGate'); if(g) g.remove(); document.documentElement.className=document.documentElement.className.replace(/\\s*openLocked/g,'');})()")
        await pg.evaluate("localStorage.setItem('trisight_kian_sheets', %s); localStorage.setItem('trisight_kian_current','試験の介護会社');" % json.dumps(json.dumps(SHEET, ensure_ascii=False), ensure_ascii=False))
        await pg.evaluate("startWorkflow()"); await pg.wait_for_timeout(500)
        if not use_kb:
            await pg.evaluate("localStorage.setItem('trisight_kian_current',''); kbRefresh(); kbSelect();")
            return await run_no_kb(pg, s, name, got)
        await pg.evaluate("kbRefresh(); kbSelect();")
        # ② 状態欄と★
        st = await pg.evaluate("document.getElementById('kbStatus').textContent")
        assert '問題の洗い出し' in st, name + '：状態欄の段が「問題の洗い出し」になっていません：' + st[-120:]
        assert '答えるまで解決提案には進みません' not in st, name + '：状態欄に旧仕様の「答えるまで解決提案には進みません」が残っています'
        await pg.evaluate("kbToggle()")
        stars = await pg.evaluate("KB_SECS.flatMap(function(s){return s[1];}).filter(function(x){return x.mark;}).map(function(x){return x.q;}).join(',')")
        assert stars == 'Q4,Q6,Q12', name + '：★の設問が Q4・Q6・Q12 になっていません：' + stars
        note = await pg.evaluate("document.querySelector('#kbForm .kb-note').textContent")
        assert '★必須' not in note and '空欄でも実行でき' in note, name + '：記入欄の注記が新しい文になっていません：' + note[:80]
        await s.shot('#kbStatus', name.replace('.html', '') + '_kb_dig_status.png')
        await pg.evaluate("kbToggle()")
        await pg.evaluate("""(function(){
          document.getElementById('purpose').value='試験の介護会社の離職を減らす';
          document.getElementById('situation').value='試験のコンサル会社（顧問契約）';
          document.getElementById('input').value='職員が続かない。原因は分からない。';
        })()""")
        await pg.click('#btn')
        for _ in range(60):
            if got['azusa']: break
            await pg.wait_for_timeout(500)
        # ① ③ あずさへの指示
        az = got['azusa']
        assert 'トライサイトの仕事は、入力された事実から問題を洗い出し' in az, name + '：あずさに洗い出しの指示が渡っていません'
        assert '五里霧中' not in az and '専門用語には平易な説明を添え' not in az and '業界知識は乏しい' not in az, name + '：あずさに旧い段・知識の段階による指示が残っています'
        assert '情報が欠けていることを理由に施策を止めない' in az, name + '：起案者の条件が新しい文になっていません'
        g = await pg.evaluate("document.getElementById('outG').innerText")
        assert '問題の洗い出し' in g and '知識の段階' not in g, name + '：関所の表示が新しい段になっていません：' + g[:120]
        assert 'そろったときの姿' not in g and 'もう一度実行してください' not in g, name + '：参考の欄に、旧い段の進め方の文が残っています'
        assert 'そろったときの姿' not in az and 'そろったときの姿' not in got['azusa_in'] and '問題の洗い出し' in got['azusa_in'], name + '：あずさに旧い段の進め方の文が渡っています'
        await s.shot('#outG', name.replace('.html', '') + '_kb_dig_gate.png')
        # ④ なぎさへの指示（本体は「渡す」を押す。自動版は自動で進む場合もある）
        for _ in range(60):
            if got['nagisa']: break
            btn = await pg.query_selector('#stageA .ho-go')
            if btn and await btn.is_visible():
                await btn.click()
            await pg.wait_for_timeout(500)
        assert '出口の候補は当事者に確かめる候補のまま扱い' in got['nagisa'], name + '：なぎさに出口の候補の扱いの指示が渡っていません'
        assert not s.errs, name + '：画面で誤りが出ました：' + ' / '.join(s.errs[:3])
    finally:
        await s.close()

async def run_no_kb(pg, s, name, got):
    try:
        sel = await pg.evaluate("document.getElementById('kbSel').value")
        assert sel == '', name + '：起案基礎情報を外せていません'
        await pg.evaluate("""(function(){
          document.getElementById('purpose').value='試験の介護会社の離職を減らす';
          document.getElementById('situation').value='試験のコンサル会社（外から見ている）';
          document.getElementById('input').value='職員が続かない。原因は分からない。';
        })()""")
        await pg.click('#btn')
        for _ in range(60):
            if got['azusa']: break
            await pg.wait_for_timeout(500)
        az = got['azusa']
        assert 'トライサイトの仕事は、入力された事実から問題を洗い出し' in az, name + '：起案基礎情報なしで、あずさに洗い出しの指示が渡っていません'
        g = await pg.evaluate("document.getElementById('outG').innerText")
        assert '問題の洗い出し' in g and 'そろったときの姿' not in g and 'もう一度実行してください' not in g, name + '：起案基礎情報なしで、起案者の立ち位置を理由に止めています：' + g[:120]
        assert 'そろったときの姿' not in got['azusa_in'], name + '：起案基礎情報なしで、あずさに旧い進め方の文が渡っています'
        await s.shot('#outG', name.replace('.html', '') + '_nokb_dig_gate.png')
        assert not s.errs, name + '：画面で誤りが出ました：' + ' / '.join(s.errs[:3])
    finally:
        await s.close()

async def test(p):
    for name in ('TriSight_v5.html', 'TriSight_v5_auto.html'):
        await one(p, name)
        await one(p, name, use_kb=False)

if __name__ == '__main__':
    sys.exit(run(test))
