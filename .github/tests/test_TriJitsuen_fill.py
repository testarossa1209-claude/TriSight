# -*- coding: utf-8 -*-
"""実演ページ（TriJitsuen.html）の試験（2026-12-04・宏史さんの指摘「Web申請がいかに簡単かが説明されておらず、実演も見えていない」）
・「トライゲイトで埋める」で、画面の欄（名札・選択肢）と申請の素が中継の form_fill に渡る
・中継の答えどおりに欄が埋まり（選択肢も）、書類が添付され、緑の枠が付く
・同意・誓約の欄には印を付けず、ご本人が行うこととして残る
・「送信」は見本のため、どこにも送らない
中継は試験の側で答える。会社は実演用ダミー。"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, SHOTS, ROOT
from playwright.async_api import async_playwright

CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS'}
ASKED = []

def answer(q):
    fields = {f['id']: f for f in q['payload']['fields']}
    m = q['payload']['material']['会社']
    v = {'f_name': m['法人名_正式名称'], 'f_kana': m['法人名_フリガナ'], 'f_zip1': '252', 'f_zip2': '0000',
         'f_pref': '神奈川県', 'f_city': '相模原市', 'f_kubun': '一般乗用旅客自動車運送事業者',
         'f_menu': '福祉タクシーの導入（UDタクシーを含む）', 'f_daisu': '2', 'f_shinsei': '2200000'}
    fill = [{'id': k, 'value': x} for k, x in v.items() if k in fields]
    files = [{'id': 'f_mitsu1', 'file': '見積書_A自動車販売.pdf'}, {'id': 'f_tsucho', 'file': '通帳の写し.pdf'},
             {'id': 'f_kyoka', 'file': 'どこにも無い書類.pdf'}]
    human = [{'id': 'f_bouryoku', 'label': '暴力団排除に関する誓約', 'reason': 'ご本人が内容を読んで同意する欄です'},
             {'id': 'f_kyoka', 'label': '旅客自動車運送事業の許可証の写し', 'reason': '申請の素に無いため、ご本人がご記入ください'}]
    return '前置き ' + json.dumps({'fill': fill, 'files': files, 'human': human}, ensure_ascii=False)

async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    pg = await (await b.new_context(viewport={'width': 1400, 'height': 900})).new_page()
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    async def gate(route):
        if route.request.method == 'OPTIONS':
            await route.fulfill(status=200, headers=CORS, body=''); return
        q = json.loads(route.request.post_data or '{}'); ASKED.append((q, route.request.url, route.request.headers.get('x-trisight-code'), route.request.headers.get('x-trisight-device')))
        await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'text': answer(q)}, ensure_ascii=False))
    await pg.route('**/api/gate*', gate)
    await pg.add_init_script("localStorage.setItem('trisight_access_code','TEST');")
    await pg.goto('file://' + os.path.join(ROOT, 'TriJitsuen.html')); await pg.wait_for_timeout(500)
    await pg.uncheck('#voice')
    await pg.click('#go'); await pg.wait_for_timeout(4000)
    assert ASKED, '中継に問い合わせていません'
    q, url, code, dev = ASKED[0]
    assert dev, '端末の札（x-trisight-device）が付いていません（TriDevice.js の読み込み漏れ）'
    assert q['task'] == 'form_fill' and 'p=trigate' in url and code == 'TEST', '中継への問い合わせの形が違います：%s %s' % (q.get('task'), url)
    labels = {f['id']: f['label'] for f in q['payload']['fields']}
    assert labels.get('f_name', '').startswith('法人名（申請者名）'), '欄の名札が渡っていません：%r' % labels.get('f_name')
    assert '上3桁' in labels.get('f_zip1', ''), '郵便番号の名札（aria-label）が渡っていません'
    menu = [f for f in q['payload']['fields'] if f['id'] == 'f_menu'][0]
    assert '福祉タクシーの導入（UDタクシーを含む）' in menu.get('options', []), '選択肢が渡っていません'
    assert q['payload']['material']['会社']['法人名_フリガナ'] == 'ヒサドミコウツウカブシキガイシャ'
    val = lambda s: pg.eval_on_selector(s, 'e => e.value')
    assert await val('#f_name') == '久富交通株式会社', '法人名が埋まっていません'
    assert await val('#f_menu') == '福祉タクシーの導入（UDタクシーを含む）', '補助メニューが選ばれていません'
    assert await val('#f_kubun') == '一般乗用旅客自動車運送事業者'
    assert await pg.eval_on_selector('#f_mitsu1', 'e => e.files.length && e.files[0].name') == '見積書_A自動車販売.pdf', '見積書が添付されていません'
    assert await pg.eval_on_selector('#f_kyoka', 'e => e.files.length') == 0, '申請の素に無い書類を添付しています'
    assert await pg.eval_on_selector('#f_bouryoku', 'e => !e.checked && e.classList.contains("need")'), '同意の欄がご本人に残っていません'
    n = await pg.eval_on_selector_all('#f .filled', 'a => a.length')
    assert n == 12, '緑の枠の数が違います：%d' % n
    st = await pg.inner_text('#st'); res = await pg.inner_text('#res')
    assert '10か所' in st and '2点' in st, '結果の表示が違います：' + st
    assert '暴力団排除' in res, 'ご本人が行うことが出ていません'
    # 2026-12-16-01（なぎさの本番の通し 20:55）：添付の欄は「そろったら添付」、残りがあるうちは送信を勧めない
    assert '許可証の写し：書類がそろったら、この欄に添付してください' in res and 'ご本人がご記入ください' not in res, '添付の欄の知らせが違います：' + res
    assert 'まだ送信できません' in res and '送信」を押せば申請は終わりです' not in res, '残りがあるのに送信を勧めています：' + res
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True); el = await pg.query_selector('#res'); await el.screenshot(path=os.path.join(SHOTS, 'jitsuen_nokori.png'))
    await pg.click('#btnSend'); m = await pg.inner_text('#msg')
    assert '印が付いていません' in m, '同意前の送信の知らせが違います：' + m
    await pg.check('#f_bouryoku'); await pg.check('#f_kyogi'); await pg.click('#btnSend')
    assert 'どこにも送信されません' in await pg.inner_text('#msg')
    await pg.click('#again')
    assert await val('#f_name') == '' and await pg.eval_on_selector_all('#f .filled', 'a => a.length') == 0, 'やり直しで消えていません'
    assert not errs, '画面の誤り：%s' % errs
    await b.close()

if __name__ == '__main__':
    sys.exit(run(test))
