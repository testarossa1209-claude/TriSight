# -*- coding: utf-8 -*-
"""会社都合の離職の期限表示と、国交省の制度の対象事業者の照合の試験（TriGate 2026-12-13-01・TriSheet 2026-12-13-01・宏史さんの指示）
① 離職日2026-09-30なら、転換日・雇入れ日・計画届の提出日を2027-04-02以降にしないと申請できないと出す（支給要領：起点の前日から起算して6か月前の日から）
② 止まらない制度（賃金規定等改定コース）には何も出さない
③ 期限を過ぎた離職日は読まない（基本情報シートも書き出し・読み込みで外す）
④ 基本情報に会社都合の離職の有無が無いときは、入れるよう知らせる。「なし」のときは何も出さない
⑤ 対象事業者に会社の事業が当たらない制度だけに「事業外の可能性」を付ける。事業が空のときは付けない
画面の関数を切り出して node で動かす。試験の会社は架空。"""
import re, subprocess, sys, os, json, tempfile
ROOT = os.path.join(os.path.dirname(__file__), '..', '..')

def run_js(js):
    f = tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8'); f.write(js); f.close()
    r = subprocess.run(['node', f.name], capture_output=True, text=True); os.unlink(f.name)
    assert r.returncode == 0, r.stderr[:600]
    return r.stdout

def main():
    g = open(os.path.join(ROOT, 'TriGate.html'), encoding='utf-8').read()
    h = g[g.index('    const TS_KAISHA_KITEN'):g.index('    window.tsKaishaNote = tsKaishaNote;')] \
        + g[g.index('    const TS_TAISHO_WORDS'):g.index('    window.tsTaishoMiss = tsTaishoMiss;')]
    js = "var company=null;\n" + h + r"""
const out={};
const RealDate=Date; global.Date=class extends RealDate{constructor(...a){ if(a.length) super(...a); else super(2026,11,13); }};
company={'会社':{'除外条件宣言':{'会社都合の離職日':['2026-09-30','2026-03-01']}},'事業':{'事業内容':['タクシー事業','トラックによる貨物の運送']}};
out.seishain=tsKaishaNote('mhlw-r8-cu-seishain'); out.tokutei=tsKaishaNote('x','雇入れ日'); out.jinzai=tsKaishaNote('mhlw-r8-jinzai-ikusei'); out.chingin=tsKaishaNote('mhlw-r8-cu-chingin');
company['会社']['除外条件宣言']={}; out.unknown=tsKaishaNote('mhlw-r8-cu-seishain');
company['会社']['除外条件宣言']={'会社都合の離職なし':true}; out.nashi=tsKaishaNote('mhlw-r8-cu-seishain');
out.gw=tsTaishoMiss({ts_taisho:['乗合バス','タクシー']}); out.tour=tsTaishoMiss({ts_taisho:['公共ライドシェア','日本版ライドシェア']});
out.jido=tsTaishoMiss({ts_taisho:['地方公共団体']}); out.asv=tsTaishoMiss({ts_taisho:['トラック']}); out.none=tsTaishoMiss({});
company['事業']={}; out.empty=tsTaishoMiss({ts_taisho:['地方公共団体']});
console.log(JSON.stringify(out));
"""
    o = json.loads(run_js(js))
    assert '2026年9月30日' in o['seishain'] and '転換日を2027年4月2日以降' in o['seishain'], o['seishain']
    assert '2026年3月1日' not in o['seishain'], '③期限を過ぎた離職日を読んでいます：' + o['seishain']
    assert '雇入れ日を2027年4月2日以降' in o['tokutei'], o['tokutei']
    assert '職業訓練実施計画届の提出日を2027年4月2日以降' in o['jinzai'] and '支給申請までの間' in o['jinzai'], o['jinzai']
    assert o['chingin'] == '', '②止まらない制度に表示が出ています'
    assert '会社都合の離職の日' in o['unknown'], '④記載が無いことを知らせていません'
    assert o['nashi'] == '', '④「なし」なのに表示が出ています'
    assert o['gw'] == '' and o['asv'] == '' and o['none'] == '' and o['empty'] == '', '⑤当たる制度・事業が空のときに印が付いています：' + json.dumps(o, ensure_ascii=False)
    assert o['tour'].startswith('事業外の可能性') and o['jido'].startswith('事業外の可能性') and '地方公共団体' in o['jido'], '⑤当たらない制度に印が付いていません'
    # 基本情報シート側の期限の計算も同じ答え
    t = open(os.path.join(ROOT, 'TriSheet.html'), encoding='utf-8').read()
    hs = t[t.index('function ksYmd'):t.index('const CARD=[')]
    o2 = json.loads(run_js(hs + "console.log(JSON.stringify({a:ksAlive(['2026-09-30','2026-03-01','なし'],new Date(2026,11,13)),e:ksYmd(ksEarliest(ksParse('2026-09-30')))}));"))
    assert o2['a'] == ['2026-09-30'] and o2['e'] == '2027-04-02', '③基本情報シートの期限の計算が違います：' + json.dumps(o2)
    assert "T('会社都合の離職の日'" in t and "decl['会社都合の離職日']" in t, '基本情報シートに会社都合の離職の欄・書き出しがありません'
    print('OK')

if __name__ == '__main__':
    try:
        main(); sys.exit(0)
    except AssertionError as e:
        print('NG', e); sys.exit(1)
