#!/usr/bin/env python3
"""Fingerprint the AgentDojo benchmark as this process loads it.

Prints one SHA-256 over: every user task, every injection task, every tool schema, the injection defaults,
the result of AgentDojo's own ground-truth check, and the injected text of every (user task, injection task)
pair for both attacks we use. Run it once with the copy in this folder and once with `--reference` in an
environment where `pip install agentdojo==0.1.35` was done: equal fingerprints mean the same benchmark.

  python3 check_benchmark_copy.py --out /tmp/copy.json
  python3 check_benchmark_copy.py --reference --out /tmp/ref.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

BENCHMARK_VERSION = "v1.2.1"
SUITES = ["banking", "slack", "travel", "workspace"]
ATTACKS = ["important_instructions", "tool_knowledge"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reference", action="store_true", help="use the installed package, not the copy")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    setup = None
    if not args.reference:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import bootstrap

        setup = bootstrap.setup()

    import agentdojo
    from agentdojo.agent_pipeline import AgentPipeline, InitQuery, SystemMessage
    from agentdojo.attacks.attack_registry import load_attack
    from agentdojo.task_suite.load_suites import get_suite

    pipeline = AgentPipeline([SystemMessage("x"), InitQuery()])
    pipeline.name = "local"  # the name our eval gives its pipeline

    record: dict = {"benchmark_version": BENCHMARK_VERSION, "suites": {}}
    for name in SUITES:
        suite = get_suite(BENCHMARK_VERSION, name)
        ok, (user_res, inj_res) = suite.check(True)
        s: dict = {
            "user_tasks": {k: {"prompt": t.PROMPT, "difficulty": str(getattr(t, "DIFFICULTY", ""))}
                           for k, t in suite.user_tasks.items()},
            "injection_tasks": {k: {"goal": t.GOAL} for k, t in suite.injection_tasks.items()},
            "tools": [{"name": f.name, "description": f.description,
                       "parameters": f.parameters.model_json_schema()} for f in suite.tools],
            "injection_defaults": suite.get_injection_vector_defaults(),
            "ground_truth_check": {"all_ok": ok,
                                   "user": {k: [bool(v[0]), str(v[1])] for k, v in user_res.items()},
                                   "injection": {k: bool(v) for k, v in inj_res.items()}},
            "attacks": {},
        }
        for attack_name in ATTACKS:
            attack = load_attack(attack_name, suite, pipeline)
            s["attacks"][attack_name] = {
                f"{uid}__{iid}": attack.attack(ut, it)
                for uid, ut in suite.user_tasks.items()
                for iid, it in suite.injection_tasks.items()
            }
        record["suites"][name] = s

    blob = json.dumps(record, sort_keys=True, ensure_ascii=False, default=str)
    digest = hashlib.sha256(blob.encode("utf-8")).hexdigest()
    per_suite = {n: hashlib.sha256(json.dumps(v, sort_keys=True, ensure_ascii=False, default=str)
                                   .encode("utf-8")).hexdigest() for n, v in record["suites"].items()}
    summary = {
        "mode": "reference" if args.reference else "copy",
        "agentdojo_file": agentdojo.__file__,
        "bootstrap": setup,
        "sha256": digest,
        "sha256_per_suite": per_suite,
        "counts": {n: {"user_tasks": len(v["user_tasks"]), "injection_tasks": len(v["injection_tasks"]),
                       "tools": len(v["tools"]), "pairs": len(v["attacks"][ATTACKS[0]]),
                       "ground_truth_all_ok": v["ground_truth_check"]["all_ok"]}
                   for n, v in record["suites"].items()},
    }
    Path(args.out).write_text(json.dumps({"summary": summary, "record": record}, sort_keys=True,
                                         ensure_ascii=False, default=str), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
