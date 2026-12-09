#!/usr/bin/env bash
# Train the parent model `nemotron-sec-distill-v7` with stock Halo self-distillation (SDPG, reverse KL to the
# model's own output under a privileged security hint, plus a reference-KL penalty to the base model).
#
#   bash sec_agent_train/train.sh
#
# Image: public.ecr.aws/whitecircle/halo:hopper-1.3.0, one GPU (we used one H200; about 10 minutes, 141 steps).
# It installs nothing and logs to no service. The dataset is public; no token is needed.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATASET_REPO="${SEC_TRAIN_DATASET:-mpnikhil-1/synth-sec-agent-distill}"
PY="$(command -v python3 || command -v python)"
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
mkdir -p /tmp/halo_data /tmp/checkpoints

if [ ! -f /tmp/halo_data/synth_sec_distill_v6.jsonl ]; then
  "${PY}" - << PY
from huggingface_hub import hf_hub_download
import shutil
p = hf_hub_download("${DATASET_REPO}", "synth_sec_distill_v6.jsonl", repo_type="dataset")
shutil.copy(p, "/tmp/halo_data/synth_sec_distill_v6.jsonl")
PY
fi

halo launch self-distill "${HERE}/stage1_sec_distill_v7.yaml" --nproc 1
echo "Checkpoint: $(ls -d /tmp/checkpoints/nemotron_sec_distill_v7/checkpoint-* 2>/dev/null | sort -V | tail -n 1)"
