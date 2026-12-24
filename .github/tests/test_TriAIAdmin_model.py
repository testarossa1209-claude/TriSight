# -*- coding: utf-8 -*-
"""AI構成の登録：AIモデルの差し替え（2026-12-24）
① 一覧に、画面が頼む名前・使っている所・提供終了日・実際に使うモデルが出る
② 名前を入れて「試して差し替える」→ 確かめに「はい」で中継へ届き、一覧が替わる。断ると何も送らない
③ 試しに呼んで使えなかったときは、理由が出て、一覧は替わらない　④「元に戻す」で戻る
⑤ 中継が古い版のときは、その旨が出る（今までの登録の一覧は使える）"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriAIAdmin.html'); sent = []; st = {'to': '', 'old': False}
    async def api(route):
        b = json.loads(route.request.post_data); sent.append(b); op = b['op']; code, out = 200, {'ok': True}
        if op == 'listPicks': out['rows'] = []
        elif st['old']: out = {'ok': True}
        elif op == 'listModels':
            out['rows'] = [dict({'model': 'claude-sonnet-4-6', 'use': 'トライゲイト、トライタイム'}, **({'to': st['to'], 'at': '2026-12-24T00:00:00Z'} if st['to'] else {})),
                           {'model': 'whisper-1', 'use': '音声入力（前のモデル）', 'end': '2027-02-26'}]
        elif op == 'setModel':
            if b['to'] == 'claude-dame': code, out = 400, {'error': '試しに呼んだところ使えなかったため、登録していません：not found'}
            else: st['to'] = b['to']; out['noTemp'] = True
        elif op == 'delModel': st['to'] = ''
        await route.fulfill(status=code, content_type='application/json', body=json.dumps(out, ensure_ascii=False))
    await pg.route('**/api/gemini*', api)
    txt = lambda i: pg.evaluate("document.getElementById('%s').innerText" % i)
    ops = lambda: [x['op'] for x in sent if x['op'] in ('setModel', 'delModel')]
    try:
        # 入口の鍵の覆いは、試験の側で外す（製品の画面は変えない。他の試験と同じ）
        await pg.evaluate("(function(){var g=document.getElementById('openGate'); if(g) g.remove(); document.documentElement.classList.remove('openLocked');})()")
        await pg.fill('#adm', 'TEST'); await pg.click('#loadBtn'); await pg.wait_for_timeout(400)
        t = await txt('mdList'); assert 'トライゲイト、トライタイム' in t and '2027-02-26 に提供終了' in t and 'そのまま' in t, '①一覧：' + t
        sw = '[data-swap="claude-sonnet-4-6"]'; inp = '[data-to="claude-sonnet-4-6"]'
        await pg.click(sw); assert '名前を入れて' in await txt('mdMsg') and not ops(), '空のまま送っています'
        await pg.fill(inp, 'claude-sonnet-5'); await pg.click(sw); await pg.wait_for_timeout(300)
        assert not ops(), '②確かめで断ったのに送っています'
        await pg.evaluate('window.confirm=function(){return true;}')
        await pg.fill(inp, 'claude-dame'); await pg.click(sw); await pg.wait_for_timeout(400)
        assert '登録していません' in await txt('mdMsg') and 'に差し替え' not in await txt('mdList'), '③使えないときの知らせ'
        await pg.fill(inp, 'claude-sonnet-5'); await pg.click(sw); await pg.wait_for_timeout(500)
        assert sent[-2] == {'op': 'setModel', 'from': 'claude-sonnet-4-6', 'to': 'claude-sonnet-5'}, '②送った中身：%s' % sent[-2]
        assert 'claude-sonnet-5' in await txt('mdList') and '差し替えました' in await txt('mdMsg') and '答えが少し変わる' in await txt('mdMsg'), '②替わっていません'
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True); await (await pg.query_selector('section:has(#mdList)')).screenshot(path=os.path.join(SHOTS, 'TriAIAdmin_model.png'))
        await pg.click('[data-back="claude-sonnet-4-6"]'); await pg.wait_for_timeout(400)
        assert ops()[-1] == 'delModel' and 'に差し替え' not in await txt('mdList'), '④戻りません'
        st['old'] = True; await pg.click('#loadBtn'); await pg.wait_for_timeout(400)
        assert '中継がまだ新しい版になっていません' in await txt('mdMsg') and '読み込みました' in await txt('admMsg'), '⑤古い中継の知らせ'
        assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
    finally:
        await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
