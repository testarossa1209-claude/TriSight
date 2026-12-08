# -*- coding: utf-8 -*-
"""トライサイト本体・AI連携オプション 2026-12-08-01：なぎさ（Claude）の答えが上限で切れたとき、
上限をどこで使ったか（AIが使った出力の量・画面に出た文字数・答えの部品）が出力の末尾に記録される。
切れていないときは記録を付けない。"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run

async def one(p, name):
    s = Screen(); state = {'stop': 'max_tokens'}
    async def anth(route):
        body = {'model': 'claude-test', 'content': [{'type': 'thinking', 'thinking': '考える過程'}, {'type': 'text', 'text': '見えている答え'}],
                'stop_reason': state['stop'], 'usage': {'input_tokens': 100, 'output_tokens': 16000}}
        await route.fulfill(status=200, content_type='application/json', body=json.dumps(body, ensure_ascii=False))
    pg = await s.open(p, name)
    await pg.route('**/api/anthropic*', anth)
    try:
        t = await pg.evaluate("tsCallAnthropic('nagisa', 'システム', '入力')")
        assert '出力が上限で途切れました' in t, '%s：上限で切れた知らせが付いていません' % name
        assert '【上限の内訳' in t and '16000' in t and '7字' in t and 'thinking×1' in t and 'text×1' in t, '%s：上限の内訳の記録が足りません：%s' % (name, t[-160:])
        state['stop'] = 'end_turn'
        t2 = await pg.evaluate("tsCallAnthropic('nagisa', 'システム', '入力')")
        assert t2 == '見えている答え', '%s：切れていないのに記録が付いています：%s' % (name, t2)
        assert not s.errs, '%s：画面で誤りが出ました：%s' % (name, ' / '.join(s.errs[:3]))
    finally:
        await s.close()

async def test(p):
    for n in ('TriSight_v5.html', 'TriSight_v5_auto.html'):
        await one(p, n)

if __name__ == '__main__':
    sys.exit(run(test))
