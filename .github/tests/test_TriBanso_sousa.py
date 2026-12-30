# -*- coding: utf-8 -*-
"""ナビゲーターが、頼まれて画面を動かす（2026-12-30・宏史さんの指摘 14:56・14:59「その機能はすべてのナビゲータの機能にしてください」）
① トライゲイト（なぎさ）・トライサイト（あずさ）・トライタスクなど（あずさ）で、ボタンを押す・見出しを出す・欄に書く、ができる
② 保存・実行・申請などのボタンと、書いてある欄の書き換えは、先に聞き、「はい」と言われてから動かす。「いいえ」なら動かさない
③ 操作の印は、画面にも声にも出ない。無いボタンは、無いと言う
④ 欄の中身は AI に渡さない。会社や案件の名前を渡さない決まりの画面では、名前の入ったボタンや見出しも渡さない"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO
GAMEN = {'TriGate.html': ('#tgAzIn', '.tgazSend', '#tgAzLog .tgaz-msg'), 'TriSight_v5.html': ('#tgKiku input', '#tgKiku [data-k=send]', '#tgKikuLog p'), 'TriTask.html': ('#tgKiku input', '#tgKiku [data-k=send]', '#tgKikuLog p'), 'TriSheet.html': ('#tgKiku input', '#tgKiku [data-k=send]', '#tgKikuLog p')}
ADD = """() => { const d = document.createElement('div'); d.id = 'sk'; d.innerHTML = '<h2>試験の見出し</h2><button id="b1">見本を開く</button><button id="b2">これで保存する</button><button id="b3">試験花子商会株式会社</button><label for="r1">試験の欄</label><input id="r1"><label for="r2">書いてある欄</label><input id="r2" value="ひみつの中身">';
  document.body.prepend(d); window.__osu = []; ['b1','b2','b3'].forEach(i => document.getElementById(i).onclick = () => __osu.push(i));
  window.__ai = []; window.TriVoice = Object.assign(window.TriVoice || {}, { listen(){}, stopListen(){} }); window.TriSecretaries = Object.assign(window.TriSecretaries || {}, { ask: (k, h, o) => { __ai.push(o.extra); return Promise.resolve(window.__kotae); } });
  TriBanso.setVoice(false); TriBanso.guide('試験の案内です。', null); }"""

async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox']); errs = []
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*'}
    async def gate(r): await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    try:
        for f, (inp, snd, log) in GAMEN.items():
            c = await b.new_context(viewport={'width': 1366, 'height': 800}, service_workers='block'); await c.route('**/api/*', gate); await c.add_init_script(FAKE_AUDIO)
            pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(f + '：' + str(e))); await pg.goto(base() + f); await pg.wait_for_timeout(1500)
            if await pg.query_selector('#ogGo'): await pg.click('#ogGo')
            await pg.wait_for_timeout(4500); await pg.evaluate(ADD); await pg.click('#tgBansoKao'); await pg.wait_for_selector(inp, state='visible', timeout=8000)
            async def iu(t, k):
                n = await pg.evaluate("([k, l]) => { window.__kotae = k; return document.querySelectorAll(l).length; }", [k, log]); await pg.fill(inp, t); await pg.click(snd)
                await pg.wait_for_function("([l, n]) => document.querySelectorAll(l).length >= n + 2", arg=[log, n], timeout=9000); await pg.wait_for_timeout(250)
                return await pg.evaluate("l => [...document.querySelectorAll(l)].pop().textContent", log)
            osu = lambda: pg.evaluate("__osu.join()")
            # ①③
            a = await iu('見本を見せて', 'はい、開きます。<<osu|見本を開く>>'); assert await osu() == 'b1' and '<<' not in a and 'はい、開きます' in a, f + '：' + a
            await iu('欄に入れて', '書きました。<<kaku|試験の欄＝こんにちは>>'); assert await pg.input_value('#r1') == 'こんにちは', f + ' の欄に書けません'
            a = await iu('見出しを見せて', 'こちらです。<<miseru|試験の見出し>>'); assert ('見当たりません' if f in ('TriTask.html', 'TriSheet.html') else 'こちらです') in a, f + '：' + a   # 名前を渡さない画面では、後から出た見出しは扱わない
            a = await iu('無いものを押して', '押します。<<osu|どこにも無い札>>'); assert '見当たりません' in a, f + '：' + a
            # ②
            a = await iu('保存して', '保存します。<<osu|これで保存する>>'); assert '「これで保存する」を押します。よろしいですか？' in a and await osu() == 'b1', f + '：聞かずに押しています：' + a
            a = await iu('いいえ', ''); assert '押さずにおきます' in a and await osu() == 'b1', f + '：' + a
            await iu('保存して', '<<osu|これで保存する>>'); a = await iu('はい、お願いします', ''); assert '押しました' in a and await osu() == 'b1,b2', f + '：' + a
            a = await iu('直して', '<<kaku|書いてある欄＝新しい言葉>>'); assert 'もう書いてあります' in a and await pg.input_value('#r2') == 'ひみつの中身', f + '：' + a
            await iu('はい', ''); assert await pg.input_value('#r2') == '新しい言葉', f + ' の欄を書き換えられません'
            # ④
            x = (await pg.evaluate("__ai"))[0]; assert 'あなたは画面を動かせます' in x and '見本を開く' in x and 'ひみつの中身' not in x, f + '：AIに渡す文が違います'
            if f != 'TriGate.html': assert 'してかまいません' in x, f + '：操作してよい、と伝えていません'
            if f in ('TriTask.html', 'TriSheet.html'): assert '試験花子商会' not in x and '試験の見出し' not in x, f + '：会社の名前を渡しています'
            if SHOTS and f != 'TriSheet.html': os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'sousa_%s.png' % f[:-5]))
            await c.close()
        assert not errs, '画面の中で誤り：' + str(errs[:3])
    finally:
        await b.close()

if __name__ == '__main__':
    sys.exit(run(test))
