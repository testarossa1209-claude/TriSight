# -*- coding: utf-8 -*-
"""トライタイムの「自分の予定」（2026-12-30-26・予定の声入力をトライタイム1つにまとめる）の試験
・右下のマイクの言葉：予定なら入れる、画面の操作（「11月2日の看護一郎さん」「予定タブを開いて」）はこれまでどおり操作
・職員：自分の予定が入り、取り消せる。訪問と重なるときは入れず、「管理者に相談する」で上申が残る。訪問の予定（weekly）は変わらない
・管理者の予定表に、その人の自分の予定が出る（私用は題名を出さない）。訪問と重なる予定は赤
・職員の携帯：自分の予定だけが出る。氏名・住所は画面にも端末の中にも無い。削った記録を共有へ送り返さない
・管理者の携帯は、これまでどおりの画面
・宏史さんのiPhone：中継から読み、中継へ入れる。デモ用iPad・ほかの職員のiPhoneでは出ない
・画面の中で誤りが出ない"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run, IPAD
IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148'

SEED = """(function(t){
  var up = Date.now();
  var ST = [
    { id:'s1', name:'常勤 一子', emp:'常勤', job:'看護師（正看）', dept:'訪問看護部', off:['4','0'], upd:up },
    { id:'s2', name:'常勤 二子', emp:'常勤', job:'看護師（正看）', dept:'訪問看護部', mgr:true, off:['6','0'], upd:up },
    { id:'s3', name:'非常勤 三子', emp:'非常勤', job:'准看護師', dept:'訪問看護部', off:['1','3','5','6','0'], upd:up },
    { id:'s4', name:'補助 四子', emp:'非常勤', job:'看護補助者', dept:'訪問看護部', off:['6','0'], upd:up } ];
  var P = [
    { no:'2010-01-看-9001', name:'試験 太郎', area:'東町', status:'利用中', ins:'精神科訪問看護（医療）', wDays:['1','3'], wish:'09:30', freq:'週2回', upd:up },
    { no:'2010-01-看-9002', name:'試験 花子', area:'東町', status:'利用中', ins:'精神科訪問看護（医療）', ngDays:['2'], freq:'週2回', upd:up },
    { no:'2010-01-看-9003', name:'試験 一郎', area:'西町', status:'利用中', ins:'精神科訪問看護（医療）', team:'2名', freq:'週3回', upd:up },
    { no:'2010-01-看-9004', name:'試験 次郎', area:'南町', status:'利用中', ins:'精神科訪問看護（医療）', wBand:'午前', freq:'週1回', upd:up },
    { no:'2010-01-看-9005', name:'試験 三郎', area:'北町', status:'利用中', ins:'精神科訪問看護（医療）', freq:'週2回', upd:up } ];
  var W = [
    { id:'w1', dow:'1', time:'09:30', min:30, no:'2010-01-看-9001', staffId:'s1', upd:up },
    { id:'w2', dow:'2', time:'10:00', min:30, no:'2010-01-看-9001', staffId:'s1', upd:up },
    { id:'w3', dow:'1', time:'10:40', min:30, no:'2010-01-看-9002', staffId:'s1', upd:up },
    { id:'w4', dow:'2', time:'11:30', min:30, no:'2010-01-看-9002', staffId:'s2', upd:up },
    { id:'w5', dow:'2', time:'09:00', min:30, no:'2010-01-看-9003', staffId:'s2', upd:up },
    { id:'w6', dow:'3', time:'09:00', min:30, no:'2010-01-看-9003', staffId:'s2', withId:'s4', upd:up },
    { id:'w7', dow:'5', time:'09:00', min:30, no:'2010-01-看-9003', staffId:'s2', withId:'s4', upd:up },
    { id:'w8', dow:'1', time:'14:00', min:30, no:'2010-01-看-9004', staffId:'s2', upd:up },
    { id:'w9', dow:'1', time:'11:00', min:30, no:'2010-01-看-9005', staffId:'s2', upd:up },
    { id:'w10', dow:'4', time:'09:00', min:30, no:'2010-01-看-9005', staffId:'s1', upd:up },
    { id:'w11', dow:'1', time:'11:40', min:30, no:'2010-01-看-9001', staffId:'s1', hv:true, why:'人情変更（相性）', note:'本人の希望', upd:up } ];
  localStorage.setItem('tritime_staff', JSON.stringify(ST)); localStorage.setItem('tritime_patients', JSON.stringify(P)); localStorage.setItem('tritime_weekly', JSON.stringify(W));
  localStorage.setItem('tritime_events', JSON.stringify([{ id:'vm1', type:'vmemo', patientNo:'2010-01-看-9001', text:'様子のメモ', upd:up }, { id:'cx1', type:'cancel', patientNo:'2010-01-看-9002', date:'2020-01-06', time:'10:40', staffId:'s1', words:'頭が痛い', upd:up }])); localStorage.setItem('tritime_settings', JSON.stringify({ work:{ mv20:1, mvMin:10, mvMax:20 } }));
  localStorage.setItem('tritime_device', JSON.stringify({ me:'s1', share:true })); localStorage.setItem('tritime_dept', 'nurse');
})()"""


# 次の月曜（訪問は 09:30 と 10:40 と 11:40）
MON = "(function(){ var d = new Date(); d.setDate(d.getDate() + ((8 - d.getDay()) % 7 || 7)); return d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2); })()"
EV = "JSON.parse(localStorage.getItem('tritime_events') || '[]').filter(function(e){ return !e.del; })"

class Relay:
    """中継のまね。AIの答え・端末の名前・宏史さんの予定・共有の記録を決めて返し、送られた中身を覚える"""
    def __init__(self, dev=None, pull=None): self.ai = {}; self.dev = dev or {'name': '看護部タブレット', 'kind': '職員'}; self.pull = pull or []; self.sent = []; self.items = []
    async def on(self, pg):
        async def ai(r): await r.fulfill(status=200, content_type='application/json', body=json.dumps({'content': [{'type': 'text', 'text': json.dumps(self.ai)}]}))
        async def gate(r):
            b = json.loads(r.request.post_data or '{}'); self.sent.append(b); p = b.get('payload') or {}; o = {'portal': True, 'ok': True, 'items': [], 'records': []}
            if b.get('task') == 'whoami': o['dev'] = self.dev
            if b.get('task') == 'tritime' and p.get('op') == 'pull': o['items'] = self.pull; o['now'] = 1
            if b.get('task') == 'tritime_cal':
                if p['op'] == 'add': self.items.append(p['item']); o['week'] = 3
                if p['op'] == 'del': self.items = [x for x in self.items if x['id'] != p['id']]
                if p['op'] == 'list': o['items'] = self.items
            if b.get('task') == 'agora': o.update({'key': 'AAAA', 'on': False})
            await r.fulfill(status=200, content_type='application/json', body=json.dumps(o))
        await pg.unroute('**/api/gate*'); await pg.route('**/api/gate*', gate); await pg.route('**/api/anthropic*', ai)

async def hiraku(p, ua=None, w=1300, h=1000, relay=None, extra=''):
    s = Screen(); pg = await s.open(p, 'TriTime.html', ua=ua, w=w, h=h); r = relay or Relay(); await r.on(pg)
    await pg.evaluate(SEED); 
    if extra: await pg.evaluate(extra)
    await pg.reload(); await pg.wait_for_timeout(2500)
    return s, pg, r

async def koe(pg, t):
    """右下のマイクで話した言葉を、部品と同じ道で渡す"""
    r = await pg.evaluate("t => window.ttKoe(t)", t); await pg.wait_for_timeout(500); return r

async def test(p):
    # 1 職員のタブレット
    s, pg, r = await hiraku(p, ua=IPAD); mon = await pg.evaluate(MON)
    try:
        for t in ['11月2日の看護一郎さん', '予定タブを開いて', '組み方を出す', '今日', '11月2日', '明日の予定を見せて']:
            assert not await koe(pg, t), '画面の操作の言葉を、予定として入れようとしました：' + t
        r.ai = {'date': mon, 'time': '14:00', 'end': '15:00', 'title': '勉強会', 'shurui': '研修・セミナー'}
        assert await koe(pg, '来週月曜14時から15時、勉強会'), '予定の言葉が入りません'
        ev = [e for e in await pg.evaluate(EV) if e['type'] == 'jibun']
        assert len(ev) == 1 and ev[0]['staffId'] == 's1' and ev[0]['date'] == mon and ev[0]['appo'] == '14:00', '自分の予定が残っていません：%s' % ev
        t = await pg.inner_text('#cardJy'); assert '勉強会' in t and '看-9001' in t and '試験 太郎' not in t, '自分の予定の中身：' + t
        await s.shot('#cardJy', 'jibun_1.png')
        assert await koe(pg, '取り消し') and not [e for e in await pg.evaluate(EV) if e['type'] == 'jibun'], '声で取り消せません'
        # 訪問と重なる
        w0 = await pg.evaluate("localStorage.getItem('tritime_weekly')")
        r.ai = {'date': mon, 'time': '09:00', 'end': '10:00', 'title': '会議', 'shurui': '会議'}
        await koe(pg, '来週月曜9時から10時、会議')
        m = await pg.inner_text('#jy_msg'); assert 'まだ入れていません' in m and '09:30' in m, '重なりを知らせていません：' + m
        assert not [e for e in await pg.evaluate(EV) if e['type'] == 'jibun'], '重なったまま入りました'
        await s.shot('#cardJy', 'jibun_2.png')
        await pg.click('#jy_msg button'); await pg.wait_for_timeout(500); ev = await pg.evaluate(EV)
        n = [e for e in ev if e['type'] == 'note']; assert len(n) == 1 and n[0]['kind'] == '上申' and n[0]['to'] == ['s2'], '管理者への上申が残りません'
        assert [e for e in ev if e['type'] == 'jibun' and e.get('soudan')], '相談中の予定が残りません'
        assert await pg.evaluate("localStorage.getItem('tritime_weekly')") == w0, '訪問の予定が変わりました'
        # 書いて入れる（1日の休み：訪問のある日は相談へ）
        r.ai = {'date': mon, 'time': '', 'title': '休み', 'shurui': '休暇'}
        await pg.fill('#jy_text', '来週月曜は休み'); await pg.click('#jy_go'); await pg.wait_for_timeout(500)
        assert 'まだ入れていません' in await pg.inner_text('#jy_msg'), '訪問のある日の休みを、そのまま入れました'
        assert not s.errs, '画面の中で誤り：%s' % s.errs
        # 2 予定を組む人の表
        await pg.evaluate("d => { var a = JSON.parse(localStorage.getItem('tritime_events')); a.push({ id:'j9', type:'jibun', staffId:'s1', date:d, appo:'16:00', end:'17:00', title:'歯医者', purpose:'私用', upd:1 }); localStorage.setItem('tritime_events', JSON.stringify(a)); localStorage.setItem('tritime_device', JSON.stringify({ me:'', share:false })); }", mon)
        await pg.reload(); await pg.wait_for_timeout(2500)
        await pg.evaluate("d => { document.getElementById('tdy_date').value = d; var x = document.getElementById('td_staff'); x.value = '*'; document.getElementById('tdy_date').dispatchEvent(new Event('change')); }", mon); await pg.wait_for_timeout(600)
        c = await pg.evaluate("[].map.call(document.querySelectorAll('#td_week .ssChip.jy'), e => [e.textContent, e.classList.contains('warn')])")
        assert any('会議' in x[0] and x[1] for x in c) and any('私用' in x[0] and not x[1] for x in c) and not any('歯医者' in x[0] for x in c), '管理者の予定表の札：%s' % c
        await s.shot('#td_week', 'jibun_3.png'); assert not s.errs, '画面の中で誤り：%s' % s.errs
    finally: await s.close()
    # 3 職員の携帯
    rl = Relay(pull=[{'col': 'patients', 'id': '2010-01-看-9009', 'data': {'no': '2010-01-看-9009', 'name': '試験 四郎', 'addr': '立川市1-1', 'status': '利用中', 'upd': 5}}])
    s, pg, r = await hiraku(p, ua=IPHONE, w=390, h=800, relay=rl)
    try:
        await pg.wait_for_timeout(2500)
        vis = "sel => { var e = document.querySelector(sel); return !!(e && e.getClientRects().length); }"
        assert await pg.evaluate(vis, '#cardJy'), '携帯に自分の予定が出ません'
        for x in ['#tabs', '#cardToday', '#kpTab', '#deptBar', '#tab-setup']: assert not await pg.evaluate(vis, x), '職員の携帯に ' + x + ' が出ています'
        st = await pg.evaluate("Object.keys(localStorage).map(k => localStorage.getItem(k)).join('|')")
        for x in ['試験 太郎', '試験 四郎', '立川市1-1', '様子のメモ', '頭が痛い']: assert x not in st, '職員の携帯の中に残っています：' + x
        assert '2010-01-看-9009' in st, '契約書番号が届いていません'
        assert not [b for b in r.sent if (b.get('payload') or {}).get('op') == 'push' and any(i['col'] == 'patients' or (i['data'] or {}).get('jyCut') for i in b['payload']['items'])], '削った記録を共有へ送っています'
        await pg.click('#jy_next'); assert await pg.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), '携帯の幅からはみ出しています'
        r.ai = {'date': mon, 'time': '14:00', 'end': '15:00', 'title': '勉強会', 'shurui': '研修・セミナー'}; await koe(pg, '来週月曜14時から勉強会')
        assert '勉強会' in await pg.inner_text('#jy_list'); await pg.evaluate("window.scrollTo(0,0)")
        if os.environ.get('SHOTS'): await pg.screenshot(path=os.path.join(os.environ['SHOTS'], 'jibun_4.png'))
        await pg.click('#jy_set'); assert await pg.evaluate(vis, '#cardDev') and await pg.evaluate(vis, '#cardKey') and not await pg.evaluate(vis, '#cardStaff'), '端末の設定'
        await pg.click('#jy_set'); assert not await pg.evaluate(vis, '#cardDev') and not s.errs, '画面の中で誤り：%s' % s.errs
    finally: await s.close()
    # 4 事務局の携帯は、これまでどおり
    s, pg, r = await hiraku(p, ua=IPHONE, w=390, h=800, extra="(function(){ var a = JSON.parse(localStorage.getItem('tritime_staff')); a.push({ id:'o1', name:'事務 五子', emp:'常勤', job:'事務局', dept:'経営企画事務職', upd:1 }); localStorage.setItem('tritime_staff', JSON.stringify(a)); localStorage.setItem('tritime_device', JSON.stringify({ me:'o1', share:true })); })()")
    try:
        assert await pg.evaluate(vis, '#tabs') and '試験 太郎' in await pg.evaluate("localStorage.getItem('tritime_patients')"), '事務局の携帯の画面が変わりました'
        assert not s.errs, '画面の中で誤り：%s' % s.errs
    finally: await s.close()
    # 5 宏史さんのiPhone
    NOGI = {'name': '野木iPhone', 'kind': '管理'}
    s, pg, r = await hiraku(p, ua=IPHONE, w=390, h=800, relay=Relay(dev=NOGI), extra="localStorage.setItem('tritime_device','{}')")
    try:
        assert '私の予定' in await pg.inner_text('#cardJy'), '宏史さんのiPhoneに私の予定が出ません'
        r.ai = {'date': mon, 'time': '10:00', 'title': '今井タクシーと打ち合わせ', 'shurui': '打ち合わせ'}; await koe(pg, '来週月曜10時、今井タクシーと打ち合わせ')
        assert len(r.items) == 1 and r.items[0]['time'] == '10:00' and r.items[0]['id'].startswith('vc'), '中継へ入りません：%s' % r.items
        t = await pg.inner_text('#cardJy'); assert '今井タクシー' in t and '今週は3件目' in t, t
        await pg.evaluate("window.scrollTo(0,0)")
        if os.environ.get('SHOTS'): await pg.screenshot(path=os.path.join(os.environ['SHOTS'], 'jibun_5.png'))
        await koe(pg, '来週月曜10時、今井タクシーと打ち合わせ'); assert len(r.items) == 1 and '重なっています' in await pg.inner_text('#jy_msg'), '重なりを知らせていません'
        await pg.click('[data-jydel]'); await pg.wait_for_timeout(400)   # 確かめの窓は「いいえ」になる
        assert len(r.items) == 1
        await pg.evaluate("window.confirm = () => true"); await pg.click('[data-jydel]'); await pg.wait_for_timeout(500); assert not r.items, '消せません'
        assert not s.errs, '画面の中で誤り：%s' % s.errs
    finally: await s.close()
    # 6 登録名に「野木」が付くデモ用iPadと、使う人がほかの職員のiPhoneでは、宏史さんの予定を出さない
    for ua, dev in [(IPAD, {'name': '野木デモ用iPad', 'kind': '職員'}), (IPHONE, NOGI)]:
        s, pg, r = await hiraku(p, ua=ua, relay=Relay(dev=dev))
        try:
            assert '自分の予定' in await pg.inner_text('#jy_h') and not [b for b in r.sent if b.get('task') == 'tritime_cal'], '宏史さんの予定が、ほかの人の端末に出ます'
        finally: await s.close()

sys.exit(run(test))
