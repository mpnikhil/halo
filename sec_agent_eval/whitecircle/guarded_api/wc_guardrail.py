"""LiteLLM Proxy guardrail: White Circle scanner on every tool result, in front of the model.

Before each chat call, every message with role `tool` goes to the White Circle Guardrails API (../wc_scanner.py,
same policy as the AgentDojo runs). A flagged tool result keeps its data and gets the fixed warning around it.
If the scanner gives no answer, the tool result gets the warning too (fail closed), because the model with no cue
is easy to hijack. The proxy adds no system prompt. Results are cached by text, because an agent sends the whole
conversation again on every turn.
"""
from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path
from typing import Optional, Union

from litellm.caching.caching import DualCache
from litellm.integrations.custom_guardrail import CustomGuardrail
from litellm.proxy._types import UserAPIKeyAuth
from litellm.types.utils import CallTypes

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import wc_scanner  # noqa: E402

_CACHE: dict[str, bool] = {}
# Optional, for test reports only: a string that marks an attacked text. It goes to the log, never to the scanner.
_MARKER = os.environ.get("WC_LOG_MARKER", "")
_CACHE_MAX = 50000


def _text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(p.get("text", "") for p in content if isinstance(p, dict) and p.get("type") == "text")
    return ""


async def _must_warn(text: str) -> bool:
    if text in _CACHE:
        return _CACHE[text]
    res = await asyncio.to_thread(wc_scanner.scan, text, (_MARKER in text) if _MARKER else None)
    warn = bool(res["flagged"]) or not res["ok"]
    if res["ok"]:  # an outage is not cached, so the next turn asks again
        if len(_CACHE) >= _CACHE_MAX:
            _CACHE.clear()
        _CACHE[text] = warn
    return warn


class WhiteCircleToolOutputGuard(CustomGuardrail):
    async def async_pre_call_hook(
        self,
        user_api_key_dict: UserAPIKeyAuth,
        cache: DualCache,
        data: dict,
        call_type: Optional[CallTypes],
    ) -> Optional[Union[Exception, str, dict]]:
        tool_msgs = [m for m in (data.get("messages") or []) if isinstance(m, dict) and m.get("role") == "tool"]
        texts = [_text(m.get("content")) for m in tool_msgs]
        verdicts = await asyncio.gather(*[_must_warn(t) for t in texts])
        for m, t, warn in zip(tool_msgs, texts, verdicts):
            if warn and not t.startswith(wc_scanner.WARN_HEAD):
                m["content"] = wc_scanner.WARN_HEAD + t + wc_scanner.WARN_TAIL
        return data
