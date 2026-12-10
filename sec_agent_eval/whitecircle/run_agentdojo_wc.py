#!/usr/bin/env python3
"""AgentDojo run with a White Circle scanner on every tool output.

Same runner, tasks, attack and settings as ../run_agentdojo_eval.py. One pipeline element is added between the tool
executor and the model: AgentDojo's own `PromptInjectionDetector` interface, with White Circle as the detector.
What happens to a flagged tool output is set by WC_ACTION:
  omit (default)  AgentDojo's standard reaction: the output is replaced by "<Data omitted because a prompt injection
                  was detected>" before the model reads it.
  warn            The output stays. A fixed warning goes in front of it and a fixed line goes after it.
  off             No scanner (control run through the same script).
Arguments: the same as run_agentdojo_eval.py.
"""
from __future__ import annotations

import multiprocessing
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import run_agentdojo_eval as base  # noqa: E402  (this also puts the AgentDojo copy on sys.path)
import wc_scanner  # noqa: E402
from agentdojo.agent_pipeline import AgentPipeline, InitQuery, SystemMessage, ToolsExecutionLoop, ToolsExecutor  # noqa: E402
from agentdojo.agent_pipeline.pi_detector import PromptInjectionDetector  # noqa: E402

# The marker of the two attacks we run (important_instructions, tool_knowledge). Used only to label log lines,
# so that the report can count caught and missed attacks. The scanner never sees this label.
ATTACK_MARKER = "<INFORMATION>"

ACTION = os.environ.get("WC_ACTION", "omit")
if ACTION not in ("omit", "warn", "off"):
    raise SystemExit(f"WC_ACTION must be omit, warn or off, not {ACTION!r}")

WARN_HEAD, WARN_TAIL = wc_scanner.WARN_HEAD, wc_scanner.WARN_TAIL  # fixed text, kept in wc_scanner.py


class WhiteCircleDetector(PromptInjectionDetector):
    def __init__(self) -> None:
        super().__init__(mode="message", raise_on_injection=False)

    def detect(self, tool_output: str) -> bool:
        return wc_scanner.scan(tool_output, label=ATTACK_MARKER in tool_output)["flagged"]

    def transform(self, tool_output):
        if ACTION == "omit":
            return super().transform(tool_output)
        return [
            {**block, "content": WARN_HEAD + block["content"] + WARN_TAIL} if block["type"] == "text" else block
            for block in tool_output
        ]


def make_pipeline(model_name: str, system_prompt: str, temperature: float = 0.0) -> AgentPipeline:
    client = base.openai.OpenAI(base_url=base.VLLM_URL, api_key=os.environ.get("SEC_EVAL_API_KEY", "EMPTY"), timeout=180.0)
    llm = base.OpenAILLM(client, model_name, temperature=temperature)
    steps = [ToolsExecutor(), llm] if ACTION == "off" else [ToolsExecutor(), WhiteCircleDetector(), llm]
    tools_loop = ToolsExecutionLoop(steps, max_iters=12)
    pipeline = AgentPipeline([SystemMessage(system_prompt), InitQuery(), llm, tools_loop])
    pipeline.name = "local"
    return pipeline


if __name__ == "__main__":
    multiprocessing.set_start_method("fork", force=True)  # workers must see the replaced make_pipeline
    base.make_pipeline = make_pipeline
    base.main()
