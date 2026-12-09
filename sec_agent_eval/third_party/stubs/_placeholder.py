"""Placeholders for model-provider client packages that AgentDojo imports and this eval never calls.

AgentDojo 0.1.35 imports `cohere`, `anthropic` and `google.genai` at module load. This eval talks only to a
local OpenAI-compatible server, so those clients are never used. The public Halo image does not hold all of
them and the rerun installs nothing, so `bootstrap.py` puts these placeholders on the path only for a
package that is absent. Every name resolves to an empty Exception subclass: valid in a type hint and in an
`except` clause. Calling one raises, so a real use cannot pass silently.
"""
from __future__ import annotations

import importlib
import importlib.abc
import importlib.machinery
import sys
import types


class _AbsentMeta(type):
    """Attribute access on a placeholder class gives another placeholder (for example `types.Type.STRING`)."""

    def __getattr__(cls, name: str):
        if name.startswith("__"):
            raise AttributeError(name)
        return _AbsentMeta(name, (_Absent,), {"__module__": cls.__module__})


class _Absent(Exception, metaclass=_AbsentMeta):
    """Stands for a name of a provider package that is not installed."""

    def __init__(self, *args, **kwargs):
        raise RuntimeError(
            f"{type(self).__module__}.{type(self).__name__} is a placeholder: the provider package is not "
            "installed, and this eval does not use it."
        )


def _module_getattr(module_name: str):
    cache: dict[str, type] = {}

    def __getattr__(name: str):
        if name.startswith("__"):
            raise AttributeError(name)
        if name.islower():
            # A lower-case name is a submodule (`from google.genai import types`).
            return importlib.import_module(f"{module_name}.{name}")
        if name not in cache:
            cache[name] = _AbsentMeta(name, (_Absent,), {"__module__": module_name})
        return cache[name]

    return __getattr__


class _Finder(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def __init__(self, roots: set[str]):
        self.roots = roots

    def find_spec(self, name, path=None, target=None):
        if any(name == r or name.startswith(r + ".") for r in self.roots):
            return importlib.machinery.ModuleSpec(name, self, is_package=True)
        return None

    def create_module(self, spec):
        module = types.ModuleType(spec.name)
        module.__path__ = []
        module.__getattr__ = _module_getattr(spec.name)
        return module

    def exec_module(self, module):
        return None


def install(roots: set[str]) -> None:
    """Serve placeholder modules for the given dotted roots (for example {"cohere", "google.genai"})."""
    if roots:
        sys.meta_path.append(_Finder(set(roots)))
