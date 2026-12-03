# -*- coding: utf-8 -*-
"""トライゲイト 2026-12-03-04 の試験：応募期間が終わった制度は「来年度に向けた事前準備」としてだけ表示する
（宏史さんの指示 2026-12-03・全タク役員会の要求「国交省の制度をとにかく表示」。例＝令和8年度のUDタクシー補助金）
① 締切日が過ぎた制度・予算到達で受付を終えた制度（中継の ts_closed_note）は事前準備の札が付く
② 受付中の制度・締切日の無い制度には札が付かない
③ 一覧から外す処理（基礎情報の「受付中のみ」）は働かない（コードの中で onlyOpen を false に固定）
④ 国交省から受け取った直後にも、締切日で外す処理を置かない（2026-12-03-05）
⑤ 一覧の案件名の下に「何に使える：（制度の一言紹介）」を出す。一言紹介の無い制度には何も出さない（2026-12-03-07）
⑥ 判定の札を付けるときの組み直しでも「何に使える」が残る（2026-12-03-08）
⑦ 発掘後の読み上げは、案件名の括弧の中身を読まない（2026-12-03-08）
⑧ 「何に使える」と判定の札の間に空の行を作らない（2026-12-03-09）"""
import sys, os, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriGate.html')
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT); H.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    await pg.goto('http://127.0.0.1:%d/TriGate.html' % srv.server_address[1])
    await pg.wait_for_function("typeof window.tsPrepBadge === 'function'", timeout=30000)
    s.errs.clear()
    try:
        await pg.wait_for_timeout(2000)
        r = await pg.evaluate("""() => {
          function txt(h){ var d = document.createElement('div'); d.innerHTML = h; return d.textContent; }
          return {
            past: txt(tsPrepBadge({ acceptance_end_datetime: '2026-05-29T17:00:00' })),
            budget: txt(tsPrepBadge({ acceptance_end_datetime: null, ts_closed_note: '予算上限に達し受付終了（試験）' })),
            open: txt(tsPrepBadge({ acceptance_end_datetime: '2099-12-25T17:00:00' })),
            none: txt(tsPrepBadge({ acceptance_end_datetime: null })),
            isPast: tsIsPrep({ acceptance_end_datetime: '2026-05-29T17:00:00' }), isOpen: tsIsPrep({ acceptance_end_datetime: '2099-01-01' })
          }; }""")
        assert '来年度に向けた事前準備' in r['past'] and '受付終了' in r['past'], '①締切の過ぎた制度に事前準備の札が付いていません：' + r['past']
        assert '来年度に向けた事前準備' in r['budget'], '①予算到達で終えた制度に事前準備の札が付いていません：' + r['budget']
        assert r['open'] == '' and r['none'] == '', '②受付中・締切日の無い制度に札が付いています'
        assert r['isPast'] is True and r['isOpen'] is False, '②受付の状態の見分けが違います'
        src = open(os.path.join(ROOT, 'TriGate.html'), encoding='utf-8').read()
        assert 'const onlyOpen = false;' in src, '③締切の過ぎた制度を一覧から外す処理が働く作りに戻っています'
        # ④（2026-12-03-05）国交省から受け取った直後にも、締切日で外す処理を置かない（04ではここが残り、UDタクシー補助金が出なかった）
        import re as _re
        left = [ln for ln in src.split('\n') if 'tsIsClosed(' in ln and '.filter(' in ln and 'onlyOpen' not in ln and not ln.strip().startswith('list = list.filter(it => !tsIsClosed')]
        assert not left, '④締切日で制度を外す処理が残っています：' + left[0].strip()[:120]
        # ⑤（2026-12-03-07）案件名の下の「何に使える」
        y = await pg.evaluate("""() => {
          function txt(h){ var d = document.createElement('div'); d.innerHTML = h; return d.textContent; }
          return { ud: txt(tsYoutoLine({ subsidy_catch_phrase: 'ユニバーサルデザインタクシー・ノンステップバスの導入、乗り場の移動円滑化を支援' })),
                   none: tsYoutoLine({ subsidy_catch_phrase: '' }), esc: tsYoutoLine({ subsidy_catch_phrase: '<b>x</b>' }) }; }""")
        assert y['ud'] == '何に使える：ユニバーサルデザインタクシー・ノンステップバスの導入、乗り場の移動円滑化を支援', '⑤用途の行が違います：' + y['ud']
        assert y['none'] == '' and '<b>' not in y['esc'], '⑤一言紹介の無い制度に行が出ているか、文字の書き換えが効いていません'
        assert src.count('+ tsYoutoLine(it)') == 2, '⑤一覧を作る2か所の両方に用途の行が入っていません'
        # ⑥（2026-12-03-08）判定の札を付けるときの組み直し（tsRowCellHead）でも「何に使える」が残る（07では消えていた）
        rb = await pg.evaluate("""() => {
          const t = document.createElement('table');
          t.innerHTML = '<tbody><tr data-id="mlit-x" data-title="令和8年度 バリアフリー化設備等整備事業"' + tsRowDataAttrs({ subsidy_catch_phrase: 'ユニバーサルデザインタクシーの導入を支援' }) + '><td></td></tr></tbody>';
          const row = t.querySelector('tr'); const d = document.createElement('div'); d.innerHTML = tsRowCellHead(row); return d.textContent; }""")
        assert '何に使える：ユニバーサルデザインタクシーの導入を支援' in rb, '⑥判定の札を付けた後の組み直しで用途の行が消えます：' + rb
        # ⑦（2026-12-03-08）発掘後の読み上げは、案件名の括弧の中身を読まない
        sp = await pg.evaluate("() => tsDigSpeakShort('令和8年度 バリアフリー化設備等整備事業（交通DX・GXによる経営改善支援事業等補助金）')")
        assert sp == '令和8年度 バリアフリー化設備等整備事業', '⑦読み上げで括弧の中身を読んでいます：' + sp
        # ⑧（2026-12-03-09）「何に使える」と判定の札の間に空の行を作らない（独立した行＝divにすると、札の<br>と重なって空の行ができた）
        gap = await pg.evaluate("""() => tsYoutoLine({ subsidy_catch_phrase: 'あ' }) + '<br><span>審査・採択枠あり</span>'""")
        assert '<div' not in gap and gap.startswith('<br>'), '⑧用途の行が独立した行（div）になっていて、札との間に空の行ができます：' + gap
        assert 'subsidy_catch_phrase: it.subsidy_catch_phrase || ""' in src, '⑥発掘結果の控えに一言紹介が入っていません（開き直した後の一覧で消えます）'
        assert not s.errs, '画面の中で誤りが出ました：' + s.errs[0]
    finally:
        srv.shutdown(); await s.b.close()

if __name__ == '__main__':
    sys.exit(run(test))
