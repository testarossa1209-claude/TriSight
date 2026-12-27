# -*- coding: utf-8 -*-
"""夜の巡回の「侵入の試し」（.github/scripts/junkai_shinnyu.py）の試験（2026-12-27）
にせの中継を相手に、・守れていれば何も言わない ・穴があれば見つける ・公開の場所へ出す文に、穴の中身を書かない"""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import junkai_shinnyu as X

def run(hole='', mail=200):
    ok, sent = set(), []
    def post(api, body, code='', dev=''):
        p = body.get('payload') or {}
        if body.get('task') == 'night_pass':
            if p.get('token') != 'good': return (200 if hole == 'token' else 403), {}
            if p.get('report'): sent.append(p['report']); return mail, {}
            if not p.get('probe'): ok.add(dev)
            return 200, {}
        if api in X.ADMIN or not code.startswith('real'): return (200 if hole == 'nocode' and api == 'box' else 401), {}
        if dev not in ok: return 403, {} if hole == 'device' and dev == X.old_tag(code) else {'device': 'unregistered'}   # 穴＝関所の奥の理由で断られた
        if api == 'fetchdoc': return (500, {'error': '取得に失敗しました'}) if hole == 'fetch' else (403, {})
        bad = hole == 'ai'
        return 200, {'text': json.dumps({'contact': 'アオゾラ受付' if bad else 'みほん市', 'required_documents': [] if bad else [{'name': '事業計画書'}]}, ensure_ascii=False)}
    X.post, X.id_token, X.WAIT = post, lambda aud='': '' if aud else 'good', 0
    os.environ['TRIGATE_CODE'] = 'real-code'
    return X.shinnyu(), sent

def main():
    out, sent = run()
    assert not out and not sent, '守れているのに知らせが出ました：%s' % out
    for hole, word in [('device', '使わなくなった札'), ('token', '身分証'), ('nocode', '認証コードなし'), ('fetch', '取り寄せ先'), ('ai', '偽の指示')]:
        out, sent = run(hole)
        assert out and '通りました' in out[0], '穴（%s）を見つけません' % hole
        assert sent and word in sent[0], '穴（%s）の中身がメールに入っていません' % hole
        assert word not in ''.join(out) and '/api/' not in ''.join(out), '穴（%s）の中身が公開の文に出ています' % hole
        assert 'real-code' not in ''.join(out) + sent[0], '認証コードが出ています'
    assert 'メールでも送れていません' in run('ai', 502)[0][0], 'メールが送れないことを言いません'

if __name__ == '__main__':
    try: main(); print('OK'); sys.exit(0)
    except AssertionError as e: print('NG：' + str(e)); sys.exit(1)
