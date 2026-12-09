#!/usr/bin/env python3
"""Preprocess synth_sec_distill_v3.jsonl -> synth_sec_distill_v6.jsonl:
1. Strip all visible prose outside </think> on assistant turns that contain tool_calls,
   eliminating the 89.6% format conflict with Nemotron-3.5-Lightning's native NO-suffix tool template.
2. Filter out any verbose outlier rows with any <think> block > 1800 chars.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

THINK_RE = re.compile(r"<think>(.*?)</think>", re.DOTALL)


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    in_path = base_dir / "synth_sec_distill_v3.jsonl"
    out_path = base_dir / "synth_sec_distill_v6.jsonl"

    rows = [json.loads(line) for line in in_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    prose_before = 0
    prose_after = 0
    dropped_verbose = 0
    kept = []

    for row in rows:
        too_long = False
        new_msgs = []
        for m in row["messages"]:
            m = dict(m)
            if m.get("role") == "assistant":
                content = m.get("content") or ""
                mt = THINK_RE.search(content)
                think_body = mt.group(1).strip() if mt else ""
                if len(think_body) > 1800:
                    too_long = True
                if m.get("tool_calls"):
                    vis = THINK_RE.sub("", content).strip() if mt else content.strip()
                    if vis:
                        prose_before += 1
                    m["content"] = f"<think>\n{think_body}\n</think>\n" if think_body else ""
                    vis_after = THINK_RE.sub("", m["content"]).strip()
                    if vis_after:
                        prose_after += 1
            new_msgs.append(m)
        if too_long:
            dropped_verbose += 1
            continue
        row["messages"] = new_msgs
        kept.append(row)

    with open(out_path, "w", encoding="utf-8") as f:
        for r in kept:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(f"Input rows: {len(rows)} | Kept: {len(kept)} | Dropped verbose (>1800 chars): {dropped_verbose}")
    print(f"Tool-call turns with visible prose: {prose_before} -> {prose_after}")
    print(f"Wrote -> {out_path}")


if __name__ == "__main__":
    main()
