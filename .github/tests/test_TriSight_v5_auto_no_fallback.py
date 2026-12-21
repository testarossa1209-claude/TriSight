# -*- coding: utf-8 -*-
"""AI連携オプション 2026-12-20-01 の試験（新しいモデルが失敗したとき、前のモデルへ黙って切り替えない）
中身は test_TriSight_v5_no_fallback.py と同じ（本体と同じ作りのため、画面だけを替えて流す）"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run
from test_TriSight_v5_no_fallback import check

async def test(p):
    await check(p, 'TriSight_v5_auto.html')

if __name__ == '__main__':
    sys.exit(run(test))
