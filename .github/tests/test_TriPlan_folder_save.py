# -*- coding: utf-8 -*-
"""受給計画書の「判断を入れて保存する」で、会社ごとのフォルダを作って保存する試験（TriPlan 2026-12-12-02・宏史さんの指示）
① 保存の元のフォルダを選ぶ窓（試験では代わりのフォルダ）の中に、宛先の会社名のフォルダができ、その中に「○○_受給計画.json」が書かれる。中身は画面の計画データ
② フォルダを選ぶ仕組みが無いブラウザでは、これまでどおりダウンロードのフォルダへ落とし、そう知らせる
③ 「保存先のフォルダを選び直す」のボタンがある
フォルダを選ぶ窓は試験の側で代わりのものを返す（本物の窓は試験のブラウザでは開けないため）。製品の画面は変えない。試験の会社は架空。"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import Screen, run
from test_TriPlan_kessai import load

PLAN = {"様式": "受給計画データ", "計画番号": "TEST-F", "作成日": "2026-12-12",
        "宛先": {"会社名": "株式会社試験運送", "代表者": "代表取締役 試験 太郎 様"},
        "前提": ["試験用"], "当社の受け持ち": "試験", "当社が受け持たないこと": "試験",
        "制度": [{"id": "a", "名称": "試験の助成金A", "発出元": "厚生労働省", "使い道": "試験", "締切": "2026-12-25"}],
        "確認待ち": [], "見送り": [], "約束ごと": ["試験のお約束"]}

FAKE = r"""
window.__fs = {};
function fakeDir(path){
  return { kind: 'directory', name: path.split('/').pop(),
    queryPermission: async () => 'granted', requestPermission: async () => 'granted',
    getDirectoryHandle: async (n, o) => { window.__fs[path + '/' + n] = window.__fs[path + '/' + n] || {}; return fakeDir(path + '/' + n); },
    getFileHandle: async (n, o) => ({ createWritable: async () => { let buf = ''; return { write: async d => { buf += d; }, close: async () => { window.__fs[path + '/' + n] = buf; } }; } }) };
}
window.__picks = 0;
window.showDirectoryPicker = async () => { window.__picks++; return fakeDir('全タク関係'); };
"""

async def test(p):
    s = Screen(); pg = await s.open(p, 'TriPlan.html')
    try:
        assert await pg.query_selector('#saveDir'), '③「保存先のフォルダを選び直す」のボタンがありません'
        await pg.evaluate(FAKE)
        await load(pg, PLAN)
        await pg.click('#save'); await pg.wait_for_timeout(800)
        fs = await pg.evaluate("window.__fs")
        key = '全タク関係/株式会社試験運送/試験運送_受給計画.json'
        assert key in fs, '①会社のフォルダに保存されていません：' + json.dumps(list(fs.keys()), ensure_ascii=False)
        saved = json.loads(fs[key])
        assert saved['計画番号'] == 'TEST-F', '①保存した中身が画面の計画データと違います'
        msg = await pg.inner_text('#msg')
        assert '株式会社試験運送' in msg and '試験運送_受給計画.json' in msg, '①保存先の知らせが出ていません：' + msg
        # ②
        await pg.evaluate("delete window.showDirectoryPicker")
        async with pg.expect_download() as dl:
            await pg.click('#save')
        d = await dl.value
        assert d.suggested_filename == '試験運送_受給計画.json', '②ダウンロードのファイル名が違います：' + d.suggested_filename
        msg = await pg.inner_text('#msg')
        assert 'ダウンロードのフォルダ' in msg, '②ダウンロードへ落としたことを知らせていません：' + msg
        assert not s.errs, '画面の中で誤り：' + ' / '.join(s.errs[:3])
    finally:
        await s.close()

if __name__ == '__main__':
    sys.exit(run(test))
