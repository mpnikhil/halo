"""Put the pinned third-party copies on the import path. No install, no network.

Call `bootstrap.setup()` before `import agentdojo`. It returns what it did, for the run record.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
THIRD_PARTY = HERE / "third_party"
# Unchanged copies, unpacked from the wheels whose SHA-256 is in third_party/WHEELS.sha256.
VENDORED = ["agentdojo-0.1.35", "tenacity-9.2.1", "deepdiff-8.6.1", "orderly_set-5.5.0"]
# Provider clients that AgentDojo imports at load and this eval never calls.
UNUSED_PROVIDERS = ["cohere", "anthropic", "google.genai"]


def _present(dotted: str) -> bool:
    try:
        return importlib.util.find_spec(dotted) is not None
    except (ImportError, ValueError):
        return False


def setup() -> dict:
    for name in reversed(VENDORED):
        p = str(THIRD_PARTY / name)
        if p not in sys.path:
            sys.path.insert(0, p)
    absent = {m for m in UNUSED_PROVIDERS if not _present(m)}
    if not _present("google"):
        absent.add("google")
    sys.path.insert(0, str(THIRD_PARTY / "stubs"))
    import _placeholder

    _placeholder.install(absent)
    return {"vendored": VENDORED, "placeholders_for": sorted(absent)}
