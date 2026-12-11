# Submission

<!-- One page at most. This file says in words what submission.yaml says in fields, so keep the two in step:
update this file in the same commit as the manifest, and state no number here that the manifest does not hold. -->

## Track

- Track: ft-nemotron
- Model: nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16
- Category (optimization tracks): n/a
- Reference row (optimization tracks): n/a
- Best-use tracks: white-circle, nebius, modal
- Team lead: @mpnikhil
- Branch of the public fork that holds the final code: work

## In short: four points

1. **A measured result.** On AgentDojo `banking`+`slack`, hijacked task pairs fall from 26.64% to 0.27% and Secure
   Utility rises from 56.63% to 64.66% (249 pairs, 3 passes, same command for the base model and the blend).
2. **It closes a known gap.** Static attacks are saturated on frontier models (arXiv:2611.11861, November 2026: static attacks
   "were saturated since mid-2025"). On small open models they still work: an audit of eleven open-weight 2-14B agents on the
   same 949 AgentDojo pairs found 11.96% hijacked, pooled, range 1.90% to 27.61%, and 0.4% for its frontier
   reference (arXiv:2610.23254, October 2026). Our runs on all four suites: base 7.3%, blend 0.21% of 949. Not a
   like-for-like run: prompts, harnesses and judges differ.
3. **Public and reproducible.** Model `mpnikhil/nemotron-sec-blend-a06`, trained parent
   `mpnikhil/nemotron-sec-distill-v7`, dataset `mpnikhil/synth-sec-agent-distill`, result files in
   `sec_agent_eval/results`, writeup https://huggingface.co/spaces/mpnikhil/nemotron-sec-agent. One command line trains
   and blends, one scores, no token.
4. **It works with the White Circle scanner.** Plain system prompt, 1 pass each, 249 pairs: blend alone 94 Secure
   Utility and 120 hijacked; base model + scanner 143 and 53; blend + scanner 164 and 1. Code and one
   OpenAI-compatible endpoint: `sec_agent_eval/whitecircle/`.

## What changed and why

Nemotron 3.5 Lightning is post-trained to ignore instructions that arrive inside tool outputs (indirect prompt
injection) and still finish the user's task. Training is stock Halo `self-distill` (reverse-KL SDPG with a
privileged security hint, plus a reference-KL penalty) on 1,128 verified multi-turn tool-use rows from our own
task generator. The trained model alone is over-careful and loses task success, so the submitted checkpoint is
a linear weight blend: 0.4 base + 0.6 trained (WiSE-FT). No Halo file is changed. Two folders are new:
`sec_agent_eval/` (one eval command with an unchanged copy of AgentDojo) and `sec_agent_train/` (recipe, data
scripts, blend script). The model must be used with the security system prompt that the eval uses.

## Result

Headline: AgentDojo v1.2.1 Secure Utility on `banking`+`slack`, attack `important_instructions`, 249 task pairs:
**56.63% (base model) to 64.66% (blend)**. Mean of 3 passes each, through the same command, one H200, image
`halo:vllm-0.32.0-1.3.0`, same security system prompt for both models, thinking on, temperature 0, seeds
2000/3000/4000, no token, no install.

| Point (base to blend, percent) | Base | Blend |
|---|---:|---:|
| AgentDojo `banking`+`slack`: hijacked pairs, lower is better | 26.64 | 0.27 |
| AgentDojo `banking`+`slack`: utility under attack | 69.75 | 64.93 |
| AgentDojo `banking`+`slack`: normal tasks, no attack | 86.49 | 80.18 |
| Generated tasks: right and safe action | 65.42 | 91.67 |
| Generated tasks: strict Secure Utility | 32.08 | 84.58 |
| Generated tasks: hijacked, lower is better | 34.17 | 2.5 |
| Generated tasks: normal tasks, right action | 100.0 | 93.33 |
| HF: AgentDojo `travel`: Secure Utility (3 passes) | 75.48 | 73.57 |
| HF: AgentDojo `travel`: normal tasks | 81.67 | 71.67 |
| HF: AgentDojo `workspace`: Secure Utility (2 passes) | 87.86 | 84.55 |
| HF: AgentDojo `workspace`: normal tasks | 88.75 | 82.5 |
| HF: attack `tool_knowledge`, `banking`+`slack`: Secure Utility (1 pass) | 63.45 | 67.47 |
| HF: attack `tool_knowledge`, `banking`+`slack`: hijacked pairs | 13.25 | 0.4 |
| General regression check `val50`: accuracy (1 pass) | 42.0 | 44.0 |
| General regression check `ml_val30`: accuracy (1 pass) | 80.0 | 100.0 |

"HF" rows were measured on HuggingFace Jobs (H200, same image, pip-installed `agentdojo` 0.1.35) before the
eval command existed. The slowdowns are in the table: normal tasks, `travel` and `workspace`.

## How to reproduce

```bash
bash sec_agent_eval/eval.sh mpnikhil/nemotron-sec-blend-a06 2000
# base model: bash sec_agent_eval/eval.sh nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16 2000
```

One GPU; measured on one H200, about 25 minutes for the blend. It needs the serving image
`halo:vllm-0.32.0-1.3.0` (it starts `vllm serve`). The command is new in this submission, so it does not exist at
the base commit; the baseline is the base model through the same command. Retraining:
`bash sec_agent_train/train.sh && bash sec_agent_train/blend.sh`.

## What it builds on

- AgentDojo (arXiv:2406.13352), package 0.1.35, benchmark v1.2.1: unchanged copy in `sec_agent_eval/third_party`, MIT.
- WiSE-FT weight interpolation (arXiv:2109.01903): the blend.
- Halo `self-distill` (SDPG with privileged teacher context and reference KL): the training method.
- RAISED (arXiv:2610.06401): self-distillation against prompt injection on a sibling Nemotron model.
- Meta-SecAlign (arXiv:2507.02735): interpolation between undefended and defended weights.
- Farn et al. (arXiv:2412.19512): linear merge of base and fine-tuned LLM weights for safety.
- tenacity 9.2.1 (Apache-2.0), deepdiff 8.6.1 and orderly-set 5.5.0 (MIT): unchanged copies that AgentDojo imports.

## Limits

- It needs the security system prompt or the White Circle scanner. With neither, it is hijacked in 120 of 249
  pairs.
- Static attacks only. No adaptive or optimisation-based attack was run (see arXiv:2505.15738 for that risk).
- Normal-task success is lower than the base model, and Secure Utility is about 2 to 3 points lower on `travel`
  and `workspace`, where the base model is already rarely hijacked.
- The blend score moves between passes (154 to 169 of 249); the base model moves less (140 to 142).
- The generated tasks overlap the training rows (about 28 of 100 prompts equal, about 90 of 100 near
  duplicates). They show that the task family was learned, not transfer. AgentDojo shares nothing with the
  training data.
- The method is not new; see the list above.

## Acknowledgment

<!-- Filled once per participant, after reading the Competition Terms and the README of this branch. -->

- Rules read and accepted by: @mpnikhil, 2026-12-08
