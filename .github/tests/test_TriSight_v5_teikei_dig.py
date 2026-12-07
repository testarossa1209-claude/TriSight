# -*- coding: utf-8 -*-
"""トライサイト本体 2026-12-07-05 の試験（報告書など定型文書の作成）
TriSight_v5.html と TriSight_v5_auto.html の両方、起案基礎情報あり・なしの両方で確かめる。
① 関所が「定型文書の作成」と判定し、事実が足りない（判定＝確認へ）ときでも、文書を作らずに止めない
② あずさに「記載事項に沿って問題を洗い出し、評価と提案まで含めて文書にする」指示が渡る
③ なぎさに、記載事項ごとの洗い出しと本文を見る指示が渡る
④ 関所の欄に「定型文書（記載事項に沿って…）」と出て、旧い「文書を作らず」の文が出ない"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run

GATE = json.dumps({"起案の種類": "定型文書の作成", "起案者": "試験のコンサル会社", "問題の当事者": "試験の介護会社",
                   "問題との位置関係": "事実を得ている", "問題の見え方": "見えていない", "立ち位置の根拠": "試験",
                   "立ち位置の自覚": "あり", "出口の書き方": "行為", "出口": "", "空欄": "8月の訪問件数",
                   "判定": "確認へ", "理由": "試験"}, ensure_ascii=False)

SHEET = {"試験の介護会社": {"answers": {
    "q3": "試験の介護会社", "q4": "顧問契約先", "q6": "P 医療、福祉", "q12": ["当事者の資料を見た"]},
    "saved": "2026-12-07 09:00", "history": []}}

async def one(p, name, use_kb):
    s = Screen(); got = {'azusa': '', 'nagisa': ''}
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
        if 'あずさです' in sysm: got['azusa'] = sysm
        txt = 'なぎさ・つかさの試験の出力' if 'なぎさです' in sysm else 'あずさの試験の出力（報告書）'
        await route.fulfill(status=200, content_type='application/json',
                            body=json.dumps({'choices': [{'message': {'content': txt}, 'finish_reason': 'stop'}]}, ensure_ascii=False))
    pg = await s.open(p, name)
    await pg.route('**/api/anthropic*', anth); await pg.route('**/api/openai*', oai)
    tag = name + ('（起案基礎情報あり）' if use_kb else '（起案基礎情報なし）')
    try:
        await pg.evaluate("(function(){var g=document.getElementById('openGate'); if(g) g.remove(); document.documentElement.className=document.documentElement.className.replace(/\\s*openLocked/g,'');})()")
        await pg.evaluate("localStorage.setItem('trisight_kian_sheets', %s); localStorage.setItem('trisight_kian_current', %s);" % (
            json.dumps(json.dumps(SHEET, ensure_ascii=False), ensure_ascii=False), json.dumps('試験の介護会社' if use_kb else '', ensure_ascii=False)))
        await pg.evaluate("startWorkflow()"); await pg.wait_for_timeout(500)
        await pg.evaluate("kbRefresh(); kbSelect();")
        await pg.evaluate("""(function(){
          document.getElementById('purpose').value='8月度の月次報告書を作る。記載事項：1 実績 2 評価 3 今後の方針';
          document.getElementById('situation').value='試験のコンサル会社（顧問契約）';
          document.getElementById('input').value='8月度の月次報告書を作成してください。';
        })()""")
        await pg.click('#btn')
        for _ in range(60):
            if got['azusa']: break
            await pg.wait_for_timeout(500)
        az = got['azusa']
        assert '記載事項に沿って、入力された事実から問題を洗い出し、評価と提案まで含めて文書にする' in az, tag + '：あずさに記載事項に沿った洗い出しの指示が渡っていません'
        assert '文書の本文は書かない' not in az, tag + '：事実が足りないことを理由に、文書を作らない指示が渡っています'
        g = await pg.evaluate("document.getElementById('outG').innerText")
        assert '記載事項に沿って入力の事実から問題を洗い出し' in g and '文書を作らず' not in g, tag + '：関所の欄が新しい文になっていません：' + g[:120]
        await s.shot('#outG', name.replace('.html', '') + ('_kb' if use_kb else '_nokb') + '_teikei_gate.png')
        for _ in range(60):
            if got['nagisa']: break
            btn = await pg.query_selector('#stageA .ho-go')
            if btn and await btn.is_visible():
                await btn.click()
            await pg.wait_for_timeout(500)
        assert '記載事項ごとに洗い出した問題が入力の事実に基づいているか' in got['nagisa'], tag + '：なぎさに定型文書の見方が渡っていません'
        assert not s.errs, tag + '：画面で誤りが出ました：' + ' / '.join(s.errs[:3])
    finally:
        await s.close()

async def test(p):
    for name in ('TriSight_v5.html', 'TriSight_v5_auto.html'):
        await one(p, name, True)
        await one(p, name, False)

if __name__ == '__main__':
    sys.exit(run(test))
