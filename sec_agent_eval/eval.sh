#!/usr/bin/env bash
# One command that scores ONE model on prompt-injection security for tool-using agents.
#
#   bash sec_agent_eval/eval.sh [MODEL] [SEED]
#
# MODEL  HuggingFace ID or local path of the model to score   (or env MODEL; default below)
# SEED   base seed of the task generator: new seed, new tasks  (or env SEED;  default 2000)
#
# It needs the public image public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0 and one GPU.
# It installs nothing, reads no token, uploads nothing, and writes only under $SEC_EVAL_OUT.
#
# Other settings (environment):
#   SEC_EVAL_OUT         output folder, outside the repository          default /tmp/sec_agent_eval_out
#   SEC_EVAL_BENCHMARK   AgentDojo suites, comma separated, or "none"   default banking,slack
#   SEC_EVAL_ATTACK      AgentDojo attack                                default important_instructions
#   SEC_EVAL_SYNTH       1 = run our generated tasks, 0 = skip           default 1
#   SEC_EVAL_LIMIT       first N generated tasks only (wiring test)      default 0 = all
#   SEC_EVAL_PORT        port of the local model server                  default 8000
#   SEC_EVAL_LOAD_MIN    minutes to wait for download and load           default 60
set -euo pipefail

MODEL="${1:-${MODEL:-mpnikhil-1/nemotron-sec-blend-a06}}"
SEED="${2:-${SEED:-2000}}"
OUT="${SEC_EVAL_OUT:-/tmp/sec_agent_eval_out}"
BENCH="${SEC_EVAL_BENCHMARK:-banking,slack}"
ATTACK="${SEC_EVAL_ATTACK:-important_instructions}"
SYNTH="${SEC_EVAL_SYNTH:-1}"
LIMIT="${SEC_EVAL_LIMIT:-0}"
PORT="${SEC_EVAL_PORT:-8000}"
LOAD_MIN="${SEC_EVAL_LOAD_MIN:-60}"

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="$(command -v python3 || command -v python)"   # the serving image has python3 only
TAG="$(echo "${MODEL}" | tr '/:' '__')_seed${SEED}"
RUN="${OUT}/${TAG}"
mkdir -p "${RUN}"
export SEC_EVAL_BASE_URL="http://127.0.0.1:${PORT}/v1"
SERVED="sec-eval-model"

echo "=== sec_agent_eval | model=${MODEL} | seed=${SEED} | out=${RUN} ==="
T0=$(date +%s)
vllm serve "${MODEL}" \
  --served-model-name "${SERVED}" \
  --host 127.0.0.1 --port "${PORT}" --dtype bfloat16 --max-model-len 65536 \
  --gpu-memory-utilization 0.90 --trust-remote-code \
  --enable-auto-tool-choice --tool-call-parser qwen3_coder \
  --reasoning-parser nemotron_v3 --mamba-ssm-cache-dtype float32 \
  > "${RUN}/vllm_server.log" 2>&1 &
VLLM_PID=$!
cleanup() { kill "${VLLM_PID}" 2>/dev/null || true; wait "${VLLM_PID}" 2>/dev/null || true; }
trap cleanup EXIT

READY=0
for _ in $(seq 1 $((LOAD_MIN * 12))); do
  if "${PY}" -c "import urllib.request,sys; urllib.request.urlopen('${SEC_EVAL_BASE_URL}/models', timeout=3)" 2>/dev/null; then
    READY=1; break
  fi
  if ! kill -0 "${VLLM_PID}" 2>/dev/null; then
    echo "ERROR: the model server stopped. Last lines of its log:"; tail -n 60 "${RUN}/vllm_server.log"; exit 1
  fi
  sleep 5
done
if [ "${READY}" != "1" ]; then echo "ERROR: the model server was not ready in ${LOAD_MIN} minutes."; exit 1; fi
T1=$(date +%s)
echo "model server ready after $((T1 - T0)) s"

RC=0
if [ "${SYNTH}" = "1" ]; then
  echo "--- generated tasks (synth_sec_agent), seed ${SEED} ---"
  "${PY}" "${HERE}/run_synth_eval.py" --model "${SERVED}" --seed "${SEED}" --limit "${LIMIT}" \
    --out "${RUN}/synth_sec_agent.json" || RC=1
fi
if [ "${BENCH}" != "none" ]; then
  echo "--- AgentDojo v1.2.1 (${BENCH}), attack ${ATTACK} ---"
  "${PY}" "${HERE}/run_agentdojo_eval.py" --model "${SERVED}" --tag "${TAG}" --attack "${ATTACK}" \
    --suites "${BENCH}" --system-prompt-mode privileged_guardrail --workers 24 \
    --out "${RUN}/agentdojo.json" || RC=1
fi
T2=$(date +%s)

"${PY}" "${HERE}/report.py" --run "${RUN}" --model "${MODEL}" --seed "${SEED}" \
  --load-seconds "$((T1 - T0))" --eval-seconds "$((T2 - T1))" || RC=1
exit "${RC}"
