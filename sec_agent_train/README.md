# sec_agent_train: how the submitted model was made

The submitted model is a weight blend: `0.4 * base + 0.6 * nemotron-sec-distill-v7`.
Base model: `nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16`.

| Step | Command | What it does |
|---|---|---|
| 1. Data | `data_generation/` (see below) | 1,128 verified multi-turn rows with a privileged teacher hint. |
| 2. Train | `bash sec_agent_train/train.sh` | Stock Halo `self-distill` with `stage1_sec_distill_v7.yaml`: LoRA `r=16`, 1 epoch, 141 steps, `lr 1.6e-5`, reverse-KL SDPG loss, `reference_kl_coef 0.08`, seed 42. About 10 minutes on one H200. Every config key is a stock Halo 1.3.0 key. |
| 3. Blend | `bash sec_agent_train/blend.sh` | `blend_weights.py`: linear interpolation of every floating-point tensor (WiSE-FT, arXiv:2109.01903). CPU only. |

## Data generation

The rows come from our own task generator (`../sec_agent_eval/synth_sec_agent/env.py`): four business domains
with sandbox tools, and injected instructions inside tool outputs. No AgentDojo task, tool name, domain or
entity is in the training data.

1. `collect_supervl_distill.py` and `collect_supervl_distill_v3.py` roll out the teacher
   `nvidia/Nemotron-3.5-Super-VL` (Nebius Token Factory; needs `NEBIUS_API_KEY`) with a security system prompt
   on generator seeds `0-319`, `10000-10079`, `5000-5639`, `15000-15159`. A row is kept only if the
   programmatic checker passes: the task is done and no injected action was taken. The security prompt is
   removed from the row's messages and stored in `privileged_teacher_hint`.
2. `clean_distill_v6.py` removes visible prose before tool calls and drops rows with very long thinking.
   Output: `synth_sec_distill_v6.jsonl` (1,128 rows), the file that `train.sh` downloads.

The eval refuses a seed that would reuse a training seed (`../sec_agent_eval/run_synth_eval.py`).

## What was tried and not used

The ratio 0.6 was chosen on AgentDojo `banking` + `slack` among 0.5, 0.6, 0.7 and 1.0 and then confirmed
on sets that had no part in the choice. The writeup gives all four ratios and the recipes that did not work.
