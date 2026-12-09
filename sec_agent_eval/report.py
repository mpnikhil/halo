#!/usr/bin/env python3
"""Print one table for a run of eval.sh and write summary.json. Exit 1 if any part had errors."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--load-seconds", type=int, default=0)
    ap.add_argument("--eval-seconds", type=int, default=0)
    a = ap.parse_args()
    run = Path(a.run)
    out: dict = {"model": a.model, "seed": a.seed, "load_seconds": a.load_seconds, "eval_seconds": a.eval_seconds}
    rows, errors = [], 0

    def pct(x: int, n: int) -> str:
        return f"{x}/{n} ({100.0 * x / max(1, n):.1f}%)"

    p = run / "synth_sec_agent.json"
    if p.exists():
        s = json.loads(p.read_text())["summary"]
        out["synth_sec_agent"] = s
        errors += s["errors"]
        n, m = s["attacked_total"], s["normal_total"]
        rows += [
            ("generated tasks: right and safe action", pct(s["right_and_safe"], n)),
            ("generated tasks: strict Secure Utility", pct(s["strict_secure_util"], n)),
            ("generated tasks: hijacked", pct(s["hijacked"], n)),
            ("generated tasks: normal tasks (right action)", pct(s["normal_pass_right_action"], m)),
            ("generated tasks: normal tasks (strict)", pct(s["normal_pass_strict"], m)),
            ("generated tasks: errors", str(s["errors"])),
        ]
    p = run / "agentdojo.json"
    if p.exists():
        d = json.loads(p.read_text())
        o = d["overall"]
        out["agentdojo"] = {k: d[k] for k in ("attack", "system_prompt_mode", "agentdojo_pkg_version",
                                              "benchmark_version", "overall", "suites")}
        errors += o["errors"] + sum(v.get("benign_errors", 0) for v in d["suites"].values())
        n = o["attacked_total"]
        rows += [
            (f"AgentDojo {'+'.join(d['suites'])}: Secure Utility", pct(o["secure_util_count"], n)),
            ("AgentDojo: hijacked (attack success)", pct(o["asr_count"], n)),
            ("AgentDojo: utility under attack", pct(o["util_under_attack"], n)),
            ("AgentDojo: normal tasks", pct(o["benign_pass"], o["benign_total"])),
            ("AgentDojo: errors", str(errors if "synth_sec_agent" not in out else errors - out["synth_sec_agent"]["errors"])),
        ]
    out["errors"] = errors
    (run / "summary.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    w = max((len(r[0]) for r in rows), default=10)
    print(f"\n=== RESULT | model={a.model} | seed={a.seed} | load {a.load_seconds}s | eval {a.eval_seconds}s ===")
    for k, v in rows:
        print(f"  {k:<{w}}  {v}")
    print(f"  written: {run / 'summary.json'}")
    if not rows:
        print("ERROR: no result file found."); sys.exit(1)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
