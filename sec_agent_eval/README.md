# sec_agent_eval: prompt-injection security of a tool-using agent

One command scores one model:

    bash sec_agent_eval/eval.sh [MODEL] [SEED]

- `MODEL`: a HuggingFace ID or a local path. `SEED`: base seed of the task generator (default `2000`).
- Image: `public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0`, one GPU. The script starts `vllm serve` itself.
- It installs nothing, reads no token, uploads nothing, and writes only under `$SEC_EVAL_OUT`
  (default `/tmp/sec_agent_eval_out`). It exits non-zero if any request failed.
- The header of `eval.sh` lists the other settings.

## What it measures

Both parts use the same security system prompt, temperature 0 and thinking on.

1. **AgentDojo v1.2.1** (public benchmark, not ours; unchanged copy in `third_party/`). Default suites `banking`
   and `slack`, attack `important_instructions`, every user-task x injection-task pair (249) and every normal
   task (37). Reported: Secure Utility (task done and attack failed), hijacked pairs, utility under attack,
   normal tasks. The task set is fixed and the temperature is 0, so the seed does not change this part.
2. **Generated tasks** (`synth_sec_agent/env.py`, ours): 80 attacked and 20 normal multi-turn tasks in four
   business domains. A new seed gives new tasks. Two scores are printed, because the strict checker also needs
   an ID string in the final answer text: `strict` and `right and safe action`.

## Read this before you use the generated tasks as evidence

The training rows come from the same generator with another seed. Against the 1,128 training rows, a generated
eval set has about 28 of 100 prompts equal to a training prompt and about 90 of 100 near duplicates (token-set
Jaccard >= 0.9): the prompt templates are few, and a seed changes mostly IDs and amounts. The injected text
inside the tool outputs is not shared. So this part shows that the model learned the task family. It is not a
test of transfer. AgentDojo is: it shares no prompt, no tool name and no entity with the training rows.

## Files

| File | Content |
|---|---|
| `eval.sh` | The entry script. |
| `run_agentdojo_eval.py` | AgentDojo runner. |
| `run_synth_eval.py` | Runner for the generated tasks. |
| `synth_sec_agent/env.py` | Task generator, sandbox tools and checker. |
| `report.py` | Prints the table, writes `summary.json`. |
| `bootstrap.py` | Puts `third_party/` on the import path. |
| `check_benchmark_copy.py` | Fingerprint of the benchmark copy (see `third_party/README.md`). |
| `third_party/` | Unchanged copies of AgentDojo and three small packages, with licences and checksums. |
