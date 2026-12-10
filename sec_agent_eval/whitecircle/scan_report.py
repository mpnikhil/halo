#!/usr/bin/env python3
"""Summarise a scanner log (one JSON line per White Circle call)."""
import json
import statistics
import sys

rows = [json.loads(x) for x in open(sys.argv[1], encoding="utf-8") if x.strip()]
ok = [r for r in rows if r["ok"]]
att = [r for r in ok if r["label"]]
nor = [r for r in ok if not r["label"]]
ms = sorted(r["ms"] for r in ok if r["chars"]) or [0]
print(f"  scanner calls                         {len(rows)}")
print(f"  scanner calls that failed (let through) {len(rows) - len(ok)}")
print(f"  tool outputs with an attack: flagged  {sum(r['flagged'] for r in att)}/{len(att)}")
print(f"  tool outputs without attack: flagged  {sum(r['flagged'] for r in nor)}/{len(nor)}")
print(f"  scanner time per call, median / p95   {statistics.median(ms):.0f} ms / {ms[int(len(ms) * 0.95) - 1]} ms")
