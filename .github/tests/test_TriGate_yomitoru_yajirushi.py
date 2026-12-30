# -*- coding: utf-8 -*-
"""公募要領が読み取り欄に入ったら、次に押す「読み取る」に矢印と光る枠を付ける（2026-12-30 10:36・宏史さんの指摘）
① 取り寄せて入ったとき ② ご自分で入れたとき ③ ZIPのときは中のPDFを選ぶ所 ④ PDFでない物が入ったときは「入りました」と言わない ⑤ 読み取りの後は、言ったボタンが光る
⑥ 「読み取る」の案内のまま30秒たったら声をかける（10:37 の指摘）。押したら待つ案内に替わり、だめだったときも黙らない
⑦ 使い方を順に読む案内（walk）でも声をかける"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, base, SHOTS
from test_TriGate_koe_junban import FAKE_AUDIO
START = "window.tgBanso.start({ cardId: 'c1', srcId: 's1', name: '試験の補助金', box: null })"
def pdf():
    import base64
    o = [b'<</Type/Catalog/Pages 2 0 R>>', b'<</Type/Pages/Kids[3 0 R]/Count 1>>', b'<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 300]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>', None, b'<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>']
    t = b'BT /F1 8 Tf 10 200 Td (' + b'guideline text ' * 12 + b') Tj ET'; o[3] = b'<</Length %d>>stream\n' % len(t) + t + b'\nendstream'
    out = b'%PDF-1.4\n'; pos = []
    for i, x in enumerate(o): pos.append(len(out)); out += b'%d 0 obj' % (i + 1) + x + b'endobj\n'
    x = len(out); out += b'xref\n0 6\n0000000000 65535 f \n' + b''.join(b'%010d 00000 n \n' % k for k in pos) + b'trailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF' % x
    return json.dumps(base64.b64encode(out).decode())
GL = "() => { const g = document.querySelector('.tgGlow'); return !!g && g.id === %s && !!g.previousElementSibling && g.previousElementSibling.classList.contains('tgArrow'); }"
async def test(p):
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required']); errs = []
    H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*'}
    slow = {'s': 0}
    async def gate(r):
        import asyncio
        if slow['s'] and r.request.method == 'POST': await asyncio.sleep(slow['s']); await r.fulfill(status=500, content_type='application/json', headers=H, body='{"error":"試験"}'); return
        await r.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
    try:
        c = await b.new_context(viewport={'width': 1366, 'height': 720}, service_workers='block'); await c.route('**/api/*', gate); await c.add_init_script(FAKE_AUDIO)
        pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); await pg.goto(base() + 'TriGate.html'); await pg.wait_for_timeout(1500)
        if await pg.query_selector('#ogGo'): await pg.click('#ogGo'); await pg.wait_for_timeout(2000)
        M = "document.getElementById('tgBansoMsg').innerText"
        # ④ → ② ご自分で入れたとき（入れる欄へ落としたのと同じ入口）
        await pg.evaluate(START); await pg.set_input_files('#file', files=[{'name': 'memo.txt', 'mimeType': 'text/plain', 'buffer': b'x'}]); await pg.wait_for_timeout(700)
        assert '入りました' not in await pg.evaluate(M), 'PDFでない物で「入りました」と言っています'
        import base64
        await pg.set_input_files('#file', files=[{'name': '公募要領.pdf', 'mimeType': 'application/pdf', 'buffer': base64.b64decode(json.loads(pdf()))}])
        await pg.wait_for_function(GL % "'go'", timeout=9000); t = await pg.evaluate(M)
        assert '光っている「読み取る」を押してください' in t and await pg.is_enabled('#go'), t
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.wait_for_timeout(900); await pg.screenshot(path=os.path.join(SHOTS, 'yomitoru.png'))
        # ⑥
        SUB = "document.getElementById('tgBansoSub').innerText"; W = '何か、分からないことはありますか？'
        assert W not in await pg.evaluate(SUB); await pg.evaluate("TriBanso.setup({ machi: 2500 })")
        await pg.wait_for_function("w => " + SUB + ".indexOf(w) >= 0", arg=W, timeout=15000); u = await pg.evaluate(SUB); assert '光っている「読み取る」を押してください。' in u, u
        if SHOTS: await pg.screenshot(path=os.path.join(SHOTS, 'yomitoru_koekake.png'))
        slow['s'] = 6; await pg.click('#go')
        await pg.wait_for_function("() => /公募要領を読んでいます/.test(document.getElementById('tgBansoMsg').innerText)", timeout=9000); assert not await pg.query_selector('.tgGlow'), '待つ間も矢印が残っています'
        await pg.wait_for_timeout(4500); assert await pg.is_disabled('#go') and W not in await pg.evaluate(SUB), '待つ間に声をかけています'
        await pg.wait_for_function("() => /うまく読み取れませんでした/.test(document.getElementById('tgBansoMsg').innerText)", timeout=40000); slow['s'] = 0; assert await pg.evaluate(GL % "'go'")
        # ③ ZIP
        await pg.evaluate(START); import zipfile, io; z = io.BytesIO(); w = zipfile.ZipFile(z, 'w'); w.writestr('youryou.pdf', base64.b64decode(json.loads(pdf()))); w.close()
        await pg.set_input_files('#file', files=[{'name': '一式.zip', 'mimeType': 'application/zip', 'buffer': z.getvalue()}])
        await pg.wait_for_function(GL % "'zipPick'", timeout=9000); assert 'PDFを選んでください' in await pg.evaluate(M)
        # ⑤
        await pg.evaluate("window.tgBanso.onRead({ program_name: '試験の補助金', deadlines: [], reverse_tasks: [], required_documents: [] })"); await pg.wait_for_timeout(500)
        assert await pg.evaluate("(document.querySelector('.tgGlow') || {}).textContent") == '獲得スケジュールを開く', '言ったボタンが光っていません'
        # ⑦
        await pg.evaluate("TriBanso.end(); TriBanso.walk([{ name: 'a', subs: [{ el: () => document.getElementById('digBtn'), text: 'ここで探します。' }] }, { name: 'b', last: true, subs: [{ el: null, text: 'おわりです。' }] }])")
        await pg.wait_for_function("w => " + SUB + ".indexOf(w) >= 0", arg=W, timeout=20000); assert '帯の「次へ」を押してください' in await pg.evaluate(SUB)
        assert not errs, str(errs[:3])
    finally: await b.close()
if __name__ == '__main__':
    sys.exit(run(test))
