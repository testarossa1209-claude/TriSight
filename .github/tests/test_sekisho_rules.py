# -*- coding: utf-8 -*-
"""関所の決まりの試験（2026-11-02）
・Merge前に人が実機で試す欄はやめた：その欄が無くても、結果が空でも止まらない
・なぎさの欄が空なら止まる／写しが無ければ止まる／印が3つそろわなければ確認待ち
・2026-12-14 改め：流す試験は、その申請で足した・直した試験だけ（画面だけの変更・共通の部品・点検の仕組みを変えたとき・変えたファイルが分からないときは流さない）"""
import sys, os
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, '..', 'scripts'))
import sekisho_check as K

OK3 = '\n## 三　宏史さんの確認\n- [x] 変わる画面を開いて見た\n- [x] 「確かめていないこと」を読んだ\n- [x] 今、本番に出してよい時期だ\n'
BASE = ('## 一　何を直したか\nあ\n## 一　どの画面のどこが変わるか\nい\n## 一　何を確かめたか\nう\n## 一　確かめていないこと\n無し（理由）\n'
        '## 一　画面の写し\n![a](https://raw.githubusercontent.com/x/y/sekisho-shots/a.png)\n')

def main():
    ng, wt = K.judge_body(BASE + '## 一　公開後に試すこと\n・iPadに届くか（島さん）結果：\n' + OK3, ['TriTime.html'])
    assert not ng and not wt, '公開後だけ空の申請が止まっています：%s %s' % (ng, wt)
    ng, wt = K.judge_body(BASE + '## 一　実機で試すこと\n・iPadで試す（島さん）結果：\n' + OK3, ['TriTime.html'])
    assert not ng and not wt, '古い「実機で試すこと」の空欄で止まっています：%s %s' % (ng, wt)
    ng, wt = K.judge_body(BASE.replace('う\n', '\n') + OK3, [])
    assert any('何を確かめたか' in n for n in ng), 'なぎさの欄が空なのに止まりません'
    ng, wt = K.judge_body(BASE.replace('![a](https://raw.githubusercontent.com/x/y/sekisho-shots/a.png)', '写しです') + OK3, [])
    assert any('画面の写し' in n for n in ng), '写しが無いのに止まりません'
    ng, wt = K.judge_body(BASE + OK3.replace('- [x] 今', '- [ ] 今'), [])
    assert any('印' in w for w in wt), '印がそろっていないのに確認待ちになりません'
    # 2026-12-14 改め：流す試験を選ぶ（宏史さん「やらなくてもいい試験をわざわざ遠回りしてやるな」）
    FS = ['/t/test_TriGate_a.py', '/t/test_TriTalk_autoopen.py', '/t/test_TriTalk_echo.py', '/t/test_TriTime_b.py']
    SRC = {'/t/test_TriGate_a.py': "s.open(p, 'TriGate.html')",
           '/t/test_TriTalk_autoopen.py': "await pg.route('**/TriGate.html*', gate)\nawait pg.goto('/TriTalk.html')",
           '/t/test_TriTalk_echo.py': "await pg.goto('/TriGate.html')", '/t/test_TriTime_b.py': "s.open(p, 'TriTime.html')"}
    pick = lambda ch: [os.path.basename(f) for f in K.pick_tests(ch, FS, SRC.get)]
    assert pick(['TriGate.html', 'version.json']) == [], '画面だけを変えた申請で試験を流しています：%s' % pick(['TriGate.html', 'version.json'])
    assert pick(['TriVoiceEngine.js']) == [], '共通の部品を変えた申請で試験を流しています'
    assert pick(['.github/scripts/sekisho_check.py']) == [], '点検の仕組みを変えた申請で試験を流しています'
    assert pick(None) == [], '変えたファイルが分からないのに試験を流しています'
    assert pick([]) == [], '変えたファイルが無いのに試験を流しています'
    assert pick(['TriTime.html', '.github/tests/test_TriTime_b.py']) == ['test_TriTime_b.py'], '足した・直した試験だけを流していません：%s' % pick(['TriTime.html', '.github/tests/test_TriTime_b.py'])
    # 2026-12-22：印を続けて押しても、いまの本文で判定する（読めないときだけ起動時の写し）
    os.environ['PR_NUMBER'] = '1'; os.environ['PR_BODY'] = 'ふるい'; keep = K.gh
    K.gh = lambda m, p, d=None: {'body': 'いま'}
    assert K.now_body() == 'いま', '起動したときの古い本文で判定しています'
    K.gh = lambda m, p, d=None: None
    assert K.now_body() == 'ふるい', '本文を読めないときに写しを使っていません'
    K.gh = keep
    y = open(os.path.join(HERE, '..', 'workflows', 'sekisho_kakunin.yml'), encoding='utf-8').read()
    assert 'cancel-in-progress: true' in y and 'kakunin-${{ github.event.pull_request.number }}' in y, '古い確認の点検が止まる決まりがありません'
    print('OK')
    return 0

if __name__ == '__main__':
    try:
        sys.exit(main())
    except AssertionError as e:
        print('NG：' + str(e)); sys.exit(1)
