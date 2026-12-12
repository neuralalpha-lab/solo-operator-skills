#!/usr/bin/env python3
"""予定・できごとの台帳（最小版・MIT）。報告の最後の PJC_EVENT 行を ledger/events.jsonl に入れる。

  python3 tools/events.py ingest report.txt --sid <送り元> --task <タスク名>
  python3 tools/events.py list [--since 2026-01-01]

行の形（1件1行の JSON）：
  PJC_EVENT {"business":"biz_a","kind":"launch","title":"無料の見本の公開","date":"2026-01-15","status":"done","note":""}
同じ business・kind・title・date は、最新の status だけを見る（scheduled → done のように更新される）。
business は英小文字・数字・_ のキー。決まった一覧で縛りたいときは businesses.json（["biz_a","biz_b"]）を置く（予定・試しの登録・数字の取り込みのすべてに効く）。
予定の更新は business・kind・title・date の4項目が同じ行を同じ予定とみなし、最新の status だけを見る。
"""
import argparse
import json
import os
import re
from datetime import datetime, timezone

LEDGER = "ledger/events.jsonl"
KINDS = {"interview", "deadline", "decision", "launch", "application", "contract", "review", "other"}
STATUSES = {"scheduled", "done", "skipped", "moved", "cancelled", "waiting"}


def allowed_businesses(path="businesses.json"):
    try:
        with open(path, encoding="utf-8") as fh:
            return set(json.load(fh))
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def load(path=LEDGER):
    try:
        with open(path, encoding="utf-8") as fh:
            return [json.loads(l) for l in fh if l.strip()]
    except FileNotFoundError:
        return []


def append(rec, path=LEDGER):
    rec = {**rec, "recorded_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def validate(d):
    ok = allowed_businesses()
    b = str(d.get("business", ""))
    if not re.fullmatch(r"[a-z0-9_]+", b) or (ok is not None and b not in ok):
        raise ValueError(f"business が不明: {b}")
    if d.get("kind") not in KINDS:
        raise ValueError(f"kind が不明: {d.get('kind')}")
    if d.get("status") not in STATUSES:
        raise ValueError(f"status が不明: {d.get('status')}")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(d.get("date", ""))):
        raise ValueError("date は YYYY-MM-DD")
    try:
        datetime.strptime(str(d["date"]), "%Y-%m-%d")
    except ValueError:
        raise ValueError(f"暦に無い日付：{d['date']}")
    if not str(d.get("title", "")).strip():
        raise ValueError("title が空")
    out = {k: str(d[k]) for k in ("business", "kind", "title", "date", "status")}
    if d.get("note"):
        out["note"] = str(d["note"])
    return out


def reason(e):
    """読めなかった理由を日本語で返す（英語の例外名を先に出さない）。"""
    if isinstance(e, json.JSONDecodeError):
        return f"JSON として読めない（{e.pos + 1} 文字目あたり。かっこ・引用符・カンマを確かめる）"
    if isinstance(e, (TypeError, AttributeError)):
        return "行の形が違う（1件1行の JSON で書く）"
    return str(e)


def parse(text):
    good, bad = [], []
    for line in text.splitlines():
        m = re.match(r"^\W*PJC_EVENT\s*:?\s*(.*)", line)
        if not m:
            continue
        try:
            good.append(validate(json.loads(m.group(1))))
        except (json.JSONDecodeError, ValueError, TypeError, AttributeError) as e:
            bad.append(reason(e))
    return good, bad


def key(r):
    return (r["business"], r["kind"], r["title"], r["date"])


def latest(rows):
    out = {}
    for r in rows:
        out[key(r)] = r
    return sorted(out.values(), key=lambda r: (r["date"], r["business"], r["title"]))


def ingest(text, task, sid, path=LEDGER):
    good, bad = parse(text)
    cur = {key(r): r["status"] for r in latest(load(path))}
    added = []
    for g in good:
        if cur.get(key(g)) == g["status"]:
            continue
        cur[key(g)] = g["status"]
        added.append(append({**g, "task": task, "sid": sid}, path))
    return added, bad


def main(argv=None):
    p = argparse.ArgumentParser(description="予定・できごとの台帳（最小版）")
    sub = p.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("ingest")
    i.add_argument("report")
    i.add_argument("--sid", required=True)
    i.add_argument("--task", required=True)
    sub.add_parser("list").add_argument("--since", default="")
    a = p.parse_args(argv)
    if a.cmd == "ingest":
        with open(a.report, encoding="utf-8") as fh:
            added, bad = ingest(fh.read(), a.task, a.sid)
        for r in added:
            print(f"記録: {r['date']} {r['business']} {r['title']} → {r['status']}")
        for b in bad:
            print(f"読めない PJC_EVENT 行: {b}")
        if bad:
            raise SystemExit(1)
    else:
        for r in latest(load()):
            if r["date"] >= a.since:
                print(f"{r['date']}  {r['status']:<9} {r['business']:<10} {r['kind']:<11} {r['title']}")


if __name__ == "__main__":
    main()
