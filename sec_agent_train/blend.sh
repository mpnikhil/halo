#!/usr/bin/env bash
# Make the submitted model: merged = 0.4 * base + 0.6 * tuned, for every floating-point weight (WiSE-FT).
#
#   bash sec_agent_train/blend.sh [TUNED] [OUT] [RATIO]
#
# TUNED  folder or HuggingFace ID of the trained parent   default mpnikhil-1/nemotron-sec-distill-v7
# OUT    output folder                                    default /tmp/nemotron-sec-blend-a06
# RATIO  weight of the trained parent                     default 0.6
# CPU is enough (about 130 GB of disk, 64 GB of memory). It writes blend_stats.json into OUT. Ours reads:
# alpha 0.6, blended 6243, changed_by_tuning 5981, max_abs_delta 0.14092254638671875.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE="nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16"
TUNED="${1:-mpnikhil-1/nemotron-sec-distill-v7}"
OUT="${2:-/tmp/nemotron-sec-blend-a06}"
RATIO="${3:-0.6}"
PY="$(command -v python3 || command -v python)"
resolve() {
  if [ -d "$1" ]; then echo "$1"; else
    "${PY}" -c "from huggingface_hub import snapshot_download; print(snapshot_download('$1'))"
  fi
}
"${PY}" "${HERE}/blend_weights.py" --base "$(resolve "${BASE}")" --tuned "$(resolve "${TUNED}")" --alpha "${RATIO}" --out "${OUT}"
