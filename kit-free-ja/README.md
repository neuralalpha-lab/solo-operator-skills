# AI社員の運用キット v3 — 無料版

**Claude のセッションを何本も動かして副業や小さな事業を回している人が、「数字と予定がどこかの会話に埋もれる」「効かない手をやめ時が分からないまま続ける」を防ぐための、いちばん小さな部品。**
報告の最後に決まった1行（PJC 行）を書かせ、それを台帳に入れて、試しを判定日に判定するところまで。
標準ライブラリだけの Python 2本とひな形です。

## 中身
| 場所 | 中身 |
|---|---|
| `docs/pjc_lines.md` | PJC 行の書式（PJC_EVENT・PJC_METRIC・PJC_EXP）と、事業部の CLAUDE.md に足す文 |
| `tools/events.py` | 予定・できごとの台帳（予定→済み を追う、同じ行は重ねない） |
| `tools/experiments.py` | 試しの台帳（やめる目安が無いと登録できない、同時は1事業3件まで、判定日が来たものを出す、やめるときは次の手か理由が要る） |
| `templates/experiments.example.jsonl` | 試しの台帳のひな形（架空の例） |
| `tests/` | テスト |

## 始め方（目安の所要時間：数分。計測した時間ではありません）
このフォルダの中でそのまま打てます（台帳は、実行したフォルダの `ledger/` に作られます）。
```
python3 -m unittest discover -s tests -q            # OK と出れば動く
python3 tools/experiments.py add --id a-first --business biz_a --title "タイトルを替える" \
  --metric store_views_7d --start 2026-01-05 --judge 2026-01-19 --keep "7日閲覧 180 以上" --stop "120 以下"
python3 tools/events.py ingest templates/report.example.txt --sid SID-A-EXAMPLE --task daily
python3 tools/experiments.py ingest templates/report.example.txt --sid SID-A-EXAMPLE
python3 tools/experiments.py due --today 2026-01-19  # 判定日が来た試し
```
- 期待する結果：events は「記録: 2026-01-05 biz_a ストアのタイトル変更 → done」、experiments は「記録 1 件」（PJC_METRIC が1件。PJC_EXP の status は登録済みと同じ running なので記録されない）、due は「判定日 2026-01-19：a-first …」を1行出す
- `templates/report.example.txt` が、報告の書き方の見本です。自分で試すときは、報告を `report.txt` に保存し、`--sid` に送り元の ID、`--task` にタスク名を書いて同じコマンドを打ちます。試しの id は、先に `add` で登録したもの（上の例では `a-first`）と同じにします。無料版は、未登録の id の PJC_EXP を受け付けません
- 読めない行（閉じかっこの無い行を含む）があると、道具は「読めない行」を表示して終了コード 1 で終わります。読めた行は台帳に入ります
- business のキーを決まった一覧で縛りたいときは、作業フォルダに `businesses.json`（例 `["biz_a","biz_b"]`）を置く。予定・試しの登録・数字の取り込み・状態変更（`set`・PJC_EXP）のすべてで、一覧にないキーは受け付けません。登録後に一覧から外した事業の試しにも適用されます
- 同時の上限（3件）は事業ごとで、登録のときも、閉じた試しを再開するときも（報告からの再開を含む）検査します。やめる・替えるときは、次の手（`--next`）か理由（`--note`）のどちらかが要ります（報告の行も同じ）

## 有料版との違い
無料版は「書く→台帳に入れる→判定日を知る」まで。有料版（個人利用ライセンス・作者の Gumroad ストアで販売）には次が入っています：
- 決まりのひな形（自律の段階 L0・L1・L2・L2+・L3、事前の確認が要るもの（L3）の線引き、COO を ID で見分けるなりすまし防止）
- 連絡係（定期タスク）の手順と道具：変わったセッションだけ読む、事業部どうしの連絡の配達、承認を名乗る連絡を同じ事業部の中でも止める
- 毎朝の利益会議、月1回のやめる会議、公開前の点検、健康チェック（止まった仕組みを見つける）の手順と道具
- 売上・経費・状況の一枚・販路の週の表の道具、Claude のスキル4つ、事業の憲章のひな形

## 正直な注意
- 作者は自分の小さな事業の運用のためにこの仕組みを作りました。売上が増えるかどうかは約束しません
- 台帳に秘密（鍵・トークン・パスワード）を書かないでください

## ライセンス
MIT（`LICENSE`）。
