# -*- coding: utf-8 -*-
"""2026-12-24-01 の試験（提供終了になるOpenAIの旧モデルからの切り替え）
① 旧モデルの名前（gpt-4o 系・gpt-4.1 系・tts-1・gpt-4o-mini-tts）で呼び出す所が、画面と部品に残っていない
② 3人の声はどれも gpt-4o-mini-tts を使わず、つかさは Google の Kore で声の窓口（/api/tts）へ頼む
③ ビジネス報告書は gpt-6-sol を max_completion_tokens で呼ぶ（旧モデルの max_tokens・temperature は送らない）。答えが章に入る
④ トライルールの OpenAI は gpt-6-sol を呼ぶ
⑤ 声の聞き比べで、つかさの候補3つがそれぞれの声の名前で頼まれる"""
import sys, os, json, re, glob
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT, SHOTS
OLD = re.compile(r"""(?:model|primary|fallback|sttModel|aiModel)["']?\s*[:=]\s*["'](gpt-4o[\w.-]*|gpt-4\.1[\w.-]*|tts-1[\w-]*)["']""")

async def test(p):
    # ①
    for f in sorted(glob.glob(os.path.join(ROOT, '*.html')) + glob.glob(os.path.join(ROOT, '*.js'))):
        m = OLD.search(open(f, encoding='utf-8').read())
        assert not m, '%s に、提供終了になる %s の呼び出しが残っています' % (os.path.basename(f), m.group(1))
    # ②⑤
    s = Screen(); pg = await s.open(p, 'TriVoiceSample.html'); sent = []
    async def tts(route):
        sent.append(json.loads(route.request.post_data)); await route.fulfill(status=500, content_type='application/json', body='{"error":"試験"}')
    await pg.route('**/api/tts*', tts)
    try:
        await pg.add_script_tag(path=os.path.join(ROOT, 'TriSecretaries.js'))
        v = await pg.evaluate("(function(){var o={};Object.keys(TriSecretaries.SEC).forEach(function(k){o[k]=TriSecretaries.SEC[k].voice;});return o;})()")
        assert v['tsukasa']['vendor'] == 'google' and v['tsukasa']['voice'] == 'Kore', 'つかさの声が変わっていません：%s' % v['tsukasa']
        await pg.evaluate("TriVoice.speak('試験', TriSecretaries.SEC.tsukasa.voice).catch(function(){})"); await pg.wait_for_timeout(300)
        for name in ('Kore', 'Gacrux', 'Erinome'):
            await pg.click('[data-voice="%s"]' % name); await pg.wait_for_timeout(300)
        assert [(x['vendor'], x['voice']) for x in sent] == [('google', n) for n in ('Kore', 'Kore', 'Gacrux', 'Erinome')], '声の頼み方が違います：%s' % sent
        await s.shot('.cmp', 'TriVoiceSample_kouho.png')
        assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
    finally:
        await s.close()
    # ③④
    s = Screen(); pg = await s.open(p, 'TriSight_Report_Business.html'); got = []
    async def ai(route):
        got.append(json.loads(route.request.post_data))
        await route.fulfill(status=200, content_type='application/json', body=json.dumps({'choices': [{'message': {'content': json.dumps({'summary': '試験の結論'}, ensure_ascii=False)}, 'finish_reason': 'stop'}]}))
    await pg.route('**/api/openai*', ai)
    try:
        await pg.evaluate("document.getElementById('txtInput').value='試験の出力'; generateReport()"); await pg.wait_for_timeout(800)
        b = got[0]
        assert b['model'] == 'gpt-6-sol' and b.get('max_completion_tokens') and 'max_tokens' not in b and 'temperature' not in b, '報告書の頼み方が違います：%s' % {k: b[k] for k in b if k != 'messages'}
        assert await pg.evaluate("document.getElementById('sec2').textContent") == '試験の結論', '答えが章に入りません'
    finally:
        await s.close()
    s = Screen(); pg = await s.open(p, 'TriOffice_redesign_v0.6.html'); await pg.route('**/api/openai*', ai); got.clear()
    try:
        await pg.evaluate("callAI('openai','','試験')")
        assert got and got[0]['model'] == 'gpt-6-sol', 'トライルールの頼み方が違います：%s' % got
    finally:
        await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
