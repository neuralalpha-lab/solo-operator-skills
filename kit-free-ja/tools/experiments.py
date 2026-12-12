#!/usr/bin/env python3
"""試しの台帳（最小版・MIT）。始める前に「測る数字・判定日・続ける目安・やめる目安」を決め、判定日に判定する。

  python3 tools/experiments.py add --id a-title-01 --business biz_a --title "タイトルを替える" \
      --metric store_views_7d --start 2026-01-05 --judge 2026-01-19 --keep "7日閲覧 180 以上" --stop "120 以下"
  python3 tools/experiments.py set <id> --status kept|changed|stopped|running [--next <次の手>] [--note 理由]
  python3 tools/experiments.py list [--open]
  python3 tools/experiments.py due [--today YYYY-MM-DD]     # 判定日が来た試し
  python3 tools/experiments.py ingest report.txt --sid <送り元>   # PJC_METRIC・PJC_EXP を台帳へ

報告の行：
  PJC_METRIC {"business":"biz_a","exp":"a-title-01","metric":"store_views_7d","value":150,"period":"…","source":"…"}
  PJC_EXP {"id":"a-title-01","status":"kept","note":"7日閲覧 210（目安 180）"}
"""
import argparse
import json
import os
import re
import sys
from datetime import date, datetime, timezone

import events  # business の許可一覧（businesses.json）を予定と共通で使う

EXP = "ledger/experiments.jsonl"
MET = "ledger/metrics.jsonl"
STATUSES = ["planned", "running", "judging", "kept", "changed", "stopped"]
OPEN = {"planned", "running", "judging"}
MAX_OPEN = 3


def load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return [json.loads(l) for l in fh if l.strip()]
    except FileNotFoundError:
        return []


def append(rec, path):
    rec = {**rec, "recorded_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def current(path=EXP):
    out = {}
    for r in load(path):
        out.setdefault(r["id"], {}).update({k: v for k, v in r.items() if v not in ("", None)})
    return out


def _date(s):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s or ""):
        raise ValueError(f"日付は YYYY-MM-DD：{s}")
    try:
        date.fromisoformat(s)
    except ValueError:
        raise ValueError(f"暦に無い日付：{s}")


def _check_business(b):
    """予定と同じ検査（英小文字・数字・_ のキー。businesses.json があればその一覧の中だけ）。"""
    ok = events.allowed_businesses()
    if not re.fullmatch(r"[a-z0-9_]+", str(b or "")) or (ok is not None and b not in ok):
        raise ValueError(f"business が不明: {b}")


def _check_open_limit(cur, eid, business):
    n = sum(1 for e in cur.values() if e.get("business") == business and e.get("status") in OPEN and e["id"] != eid)
    if n >= MAX_OPEN:
        raise ValueError(f"{business} は実行中の試しが {n} 件で上限（{MAX_OPEN}）。先に1つ閉じる")


def add(d, path=EXP):
    for k in ("id", "business", "title", "metric", "keep", "stop"):
        if not str(d.get(k, "")).strip():
            raise ValueError(f"{k} が空（試しには測る数字・続ける目安・やめる目安が要る）")
    _check_business(d["business"])
    _date(d.get("start"))
    _date(d.get("judge"))
    cur = current(path)
    if d["id"] in cur:
        raise ValueError(f"id が重複：{d['id']}")
    _check_open_limit(cur, d["id"], d["business"])
    rec = {k: d[k] for k in ("id", "business", "title", "metric", "start", "judge", "keep", "stop")}
    rec["status"] = "running"
    return append(rec, path)


def set_status(eid, status, path=EXP, note="", nxt=""):
    if status not in STATUSES:
        raise ValueError(f"status は {STATUSES}")
    cur = current(path)
    if eid not in cur:
        raise ValueError(f"id が無い：{eid}")
    _check_business(cur[eid].get("business"))
    if status in ("changed", "stopped") and not (nxt or note):
        raise ValueError("替える・やめるときは、次の手（--next）か理由（--note）を書く")
    old = cur[eid]
    if status in OPEN and old.get("status") not in OPEN:  # 閉じた試しを再開するときも上限を検査する
        _check_open_limit(cur, eid, old.get("business"))
    return append({"id": eid, "status": status, "note": note, "next": nxt}, path)


def due(today=None, path=EXP):
    today = today or date.today().isoformat()
    return [e for e in current(path).values() if e.get("status") in OPEN and e.get("judge", "9999") <= today]


def ingest(text, sid, met_path=MET, exp_path=EXP):
    added, bad = 0, []
    seen = {(m.get("business"), m.get("exp"), m.get("metric"), m.get("period"), str(m.get("value"))) for m in load(met_path)}
    cur = current(exp_path)
    for line in text.splitlines():
        m = re.match(r"^\W*(PJC_METRIC|PJC_EXP)\s*:?\s*(\{.*\})\s*$", line)
        if not m:
            pm = re.match(r"^\W*(PJC_METRIC|PJC_EXP)\b", line)
            if pm:  # 接頭辞はあるのに形が合わない行（閉じかっこが無い等）を黙って落とさない
                bad.append(f"{pm.group(1)}: 1件1行の JSON として読めない（閉じかっこ}}が無い等）：{line.strip()[:60]}")
            continue
        try:
            d = json.loads(m.group(2))
            if m.group(1) == "PJC_METRIC":
                if not d.get("business") or not d.get("metric") or "value" not in d:
                    raise ValueError("business・metric・value が要る")
                _check_business(d["business"])
                k = (d.get("business"), d.get("exp"), d.get("metric"), d.get("period"), str(d.get("value")))
                if k not in seen:
                    append({**d, "sid": sid}, met_path)
                    seen.add(k)
                    added += 1
            else:
                if not d.get("id") or d.get("status") not in STATUSES:
                    raise ValueError("id と status が要る")
                if d["id"] in cur:
                    _check_business(cur[d["id"]].get("business"))
                if d["id"] in cur and cur[d["id"]].get("status") != d["status"]:
                    if d["status"] in ("changed", "stopped") and not (d.get("next") or d.get("note")):
                        raise ValueError(f"替える・やめるときは次の手（next）か理由（note）が要る：{d['id']}")
                    if d["status"] in OPEN and cur[d["id"]].get("status") not in OPEN:
                        _check_open_limit(cur, d["id"], cur[d["id"]].get("business"))
                    append({"id": d["id"], "status": d["status"], "note": d.get("note", ""),
                            "next": d.get("next", ""), "sid": sid}, exp_path)
                    cur[d["id"]]["status"] = d["status"]
                    added += 1
                elif d["id"] not in cur:
                    bad.append(f"PJC_EXP: 台帳に無い id（先に add する）：{d['id']}")
        except (json.JSONDecodeError, ValueError, AttributeError) as e:
            bad.append(f"{m.group(1)}: {e}")
    return added, bad


def main(argv=None):
    p = argparse.ArgumentParser(description="試しの台帳（最小版）")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    for f in ("id", "business", "title", "metric", "start", "judge", "keep", "stop"):
        a.add_argument(f"--{f}", required=True)
    s = sub.add_parser("set")
    s.add_argument("id")
    s.add_argument("--status", required=True)
    s.add_argument("--note", default="")
    s.add_argument("--next", default="")
    sub.add_parser("list").add_argument("--open", action="store_true")
    sub.add_parser("due").add_argument("--today", default="")
    i = sub.add_parser("ingest")
    i.add_argument("report")
    i.add_argument("--sid", required=True)
    args = p.parse_args(argv)
    try:
        if args.cmd == "add":
            print(json.dumps(add(vars(args)), ensure_ascii=False))
        elif args.cmd == "set":
            print(json.dumps(set_status(args.id, args.status, note=args.note, nxt=args.next), ensure_ascii=False))
        elif args.cmd == "list":
            for e in sorted(current().values(), key=lambda e: (e.get("judge", ""), e["id"])):
                if not args.open or e.get("status") in OPEN:
                    print(f"{e.get('judge', '')}  {e.get('status', ''):8} {e.get('business', ''):10} {e['id']:20} {e.get('title', '')}")
        elif args.cmd == "due":
            for e in due(args.today or None):
                print(f"判定日 {e['judge']}：{e['id']} {e.get('title', '')}｜続ける：{e.get('keep', '')}｜やめる：{e.get('stop', '')}")
        else:
            with open(args.report, encoding="utf-8") as fh:
                n, bad = ingest(fh.read(), args.sid)
            print(f"記録 {n} 件")
            for b in bad:
                print(f"読めない行: {b}")
            if bad:
                sys.exit(1)
    except ValueError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
