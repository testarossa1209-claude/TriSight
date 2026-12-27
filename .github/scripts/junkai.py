# -*- coding: utf-8 -*-
"""夜の巡回（2026-12-25・宏史さんの指示「定期巡廻を自動で回すシステムをのせたい」の一つ目＝不具合の巡回）
毎晩、次の5つを見回る。見つけて知らせるだけで、何も直さない。
  1 動かす試験を全部流す（申請のときは、足した・直した試験しか流さないため）。落ちたものは2回までやり直し、3回とも落ちたものだけ知らせる
  2 全部の画面を開き、画面の中で誤りが出ないか
  3 版の食い違い・文法の誤り（関所の点検と同じもの）と、公開されている画面が最新の中身と同じか
  4 中継の口が答えるか（中身の無い問い合わせ。認証コードは使わず、AIも呼ばないので費用はかからない）
  5 侵入の試し（junkai_shinnyu.py・2026-12-27）。中継をこちらから攻め、通る所が無いか。中身は公開せず、件数だけを知らせる
知らせは「夜の巡回」の題の Issue に書く（宏史さんのメールに届く）。異常が無い夜は何も送らず、前の知らせが残っていれば「直りました」と書いて閉じる。
この場所は公開なので、会社名・個人情報・認証コードは書かない（試験は架空の名前だけを使う）。"""
import os, sys, glob, json, time, hashlib, asyncio, datetime, urllib.request
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
os.chdir(ROOT); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, '.github', 'tests'))
import sekisho_check as S
from junkai_shinnyu import shinnyu

SITE = 'https://testarossa1209-claude.github.io/TriSight/'
RELAY = 'https://trisight-relay.vercel.app/api/'
APIS = ['anthropic', 'openai', 'gemini', 'gate', 'transcribe', 'tts', 'box', 'fetchdoc', 'jgrants', 'mhlw', 'mlit', 'pref']
TITLE = '夜の巡回：気になる所が見つかりました'
OWNER = '@testarossa1209-claude'

def http(url, method='GET', tries=3):
    """(状態, 中身)。つながらなければ (0, 理由)。3回まで間をあけてやり直す"""
    why = ''
    for i in range(tries):
        if i: time.sleep(10)
        try:
            h = {'User-Agent': 'trisight-junkai', 'Cache-Control': 'no-cache'}
            if method == 'OPTIONS': h.update({'Origin': 'https://testarossa1209-claude.github.io', 'Access-Control-Request-Method': 'POST'})
            with urllib.request.urlopen(urllib.request.Request(url, method=method, headers=h), timeout=40) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            why = str(e.code)
            if e.code < 500: return e.code, b''
        except Exception as e:
            why = str(e)
    return 0, why

def tests():
    fs = sorted(glob.glob('.github/tests/test_*.py'))
    with ThreadPoolExecutor(max_workers=3) as ex:
        res = list(ex.map(S.run_one, fs))
    ng, wobble = [], []
    for f, why in zip(fs, res):
        n = 0
        while why is not None and n < 2:
            n += 1; why = S.run_one(f)
        if why is not None: ng.append('%s：%s' % (os.path.basename(f), why[:300]))
        elif n: wobble.append(os.path.basename(f))
    return len(fs), ng, wobble

def screens():
    from tt_helper import Screen
    from playwright.async_api import async_playwright
    fs = sorted(glob.glob('*.html')); ng = []
    async def one(p, f):
        s = Screen()
        try:
            await s.open(p, f); await s.pg.wait_for_timeout(700)
            return s.errs[0] if s.errs else ''
        except Exception as e:
            return '開けません：' + str(e).splitlines()[0]
        finally:
            try: await s.close()
            except Exception: pass
    async def main():
        async with async_playwright() as p:
            for f in fs:
                why = await one(p, f)
                if why: why = await one(p, f)
                if why: ng.append('%s：%s' % (f, why[:300]))
    asyncio.run(main())
    return len(fs), ng

def live():
    ng = []
    for f in sorted(glob.glob('*.html') + glob.glob('*.js') + ['version.json']):
        st, body = http(SITE + f + '?junkai=%d' % time.time())
        if st == 0: return ng + ['公開の場所につながりません（%s）' % str(body)[:120]]   # 1枚ごとに待ち続けない
        if st != 200: ng.append('%s が公開の場所で開けません（%s）' % (f, st or body))
        elif hashlib.sha256(body).digest() != hashlib.sha256(open(f, 'rb').read()).digest(): ng.append('%s は、公開されている中身が最新と違います' % f)
    return ng

def relay():
    ng = []
    for a in APIS:
        st, why = http(RELAY + a, 'OPTIONS')
        if st == 0: return ng + ['中継につながりません（/api/%s・%s）' % (a, str(why)[:120])]
        if st not in (200, 204): ng.append('中継の /api/%s が答えません（%s）' % (a, st or why))
    return ng

def already():
    """同じ夜の1回目がもう終わっていれば、2回目（予備）は何もしない"""
    if os.environ.get('GITHUB_EVENT_NAME') != 'schedule': return False
    me = os.environ.get('GITHUB_RUN_ID', ''); now = datetime.datetime.now(datetime.timezone.utc)
    for r in (S.gh('GET', '/actions/workflows/junkai.yml/runs?per_page=5') or {}).get('workflow_runs', []):
        at = datetime.datetime.fromisoformat(r['created_at'].replace('Z', '+00:00'))
        if str(r['id']) != me and r['event'] == 'schedule' and r['status'] == 'completed' and r['conclusion'] == 'success' and (now - at).total_seconds() < 8 * 3600: return True
    return False

def report(parts, note):
    """異常を Issue へ。前の知らせが開いていれば、中身が変わったときだけ書き足す（同じ内容で毎晩メールを送らない）"""
    total = sum(len(x) for _, x in parts)
    opened = [i for i in (S.gh('GET', '/issues?state=open&per_page=100') or []) if i['title'] == TITLE and 'pull_request' not in i]
    if not total:
        for i in opened:
            S.gh('POST', '/issues/%d/comments' % i['number'], {'body': '今夜の巡回では、すべて直っていました。この知らせを閉じます。'})
            S.gh('PATCH', '/issues/%d' % i['number'], {'state': 'closed'})
        return True
    day = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).strftime('%Y年%m月%d日')
    lines = ['%s の巡回で、%d件見つかりました。直すのはなぎさの仕事です。宏史さんの作業はありません。' % (day, total), '']
    for name, x in parts:
        if x: lines += ['**%s**' % name] + ['- ' + m for m in x[:30]] + (['- ほか%d件' % (len(x) - 30)] if len(x) > 30 else []) + ['']
    mark = '<!-- junkai %s -->' % hashlib.sha256(json.dumps([sorted(m.split('：')[0] for m in x) for _, x in parts], ensure_ascii=False).encode()).hexdigest()[:16]
    body = '\n'.join(lines) + '\n' + note + '\n\n' + OWNER + '\n' + mark
    if not opened: return bool(S.gh('POST', '/issues', {'title': TITLE, 'body': body}))
    i = opened[0]; old = [i.get('body') or ''] + [c.get('body') or '' for c in (S.gh('GET', '/issues/%d/comments?per_page=100' % i['number']) or [])]
    last = [b for b in old if '<!-- junkai ' in b][-1:]
    if last and mark in last[0]: print('前の知らせと同じ中身なので、書き足しません'); return True
    return bool(S.gh('POST', '/issues/%d/comments' % i['number'], {'body': body}))

def main():
    if already(): print('今夜の巡回はもう済んでいます'); return 0
    nt, t, wob = tests(); ns, sc = screens()
    parts = [('動かす試験（全%d本）' % nt, t), ('画面を開く（全%d枚）' % ns, sc), ('版・文法', S.machine_ng()), ('公開の画面', live()), ('中継', relay()), ('侵入の試し', shinnyu())]
    for name, x in parts: print('■%s：%s' % (name, '異常なし' if not x else '%d件' % len(x))); [print('  ・' + m) for m in x]
    note = ('やり直したら通った試験：' + '、'.join(wob)) if wob else ''
    if note: print(note)
    if not os.environ.get('GITHUB_TOKEN'): print('（手元の試し：知らせは送りません）'); return 0
    if report(parts, note): return 0
    print('知らせを書けませんでした'); return 1   # 失敗にすると、GitHubから宏史さんへ失敗のメールが届く

if __name__ == '__main__':
    sys.exit(main())
