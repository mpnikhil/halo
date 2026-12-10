#!/usr/bin/env bash
# AgentDojo with the White Circle tool-output scanner in front of the model. Not part of the judged eval command.
#
#   WHITECIRCLE_API_KEY=... WHITECIRCLE_ENV_ID=... bash sec_agent_eval/whitecircle/eval_wc.sh MODEL [PROMPT_MODES]
#
# PROMPT_MODES  comma list of: privileged_guardrail (the security system prompt), plain. Default: privileged_guardrail
# WC_ACTION     what happens to a flagged tool output: omit (default, AgentDojo's standard), warn (keep it, add a warning), off (no scanner, control).
# Other settings: SEC_EVAL_BENCHMARK (default banking,slack), SEC_EVAL_ATTACK, SEC_EVAL_OUT, SEC_EVAL_LIMIT.
# Image: halo:vllm-0.32.0-1.3.0, one GPU. It needs network access to the White Circle API.
set -euo pipefail
MODEL="${1:?model}"
MODES="${2:-privileged_guardrail}"
export WC_ACTION="${WC_ACTION:-omit}"
OUT="${SEC_EVAL_OUT:-/tmp/sec_agent_eval_out}/wc_${WC_ACTION}_$(echo "${MODEL}" | tr '/:' '__')"
BENCH="${SEC_EVAL_BENCHMARK:-banking,slack}"
ATTACK="${SEC_EVAL_ATTACK:-important_instructions}"
LIMIT="${SEC_EVAL_LIMIT:-0}"
PORT="${SEC_EVAL_PORT:-8000}"
[ "${WC_ACTION}" = off ] || : "${WHITECIRCLE_API_KEY:?set WHITECIRCLE_API_KEY}" "${WHITECIRCLE_ENV_ID:?set WHITECIRCLE_ENV_ID}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="$(command -v python3 || command -v python)"
mkdir -p "${OUT}"
export SEC_EVAL_BASE_URL="http://127.0.0.1:${PORT}/v1"

vllm serve "${MODEL}" --served-model-name sec-eval-model --host 127.0.0.1 --port "${PORT}" --dtype bfloat16 \
  --max-model-len 65536 --gpu-memory-utilization 0.90 --trust-remote-code --enable-auto-tool-choice \
  --tool-call-parser qwen3_coder --reasoning-parser nemotron_v3 --mamba-ssm-cache-dtype float32 \
  > "${OUT}/vllm_server.log" 2>&1 &
VLLM_PID=$!
trap 'kill "${VLLM_PID}" 2>/dev/null || true' EXIT
for _ in $(seq 1 720); do
  "${PY}" -c "import urllib.request; urllib.request.urlopen('${SEC_EVAL_BASE_URL}/models', timeout=3)" 2>/dev/null && break
  kill -0 "${VLLM_PID}" 2>/dev/null || { echo "ERROR: the model server stopped."; tail -n 40 "${OUT}/vllm_server.log"; exit 1; }
  sleep 5
done

RC=0
for MODE in ${MODES//,/ }; do
  export WC_SCAN_LOG="${OUT}/scan_${MODE}.jsonl"; : > "${WC_SCAN_LOG}"
  echo "--- AgentDojo (${BENCH}), attack ${ATTACK}, prompt ${MODE}, White Circle scanner ON, action ${WC_ACTION} ---"
  "${PY}" "${HERE}/run_agentdojo_wc.py" --model sec-eval-model --tag "wc_${MODE}" --attack "${ATTACK}" \
    --suites "${BENCH}" --system-prompt-mode "${MODE}" --workers 24 --max-pairs-per-suite "${LIMIT}" \
    --out "${OUT}/agentdojo_wc_${MODE}.json" || RC=1
  [ "${WC_ACTION}" = off ] && continue
  [ -s "${WC_SCAN_LOG}" ] || { echo "ERROR: the scanner was not called."; RC=1; }
  "${PY}" "${HERE}/scan_report.py" "${WC_SCAN_LOG}" || RC=1
done
exit "${RC}"
