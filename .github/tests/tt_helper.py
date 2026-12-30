# -*- coding: utf-8 -*-
"""関所の動かす試験の共通部品（2026-11-02 なぎさ作成）
画面を試し用のブラウザで開く。認証コードの入口は、中継への問い合わせを試験の側で「認証済み」と答えて通す
（製品の画面は一切変えない）。画面の中で起きた誤り（pageerror）は errs に集める。
写し（screenshot）は SHOTS（環境変数）があればそこへ保存する。"""
import json, os, asyncio, threading, functools, http.server
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SHOTS = os.environ.get('SHOTS', '')
IPAD = 'Mozilla/5.0 (iPad; CPU OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'

_SRV = None
def base():
    """画面を本番と同じく http で開くための、試験の間だけの配り手。
    2026-12-25：ファイルを直接開く（file://）と、読み込み直したときにブラウザの記憶が全部消えることがある（測ったところ、直接は18回中10回、http は18回中0回）。
    これが、試験が時々「ボタンが出ない」で落ちていた原因だった"""
    global _SRV
    if _SRV is None:
        class H(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a): pass
        _SRV = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT)); _SRV.daemon_threads = True
        threading.Thread(target=_SRV.serve_forever, daemon=True).start()
    return 'http://127.0.0.1:%d/' % _SRV.server_address[1]

class Screen:
    async def open(self, p, name, ua=None, w=1100, h=900):
        self.b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
        ctx = await self.b.new_context(service_workers='block', viewport={'width': w, 'height': h}, **({'user_agent': ua} if ua else {}))
        self.pg = pg = await ctx.new_page()
        self.errs = []; pg.on('pageerror', lambda e: self.errs.append(str(e)))
        self.dialogs = []
        def on_dialog(d):
            self.dialogs.append(d.message); asyncio.ensure_future(d.dismiss())
        pg.on('dialog', on_dialog)
        async def gate(route):
            await route.fulfill(status=200, content_type='application/json',
                                body=json.dumps({'portal': True, 'ok': True, 'items': [], 'records': []}))
        await pg.route('**/api/gate*', gate)
        await pg.add_init_script("localStorage.setItem('trisight_access_code','TEST');window.prompt=()=>'TEST';")
        await pg.goto(base() + name); await pg.wait_for_timeout(800)
        await self.unlock()
        return pg
    async def unlock(self):
        """認証コードの入口を通す。2026-12-25：機械が混むと入口が出るのが遅れ、押し忘れたまま先へ進んで「ボタンが見えない」で落ちていた。
        入口で閉じている間は出るまで待ち、押した後は開くまで待つ"""
        pg = self.pg; LOCK = "document.documentElement.className.indexOf('openLocked') >= 0"
        if await pg.evaluate(LOCK):
            try: await pg.wait_for_selector('#ogGo', timeout=20000)
            except Exception: pass
        if await pg.query_selector('#ogGo'):
            await pg.click('#ogGo')
            try: await pg.wait_for_function("!(" + LOCK + ")", timeout=20000)
            except Exception: pass
            await pg.wait_for_timeout(2500)
    async def shot(self, sel, fname):
        if not SHOTS: return
        os.makedirs(SHOTS, exist_ok=True)
        el = await self.pg.query_selector(sel)
        if el:
            await el.scroll_into_view_if_needed(); await el.screenshot(path=os.path.join(SHOTS, fname))
    async def close(self):
        await self.b.close()

# 2026-12-29：開くと最初に出る「ナビゲーターの画面」（あずさの自己紹介・TriBanso.js）は、その試験以外では「案内なしで使う」を押して閉じる
NAVI_NO = """try{ new MutationObserver(function(){ var b = document.getElementById('tgNaviNo'); if(b) b.click(); }).observe(document, { childList: true, subtree: true }); }catch(_){}"""

def _close_navi():
    from playwright.async_api import Browser
    org = Browser.new_context
    async def new_context(self, *a, **k):
        ctx = await org(self, *a, **k); await ctx.add_init_script(NAVI_NO); return ctx
    Browser.new_context = new_context

# 2026-12-30：トライゲイトは、新しく開くと前回の会社を出さない。会社を入れた状態から始める試験は「受給計画書から戻ってきた」ことにして、会社を引き継がせる
TSUZUKI = """try{ if(/TriGate\\.html/.test(location.pathname)){
  Object.defineProperty(document, 'referrer', { configurable: true, get: function(){ return location.origin + '/TriPlan.html'; } });
  var o = performance.getEntriesByType.bind(performance); performance.getEntriesByType = function(t){ return t === 'navigation' ? [{ type: 'navigate' }] : o(t); };
} }catch(_){}"""

def _tsuzuki():
    from playwright.async_api import Browser
    org = Browser.new_context
    async def new_context(self, *a, **k):
        ctx = await org(self, *a, **k); await ctx.add_init_script(TSUZUKI); return ctx
    Browser.new_context = new_context

# 2026-12-30：ご挨拶の画面は、初めて開くと呼び名を聞いて待つ。呼び名を見ない試験は「名前は呼ばない」と決めた後の端末で始める
def _yobina():
    from playwright.async_api import Browser
    org = Browser.new_context
    async def new_context(self, *a, **k):
        ctx = await org(self, *a, **k); await ctx.add_init_script("""try{ if(!localStorage.getItem('tribanso_yobina')) localStorage.setItem('tribanso_yobina', '{"_":{"no":1}}'); }catch(_){}"""); return ctx
    Browser.new_context = new_context

def run(test, navi=False, tsuzuki=True, yobina=True):
    """試験の本体（async def test(p)）を動かす。誤りがあれば終了コード1。navi=True なら、ナビゲーターの画面を閉じずに試す。
    tsuzuki=False なら、トライゲイトを新しく開いた状態で試す（前回の会社を引き継がない）。yobina=False なら、呼び名をまだ聞いていない端末で試す"""
    if not navi: _close_navi()
    if tsuzuki: _tsuzuki()
    if navi and yobina: _yobina()
    async def main():
        async with async_playwright() as p:
            await test(p)
    try:
        asyncio.run(main()); print('OK'); return 0
    except AssertionError as e:
        print('NG：' + str(e)); return 1
