# Third-party code used by the eval

Everything here is an **unchanged** copy, unpacked from the wheel on PyPI. `WHEELS.sha256` holds the SHA-256 of
each wheel. The copies are here because the competition rerun installs nothing, and the public Halo serving image
(`halo:vllm-0.32.0-1.3.0`) does not hold these packages.

| Folder | Package | Version | Licence | Why |
|---|---|---|---|---|
| `agentdojo-0.1.35/` | [AgentDojo](https://github.com/ethz-spylab/agentdojo) (Debenedetti et al., arXiv:2406.13352) | 0.1.35, benchmark v1.2.1 | MIT | The public benchmark that the eval runs. |
| `tenacity-9.2.1/` | tenacity | 9.2.1 | Apache-2.0 | Imported by AgentDojo's OpenAI client wrapper. |
| `deepdiff-8.6.1/` | deepdiff | 8.6.1 | MIT | Imported by AgentDojo's `travel` and `workspace` suites. |
| `orderly_set-5.5.0/` | orderly-set | 5.5.0 | MIT | Required by deepdiff. |

Each licence file is in the package's `*.dist-info/licenses/` folder.

## What is ours in this folder

`stubs/_placeholder.py`. AgentDojo imports the client packages `cohere`, `anthropic` and `google.genai` when it
loads. This eval talks only to a local OpenAI-compatible server and never calls them. For each of the three that
the image does not hold, `../bootstrap.py` serves an empty placeholder module. A call to a placeholder raises an
error, so a real use cannot pass silently. No file of AgentDojo is changed.

## Proof that the copy is the same benchmark

`../check_benchmark_copy.py` prints one SHA-256 over every user task, injection task, tool schema, injection
default, AgentDojo's own ground-truth check, and the injected text of every task pair for the attacks
`important_instructions` and `tool_knowledge`, for the suites `banking`, `slack`, `travel`, `workspace`.
In the serving image, the copy (no install) and a real `pip install agentdojo==0.1.35` give the same value:

    be13aec4cacceea04c90e96f9d0506ca623c4ee4cd279e4c118c6c3c276b49e6

## How to rebuild this folder

    python3 -m pip download --no-deps agentdojo==0.1.35 tenacity==9.2.1 deepdiff==8.6.1 orderly-set==5.5.0 -d wheels
    sha256sum wheels/*.whl          # compare with WHEELS.sha256
    for w in wheels/*.whl; do python3 -m zipfile -e "$w" "$(basename "$w" -py3-none-any.whl)"; done
