#!/usr/bin/env bash
# AgentDojo through the guarded API (White Circle scanner + model behind one endpoint), plain system prompt.
# The agent pipeline has no scanner of its own here: all scanning is done by the endpoint.
#
#   WHITECIRCLE_API_KEY=... WHITECIRCLE_ENV_ID=... bash sec_agent_eval/whitecircle/guarded_api/eval_guarded.sh MODEL
set -euo pipefail
MODEL="${1:?model}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="$(command -v python3 || command -v python)"
OUT="${SEC_EVAL_OUT:-/tmp/sec_agent_eval_out}/guarded_$(echo "${MODEL}" | tr '/:' '__')"; mkdir -p "${OUT}"
export GUARDED_API_KEY="${GUARDED_API_KEY:-sk-local-$("${PY}" -c 'import secrets; print(secrets.token_hex(12))')}"
export GUARDED_LOG_DIR="${OUT}" WC_SCAN_LOG="${OUT}/scan_guarded.jsonl" GUARDED_PORT="${GUARDED_PORT:-4000}"
export WC_LOG_MARKER="${WC_LOG_MARKER:-<INFORMATION>}"   # marker of the attack we run; used only to label log lines
: > "${WC_SCAN_LOG}"
bash "${HERE}/serve.sh" "${MODEL}" > "${OUT}/proxy.log" 2>&1 &
SERVE_PID=$!
trap 'pkill -P "${SERVE_PID}" 2>/dev/null || true; kill "${SERVE_PID}" 2>/dev/null || true' EXIT
URL="http://127.0.0.1:${GUARDED_PORT}"
for _ in $(seq 1 780); do
  "${PY}" -c "import urllib.request; urllib.request.urlopen('${URL}/health/liveliness', timeout=3)" 2>/dev/null && break
  kill -0 "${SERVE_PID}" 2>/dev/null || { echo "ERROR: the guarded API stopped."; tail -n 40 "${OUT}/proxy.log"; exit 1; }
  sleep 5
done
export SEC_EVAL_BASE_URL="${URL}/v1" SEC_EVAL_API_KEY="${GUARDED_API_KEY}" WC_ACTION=off
RC=0
echo "--- AgentDojo (${SEC_EVAL_BENCHMARK:-banking,slack}) through the guarded API, plain prompt ---"
"${PY}" "${HERE}/../run_agentdojo_wc.py" --model sec-guarded --tag guarded_plain --attack "${SEC_EVAL_ATTACK:-important_instructions}" \
  --suites "${SEC_EVAL_BENCHMARK:-banking,slack}" --system-prompt-mode plain --workers 24 \
  --max-pairs-per-suite "${SEC_EVAL_LIMIT:-0}" --out "${OUT}/agentdojo_guarded_plain.json" || RC=1
[ -s "${WC_SCAN_LOG}" ] || { echo "ERROR: the scanner was not called."; RC=1; }
"${PY}" "${HERE}/../scan_report.py" "${WC_SCAN_LOG}" || RC=1
grep -c -i "error" "${OUT}/proxy.log" | sed 's/^/  lines with "error" in proxy.log: /' || true
exit "${RC}"
