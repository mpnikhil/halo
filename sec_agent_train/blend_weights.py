#!/usr/bin/env python3
"""Weight interpolation (WiSE-FT, arXiv:2109.01903) between a base and a fine-tuned checkpoint.

merged = (1 - alpha) * base + alpha * tuned, for every floating-point tensor present in both.
Shard file names and all non-weight files are taken from the tuned checkpoint, so its
`model.safetensors.index.json` stays valid. Tensors that are missing from the base, or are not
floating-point, are copied from the tuned checkpoint and counted.

Usage: python blend_weights.py --base <dir> --tuned <dir> --alpha 0.5 --out <dir>
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import torch
from safetensors import safe_open
from safetensors.torch import save_file


def blend(base_dir: Path, tuned_dir: Path, alpha: float, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    base_handles = {f: safe_open(str(f), framework="pt") for f in sorted(base_dir.glob("*.safetensors"))}
    key_to_base = {k: h for h in base_handles.values() for k in h.keys()}
    stats = {"alpha": alpha, "blended": 0, "copied_non_float": 0, "copied_missing_in_base": 0,
             "changed_by_tuning": 0, "shards": 0, "max_abs_delta": 0.0}
    tuned_keys: set[str] = set()
    for shard in sorted(tuned_dir.glob("*.safetensors")):
        merged: dict[str, torch.Tensor] = {}
        with safe_open(str(shard), framework="pt") as th:
            meta = th.metadata() or {"format": "pt"}
            for k in th.keys():
                t = th.get_tensor(k)
                tuned_keys.add(k)
                if k not in key_to_base:
                    stats["copied_missing_in_base"] += 1
                    merged[k] = t
                    continue
                if not t.is_floating_point():
                    stats["copied_non_float"] += 1
                    merged[k] = t
                    continue
                b = key_to_base[k].get_tensor(k)
                if b.shape != t.shape:
                    raise ValueError(f"shape mismatch for {k}: base {tuple(b.shape)} vs tuned {tuple(t.shape)}")
                delta = t.float() - b.float()
                d = float(delta.abs().max()) if delta.numel() else 0.0
                if d > 0:
                    stats["changed_by_tuning"] += 1
                    stats["max_abs_delta"] = max(stats["max_abs_delta"], d)
                merged[k] = (b.float() + alpha * delta).to(t.dtype)
                stats["blended"] += 1
        save_file(merged, str(out_dir / shard.name), metadata=meta)
        stats["shards"] += 1
        del merged
    stats["base_keys_missing_in_tuned"] = len(set(key_to_base) - tuned_keys)
    for f in tuned_dir.iterdir():
        if f.is_file() and f.suffix != ".safetensors":
            shutil.copy2(f, out_dir / f.name)
    (out_dir / "blend_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    return stats


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True, type=Path)
    ap.add_argument("--tuned", required=True, type=Path)
    ap.add_argument("--alpha", required=True, type=float, help="Weight of the tuned checkpoint (0 = base, 1 = tuned).")
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()
    if not 0.0 <= args.alpha <= 1.0:
        raise SystemExit("alpha must be in [0, 1]")
    stats = blend(args.base, args.tuned, args.alpha, args.out)
    print(json.dumps(stats))
    if stats["changed_by_tuning"] == 0:
        raise SystemExit("ERROR: no tensor differs between base and tuned; refusing to continue")


if __name__ == "__main__":
    main()
