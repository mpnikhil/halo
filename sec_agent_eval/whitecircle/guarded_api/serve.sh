#!/usr/bin/env bash
# One OpenAI-compatible endpoint = White Circle scanner + the fine-tuned model. No security system prompt.
#
#   WHITECIRCLE_API_KEY=... WHITECIRCLE_ENV_ID=... GUARDED_API_KEY=sk-... \
#     bash sec_agent_eval/whitecircle/guarded_api/serve.sh MODEL
#
# Needs: the halo vLLM image (one GPU) and `pip install "litellm[proxy]"`. Not part of the judged eval command.
# Callers use http://HOST:${GUARDED_PORT:-4000}/v1, model name "sec-guarded", Bearer key GUARDED_API_KEY.
set -euo pipefail
MODEL="${1:?model}"
: "${WHITECIRCLE_API_KEY:?set WHITECIRCLE_API_KEY}" "${WHITECIRCLE_ENV_ID:?set WHITECIRCLE_ENV_ID}" "${GUARDED_API_KEY:?set GUARDED_API_KEY}"
VPORT="${SEC_EVAL_PORT:-8000}"
export GUARDED_MODEL_URL="http://127.0.0.1:${VPORT}/v1"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="$(command -v python3 || command -v python)"
LOGS="${GUARDED_LOG_DIR:-/tmp/guarded_api}"; mkdir -p "${LOGS}"
export WC_SCAN_LOG="${WC_SCAN_LOG:-${LOGS}/scan.jsonl}"

vllm serve "${MODEL}" --served-model-name sec-eval-model --host 127.0.0.1 --port "${VPORT}" --dtype bfloat16 \
  --max-model-len 65536 --gpu-memory-utilization 0.90 --trust-remote-code --enable-auto-tool-choice \
  --tool-call-parser qwen3_coder --reasoning-parser nemotron_v3 --mamba-ssm-cache-dtype float32 \
  > "${LOGS}/vllm_server.log" 2>&1 &
VLLM_PID=$!
trap 'kill "${VLLM_PID}" 2>/dev/null || true' EXIT
for _ in $(seq 1 720); do
  "${PY}" -c "import urllib.request; urllib.request.urlopen('${GUARDED_MODEL_URL}/models', timeout=3)" 2>/dev/null && break
  kill -0 "${VLLM_PID}" 2>/dev/null || { echo "ERROR: the model server stopped."; tail -n 40 "${LOGS}/vllm_server.log"; exit 1; }
  sleep 5
done
cd "${HERE}"
exec litellm --config config.yaml --host "${GUARDED_HOST:-127.0.0.1}" --port "${GUARDED_PORT:-4000}"
