# -*- coding: utf-8 -*-
"""トライゲイトの作業ごとの所要日数の見積りと、締切から逆算した予定の試験（2026-12-15-07・宏史さんの決定 2026-12-15 19:40〜19:43）
宏史さんがラップトップで試した流れ（久富交通株式会社〔実演用ダミー〕で、発掘→詳細の「この補助金を取る」→公募要領の読み取り→予定表）を、
次の4つの状態で流す（日付は今日から作る。今日が 2026-12-15 のとき (a) は公募要領の実物の日付と同じになる）：
  (a) 締切を過ぎた公募（前年度）：参加申込締切が今日の207日前（2026-05-22）、交付申請受付締切はその7日後
  (b) 参加申込締切まで残り60日（交付申請受付締切まで67日）
  (c) 参加申込締切まで残り10日（交付申請受付締切まで17日）
  (d) 参加申込締切まで残り3日（交付申請受付締切まで10日）
確かめること：
・読み取りの後、中継の nissu（作業ごとの所要日数の見積り）が呼ばれ、カードの工程（tt_steps）が締切から逆算した段に置き換わる
  （段ごとに1つ。必要書類は要るものだけの「必要書類をそろえる（10点）」、要否を確かめるものは「要否を確かめる書類（14点）」。書類1点ずつの工程は作らない）
・あずさの助言（伴走の帯の文字）：(a)「来期に向けて、標準の日数で準備の予定を組みました」(b)「今期に間に合う見込みです」
  (c)「急げば間に合う見込みです。決め手は『…』を〇月〇日までに済ませることです」(d)「申請書の提出まで最短で11日かかります。…頑張らなければ取れない日程です。当社はサポートを続けます」。
  どれも「日数はAIの見込みです」を添える。決めつけの言い方（お勧めします等）を使わない
・(c)(d) は今日より前になる段を今日から最短の日数で詰め、札に（最短で組んでいます）が付く。(a) は全部見込み。どの状態も、申請前の段は今日より前に置かない
・交付決定より後の段：日付のある事業完了実績報告だけ日付が付き、日付の無い段（交付決定・補助金請求書の提出など）は日付が空（予定表に載らない）。
  申請前の段より前の日に、交付決定より後の段を置かない
・書類の絞り込み：タクシーの会社なので、貸切バス事業者安全性評価認定証・バスターミナルの許可証・自家用有償旅客運送者登録証などは「要らない」に入り、予定表に出ない
・獲得スケジュールに助言・日数の内訳と根拠・書類の仕分けが出る。予定表（TriTimeCal.html）の箇条書きに助言と交付決定より後の流れが出る
・見積りが届かないとき（古い中継が「未知のtask」を返す）は、これまでの組み方のまま、届かなかった理由が伴走の帯の下の行に出る
・（2026-12-15・なぎさの点検の4点）①締切が2つある公募は、予定表の【締切】の札を締切の種類の名前で2枚（参加申込（アカウント登録）締切・交付申請受付締切）出し、
  箇条書き・獲得スケジュールも締切の種類ごとに並べる ②作業の日（御社・当社とも）は土日・祝日・年末年始（12/29〜1/3）に置かない（前の平日へ。今日より前なら今日）
  ③決め手の文は「決め手は『〇〇』を〇月〇日までに済ませることです」 ④予定表のカレンダーの札の制度名は短く（先頭から15字＋…）、全文は箇条書きに出す
・画面の中で誤りが出ない
写し：SHOTS があれば SHOTS/a〜d/ に ①伴走の帯 ②獲得スケジュール ③予定表の箇条書き ④予定のある月すべて（1か月ずつ）を置く。
公募要領は実物（令和8年度 交通ＤＸ・ＧＸ等 公募要領 第1.3版）から作った読み取り結果と見積りの答え（中継は page.route で答える）。会社は実演用ダミー。"""
import sys, os, json, base64, datetime, asyncio
sys.path.insert(0, os.path.dirname(__file__))
from tt_helper import run, SHOTS
from test_TriTimeCal_kyotsu import serve, page, CORS
from test_TriGate_mikomi import make_pdf, open_gate, put_row, detail, DETAILS

TODAY = datetime.date.today()
def ymd(d): return d.strftime('%Y-%m-%d')
def md(d): return '%d月%d日' % (d.month, d.day)
def jd(d): return '%d年%d月%d日' % (d.year, d.month, d.day)
def rw(d): return '令和%d年%d月%d日' % (d.year - 2018, d.month, d.day)
def plus1(d):
    try: return d.replace(year=d.year + 1)
    except ValueError: return d.replace(year=d.year + 1, day=28)
def add(d, n): return d + datetime.timedelta(days=n)

CO = '久富交通株式会社（実演用ダミー）'
# 企業基礎情報（実演用ダミーの見本と同じ中身。業種＝法人タクシー・神奈川県相模原市・従業員50名・今後1年でUDタクシー車両3台）
COMPANY = {"様式版": "2.3", "会社": {"名称": CO, "法人名_正式名称": "久富交通株式会社", "法人形態": "株式会社", "法人種別": "民間企業（中小企業者）",
           "代表者_役職": "代表取締役", "代表者_氏名": "見本 太郎", "本店所在地_都道府県": "神奈川県", "本店所在地_市区町村": "相模原市",
           "本店所在地_番地以下": "中央区見本町1-2-3", "決算期": "3月", "資本金": 10000000, "従業員数_合計": 50, "従業員数_正社員": 40, "従業員数_非常勤": 10},
           "事業": {"業種_大分類": "運輸業、郵便業", "業種_該当するもの": ["運輸業、郵便業", "道路旅客運送業", "一般乗用旅客自動車運送事業（タクシー）"],
                    "事業目的_主要事業": "一般乗用旅客自動車運送事業（法人タクシー）", "事業内容": ["法人タクシー"], "取り扱う設備_技術": ["タクシー車両"], "サービス提供エリア": ["相模原市"]},
           "ゲート判定文脈": {"今後1年で予定している投資や取組": ["UDタクシー車両の導入（3台）"]},
           "今後の計画": "国土交通省のUDタクシー補助金でUDタクシー車両を導入したい。あわせて取れる補助金・助成金は幅広く活用したい",
           "備考": "実演用のダミー（実在しない会社）"}
TITLE = '令和8年度 交通ＤＸ・ＧＸによる経営改善支援事業等（バリアフリー化設備等整備事業）'
L_START, L_ENTRY, L_FIN, L_REP = '交付申請受付開始', '参加申込（アカウント登録）締切', '交付申請受付締切', '事業完了実績報告の期限'

# 公募要領（第1.3版）の提出書類の表 A)〜D) の全34件。名前と備考は表のとおり（p.16〜19）
DOCS = [
 ('A1 通帳の写し、またはネットバンキングのコピー', '', 'p.16 A表1'),
 ('A2 旅客自動車運送事業又はレンタカー事業を営んでいることを証する書面（旅客自動車運送事業許可証の写し等）', '交付申請者が旅客自動車運送事業者又はこれに車両を貸与する者、レンタカー事業者の場合', 'p.16 A表2'),
 ('A3 貸切バス事業者安全性評価認定証の写し', '交付申請者が一般貸切旅客自動車運送事業者又はこれに車両を貸与する者の場合', 'p.16 A表3'),
 ('A4 自家用有償旅客運送を行っていることを証する書面（自家用有償旅客運送者登録証の写し等）', '交付申請者が自家用有償旅客運送者の場合', 'p.16 A表4'),
 ('A5 自家用車活用事業許可証の写し', '交付申請者が自家用車活用事業の許可を受けた一般乗用旅客自動車運送事業者の場合', 'p.16 A表5'),
 ('A6 自動車ターミナル法に基づくバスターミナル事業の許可証等の写し', '交付申請者がバスターミナル事業者の場合', 'p.16 A表6'),
 ('A7 旅客自動車運送事業者を構成員に含むことを証する資料（団体のメンバーリスト等）', '団体が交付申請者となる場合', 'p.16 A表7'),
 ('A8 補助対象事業にかかる2者以上の見積書', '原則2者以上。ただしB4及びB5は1者のみの見積書及び業者選定理由書を提出', 'p.16 A表8'),
 ('A9 業者選定理由書【様式BもしくはC】', '1者しか見積書を取得できない場合', 'p.17 A表9'),
 ('A10 補助対象事業にかかるリース見積書', '交付申請者が旅客自動車運送事業者に車両を貸与する者で交付決定後に着手する事業を行う場合', 'p.17 A表10'),
 ('A11 補助対象事業にかかるリース契約書', '交付申請者が旅客自動車運送事業者に車両を貸与する者で交付決定前着手が認められる事業を行う場合', 'p.17 A表11'),
 ('A12 補助対象事業にかかる注文書または契約書', '交付決定前着手が認められる事業を交付決定前に着手した場合', 'p.17 A表12'),
 ('A13 利益排除が必要な場合の追加提出資料', '自社・関連会社等からの調達がある場合のみ提出', 'p.17 A表13'),
 ('A14 消費税の仕入れ税額控除を行うことができない旨の理由書【様式A】', '消費税の仕入れ税額控除を行うことができない事業者の場合', 'p.17 A表14'),
 ('B1 暴力団排除に関する誓約【別表7】', '', 'p.17 B表1'),
 ('B2 利益排除に関する誓約【別表8】', '関係会社等から調達を行う場合', 'p.17 B表2'),
 ('B3 重複申請に関する誓約【別表9】', '', 'p.17 B表3'),
 ('B4 単純更新に関する誓約【別表10】', '', 'p.17 B表4'),
 ('C1 事業概況報告書及び一般旅客自動車運送事業損益明細表の写し（令和6年度及び令和5年度）又は要素別原価報告書', 'B4・B5等を実施する事業者で、営業利益又は経常利益が生じていない場合', 'p.17〜18 C表1'),
 ('C2 運転者職場環境良好度認証制度認定証の写し', 'バリアフリー化設備等整備事業（B4及びB5に限る）等を実施する場合', 'p.18 C表2'),
 ('C3 生活交通確保維持改善計画又は生活交通改善事業計画', 'バリアフリー化設備等整備事業を実施する場合', 'p.18 C表3'),
 ('C4 ユニバーサルドライバー研修の受講者数調べ【様式D】', 'バリアフリー化設備等整備事業（B4及びB5に限る）を実施する場合', 'p.18 C表4'),
 ('C5 補助金交付に必要な研修受講人数分のユニバーサルドライバー研修受講修了証', 'バリアフリー化設備等整備事業（B4及びB5に限る）を実施する場合', 'p.18 C表5'),
 ('C6 通達「ユニバーサルデザインタクシーによる運送の適切な実施について」に基づく研修（実車を用いた研修）の実施状況【様式E】', 'バリアフリー化設備等整備事業（B4及びB5に限る）を実施する場合', 'p.18 C表6'),
 ('C7 システム構築、実施する事業、研修等の概要がわかる資料', '交付申請の手引き別表にて指定する事業を申請する場合', 'p.18 C表7'),
 ('D1 賃上げの実施に関する計画【別表11】', 'B4及びB5等を実施する事業者で、賃上げの実施を計画する場合', 'p.18 D表1'),
 ('D2 運転者職場環境良好度認証制度認定証に関する誓約【別表12】', '認定証の写しを提出できない場合', 'p.18〜19 D表2'),
 ('D3 現在受けているよりも上位の運転者職場環境良好度認証の取得に関する誓約【別表13】', '旅客自動車運送事業者の人材確保事業を実施する事業者で上位の認証を狙う場合', 'p.19 D表3'),
 ('D4 厚生労働省の人材開発支援助成金及び教育訓練給付制度の受給要件に関する誓約【別表14】', '旅客自動車運送事業者の人材確保事業の場合（H1及びH2に限る）', 'p.19 D表4'),
 ('D5 第二種運転免許取得者の雇用に関する誓約【別表15】', '旅客自動車運送事業者の人材確保事業の場合（H1及びH2に限る）', 'p.19 D表5'),
 ('D6 生活交通確保維持改善計画又は生活交通改善事業計画の策定に関する誓約【別表16】', '計画を提出できない場合', 'p.19 D表6'),
 ('D7 ユニバーサルドライバー研修を受講済の運転者の配置に関する誓約【別表17】', '交付申請日において配置の要件を充足していない場合', 'p.19 D表7'),
 ('D8 「ユニバーサルデザインタクシーによる運送の適切な実施について」に基づく研修（実車を用いた研修）に関する誓約【別表18】', '交付申請日において研修の要件を充足していない場合', 'p.19 D表8'),
 ('D9 交通サービス利便向上促進事業「I9 ジャンボタクシー」にて導入する車両に関する誓約【別表19】', '交通サービス利便向上促進事業（I9に限る）を実施する場合', 'p.19 D表9'),
]
assert len(DOCS) == 34
NAME = {d[0].split(' ', 1)[0]: d[0].split(' ', 1)[1] for d in DOCS}
NEED = ['A1', 'A2', 'A8', 'A9', 'B1', 'B3', 'B4', 'C4', 'C5', 'C6']
NOT = {'A3': '一般貸切旅客自動車運送事業者（又はこれに車両を貸与する者）の場合のみ。企業情報の業種は一般乗用（法人タクシー）',
       'A4': '自家用有償旅客運送者の場合のみ。企業情報の業種は一般乗用（法人タクシー）',
       'A6': 'バスターミナル事業者の場合のみ。企業情報の事業にバスターミナルは無い',
       'A7': '団体が交付申請者となる場合のみ。御社は単独の法人',
       'A10': '車両を貸与する者の場合のみ。御社はタクシー事業者として自ら車両を導入する計画',
       'A11': '車両を貸与する者の場合のみ。御社はタクシー事業者として自ら車両を導入する計画',
       'D3': '人材確保事業を実施する場合のみ。御社の計画はUDタクシー車両の導入（バリアフリー化設備等整備事業）',
       'D4': '人材確保事業（H1・H2）の場合のみ。御社の計画はUDタクシー車両の導入',
       'D5': '人材確保事業（H1・H2）の場合のみ。御社の計画はUDタクシー車両の導入',
       'D9': '交通サービス利便向上促進事業（I9）の場合のみ。御社の計画はUDタクシー車両の導入'}
CHECK = [k for k in NAME if k not in NEED and k not in NOT]
assert len(NEED) == 10 and len(NOT) == 10 and len(CHECK) == 14

def dates(state):
    """参加申込締切（DL）・交付申請受付締切（FIN）・受付開始（ST）・実績報告の期限（REP）。実物の間隔（4/27→5/22→5/29→翌2/26）のまま今日からずらす"""
    dl = add(TODAY, {'a': -207, 'b': 60, 'c': 10, 'd': 3, 'e': 0, 'f': 7, 'g': 8}[state])
    return {'DL': dl, 'FIN': add(dl, 7), 'ST': add(dl, -25), 'REP': add(dl, 280), 'PLG': add(dl, 132)}   # PLG＝認証の誓約の期限（令和8年10月1日）

def read_of(state):
    D = dates(state)
    return {"program_name": '令和８年度 交通ＤＸ・ＧＸによる経営改善支援事業、旅客自動車運送事業における人材確保支援事業、バリアフリー化設備等整備事業、交通サービス利便向上促進事業、地方ゲートウェイの刷新事業及び観光二次交通の高度化事業',
            "issuer": "国土交通省（交通ＤＸ・ＧＸによる経営改善支援事業等 事務局）", "summary": "旅客自動車運送事業者等のバリアフリー化設備等の整備、DX・GX、人材確保等の経費を補助する",
            "contact": "交通ＤＸ・ＧＸによる経営改善支援事業等 事務局 0570-200-835",
            "deadlines": [{"label": L_START, "date_text": rw(D['ST']) + ' 14:00', "date_iso": ymd(D['ST']), "type": "その他", "is_absolute": False},
                          {"label": L_ENTRY, "date_text": rw(D['DL']) + ' 15:00', "date_iso": ymd(D['DL']), "type": "必着", "is_absolute": True},
                          {"label": L_FIN, "date_text": rw(D['FIN']) + ' 15:00', "date_iso": ymd(D['FIN']), "type": "必着", "is_absolute": True},
                          {"label": L_REP, "date_text": '補助事業が完了した日から起算して10日後または' + rw(D['REP']) + ' 15時のいずれか早い日', "date_iso": ymd(D['REP']), "type": "必着", "is_absolute": True}],
            "reverse_tasks": [{"due_text": rw(add(D['DL'], -157)) + '以降（バリアフリー化設備等整備事業の補助事業の着手可能日）', "action": "交付決定通知書を受領し、補助事業を実施する（契約・発注・納品・支払い等）", "must_verify": False, "basis": "p.4"},
                              {"due_text": rw(D['DL']) + 'まで', "action": "特設Webサイトから参加申込（アカウント登録）を行う", "must_verify": False, "basis": "p.1・p.15"},
                              {"due_text": rw(D['FIN']) + 'まで', "action": "交付申請フォームから交付申請を行う", "must_verify": False, "basis": "p.1・p.15"},
                              {"due_text": "交付決定の後", "action": "補助事業を実施する（契約・納品・発注先への支払い等）", "must_verify": False, "basis": "p.1〜2"},
                              {"due_text": rw(D['REP']) + 'まで', "action": "実績報告フォームから事業完了実績報告を行う", "must_verify": False, "basis": "p.21"},
                              {"due_text": "補助額の確定の通知を受け取った後", "action": "補助金請求書を提出する", "must_verify": False, "basis": "p.2"}],
            "required_documents": [{"name": n, "note": note, "must_verify": bool(note), "basis": b} for n, note, b in [(d[0].split(' ', 1)[1], d[1], d[2]) for d in DOCS]],
            "verify_items": [], "to_parent": {"is_for_parent": False}}

def nissu_of(state):
    D = dates(state)
    return {"stages": [
        # 2026-12-15-13：名義の手続き（参加申込・提出・認証の取得）を、AIがわざと「当社」で返す（画面が御社に直すことを確かめる）
        {"name": "参加申込（アカウント登録）", "who": "当社", "kind": "entry", "std_days": 2, "min_days": 1, "deadline_label": L_ENTRY,
         "why_days": "特設Webサイトでの登録と、事務局からの案内メールを受け取るまで", "basis": "p.1 本事業の流れ１・p.15 (2)交付申請方法"},
        {"name": "UDタクシー車両の見積書（1者）と業者選定理由書をそろえる", "who": "御社", "kind": "collect", "std_days": 10, "min_days": 5, "deadline_label": L_FIN,
         "why_days": "車両3台分の見積を販売店から取り寄せ、業者選定理由書を作るため", "basis": "p.16 A表8（B4・B5は1者のみの見積書及び業者選定理由書）"},
        {"name": "添付書類をそろえる", "who": "御社", "kind": "docs", "std_days": 7, "min_days": 3, "deadline_label": L_FIN,
         "why_days": "許可証の写し・研修の受講修了証などを社内で集めるため", "basis": "p.16〜19 A表〜D表"},
        {"name": "交付申請フォームに入れる内容を作る", "who": "当社", "kind": "write", "std_days": 3, "min_days": 1, "deadline_label": L_FIN,
         "why_days": "申請額の計算（補助対象経費の1/3と1両あたり上限の少ない額）を含めて作るため", "basis": "p.15 (2)・p.34 交付申請額の計算方法③"},
        {"name": "交付申請フォームから提出する", "who": "当社", "kind": "submit", "std_days": 3, "min_days": 1, "deadline_label": L_FIN,
         "why_days": "締切当日を避けて出し、自動返信メールが届いたことを確かめるため", "basis": "p.15 (1)※・(2)※"}],
        "submit": {"method": "web", "where": "特設Webサイト（https://kotsu-dxgx-hojo.go.jp）の交付申請フォーム",
                   "when": rw(add(D['FIN'], -2)) + "（" + "月火水木金土日"[add(D['FIN'], -2).weekday()] + "）中に提出を完了し、事務局の自動返信メールが届いたことを確かめる（締切当日の15:00を避ける）", "basis": "p.15 (1)※・(2)※"},
        "documents": {"need": [{"name": NAME[k], "basis": "p.16〜19"} for k in NEED],
                      "not_needed": [{"name": NAME[k], "reason": NOT[k], "basis": "p.16〜19"} for k in NOT],
                      "check": [{"name": NAME[k], "what": "企業情報からは当てはまるか分からないため、御社の事情を確かめる", "basis": "p.16〜19"} for k in CHECK]},
        "after": [{"name": "交付決定", "date_iso": None, "date_text": "", "basis": "p.1"},
                  {"name": "補助事業の実施（契約・納品・発注先への支払い等）", "date_iso": None, "date_text": "", "basis": "p.1〜2"},
                  {"name": "事業完了実績報告", "date_iso": ymd(D['REP']), "date_text": "補助事業が完了した日から起算して10日後または" + rw(D['REP']) + " 15時のいずれか早い日", "basis": "p.21"},
                  {"name": "補助額の確定", "date_iso": None, "date_text": "", "basis": "p.2"},
                  {"name": "補助金請求書の提出", "date_iso": None, "date_text": "締切は補助事業者向けに別途お知らせ", "basis": "p.2"},
                  {"name": "補助金交付", "date_iso": None, "date_text": "", "basis": "p.2"}],
        # 2026-12-15-11：事前準備（公募要領 p.8〜10 バリアフリー化設備等整備事業の交付決定の条件、p.18〜19 C表・D表）。期間は一般的な目安
        "prep": [
            {"name": PREP[0], "who": "御社", "need": "need", "std_days": 60, "min_days": 21, "period_note": "一般的な目安（研修の申込から受講まで）",
             "why": "補助対象車両1両につき、ユニバーサルドライバー研修を受講した運転者を2名以上配置できること（3両で6名以上）", "basis": "p.10 (ウ)・p.18 C表4・5",
             "pledge": {"ok": True, "deadline_iso": ymd(D['REP']), "deadline_text": "事業完了実績報告まで", "basis": "p.10 (ウ)・p.19 D表7（別表17）"}},
            {"name": PREP[1], "who": "御社", "need": "need", "std_days": 180, "min_days": 30, "period_note": "一般的な目安（年2回の研修の間隔）",
             "why": "通達「ユニバーサルデザインタクシーによる運送の適切な実施について」に基づく実車を用いた研修を年2回以上実施していること", "basis": "p.10 (エ)・p.18 C表6",
             "pledge": {"ok": True, "deadline_iso": ymd(D['REP']), "deadline_text": "事業完了実績報告まで", "basis": "p.10 (エ)・p.19 D表8（別表18）"}},
            {"name": PREP[2], "who": "当社", "need": "need", "std_days": 120, "min_days": 60, "period_note": "一般的な目安（申請から認証まで）",
             "why": "交付申請日において有効な運転者職場環境良好度認証を受けていること", "basis": "p.9〜10 (イ)・p.18 C表2",
             "pledge": {"ok": True, "deadline_iso": ymd(D['PLG']), "deadline_text": rw(D['PLG']) + "又は事業完了実績報告日のいずれか早い日", "basis": "p.10 (イ)・p.18〜19 D表2（別表12）"}},
            {"name": PREP[3], "who": "御社", "need": "need", "std_days": 90, "min_days": 45, "period_note": "一般的な目安（地域の協議会での計画の策定・変更）",
             "why": "生活交通確保維持改善計画又は生活交通改善事業計画に、この事業が具体的に記載されていること", "basis": "p.8 ①・p.18 C表3",
             "pledge": {"ok": True, "deadline_iso": ymd(D['REP']), "deadline_text": "事業完了実績報告まで", "basis": "p.8 ①・p.19 D表6（別表16）"}},
            {"name": "賃上げの計画（給与総額を前年度比1.5％以上）", "who": "御社", "need": "check", "std_days": 7, "min_days": 3, "period_note": "一般的な目安",
             "why": "営業利益・経常利益が生じていない事業者は除かれるため、企業情報からは要否が決められない", "basis": "p.8〜9 (ア)・p.18 D表1（別表11）",
             "pledge": {"ok": False, "deadline_iso": None, "deadline_text": "", "basis": ""}}],
        "min_rule": {"docs": 3, "write": 1}}

PREP = ['ユニバーサルドライバー研修の受講者を1両につき2名以上配置する', 'UDタクシーの実車を用いた研修を年2回以上実施する', '運転者職場環境良好度認証を取得する', '生活交通確保維持改善計画にこの事業を記載する']
META = {'relay_version': '2026-12-12-02', 'read_version': 'r2', 'model': 'claude-sonnet-4-6'}

for st in 'abcdefg':
    D = dates(st)
    DETAILS['mlit-nissu-' + st] = detail('mlit-nissu-' + st, TITLE, ymd(D['FIN']) + 'T15:00:00+09:00', 'koubo-nissu-' + st)

def init():
    v = json.dumps(json.dumps(COMPANY, ensure_ascii=False), ensure_ascii=False)
    return ("(function(){ if(sessionStorage.getItem('seeded')) return; sessionStorage.setItem('seeded','1');"
            "localStorage.setItem('trisight_access_code','TEST'); localStorage.setItem('trisight_open_trigate','1'); localStorage.setItem('trisight_open_trigate_code','TEST');"
            "localStorage.setItem('tg_yomiage','0'); localStorage.setItem('tg_azusa_voice','0');"
            "localStorage.setItem('trisight_dig_company', %s); localStorage.setItem('trisight_dig_company_name', %s); })();" % (v, json.dumps(CO, ensure_ascii=False)))

async def routes(pg, state, old_relay=False):
    calls = []
    async def fetchdoc(route):
        if route.request.method == 'OPTIONS':
            await route.fulfill(status=204, headers=CORS); return
        await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'base64': base64.b64encode(make_pdf('koubo-nissu-' + state)).decode(), 'name': 'koubo.pdf'}))
    async def gate(route):
        if route.request.method == 'OPTIONS':
            await route.fulfill(status=204, headers=CORS); return
        q = {}
        try: q = json.loads(route.request.post_data or '{}')
        except Exception: q = {}
        t = q.get('task')
        calls.append((t, q.get('payload') or {}))
        if t == 'read':
            body, code = dict(META, text=json.dumps(read_of(state), ensure_ascii=False)), 200
        elif t == 'nissu':
            if old_relay:
                body, code = dict(META, error='未知のtaskです: nissu'), 400
            else:
                n = nissu_of(state)
                body, code = dict(META, ok=True, nissu=n, text=json.dumps(n, ensure_ascii=False)), 200
        else:
            body, code = {'portal': True, 'ok': True, 'items': [], 'records': []}, 200
        await route.fulfill(status=code, content_type='application/json', headers=CORS, body=json.dumps(body, ensure_ascii=False))
    async def mlit(route):
        if route.request.method == 'OPTIONS':
            await route.fulfill(status=204, headers=CORS); return
        await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'result': [DETAILS['mlit-nissu-' + state]]}, ensure_ascii=False))
    async def gem(route):
        if route.request.method == 'OPTIONS':
            await route.fulfill(status=204, headers=CORS); return
        await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps({'ok': True, 'pro': False}))
    await pg.route('**/api/fetchdoc*', fetchdoc)
    await pg.route('**/api/gate*', gate)
    await pg.route('**/api/mlit*', mlit)
    await pg.route('**/api/gemini*', gem)
    return calls

async def take_and_read(pg, state):
    i = 'mlit-nissu-' + state
    await put_row(pg, i)
    await pg.click('#digOut button[data-act="detail"]')
    await pg.wait_for_selector('#digOut button[data-act="take"]', timeout=15000)
    await pg.click('#digOut button[data-act="take"]'); await pg.wait_for_timeout(700)
    inbox = await pg.evaluate("JSON.parse(localStorage.getItem('tritask_inbox') || '[]')")
    cards = [c for c in inbox if c.get('src_id') == i]
    assert len(cards) == 1, '[%s] 受け渡し箱にこの制度のカードができていません：%s' % (state, inbox)
    cid = cards[0]['id']
    await pg.click('#digOut tr.digdetail button[data-act="guide"]')
    await pg.wait_for_function("() => !document.getElementById('go').disabled", timeout=15000)
    await pg.click('#go')
    await pg.wait_for_function("(id) => (JSON.parse(localStorage.getItem('tritask_inbox') || '[]')).some(c => c.id === id && c.tt_source === 'youryou')", arg=cid, timeout=20000)
    return cid

def card_of(inbox, cid):
    return [c for c in inbox if c['id'] == cid][0]

def P(s): return datetime.date.fromisoformat(s)

async def months_of(pg):
    return await pg.evaluate("""() => { const t = document.getElementById('monList').textContent.replace('予定のある月：', '');
      return t ? t.split('、').map(s => { const m = s.match(/(\\d+)年(\\d+)月/); return m[1] + '-' + (m[2].length < 2 ? '0' : '') + m[2]; }) : []; }""")

async def biz(pg, d):
    """作業の日のずらし方（画面と同じ）：お休みの日（TriTimeCal.offDay）なら前の平日へ。今日より前なら今日"""
    g = 0
    while await pg.evaluate("(k) => window.TriTimeCal.offDay(k)", ymd(d)) and g < 20:
        d = add(d, -1); g += 1
    return max(d, TODAY)

WD = '月火水木金土日'
async def cal_items(pg):
    """予定表の予定のある月すべての札：[(日, 札の文字)]"""
    out = []
    for m in await months_of(pg):
        await pg.evaluate("(m) => { const b = document.getElementById('calBox'); let g = 0; while(b.getAttribute('data-month') < m && g++ < 40) document.getElementById('nextMon').click(); while(b.getAttribute('data-month') > m && g++ < 80) document.getElementById('prevMon').click(); }", m)
        out += [tuple(x) for x in await pg.evaluate("[].concat.apply([], [].map.call(document.querySelectorAll('#cal td[data-day]'), function(td){ return [].map.call(td.querySelectorAll('.ttcC'), function(e){ return [td.getAttribute('data-day'), e.innerText.trim()]; }); }))")]
    return out

def want_items(c):
    """カードの工程と締切から、予定表に出るはずの札（獲得スケジュールの予定と同じ日・同じ段）"""
    N = c['tg_nissu']; sh = TITLE[:15] + '…'; mk = '（見込み）' if N.get('est') else ''
    w = [(s['due'], '【%s】%s：%s%s%s%s' % (s['who'], sh, s['title'], '（最短で組んでいます）' if s.get('tight') else '', '（標準より短い期間で組んでいます）' if s.get('short') else '', '（見込み）' if s.get('est') else '')) for s in c['tt_steps'] if s.get('due')]
    w += [(x['date'], '【締切】%s：%s%s' % (sh, x['label'], mk)) for x in N['dls']]
    return sorted(w)

async def one(b, base, state):
    D = dates(state)
    out = os.path.join(SHOTS, state) if SHOTS else ''
    if out: os.makedirs(out, exist_ok=True)
    pg, errs = await page(b, init(), w=1400, h=950)
    calls = await routes(pg, state)
    await open_gate(pg, base + 'TriGate.html')
    cid = await take_and_read(pg, state)
    # 2026-12-15-08：短期の申請の確認。(d) は参加申込締切まで3日なので、読み取りの後に出る（押した時点の詳細の締切は10日後なので、押した時には出ない）。ほかの状態では出ない
    if state == 'd':
        await tanki_ok(pg, 3, out)
    else:
        await pg.wait_for_timeout(300)
        assert not await pg.query_selector('#tgTanki'), '[%s] 締切が7日より先（または前年度）なのに、短期の申請の確認が出ています' % state
    await pg.wait_for_function("(id) => (JSON.parse(localStorage.getItem('tritask_inbox') || '[]')).some(c => c.id === id && c.tg_nissu)", arg=cid, timeout=20000)
    await pg.wait_for_function("() => /日数はAIの見込みです/.test(document.getElementById('tgBansoMsg').innerText)", timeout=8000)
    # 中継へ渡したもの：読み取り結果・本文・企業基礎情報・今日
    nq = [p for t, p in calls if t == 'nissu']
    assert len(nq) == 1, '[%s] 見積りの口（nissu）が1回呼ばれていません：%d回' % (state, len(nq))
    assert nq[0].get('today') == ymd(TODAY) and nq[0]['company']['会社']['名称'] == CO and len(nq[0]['read']['required_documents']) == 34 and 'deadlines' in nq[0]['read'], \
        '[%s] 見積りの口へ渡す中身が足りません：%s' % (state, {k: (v if k != 'read' else list(v)) for k, v in nq[0].items() if k != 'company'})
    msg = await pg.inner_text('#tgBansoMsg')
    inbox = await pg.evaluate("JSON.parse(localStorage.getItem('tritask_inbox') || '[]')")
    assert len(inbox) == 1, '[%s] カードが1枚になっていません：%s' % (state, [c['id'] for c in inbox])
    c = card_of(inbox, cid); N = c['tg_nissu']; S = c['tt_steps']
    titles = [s['title'] for s in S]
    pre = [s for s in S if s.get('kind') not in ('after', 'prep')]; aft = [s for s in S if s.get('kind') == 'after']; prp = [s for s in S if s.get('kind') == 'prep']
    titles = [s['title'] for s in S if s.get('kind') != 'prep']
    # 工程の形：段ごとに1つ。書類1点ずつの工程は無い
    assert titles[:6] == ['参加申込（アカウント登録）', 'UDタクシー車両の見積書（1者）と業者選定理由書をそろえる', '要否を確かめる書類（14点）', '必要書類をそろえる（10点）',
                          '交付申請フォームに入れる内容を作る', '交付申請フォームから提出する'], '[%s] 申請前の段の並びが違います：%s' % (state, titles)
    assert [s['title'] for s in aft] == ['交付決定', '補助事業の実施（契約・納品・発注先への支払い等）', '事業完了実績報告', '補助額の確定', '補助金請求書の提出', '補助金交付'], '[%s] 交付決定より後の段が違います：%s' % (state, [s['title'] for s in aft])
    assert not any('貸切バス' in t or 'バスターミナル' in t or '自家用有償' in t for t in titles), '[%s] 業種に関係ない書類が工程に出ています：%s' % (state, titles)
    nn = ' '.join(x['name'] for x in N['documents']['not_needed'])
    assert all(k in nn for k in ('貸切バス事業者安全性評価認定証', 'バスターミナル事業の許可証', '自家用有償旅客運送者登録証')), '[%s] 「要らない」に貸切バス認定証などが入っていません：%s' % (state, nn)
    docstep = [s for s in S if s['title'] == '必要書類をそろえる（10点）'][0]
    assert docstep['kind'] == 'doc' and len(docstep['docs']) == 10 and not any('貸切バス' in x for x in docstep['docs']), '[%s] 必要書類の段に要る書類だけが入っていません：%s' % (state, docstep)
    # 交付決定より後：日付のあるもの（実績報告）だけ日付。申請前の段より前に置かない
    rep_due = ymd(plus1(D['REP'])) if state == 'a' else ymd(D['REP'])
    assert [s['due'] for s in aft] == ['', '', rep_due, '', '', ''], '[%s] 交付決定より後の段の日付が違います：%s' % (state, [(s['title'], s['due']) for s in aft])
    assert max(s['due'] for s in pre) < rep_due, '[%s] 交付決定より後の段が申請前の段より前にあります' % state
    # 申請前の段：今日より前に置かない・締切を越えない
    fin = plus1(D['FIN']) if state == 'a' else D['FIN']
    for s in pre:
        assert P(s['due']) >= TODAY and P(s['due']) < fin, '[%s] 段の日付が今日より前か、締切を越えています：%s（締切 %s）' % (state, s, ymd(fin))
    dues = [s['due'] for s in pre]
    assert dues == sorted(dues), '[%s] 申請前の段が順に並んでいません：%s' % (state, dues)
    ent = pre[0]; dl = plus1(D['DL']) if state == 'a' else D['DL']
    assert P(ent['due']) < dl, '[%s] 参加申込の段が、参加申込締切より前に置かれていません：%s（締切 %s）' % (state, ent, ymd(dl))
    # 助言と状態ごとの組み方
    tail = '日数はAIの見込みです。内訳は、獲得スケジュールで見られます。続けて、申請書を作ります。'   # 2026-12-16-05：予定表の後も伴走を続ける
    plg = '事前準備の' + ''.join('『%s』' % x for x in PREP) + 'は、誓約で申請し、期限までに満たす形で組みました。'
    # 2026-12-15-13（宏史さんの指摘 22:05）：名義の手続きは、AIが当社と返しても御社。申請の内容を作る・要否を確かめるは当社のまま
    wh = {s['title']: s['who'] for s in S}
    assert wh['参加申込（アカウント登録）'] == '御社' and wh['交付申請フォームから提出する'] == '御社', '[%s] 参加申込・提出が御社になっていません：%s' % (state, wh)
    assert wh['交付申請フォームに入れる内容を作る'] == '当社' and wh['要否を確かめる書類（14点）'] == '当社', '[%s] 内容の作成・要否の確かめが当社のままになっていません：%s' % (state, wh)
    # 2026-12-15-11：事前準備。要否を確かめるもの（賃上げの計画）は1つにまとめる
    assert prp and prp[0]['title'] == '事前準備の要否を確かめる（1点）' and prp[0]['who'] == '当社', '[%s] 事前準備の要否を確かめる段がありません：%s' % (state, prp[:1])
    # 2026-12-16-06：要否を確かめるもの（賃上げの計画）も、要った場合の準備を逆算して置き、「要否を確かめる」はそれより前（同じか早い日）
    ck = [s for s in prp if s['title'].startswith('事前準備（要るか確かめてから）：賃上げの計画')]
    assert ck and ck[0].get('check') and ck[0].get('due'), '[%s] 要否を確かめる事前準備の予定が置かれていません：%s' % (state, [s['title'] for s in prp])
    if state in ('a', 'b'):
        assert P(prp[0]['due']) <= P(ck[0]['due']), '[%s] 「要否を確かめる」が、要った場合の準備を始める日より後になっています：%s／%s' % (state, prp[0], ck[0])
    pt = {x: [s for s in prp if s['title'].startswith('事前準備：' + x)][0] for x in PREP}
    assert pt[PREP[2]]['who'] == '御社', '[%s] 認証の取得（事前準備）が御社になっていません：%s' % (state, pt[PREP[2]])
    if state in ('c', 'd'):
        for x in PREP:
            w_ = D['PLG'] if '認証' in x else D['REP']
            assert pt[x].get('pledge') and pt[x]['due'] == ymd(w_) and ('誓約で申請し、' + jd(w_) + 'までに満たす') in pt[x]['title'], '[%s] 短期で、事前準備が誓約の期限の日に置かれていません：%s' % (state, pt[x])
    else:
        sub = P(pre[-1]['due'])
        for x in PREP:
            assert not pt[x].get('pledge') and P(pt[x]['due']) < sub and P(pt[x]['end']) < sub, '[%s] 事前準備が申請の前に置かれていません：%s' % (state, pt[x])
        if state == 'a':
            assert P(pt[PREP[2]]['due']) <= add(fin, -100) and P(pt[PREP[3]]['due']) <= add(fin, -80), '[a] 来期の事前準備が、締切の何か月も前に置かれていません：%s' % [(s['title'], s['due']) for s in prp]
    assert 'お勧め' not in msg and '取るべき' not in msg, '[%s] 決めつけの言い方になっています：%s' % (state, msg)
    if state == 'a':
        want = '来期に向けて、標準の日数で準備の予定を組みました。見込みの交付申請受付締切は' + jd(plus1(D['FIN'])) + '、標準の日数の合計は25日です。' + tail
        assert N['verdict'] == 'next' and msg == want, '[a] 助言が違います：%s／期待 %s' % (msg, want)
        assert all(s.get('est') for s in S) and c.get('est') is True, '[a] 全部が見込みになっていません：%s' % S
        assert not any(s.get('tight') for s in pre), '[a] 来期の予定なのに申請の段を最短で詰めています'
        # 実車研修（標準180日）は、来期でも標準で逆算すると今日より前になるので、始めを今日・終わりを申請の日のまま（標準より短い期間）。最短の日数で詰めない
        e1 = ymd(await biz(pg, add(P(pre[-1]['due']), -1)))
        assert pt[PREP[1]].get('short') and pt[PREP[1]]['due'] == ymd(await biz(pg, TODAY)) and pt[PREP[1]]['end'] == e1 and not pt[PREP[1]].get('tight') and not any(pt[x].get('short') for x in (PREP[0], PREP[2], PREP[3])), '[a] 事前準備の組み方が違います：%s（終わりの期待 %s）' % ([(s['title'], s['due'], s.get('end'), s.get('short')) for s in prp], e1)
        # 標準の日数で逆算：提出は締切の3日前、作るのはその前日まで、必要書類はさらに3日前まで
        w = [ymd(await biz(pg, add(fin, k))) for k in (-3, -4, -7)]
        assert [pre[-1]['due'], pre[-2]['due'], pre[-3]['due']] == w, '[a] 標準の日数の逆算（お休みの日は前の平日）になっていません：%s／期待 %s' % (dues, w)
    elif state == 'b':
        # 事前準備（実車研修・認証・計画）は最短で入る＝急げば間に合う。決め手は標準の期間がいちばん長い実車研修
        kd = await biz(pg, add(P(pre[-1]['due']), -1))   # 2026-12-15-12：事前準備は終わりを申請の日のまま
        want = '急げば間に合う見込みです。決め手は『' + PREP[1] + '』を' + md(kd) + 'までに済ませることです。交付申請受付締切（' + md(D['FIN']) + '）まで残り67日、標準の日数の合計は25日、最短の合計は11日です。' + tail
        assert N['verdict'] == 'hurry' and msg == want, '[b] 助言が違います：%s／期待 %s' % (msg, want)
        assert not any(s.get('est') or s.get('tight') for s in pre), '[b] 申請の段に見込み・最短の印が付いています'
        assert pt[PREP[0]].get('short') is None and all(pt[x].get('short') for x in PREP[1:]), '[b] 事前準備の「標準より短い期間」の印が違います：%s' % prp
        w = [ymd(await biz(pg, add(fin, -3))), ymd(await biz(pg, add(fin, -14)))]
        assert [pre[-1]['due'], pre[1]['due']] == w, '[b] 標準の日数の逆算（お休みの日は前の平日）になっていません：%s／期待 %s' % (dues, w)
    elif state == 'c':
        want = '急げば間に合う見込みです。決め手は『UDタクシー車両の見積書（1者）と業者選定理由書をそろえる』を' + md(await biz(pg, add(TODAY, 5))) + 'までに済ませることです。交付申請受付締切（' + md(D['FIN']) + '）まで残り17日、標準の日数の合計は25日、最短の合計は11日です。' + plg + tail
        assert N['verdict'] == 'hurry' and msg == want, '[c] 助言が違います：%s／期待 %s' % (msg, want)
        assert [bool(s.get('tight')) for s in pre] == [True, True, False, True, False, False], '[c] 最短で詰めた段の印が違います：%s' % [(s['title'], s.get('tight')) for s in pre]
        w = [ymd(await biz(pg, TODAY)), ymd(await biz(pg, add(fin, -3)))]
        assert [pre[0]['due'], pre[-1]['due']] == w, '[c] 今日から最短で詰め、後ろの段は標準のままのはず：%s／期待 %s' % (dues, w)
    else:
        want = '申請書の提出まで最短で11日かかります。交付申請受付締切（' + md(D['FIN']) + '）まで10日なので、頑張らなければ取れない日程です。当社はサポートを続けます。取れる最短の日程で予定を組みました。' + plg + tail
        assert N['verdict'] == 'hard' and msg == want, '[d] 助言が違います：%s／期待 %s' % (msg, want)
        assert all(s.get('tight') for s in pre if s['title'] != '要否を確かめる書類（14点）'), '[d] 最短で詰めた印が付いていません：%s' % pre
    # ② 作業の日はお休みの日に置かない（今日に詰めた日を除く）
    for s in pre:
        o = await pg.evaluate("(k) => window.TriTimeCal.offDay(k)", s['due'])
        assert not o or s['due'] == ymd(TODAY), '[%s] 作業の日がお休みの日（%s）に置かれています：%s' % (state, o, s)
    # ① 締切の種類
    assert [x['label'] for x in N['dls']] == [L_ENTRY, L_FIN] and [x['date'] for x in N['dls']] == [ymd(dl), ymd(fin)], '[%s] 段が向かう締切が種類ごとに持たれていません：%s' % (state, N['dls'])
    assert not errs, '[%s] 画面の中で誤り：%s' % (state, errs)
    if out:
        await pg.evaluate("document.getElementById('tgBanso').scrollIntoView()")
        await pg.screenshot(path=os.path.join(out, '1_bansou_obi.png'))
    # 獲得スケジュール：助言・内訳・書類の仕分け
    await pg.click('#tgSchTab', force=True); await pg.wait_for_timeout(500)
    await pg.evaluate("document.querySelectorAll('#tgSchBody details').forEach(d => d.open = true)")
    sch = await pg.inner_text('#tgSchBody')
    for t in (N['msg'], '【御社】事前準備：' + PREP[2], '事前準備の要否を確かめる：賃上げの計画', L_ENTRY + ('（見込み）' if state == 'a' else ''), L_FIN + ('（見込み）' if state == 'a' else ''), '日数の内訳と根拠（AIの見込み・暦の日数）', '標準25日／最短11日', '必要書類の仕分け（要る10点・要否を確かめる14点・要らない10点）', 'p.16 A表8', '交付決定より後の流れ'):
        assert t in sch, '[%s] 獲得スケジュールに「%s」が出ていません：%s' % (state, t, sch[:1500])
    # 2026-12-15-10：提出の時期の提案の日付は、組んだ提出の日（見込みなら（見込み））に差し替わる
    sd = P(N['submit_date']); sdt = jd(sd) + '（' + WD[sd.weekday()] + '）' + ('（見込み）' if state == 'a' else '')
    assert (sdt + '中に提出を完了し') in sch and rw(add(D['FIN'], -2)) not in sch, '[%s] 提出の時期の提案の日付が、組んだ提出の日になっていません（期待 %s）：%s' % (state, sdt, sch[sch.find('提出のしかた'):][:200])
    fixed = await pg.evaluate("[].filter.call(document.querySelectorAll('#tgSchBody td'), function(t){ return /^(書類をそろえ終える|申請書を最終確認)$/.test(t.innerText.trim()); }).length")
    assert fixed == 0, '[%s] 決まった日数の行（書類をそろえ終える・申請書を最終確認）が残っています' % state
    if out:
        h = await pg.evaluate("document.getElementById('tgSchBody').scrollHeight + 120")
        await pg.set_viewport_size({'width': 1400, 'height': max(950, min(h, 6000))}); await pg.wait_for_timeout(300)
        el = await pg.query_selector('#tgSch')
        await el.screenshot(path=os.path.join(out, '2_kakutoku_schedule.png'))
        await pg.set_viewport_size({'width': 1400, 'height': 950})
    await pg.click('#tgSchClose'); await pg.wait_for_timeout(200)
    # 予定表：箇条書きと、予定のある月すべて
    await pg.goto(base + 'TriTimeCal.html?co=' + CO); await pg.wait_for_selector('#calBox[data-month]', timeout=8000)
    li = await pg.inner_text('#caseList')
    mk = '（見込み）' if state == 'a' else ''
    wl = L_ENTRY + ' ' + jd(dl) + mk + '／' + L_FIN + ' ' + jd(fin) + mk
    assert ('事前準備：' + PREP[0]) in li, '[%s] 予定表の箇条書きに事前準備が出ていません：%s' % (state, li)
    assert wl in li and TITLE in li and '申請締切' not in li, '[%s] 箇条書きに締切の種類ごとの日付・制度名の全文が出ていません：%s（期待 %s）' % (state, li, wl)
    assert N['msg'] in li and '交付決定より後の流れ：1．交付決定' in li and '（日付の無いものは順番だけです）' in li, '[%s] 予定表の箇条書きに助言・交付決定より後の流れが出ていません：%s' % (state, li)
    if out:
        el = await pg.query_selector('#caseList'); await el.screenshot(path=os.path.join(out, '3_yoteihyo_kajougaki.png'))
    ms = await months_of(pg)
    assert ms, '[%s] 予定のある月がありません' % state
    # 2026-12-15-10：予定表の札が、獲得スケジュールの予定（カードの工程と締切）と同じ日・同じ段で一致する。着手可能日の札は出ない
    got = sorted(await cal_items(pg)); want = want_items(c)
    assert got == want, '[%s] 予定表の札が獲得スケジュールの予定と一致しません：\n予定表 %s\n期待   %s' % (state, got, want)
    assert not any('着手' in t or '補助事業を実施' in t for d_, t in got), '[%s] 着手可能日の札が出ています' % state
    cal = ''
    for m in ms:
        await pg.evaluate("(m) => { const b = document.getElementById('calBox'); let g = 0; while(b.getAttribute('data-month') < m && g++ < 40) document.getElementById('nextMon').click(); while(b.getAttribute('data-month') > m && g++ < 80) document.getElementById('prevMon').click(); }", m)
        assert await pg.evaluate("document.getElementById('calBox').getAttribute('data-month')") == m
        cal += await pg.evaluate("[].map.call(document.querySelectorAll('#cal .ttcC'), function(e){ return e.innerText; }).join('｜')") + '｜'
        if out:
            el = await pg.query_selector('#calBox'); await el.screenshot(path=os.path.join(out, '4_tsuki_%s.png' % m))
    assert ('事前準備：' + PREP[2]) in cal, '[%s] 予定表に事前準備の札が出ていません' % state
    assert '必要書類をそろえる（10点）' in cal and '要否を確かめる書類（14点）' in cal and '事業完了実績報告' in cal, '[%s] 予定表に段が出ていません：%s' % (state, cal)
    assert '貸切バス' not in cal and '交付決定' not in cal.replace('交付決定より', '') and '補助金請求書' not in cal, '[%s] 予定表に、要らない書類か日付の無い交付決定より後の段が出ています：%s' % (state, cal)
    chips = cal.split('｜')
    short = TITLE[:15] + '…'
    assert all(('：' not in x) or (short + '：' in x) for x in chips if x) and TITLE not in cal, '[%s] 札の制度名が短くなっていません：%s' % (state, chips[:3])
    dlc = [x for x in chips if x.startswith('【締切】')]
    assert dlc == ['【締切】' + short + '：' + L_ENTRY + mk, '【締切】' + short + '：' + L_FIN + mk], '[%s] 【締切】の札が締切の種類ごとに2枚出ていません：%s' % (state, dlc)
    if state in ('c', 'd'): assert '（最短で組んでいます）' in cal, '[%s] 予定表の札に（最短で組んでいます）が出ていません' % state
    if state == 'a': assert '（見込み）' in cal and (L_FIN + '（見込み）') in cal, '[a] 予定表に（見込み）が出ていません'
    assert not errs, '[%s] 予定表の画面の中で誤り：%s' % (state, errs)
    await pg.context.close()

TK_TEXTS = ['申請期間が短い補助・助成金を選択しました。', '申請に間に合わない可能性があることを理解しております。', '申請書が不受理または未完成となっても結果を了解し、システムの問題ではないことを理解しています。']

async def tanki_ok(pg, days, out=''):
    """短期の申請の確認の窓：文言3つ・印が3つ揃うまで進めない・揃えて「確認して進む」"""
    await pg.wait_for_selector('#tgTanki', timeout=10000)
    tx = await pg.inner_text('#tgTanki')
    assert ('締切まで%d日の短い申請です' % days) in tx and all(t in tx for t in TK_TEXTS), '短期の申請の確認の文が違います：' + tx
    go = '#tgTanki button[data-tkb="ok"]'
    for i in range(3):
        assert await pg.is_disabled(go), '印が%dつで「確認して進む」が押せます' % i
        await pg.check('#tgTanki input[data-tk="%d"]' % i)
    if out: await pg.screenshot(path=os.path.join(out, 'tanki_mado.png'))
    assert not await pg.is_disabled(go), '印が3つ揃っても「確認して進む」が押せません'
    await pg.click(go); await pg.wait_for_timeout(300)
    assert not await pg.query_selector('#tgTanki'), '「確認して進む」の後も窓が残っています'

async def tanki_cases(b, base):
    """2026-12-15-08（宏史さんの決定 20:25）：締切7日以内の短期の申請の確認"""
    out3 = os.path.join(SHOTS, 'tanki') if SHOTS else ''
    if out3: os.makedirs(out3, exist_ok=True)
    # (e) 押した時点で詳細の締切が7日後：押すと窓が出る。「やめる」で何も付かない。もう一度押して3つ印→進む
    pg, errs = await page(b, init(), w=1400, h=950)
    await routes(pg, 'e')
    await open_gate(pg, base + 'TriGate.html')
    await put_row(pg, 'mlit-nissu-e')
    await pg.click('#digOut button[data-act="detail"]')
    await pg.wait_for_selector('#digOut button[data-act="take"]', timeout=15000)
    await pg.click('#digOut button[data-act="take"]')
    await pg.wait_for_selector('#tgTanki', timeout=8000)
    assert '締切まで7日の短い申請です' in await pg.inner_text('#tgTanki'), '押した時の窓の日数が違います'
    if out3: await pg.screenshot(path=os.path.join(out3, '1_tanki_mado_oshitatoki.png'))
    await pg.check('#tgTanki input[data-tk="0"]'); await pg.check('#tgTanki input[data-tk="1"]')
    assert await pg.is_disabled('#tgTanki button[data-tkb="ok"]'), '印が2つで進めます'
    await pg.click('#tgTanki button[data-tkb="no"]'); await pg.wait_for_timeout(400)
    inbox = await pg.evaluate("JSON.parse(localStorage.getItem('tritask_inbox') || '[]')"); ks = await pg.evaluate("JSON.parse(localStorage.getItem('tg_kessai') || '{}')")
    bs = await pg.evaluate("(window.tgBanso.state() ? '伴走中' : 'none')")   # 2026-12-29-01：帯には開いた時からの案内が残るので、伴走が始まっていないことを見る
    assert inbox == [] and not any(v == 'go' for v in ks.values()) and bs == 'none', '「やめる」で何か付いています：%s %s 伴走=%s' % (inbox, ks, bs)
    await pg.click('#digOut button[data-act="take"]')
    await tanki_ok(pg, 7)
    inbox = await pg.evaluate("JSON.parse(localStorage.getItem('tritask_inbox') || '[]')")
    assert len(inbox) == 1 and inbox[0].get('tg_tanki', {}).get('code') == 'TEST' and inbox[0]['tg_tanki'].get('days') == 7 and inbox[0]['tg_tanki'].get('at'), '印の記録がカードにありません：%s' % inbox
    ks = await pg.evaluate("JSON.parse(localStorage.getItem('tg_kessai') || '{}')")
    assert ks.get(inbox[0]['id']) == 'go', '印を付けて進んだのに、取ると決まった印が付いていません'
    await pg.click('#tgSchTab', force=True); await pg.wait_for_timeout(500)
    sch = await pg.inner_text('#tgSchBody')
    assert '短期の申請の確認\t済（' in sch or '短期の申請の確認\n済（' in sch or ('短期の申請の確認' in sch and '済（' in sch), '獲得スケジュールに確認済みの行が出ていません：' + sch[:600]
    # 2026-12-15-09：読み取る前の仮の予定（締切の14日前・7日前）が今日より前の日・「過ぎています」で出ない。今日に詰めて「（最短で組んでいます）」
    assert '過ぎています' not in sch, '取ると決めた直後の獲得スケジュールに「過ぎています」が出ています：' + sch[:600]
    rows = await pg.evaluate("[].map.call(document.querySelectorAll('#tgSchBody tr'), function(r){ return [].map.call(r.cells, function(c){ return c.innerText.trim(); }); })")
    pv = {r[0]: r[1] for r in rows if len(r) >= 2 and r[0] in ('書類をそろえ終える', '申請書を最終確認')}
    assert pv.get('書類をそろえ終える') == jd(TODAY) + '（最短で組んでいます）' and pv.get('申請書を最終確認') == jd(TODAY), '仮の予定が今日に詰められていません：%s' % pv
    if out3:
        el = await pg.query_selector('#tgSch'); await el.screenshot(path=os.path.join(out3, '2_kakutoku_kakunin_zumi.png'))
    assert not errs, '画面の中で誤り（短期・押した時）：%s' % errs
    await pg.context.close()
    # (f) 参加申込締切まで7日：押した時は出ず、読み取りの後に出る。印が付くまで助言を出さない
    pg, errs = await page(b, init(), w=1400, h=950)
    await routes(pg, 'f')
    await open_gate(pg, base + 'TriGate.html')
    cid = await take_and_read(pg, 'f')
    await pg.wait_for_selector('#tgTanki', timeout=10000)
    await pg.wait_for_timeout(800)
    assert '日数はAIの見込みです' not in await pg.inner_text('#tgBansoMsg'), '印が付く前に助言が出ています'
    if out3: await pg.screenshot(path=os.path.join(out3, '3_tanki_mado_yomitorigo.png'))
    await tanki_ok(pg, 7)
    await pg.wait_for_function("() => /日数はAIの見込みです/.test(document.getElementById('tgBansoMsg').innerText)", timeout=8000)
    c = card_of(await pg.evaluate("JSON.parse(localStorage.getItem('tritask_inbox') || '[]')"), cid)
    assert c.get('tg_tanki', {}).get('days') == 7, '読み取りの後の印の記録がありません：%s' % c.get('tg_tanki')
    assert not errs, '画面の中で誤り（短期・読み取りの後）：%s' % errs
    await pg.context.close()
    # (f) 読み取りの後に「やめる」：取ると決まった印が外れ、伴走が終わる
    pg, errs = await page(b, init(), w=1400, h=950)
    await routes(pg, 'f')
    await open_gate(pg, base + 'TriGate.html')
    cid = await take_and_read(pg, 'f')
    await pg.wait_for_selector('#tgTanki', timeout=10000)
    await pg.click('#tgTanki button[data-tkb="no"]'); await pg.wait_for_timeout(800)
    ks = await pg.evaluate("JSON.parse(localStorage.getItem('tg_kessai') || '{}')")
    c = card_of(await pg.evaluate("JSON.parse(localStorage.getItem('tritask_inbox') || '[]')"), cid)
    assert ks.get(cid) != 'go' and 'tg_tanki' not in c and await pg.evaluate("document.getElementById('tgBanso').style.display") == 'none', '読み取りの後の「やめる」で、印が外れていないか伴走が続いています：%s' % ks
    assert not errs, '画面の中で誤り（短期・やめる）：%s' % errs
    await pg.context.close()
    # (g) 参加申込締切まで8日：どこでも出ない
    pg, errs = await page(b, init(), w=1400, h=950)
    await routes(pg, 'g')
    await open_gate(pg, base + 'TriGate.html')
    cid = await take_and_read(pg, 'g')
    await pg.wait_for_function("() => /日数はAIの見込みです/.test(document.getElementById('tgBansoMsg').innerText)", timeout=10000)
    assert not await pg.query_selector('#tgTanki'), '締切まで8日なのに短期の申請の確認が出ています'
    assert not errs, '画面の中で誤り（短期・8日）：%s' % errs
    await pg.context.close()

async def box_route(pg, store, state):
    """保管庫（api/box）の代わり：取り込み（get）・預け入れ（put）・読み取りの記憶（read_get は今朝の読み取りがある＝当たり）"""
    async def box(route):
        if route.request.method == 'OPTIONS':
            await route.fulfill(status=204, headers=CORS); return
        q = json.loads(route.request.post_data or '{}'); op = q.get('op'); V = {'box_version': '2026-09-16-01'}
        if op == 'get': body = dict(V, data=dict(store), hidden={}, share='code')
        elif op == 'put':
            store.update({k: v for k, v in (q.get('data') or {}).items() if v is not None}); body = dict(V, ok=True)
        elif op == 'read_get': body = dict(V, hit=True, rec={'t': json.dumps(read_of(state), ensure_ascii=False)})
        else: body = dict(V, ok=True)
        await route.fulfill(status=200, content_type='application/json', headers=CORS, body=json.dumps(body, ensure_ascii=False))
    await pg.route('**/api/box*', box)

async def slow_nissu(pg, sec):
    async def slow(route):
        q = {}
        try: q = json.loads(route.request.post_data or '{}')
        except Exception: pass
        if q.get('task') == 'nissu': await asyncio.sleep(sec)
        await route.fallback()
    await pg.route('**/api/gate*', slow)

async def honban(b, base):
    """2026-12-15-10（宏史さんの本番の試験の再現）：今朝の読み取りが保管庫にあり、go の付いた古い工程入りのカード（見積りの無い仮の工程・34書類）がある状態で、
    もう一度「この補助金を取る」→読み取り（保管庫の記憶を使う）。見積りは数秒かかる。
    直す前の作り：伴走の帯に「カレンダーで見る」がすぐ出て、見積りが届く前に予定表を開くと答えを受け取れず、予定表は仮の工程のまま（獲得スケジュールと食い違う）。
    直した後：①見積りの途中は帯に「カレンダーで見る」を出さない ②届く前に画面を離れても、トライゲイトを次に開くと見積りを頼み直し、予定表が獲得スケジュールと一致する
    ③予定表を別のタブで開いたままでも、見積りが届くと描き直される"""
    st = 'a'; store = {}
    out = os.path.join(SHOTS, 'honban') if SHOTS else ''
    if out: os.makedirs(out, exist_ok=True)
    # 今朝：見積りの無い仮の工程のカード（取ると決まった）
    pg, errs = await page(b, init(), w=1400, h=950)
    await routes(pg, st, old_relay=True); await box_route(pg, store, st)
    await open_gate(pg, base + 'TriGate.html')
    cid = await take_and_read(pg, st); await pg.wait_for_timeout(3500)
    morning = await pg.evaluate("localStorage.getItem('tritask_inbox')"); ks = await pg.evaluate("localStorage.getItem('tg_kessai')")
    m = json.loads(morning)
    assert len(m) == 1 and 'tg_nissu' not in m[0] and len(m[0]['tt_steps']) > 30 and 'tritask_inbox' in store, '今朝の状態が作れていません'
    await pg.context.close()
    seed = init().replace("})();", "localStorage.setItem('tritask_inbox', %s); localStorage.setItem('tg_kessai', %s); })();" % (json.dumps(morning, ensure_ascii=False), json.dumps(ks)))
    # ①② 見積りの途中で予定表を開き、戻る
    pg, errs = await page(b, seed, w=1400, h=950)
    await routes(pg, st); await box_route(pg, store, st); await slow_nissu(pg, 5)
    await open_gate(pg, base + 'TriGate.html')
    i = 'mlit-nissu-' + st
    await put_row(pg, i)
    await pg.click('#digOut button[data-act="detail"]'); await pg.wait_for_selector('#digOut button[data-act="take"]', timeout=15000)
    await pg.click('#digOut button[data-act="take"]'); await pg.wait_for_timeout(700)
    await pg.click('#digOut tr.digdetail button[data-act="guide"]')
    await pg.wait_for_function("() => !document.getElementById('go').disabled", timeout=15000)
    await pg.click('#go')
    await pg.wait_for_function("() => /読み取りが終わりました/.test(document.getElementById('tgBansoMsg').innerText)", timeout=15000)
    assert not await pg.query_selector('#tgBansoNext button[data-bs="cal"]'), '見積りの途中なのに、伴走の帯に「カレンダーで見る」が出ています'
    bm = await pg.inner_text('#tgBansoMsg')
    assert bm.endswith('作業ごとの日数を見積っています。終わったら、カレンダーで見られるようになります。') and 'カレンダーで見るで確かめて' not in bm, '見積りの途中の帯の文が違います：' + bm
    await pg.click('#tgSchTab', force=True); await pg.wait_for_timeout(300)
    # 2026-12-16-03：見積りの途中に獲得スケジュールの「カレンダーで見る」を押すと、予定表は別のタブで開き、この画面は開いたまま見積りを待つ
    async with pg.context.expect_page() as npg:
        await pg.click('#tgSchCal')
    cal = await npg.value
    await cal.wait_for_selector('#calBox[data-month]', timeout=8000)
    assert 'TriGate.html' in pg.url, '見積りの途中なのに、トライゲイトの画面が予定表へ移ってしまいました'
    assert '別のタブで開きました' in await pg.inner_text('#tgBansoSub'), '見積りの途中に予定表を別のタブで開いた知らせが出ていません'
    await pg.wait_for_timeout(1500)
    sb = await pg.inner_text('#tgBansoSub')
    assert '別のタブで開きました' in sb and '秒）' in sb, '別のタブで開いた知らせが、経過の秒数の行で消されています：' + sb
    if out:
        await pg.screenshot(path=os.path.join(out, '0_betsu_tab.png'))
    raw = json.loads(await pg.evaluate("localStorage.getItem('tritask_inbox')"))
    assert not any(c.get('tg_nissu') for c in raw), '見積りが届く前のはずが、もう入っています（試験の前提が崩れています）'
    await cal.close()
    await pg.wait_for_function("(id) => (JSON.parse(localStorage.getItem('tritask_inbox') || '[]')).some(c => c.id === id && c.tg_nissu)", arg=cid, timeout=25000)
    await pg.wait_for_timeout(500)
    c = card_of(await pg.evaluate("JSON.parse(localStorage.getItem('tritask_inbox') || '[]')"), cid)
    if not await pg.evaluate("document.getElementById('tgSch').classList.contains('open')"):   # 引き出しは開いたまま（画面を移らなかったため）
        await pg.click('#tgSchTab', force=True)
    await pg.wait_for_timeout(500)
    await pg.evaluate("document.querySelectorAll('#tgSchBody details').forEach(d => d.open = true)")
    sch = await pg.inner_text('#tgSchBody')
    assert c['tg_nissu']['msg'] in sch, '見積りが届いた後の獲得スケジュールに見積りの予定が出ていません'
    if out:
        h = await pg.evaluate("document.getElementById('tgSchBody').scrollHeight + 120")
        await pg.set_viewport_size({'width': 1400, 'height': max(950, min(h, 6000))}); await pg.wait_for_timeout(300)
        el = await pg.query_selector('#tgSch'); await el.screenshot(path=os.path.join(out, '1_kakutoku_schedule.png'))
        await pg.set_viewport_size({'width': 1400, 'height': 950})
    await pg.goto(base + 'TriTimeCal.html?co=' + CO); await pg.wait_for_selector('#calBox[data-month]', timeout=8000)
    got = sorted(await cal_items(pg)); want = want_items(c)
    assert got == want, '頼み直した後の予定表が獲得スケジュールの予定と一致しません：\n予定表 %s\n期待   %s' % (got, want)
    assert not any('着手' in t or '補助事業を実施' in t or '（34点）' in t for d_, t in got), '予定表に仮の工程（着手可能日・34点）が残っています：%s' % got
    if out:
        el = await pg.query_selector('#caseList'); await el.screenshot(path=os.path.join(out, '2_yoteihyo_kajougaki.png'))
        for mo in await months_of(pg):
            await pg.evaluate("(m) => { const b = document.getElementById('calBox'); let g = 0; while(b.getAttribute('data-month') < m && g++ < 40) document.getElementById('nextMon').click(); while(b.getAttribute('data-month') > m && g++ < 80) document.getElementById('prevMon').click(); }", mo)
            el = await pg.query_selector('#calBox'); await el.screenshot(path=os.path.join(out, '3_tsuki_%s.png' % mo))
    assert not errs, '画面の中で誤り（本番の再現）：%s' % errs
    await pg.context.close()
    # ③ 予定表を別のタブで開いたまま、見積りが届く
    pg, errs = await page(b, seed, w=1400, h=950)
    await routes(pg, st); await box_route(pg, store, st); await slow_nissu(pg, 4)
    await open_gate(pg, base + 'TriGate.html')
    await put_row(pg, i)
    await pg.click('#digOut button[data-act="detail"]'); await pg.wait_for_selector('#digOut button[data-act="take"]', timeout=15000)
    await pg.click('#digOut button[data-act="take"]'); await pg.wait_for_timeout(700)
    await pg.click('#digOut tr.digdetail button[data-act="guide"]')
    await pg.wait_for_function("() => !document.getElementById('go').disabled", timeout=15000)
    await pg.click('#go')
    await pg.wait_for_function("() => /読み取りが終わりました/.test(document.getElementById('tgBansoMsg').innerText)", timeout=15000)
    p2 = await pg.context.new_page()
    await p2.goto(base + 'TriTimeCal.html?co=' + CO); await p2.wait_for_selector('#calBox[data-month]', timeout=8000)
    await pg.wait_for_function("() => /日数はAIの見込みです/.test(document.getElementById('tgBansoMsg').innerText)", timeout=20000)
    assert await pg.query_selector('#tgBansoNext button[data-bs="cal"]'), '見積りが届いた後に、伴走の帯に「カレンダーで見る」が出ていません'
    await p2.wait_for_timeout(800)
    c = card_of(await pg.evaluate("JSON.parse(localStorage.getItem('tritask_inbox') || '[]')"), cid)
    got = sorted(await cal_items(p2)); want = want_items(c)
    assert got == want, '開いたままの予定表が描き直されていません：\n予定表 %s\n期待   %s' % (got, want)
    assert not errs, '画面の中で誤り（開いたままの予定表）：%s' % errs
    await pg.context.close()

async def leave_resume(b, base):
    """2026-12-16-03（宏史さんの本番の試験 11:31 の再現）：見積りの途中で画面を離れ、問い合わせが切れた。
    直す前の作り：切れたことを失敗として「見積り待ち」の印を消し、次に開いても頼み直さなかった（予定表に事前準備が入らない）。
    直した後：画面を離れる途中（pagehide の後）に切れたときは印を残し、次に開いたときに頼み直して見積りが入る"""
    pg, errs = await page(b, init(), w=1400, h=950)
    calls = await routes(pg, 'a')
    flag = {'cut': True}
    async def cut(route):
        q = {}
        try: q = json.loads(route.request.post_data or '{}')
        except Exception: pass
        if q.get('task') == 'nissu' and flag['cut']:
            await asyncio.sleep(1.5); await route.abort(); return
        await route.fallback()
    await pg.route('**/api/gate*', cut)
    await open_gate(pg, base + 'TriGate.html')
    cid = await take_and_read(pg, 'a')
    await pg.evaluate("window.dispatchEvent(new Event('pagehide'))")   # 画面を離れる途中（予定表へ移る・閉じる）
    await pg.wait_for_timeout(3000)
    w = json.loads(await pg.evaluate("localStorage.getItem('tg_nissu_wait') || '{}'"))
    assert cid in w, '画面を離れる途中で見積りが切れたのに、見積り待ちの印が消えています'
    flag['cut'] = False
    await open_gate(pg, base + 'TriGate.html')
    await pg.wait_for_function("(id) => (JSON.parse(localStorage.getItem('tritask_inbox') || '[]')).some(c => c.id === id && c.tg_nissu)", arg=cid, timeout=25000)
    c = card_of(await pg.evaluate("JSON.parse(localStorage.getItem('tritask_inbox') || '[]')"), cid)
    assert c['tg_nissu'].get('prep') is not None, '頼み直した見積りに事前準備の欄がありません'
    # 2026-12-16-04：公募要領が6つの事業を1冊にまとめていても、発掘一覧で選んだ制度の名前を「申請する事業」として見積りへ渡す
    ms = [q.get('menu') for t, q in calls if t == 'nissu']
    assert ms and all(x == c['program_name'] for x in ms) and c['program_name'] != read_of('a')['program_name'], '見積りに、発掘一覧で選んだ制度の名前が渡っていません：%s' % ms
    assert not errs, '画面の中で誤り（離れた後の頼み直し）：%s' % errs
    await pg.context.close()

async def old_relay(b, base):
    """見積りの口が無い古い中継：これまでの組み方のまま、届かなかった理由が伴走の帯の下の行に出る"""
    pg, errs = await page(b, init(), w=1400, h=950)
    await routes(pg, 'b', old_relay=True)
    await open_gate(pg, base + 'TriGate.html')
    cid = await take_and_read(pg, 'b')
    await pg.wait_for_function("() => /見積りができませんでした/.test(document.getElementById('tgBansoSub').innerText)", timeout=10000)
    sub = await pg.inner_text('#tgBansoSub')
    assert '中継が古く、作業ごとの日数を見積る口がまだありません' in sub and '締切の前の決まった日で組んでいます' in sub, '古い中継のときの文が違います：' + sub
    c = card_of(await pg.evaluate("JSON.parse(localStorage.getItem('tritask_inbox') || '[]')"), cid)
    assert 'tg_nissu' not in c and c.get('tt_steps'), '古い中継のときに、これまでの組み方の工程が残っていません：%s' % c
    ea = [x for x in c['tt_steps'] if 'アカウント登録' in x['title']]
    assert ea and ea[0]['who'] == '御社', '仮の工程で、参加申込（アカウント登録）が御社になっていません：%s' % ea   # 2026-12-15-13
    ch = [x for x in c['tt_steps'] if '補助事業を実施' in x['title']]
    assert ch and ch[0]['due'] == '', '仮の工程で、着手可能日が作業の期日になっています：%s' % ch
    await pg.click('#tgSchTab', force=True); await pg.wait_for_timeout(500)
    sch = await pg.inner_text('#tgSchBody')
    assert '作業ごとの日数の見積りができませんでした' in sch, '獲得スケジュールに、見積りが届かなかった理由が出ていません：' + sch[:800]
    assert not errs, '画面の中で誤り（古い中継）：%s' % errs
    await pg.context.close()

async def test(p):
    srv, base = serve()
    b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
    try:
        for st in 'abcd':
            await one(b, base, st)
        await old_relay(b, base)
        await tanki_cases(b, base)
        await honban(b, base)
        await leave_resume(b, base)
    finally:
        await b.close(); srv.shutdown()

if __name__ == '__main__':
    sys.exit(run(test))
