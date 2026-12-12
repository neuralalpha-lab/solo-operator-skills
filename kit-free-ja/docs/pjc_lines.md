# PJC 行の書式（無料版）

AI のセッションに、報告の**最後**に1件1行の JSON を書かせる。人が読む本文はそのまま、機械が読む行だけを決まった形にする。
これだけで「どこかの会話に書いてあったはずの数字・予定」が台帳に残り、あとから数えられる。

## 決まり
- 1件1行。改行しない。分からないことは書かない（推測で埋めない）
- 「見て0だった（計測0）」と「見られなかった（未取得）」を分ける。見られなかったら行を書かず、本文に「未取得（理由）」
- 秘密（トークン・パスワード・メールアドレス・口座）は書かない

## PJC_EVENT（予定の結果・決まったこと・公開したこと）
```
PJC_EVENT {"business":"biz_a","kind":"launch","title":"無料の見本の公開","date":"2026-01-12","status":"done","note":"戻し方：非公開に切り替え"}
```
- kind：interview / deadline / decision / launch / application / contract / review / other
- status：scheduled / done / skipped / moved / cancelled / waiting
- 予定は scheduled で1回。結果が出たら、同じ business・kind・title・date で status を変えて書く（この4項目が同じ行を同じ予定とみなす）
- 日程が変わったとき：元の日の行を `moved`、新しい日の行を `scheduled` で書く（date が違うので別の予定として追える）
```
PJC_EVENT {"business":"biz_a","kind":"interview","title":"面談","date":"2026-01-20","status":"moved","note":"1/27 に延期"}
PJC_EVENT {"business":"biz_a","kind":"interview","title":"面談","date":"2026-01-27","status":"scheduled"}
```

## PJC_METRIC（試しの判定に使う数字）
```
PJC_METRIC {"business":"biz_a","exp":"a-title-01","metric":"store_views_7d","value":150,"period":"2026-01-06〜01-12","source":"ストアの管理画面"}
```

## PJC_EXP（試しの状態）
```
PJC_EXP {"id":"a-title-01","status":"kept","note":"7日閲覧 210（目安 180）"}
PJC_EXP {"id":"a-title-01","status":"stopped","note":"目安を割った","next":"a-intro-02"}
```
- やめる・替えるときは、次の手（next）か理由（note）のどちらかを必ず書く（どちらも無い行は受け付けない）
- 試しの id は、先に `tools/experiments.py add` で登録したものを使う（無料版は未登録の id を受け付けない）

## 事業部の CLAUDE.md に足す文（例）
```
報告の最後に、PJC 行（PJC_EVENT・PJC_METRIC・PJC_EXP）を1件1行の JSON で書く。見ていない数字は書かない。
business は biz_a。試しの id は、登録済みのものを使う。
```

有料版には、このほかに PJC_REVENUE（売上）・PJC_ASK（オーナーに決めてほしいこと）・PJC_TO（事業部どうしの連絡）・PJC_RESULT（定時タスクの結果）の形と、それを読む道具があります。
