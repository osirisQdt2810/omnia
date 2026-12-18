"""A checked source executed as a fresh module of its own (:class:`UserModule`).

Pure: no ``aqt``/``anki`` imports. The module is registered in ``sys.modules`` under its name
BEFORE the code runs: pydantic v1 resolves a model's annotations through
``sys.modules[cls.__module__]`` while the class is created, so a model defined by the code
would otherwise fail to build.
"""

from __future__ import annotations

import sys
from types import ModuleType


class UserModule:
    """Executes one source as a module named ``name``, attributed to ``filename``."""

    @staticmethod
    def execute(code: str, name: str, filename: str) -> ModuleType:
        """Run ``code`` as module ``name`` and return it (whatever the code raises, raises).

        A module of the same name left from an earlier run is replaced, so an edited source
        takes effect without a restart.
        """
        module = ModuleType(name)
        module.__file__ = filename
        sys.modules[name] = module
        exec(compile(code, filename, "exec"), module.__dict__)
        return module

    @staticmethod
    def forget(name: str) -> None:
        """Drop module ``name`` from ``sys.modules`` (safe when it is not there)."""
        sys.modules.pop(name, None)
