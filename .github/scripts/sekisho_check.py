# -*- coding: utf-8 -*-
"""トライサイト 関所の点検（2026-10-15 作成／同日 改め）
二の関所＝機械の点検：版番号・戻るボタン・同じ中身のファイル・画面の書き込みの文法
  2026-11-02 足した（宏史さんの指摘「結局、私の盲判の作業だけ」）：
  5 動かす試験：.github/tests/test_*.py を全部、試し用のブラウザで実際に動かす（4本ずつ同時。落ちた分はもう一度流し、2回とも落ちたら止める）
  2026-12-03 改め（宏史さん「とにかく無駄な時間を作らないようにしてくれ」）：5 で全部を流すのをやめ、
    この申請で変えた画面を実際に開く試験だけを流す（選び方は pick_tests）。共通の部品（*.js・点検の仕組み・試験の道具）を変えたときは全部流す
  6 試験の無い画面の変更は止める：この申請で変えた画面（*.html）に、test_画面名_*.py が1つも無ければ止める
三の関所＝宏史さんの確認：申請の本文の印3つ（一行はやめた）
  2026-11-02 足した：「画面の写し」（なぎさが動かして撮った写し）の欄。写しが無い申請は、印がそろっても通さない。
  同日、人が実機で試す欄（公開前・公開後とも）と毎朝の知らせはやめた（宏史さんの判断）
止まった理由は、申請の画面の点検一覧に「関所の理由（…）」として出す。
2026-10-19 改め（宏史さんの指示）：知らせ（申請への書き込み＝宏史さんのGmailに届く）を逆にした。
  ・通ったときは知らせない（点検一覧の「関所の理由（…）：すべて通りました」で分かる）
  ・止まったとき・点検できなかったときだけ知らせる
  ・ただし「三」の印がまだ付いていないだけ（宏史さんの確認待ち）は、止まったのではなく待っている状態なので知らせない
  ・同じ申請の同じ版・同じ理由では、一度だけ知らせる
使い方：python3 sekisho_check.py machine   /   python3 sekisho_check.py approval
"""
import glob, hashlib, json, os, re, subprocess, sys, tempfile, urllib.request

FAIL_MARK = '<!-- sekisho-tomatta -->'

def gh(method, path, data=None):
    token = os.environ.get('GITHUB_TOKEN'); repo = os.environ.get('REPO')
    if not token or not repo:
        return None
    req = urllib.request.Request('https://api.github.com/repos/%s%s' % (repo, path), method=method,
        data=(json.dumps(data).encode('utf-8') if data is not None else None),
        headers={'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json',
                 'Content-Type': 'application/json', 'User-Agent': 'trisight-sekisho'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode('utf-8') or 'null')
    except Exception as e:
        print('（知らせの書き込みに失敗：%s）' % e)
        return None

def show_reason(label, msgs):
    """止まった理由を、申請の画面の点検一覧に1行で出す（メールは出ない）"""
    sha = os.environ.get('HEAD_SHA')
    if not sha:
        return
    ok = not msgs
    title = 'すべて通りました' if ok else msgs[0] + ('（ほか%d件）' % (len(msgs) - 1) if len(msgs) > 1 else '')
    summary = '\n'.join('・' + m for m in msgs) if msgs else 'すべて通りました。'
    gh('POST', '/check-runs', {'name': '関所の理由（%s）' % label, 'head_sha': sha, 'status': 'completed',
        'conclusion': 'success' if ok else 'failure', 'output': {'title': title[:250], 'summary': summary}})

def notify_fail(label, msgs):
    """止まったとき・点検できなかったときだけ、申請に理由を書き込む（宏史さんのGmailに届く）。同じ版・同じ理由には一度だけ"""
    n = os.environ.get('PR_NUMBER'); sha = os.environ.get('HEAD_SHA', '')
    if not n or not msgs:
        return
    mark = FAIL_MARK + '<!-- %s %s %s -->' % (sha, label, hashlib.sha256('\n'.join(msgs).encode('utf-8')).hexdigest()[:12])
    for c in (gh('GET', '/issues/%s/comments?per_page=100' % n) or []):
        if mark in (c.get('body') or ''):
            return
    body = mark + '\n関所で止まりました（%s）。直すまで「Merge pull request」は押せません。\n\n' % label + '\n'.join('・' + m for m in msgs)
    gh('POST', '/issues/%s/comments' % n, {'body': body})

def fail(msgs, label, notify=True):
    for m in msgs:
        print('NG：' + m)
    show_reason(label, msgs)
    if notify:
        notify_fail(label, msgs)
    sys.exit(1)

# version.json の欄と画面ファイルの対応表。欄を足したらここにも足す（足さないと点検で止まる）
VERSION_MAP = {
    'trigate': 'TriGate.html', 'triform': 'TriForm.html', 'tritask': 'TriTask.html',
    'trisight': 'TriSight_v5.html', 'trisheet': 'TriSheet.html', 'trisight_auto': 'TriSight_v5_auto.html',
    'trirobo': 'TriRobo.html', 'report_business': 'TriSight_Report_Business.html',
    'tritime': 'TriTime.html', 'tricare_asm': 'TriCare_Assessment.html',
    'triplan': 'TriPlan.html', 'tritalk': 'TriTalk.html',
}
# 戻るボタンを付けない画面（表札そのものと、使っていない古い控え）
BACK_SKIP = {'index.html', 'TriBase_20260802.html', 'TriReward_kourei_20260802.html'}

def machine_ng():
    ng = []
    # 1 版番号：version.json の版が、対応する画面の版表示と一致しているか
    v = json.load(open('version.json', encoding='utf-8'))
    for k, ver in v.items():
        f = VERSION_MAP.get(k)
        if not f:
            ng.append('version.json の「%s」に対応する画面が、点検の対応表にありません（.github/scripts/sekisho_check.py の VERSION_MAP に足してください）' % k); continue
        if not os.path.exists(f):
            ng.append('version.json の「%s」の画面 %s がありません' % (k, f)); continue
        s = open(f, encoding='utf-8').read()
        # 画面ごとに版の書き方が違う（版の表示欄・変数・画面の下の行）ので、版の文字そのものが画面に入っているかで見る
        if ver not in s:
            ng.append('%s に version.json の版「%s」が入っていません（画面の版を上げ忘れたか、version.json の書き換え忘れ）' % (f, ver))
    # 2 戻るボタン：表札以外の画面すべてにあるか
    for f in sorted(glob.glob('*.html')):
        if f in BACK_SKIP: continue
        if 'id="tsBackBar"' not in open(f, encoding='utf-8').read():
            ng.append('%s に「前のページに戻る」ボタンがありません' % f)
    # 3 同じ中身のファイルが2つないか（数値解析ロボ v2/v3 の再発防止）
    seen = {}
    for f in sorted(glob.glob('*.html') + glob.glob('*.js')):
        h = hashlib.sha256(open(f, 'rb').read()).hexdigest()
        if h in seen:
            ng.append('%s と %s は中身が同じです。片方を直すともう片方と食い違うので、1つにまとめてください' % (seen[h], f))
        else:
            seen[h] = f
    # 4 画面の書き込みの文法：画面の中のプログラムと .js が、文法として読めるか
    tmp = tempfile.mkdtemp()
    for f in sorted(glob.glob('*.html')):
        s = open(f, encoding='utf-8').read()
        for i, (attrs, body) in enumerate(re.findall(r'<script([^>]*)>(.*?)</script>', s, re.S)):
            if 'src=' in attrs or not body.strip(): continue
            t = re.search(r'type="([^"]*)"', attrs)
            if t and t.group(1) not in ('text/javascript', 'application/javascript'): continue
            p = os.path.join(tmp, '%s_%d.js' % (f, i))
            open(p, 'w', encoding='utf-8').write(body)
            r = subprocess.run(['node', '--check', p], capture_output=True, text=True)
            if r.returncode:
                ng.append('%s の中の %d 番目のプログラムに文法の誤りがあります：%s' % (f, i + 1, (r.stderr.strip().splitlines() or [''])[-1]))
    for f in sorted(glob.glob('*.js')):
        r = subprocess.run(['node', '--check', f], capture_output=True, text=True)
        if r.returncode:
            ng.append('%s に文法の誤りがあります：%s' % (f, (r.stderr.strip().splitlines() or [''])[-1]))
    return ng

TESTS = '.github/tests'

def run_one(f):
    """試験を1本流す。通れば None、落ちれば理由"""
    try:
        r = subprocess.run([sys.executable, f], capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        return '時間内に終わりませんでした'
    if not r.returncode:
        return None
    out = (r.stdout.strip().splitlines() or [''])[-1]
    why = out if out.startswith('NG') else ((r.stderr.strip().splitlines() or ['理由不明'])[-1])
    return why.replace('NG：', '')

RETRIED = []

ALL_TRIGGER = re.compile(r'^([^/]+\.js|\.github/scripts/.*|\.github/workflows/.*|\.github/tests/(?!test_)[^/]+\.py)$')

def mentions(src, fn):
    """試験が画面 fn を開いているか。代わりの中身を返して済ませるだけの行（route(）は数えない"""
    body = '\n'.join(l for l in src.splitlines() if 'route(' not in l)
    return re.search(r'(?<![A-Za-z0-9_.])' + re.escape(fn) + r'(?![A-Za-z0-9_])', body) is not None

def pick_tests(changed, fs, read):
    """2026-12-03：流す試験を選ぶ。changed＝この申請で変えたファイル（None＝分からない→全部）。
    共通の部品を変えた申請は全部。それ以外は、変えた画面の名前の試験・その画面を開く試験・変えた試験そのもの"""
    if changed is None or any(ALL_TRIGGER.match(c) for c in changed):
        return list(fs)
    htmls = [c for c in changed if re.match(r'^[^/]+\.html$', c)]
    tests = set(os.path.basename(c) for c in changed if c.startswith('.github/tests/test_'))
    out = []
    for f in fs:
        b = os.path.basename(f)
        if b in tests or any(b.startswith('test_%s_' % h[:-5]) for h in htmls):
            out.append(f); continue
        src = read(f)
        if any(mentions(src, h) for h in htmls):
            out.append(f)
    return out

RAN = []

def run_tests():
    """5 動かす試験。落ちた試験の名前と理由を返す。
    2026-11-03 改め（宏史さん「コミットに時間がかかりすぎ」）：1本ずつ順番に流すのをやめ、4本ずつ同時に流す。
    落ちた試験だけもう一度流し、2回とも落ちたら止める（ブラウザの立ち上がりの遅れでたまに落ちる分を除くため）。
    もう一度流して通った試験は、通ったときの知らせに名前を出す"""
    from concurrent.futures import ThreadPoolExecutor
    fs = sorted(glob.glob(os.path.join(TESTS, 'test_*.py')))
    fs = pick_tests(changed_files(), fs, lambda f: open(f, encoding='utf-8').read())
    RAN[:] = [os.path.basename(f) for f in fs]
    with ThreadPoolExecutor(max_workers=4) as ex:
        res = list(ex.map(run_one, fs))
    ng = []
    for f, why in zip(fs, res):
        if why is None:
            continue
        why2 = run_one(f)
        if why2 is None:
            RETRIED.append(os.path.basename(f)); continue
        ng.append('動かす試験 %s が落ちました：%s' % (os.path.basename(f), why2))
    return ng

_CHANGED = []

def changed_files():
    """この申請で変えたファイル（消したものを除く）。申請の番号が分からないときは None"""
    n = os.environ.get('PR_NUMBER')
    if not n:
        return None
    if _CHANGED:
        return _CHANGED[0]
    out, page = [], 1
    while True:
        fs = gh('GET', '/pulls/%s/files?per_page=100&page=%d' % (n, page)) or []
        out += [f['filename'] for f in fs if f.get('status') != 'removed']
        if len(fs) < 100: break
        page += 1
    _CHANGED.append(out)
    return out

def changed_screens():
    """この申請で変えた画面（*.html）の名前。申請の番号が分からないときは空"""
    return [f for f in (changed_files() or []) if re.match(r'^[^/]+\.html$', f)]

def need_tests():
    """6 試験の無い画面の変更は止める"""
    ng = []
    for f in changed_screens():
        stem = f[:-5]
        if not glob.glob(os.path.join(TESTS, 'test_%s_*.py' % stem)):
            ng.append('%s を変えていますが、動かす試験（.github/tests/test_%s_*.py）がありません。なぎさが試験を書いてから申請してください' % (f, stem))
    return ng

def machine():
    ng = machine_ng() + need_tests() + run_tests()
    if ng: fail(ng, '機械の点検')
    show_reason('機械の点検', [])
    ts = RAN
    print('OK：機械の点検はすべて通りました（版番号・戻るボタン・同じ中身のファイル・文法・この申請で変えた画面に関わる試験 %d本：%s）' % (len(ts), '、'.join(ts) or 'なし'))
    if RETRIED:
        print('（1回目に落ちて、もう一度流して通った試験：%s）' % '、'.join(RETRIED))

def section(body_nc, name):
    """申請の本文から、見出しに name を含む欄の中身を取り出す（無ければ None）"""
    mm = re.search(r'##[^\n]*' + name + r'[^\n]*\n(.*?)(?=\n##|\Z)', body_nc, re.S)
    return mm.group(1) if mm else None

def judge_body(body, screens):
    """申請の本文を読んで、止める理由（ng）と確認待ち（waiting）を返す。
    2026-11-02 改め（宏史さんの判断「試し版は本当に必要なの？」）：Merge前に人が実機で試す欄（公開前に試すこと・実機で試すこと）と試し版はやめた。
    画面を動かして確かめるのは機械の点検（動かす試験と画面の写し）が受け持つ。公開後の欄と毎朝の知らせもやめた"""
    ng, waiting = [], []
    body_nc = re.sub(r'<!--.*?-->', '', body, flags=re.S)
    if re.search(r'^\s*- \[ \]', body_nc, re.M):
        waiting.append('宏史さんの確認の印に、まだ付いていないものがあります')
    if len(re.findall(r'^\s*- \[[xX]\]', body_nc, re.M)) < 3:
        waiting.append('宏史さんの確認の印が3つそろっていません')
    for sec in ('何を直したか', 'どの画面のどこが変わるか', '何を確かめたか', '確かめていないこと', '画面の写し'):
        t = section(body_nc, sec)
        if t is None or not t.strip():
            ng.append('なぎさの欄「%s」が空です' % sec)
    # 2026-11-02：画面の写しは、なぎさが実際に動かして撮ったもの（写し専用の枝 sekisho-shots に置いた画像）か、「無し」とその理由
    t = section(body_nc, '画面の写し')
    if t and t.strip() and 'sekisho-shots/' not in t and not t.strip().startswith('無し'):
        ng.append('「画面の写し」に、動かして撮った写し（sekisho-shots の画像）がありません。画面を変えない申請なら「無し」とその理由を書いてください')
    return ng, waiting

def approval():
    body = os.environ.get('PR_BODY', '') or ''
    # 2026-12-04：印を続けて付けると点検が印の数だけ走り、途中の本文（印がそろっていない控え）で判定した結果が最後に残って
    # マージできなかった（申請278）。届いた控えではなく、判定のときにGitHubから最新の本文を読み直す
    n = os.environ.get('PR_NUMBER')
    if n:
        pr = gh('GET', '/pulls/%s' % n)
        if pr and isinstance(pr.get('body'), str):
            body = pr.get('body') or ''
    actor = os.environ.get('ACTOR', '')
    owner = os.environ.get('OWNER', '')
    ng, waiting = judge_body(body, changed_screens())   # waiting＝確認待ち。止まったのではないので知らせない
    if owner and actor and actor.lower() != owner.lower():
        ng.append('この点検を最後に動かしたのが宏史さん（%s）ではなく「%s」です。宏史さんが「三」の印を1つ外して付け直すと、もう一度点検されます' % (owner, actor))
    if ng: fail(ng + waiting, '宏史さんの確認')
    if waiting: fail(waiting, '宏史さんの確認', notify=False)
    # 三が通っても、二（機械の点検）が通っていなければ通さない（知らせは機械の点検の側で出るので、ここでは出さない）
    mng = machine_ng() + need_tests()
    if mng: fail(['機械の点検が通っていません：' + mng[0]], '宏史さんの確認', notify=False)
    show_reason('宏史さんの確認', [])
    print('OK：宏史さんの確認がそろいました')

if __name__ == '__main__':
    label = {'machine': '機械の点検', 'approval': '宏史さんの確認'}.get(sys.argv[1], sys.argv[1])
    try:
        {'machine': machine, 'approval': approval}[sys.argv[1]]()
    except SystemExit:
        raise
    except Exception as e:
        # 点検そのものが最後まで動かなかったとき（「出来なかったとき」）も知らせる
        msg = '点検そのものが最後まで動きませんでした（%s: %s）' % (type(e).__name__, e)
        print('NG：' + msg)
        show_reason(label, [msg])
        notify_fail(label, [msg])
        sys.exit(1)
