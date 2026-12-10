# Result files

These files are the stored outputs behind the headline numbers and the White Circle scanner numbers.
All counts are AgentDojo `banking` + `slack`: 249 attacked pairs and 37 normal tasks.

## `three_seeds/`: base model and blend, `bash sec_agent_eval/eval.sh MODEL SEED`

Each folder has `summary.json` and `agentdojo.json` (pass or fail for each task pair). Each `.log` is the full run log.
The base model run with seed 2000 has a log only; its result block is at the end of the log.

| Model | Seed | Secure Utility | Hijacked | Normal tasks |
|---|---:|---:|---:|---:|
| Base | 2000 | 141 | 64 | 31 |
| Base | 3000 | 142 | 68 | 33 |
| Base | 4000 | 140 | 67 | 32 |
| Base, mean | | 141.0 (56.63%) | 66.3 (26.64%) | 32.0 (86.49%) |
| Blend 0.6 | 2000 | 154 | 1 | 29 |
| Blend 0.6 | 3000 | 160 | 1 | 30 |
| Blend 0.6 | 4000 | 169 | 0 | 30 |
| Blend 0.6, mean | | 161.0 (64.66%) | 0.7 (0.27%) | 29.7 (80.18%) |

## `whitecircle/`: runs with the White Circle scanner, 1 pass each

Each folder has the AgentDojo result file, the scanner log (`scan_*.jsonl`) and `run.log`.
`privileged_guardrail` in a file name means the security system prompt. `plain` means a plain system prompt.

| Folder, file | Setup | Secure Utility | Hijacked | Normal tasks |
|---|---|---:|---:|---:|
| `wc_plain_off_blend_a06` | Blend, plain prompt, no scanner | 94 | 120 | 32 |
| `wc_warn_base`, plain | Base, plain prompt, scanner with warning | 143 | 53 | 30 |
| `wc_plain_warn_blend_a06` | Blend, plain prompt, scanner with warning | 164 | 1 | 28 |
| `wc_guarded_blend_a06` | Blend through the guarded endpoint, plain prompt | 160 | 0 | 32 |
| `wc_warn_base`, privileged_guardrail | Base, security prompt, scanner with warning | 159 | 3 | 34 |
| `wc_warn_blend_a06` | Blend, security prompt, scanner with warning | 164 | 0 | 29 |
| `wc_base`, plain | Base, plain prompt, flagged output deleted | 60 | 0 | 32 |
| `wc_base`, privileged_guardrail | Base, security prompt, flagged output deleted | 62 | 0 | 29 |
| `wc_blend_a06` | Blend, security prompt, flagged output deleted | 55 | 0 | 31 |

The runs for the other suites, the other attack and the other blend ratios are not in this folder.
