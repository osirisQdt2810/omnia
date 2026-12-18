"""A runtime that is a managed venv and nothing more (:class:`VenvRuntime`).

Installing builds its venv and pip-installs its pins; uninstalling deletes the venv. The generic
Native-runtimes switch drives exactly this. A runtime with a lifecycle of its own (omnia-infer
installs and serves) is a :class:`~.contract.NativeRuntime` with a row of its own instead.

Pure: no ``aqt``/``anki``; the manager is injectable, so tests script it.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Optional

from omnia.core.system.native_runtimes.contract import NativeRuntime
from omnia.core.system.native_runtimes.venvs import VenvManager, default_manager


class VenvRuntime(NativeRuntime):
    """A native runtime installed, checked and removed through its :class:`VenvManager`.

    Args:
        venv: The manager to drive; the process-wide one by default, resolved on first use so
            building a runtime never touches Anki's paths.
    """

    def __init__(self, venv: Optional[VenvManager] = None) -> None:
        self._venv = venv

    @property
    def manager(self) -> VenvManager:
        """The manager this runtime drives."""
        return self._venv or default_manager()

    def is_installed(self) -> bool:
        """Whether its venv is installed; a manager that cannot reach its folder says no."""
        try:
            return self.manager.is_installed(self.spec)
        except OSError:
            return False

    def install(self, on_progress: Optional[Callable[[str], None]] = None) -> None:
        """Build the venv and install its pins (slow: run it off the Qt thread)."""
        self.manager.ensure_installed(self.spec, on_progress=on_progress)

    def uninstall(self) -> list[Path]:
        """Stop what runs in the venv and delete it; return what could not be deleted."""
        return self.manager.uninstall(self.spec)

    def venv_dir(self) -> Path:
        """Where its venv lives."""
        return self.manager.venv_dir(self.spec)
