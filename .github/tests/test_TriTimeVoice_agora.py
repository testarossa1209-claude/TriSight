# -*- coding: utf-8 -*-
"""「予定を声で」の画面 2026-12-21-01：アゴラの報告の知らせの登録。中継と通知の部品は試験の側で答える。
① 登録がまだなら「アゴラの知らせをこのiPhoneで受け取る」が出て、押すと宛先を中継へ渡し、ボタンが消える
② 許可しなければ登録せず、理由を出す ③ sw.js の知らせの文は決まった英語だけ"""
import sys, os, threading, http.server, socketserver, functools
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, ROOT, SHOTS
INIT = r"""
(function(){
  localStorage.setItem('trisight_open_tritime_code','TEST'); window.__ag = [];
  var of = window.fetch; window.fetch = function(u, o){
    var s = String((u && u.url) || u); if(s.indexOf('/api/gate') < 0) return of.apply(this, arguments);
    var b = JSON.parse(o.body), a = { ok: true };
    if(b.task === 'whoami') a.dev = { name: '野木iPhone', kind: '利用' };
    if(b.task === 'agora'){ window.__ag.push(b.payload); if(b.payload.op === 'key'){ a.key = 'BAAA'; a.on = false; } if(b.payload.op === 'sub') a.sent = 1; }
    return Promise.resolve(new Response(JSON.stringify(a), { status: 200 }));
  };
  var reg = { pushManager: { getSubscription: function(){ return Promise.resolve(null); }, subscribe: function(){ return Promise.resolve({ endpoint: 'https://web.push.apple.com/x' }); } } };
  Object.defineProperty(navigator, 'serviceWorker', { value: { register: function(){ return Promise.resolve(reg); }, ready: Promise.resolve(reg), getRegistrations: function(){ return Promise.resolve([]); } }, configurable: true });
  window.PushManager = function(){}; window.__perm = 'denied';
  window.Notification = { permission: 'default', requestPermission: function(){ return Promise.resolve(window.__perm); } };
})();
"""
async def test(p):
    s = Screen(); pg = await s.open(p, 'TriTimeVoice.html', w=390, h=780); await pg.add_init_script(INIT)
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT)); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        await pg.goto('http://127.0.0.1:%d/TriTimeVoice.html' % srv.server_address[1]); await pg.wait_for_timeout(1500)
        assert await pg.is_visible('#vc_agora'), '登録のボタンが出ていません'
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); await pg.screenshot(path=os.path.join(SHOTS, 'agora_iphone.png'))
        await pg.click('#vc_agora'); await pg.wait_for_timeout(300)
        assert '許可されていません' in await pg.inner_text('#vc_say') and not [x for x in await pg.evaluate('window.__ag') if x['op'] == 'sub'], '許可が無いのに登録しています'
        await pg.evaluate("window.__perm = 'granted'"); await pg.click('#vc_agora'); await pg.wait_for_timeout(300)
        assert [x['endpoint'] for x in await pg.evaluate('window.__ag') if x['op'] == 'sub'] == ['https://web.push.apple.com/x'], '宛先を渡していません'
        assert not await pg.is_visible('#vc_agora') and '登録しました' in await pg.inner_text('#vc_say'), '登録の後の画面が違います'
        assert "showNotification('Agora Meeting. Report Ready.'" in open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read(), '知らせの文が違います'
        assert not s.errs, '画面で誤りが出ました：' + ' / '.join(s.errs[:3])
    finally:
        srv.shutdown(); await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
