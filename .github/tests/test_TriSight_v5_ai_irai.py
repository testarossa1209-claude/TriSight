# -*- coding: utf-8 -*-
"""トライサイト本体 2026-12-24-07（TriAIPick.js）の試験：AIの組み合わせの変更を依頼する
① 標準・プロのお客様の画面に依頼のボタンが出る。選択窓は出ない　② 名前と連絡先が無ければ送らない。送ると中継へ届き、受け付けの画面になる。組み合わせは変わらない
③ 送れなかったときは理由が出て、書いた中身は残る　④ 管理PC（中継が win を返す）では選択窓が出て、依頼のボタンは出ない　⑤ 登録の無いプロは最上位ではなく標準で動く"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, SHOTS
UNLOCK = "(function(){var g=document.getElementById('openGate'); if(g) g.remove(); document.documentElement.classList.remove('openLocked');})()"

async def test(p):
    for plan, win, name in (({'ok': True, 'pro': False, 'picks': None}, False, '標準'), ({'ok': True, 'pro': True, 'picks': None}, False, '登録の無いプロ'),
                            ({'ok': True, 'pro': True, 'picks': {'azusa': 'openai-std', 'nagisa': 'claude-std', 'tsukasa': 'openai-std', 'win': True}}, True, '管理PC')):
        s = Screen(); pg = await s.open(p, 'TriSight_v5.html'); sent = []; st = {'ng': True}
        async def api(route):
            b = json.loads(route.request.post_data); sent.append(b)
            if b.get('op') == 'plan': code, o = 200, plan
            elif st['ng']: st['ng'] = False; code, o = 503, {'error': '試験の失敗'}
            else: code, o = 200, {'ok': True}
            await route.fulfill(status=code, content_type='application/json', body=json.dumps(o, ensure_ascii=False))
        await pg.route('**/api/gemini*', api)
        try:
            await pg.reload(); await pg.wait_for_timeout(1200); await pg.evaluate(UNLOCK)
            assert await pg.evaluate("[TS_MODELS.azusa.primary,TS_MODELS.nagisa.primary].join()") == 'gpt-6-sol,claude-sonnet-5', '⑤%s：標準で動いていません' % name
            assert (await pg.locator('.ai-pick select').count() == 3) == win and (await pg.locator('#tsAskPicks').count() == 0) == win, '①④%s：ボタンか選択窓の出し分けが違います' % name
            if win: continue
            await pg.locator('#tsAskPicks').scroll_into_view_if_needed()
            if SHOTS and name == '標準': os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'irai_1.png'))
            await pg.click('#tsAskPicks button'); n = len(sent); await pg.click('#tsAskBox [type=submit]'); assert len(sent) == n and 'お名前' in await pg.inner_text('#tsAskBox .m'), '②空で送っています'
            await pg.fill('#tsAskBox [name=why]', '見本：改善計画を深く検討したい'); await pg.fill('#tsAskBox [name=name]', '見本 太郎'); await pg.fill('#tsAskBox [name=contact]', '03-0000-0000')
            if SHOTS and name == '標準': await pg.screenshot(path=os.path.join(SHOTS, 'irai_2.png'))
            await pg.click('#tsAskBox [type=submit]'); await pg.wait_for_timeout(300); assert '試験の失敗' in await pg.inner_text('#tsAskBox .m') and await pg.input_value('#tsAskBox [name=name]') == '見本 太郎', '③'
            await pg.click('#tsAskBox [type=submit]'); await pg.wait_for_timeout(300)
            assert sent[-1] == {'op': 'requestPicks', 'want': 'high', 'why': '見本：改善計画を深く検討したい', 'name': '見本 太郎', 'contact': '03-0000-0000'} and '受け付けました' in await pg.inner_text('#tsAskBox'), '②%s' % sent[-1]
            await pg.click('#tsAskBox button'); assert await pg.locator('#tsAskBox').count() == 0 and await pg.evaluate("TS_MODELS.azusa.primary") == 'gpt-6-sol'
            assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
        finally:
            await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
