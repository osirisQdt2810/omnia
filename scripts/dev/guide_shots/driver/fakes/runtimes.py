"""Native runtimes shown installed, and omnia-infer shown running, from a canned state.

The AI settings' Native runtimes rows read what is on disk (a runtime's venv and its install
marker) and the omnia-infer row reads its runtime's live state (the port, the process). A guide
shows them installed and running without installing anything: for the length of a shot,
:class:`CannedRuntimes` answers those two questions on the process-wide manager and runtime
(their own instances, nothing patched on a class) from the shot's ``fakes``, and takes the
answers back afterwards. Nothing is installed, started or downloaded.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any
from urllib.parse import urlsplit

#: What the omnia-infer row shows once installed (ADR-068): a placeholder address and key (the
#: row hides the key behind dots until Show is pressed), and a fixed platform line.
_ADDRESS = "http://localhost:8765/v1"
_KEY = "omnia-guide-shots-key"
_PLATFORM = "Darwin arm64"
#: The ``desired`` each faked state reads as (what the learner last asked the runtime for).
_DESIRED = {
    "not_installed": "",
    "idle": "running",
    "running": "running",
    "stopped": "stopped",
}


class CannedRuntimes:
    """Answers "is it installed?" and "where does omnia-infer stand?" for one shot."""

    def __init__(self, manager: Any) -> None:
        """Args:
        manager: The plugin manager (its configuration repository).
        """
        self._manager = manager
        self._patched: list[tuple[Any, str]] = []

    def apply(self, installed: Sequence[str], omnia_infer: str) -> None:
        """Show ``installed`` as installed, and the omnia-infer row as ``omnia_infer``.

        Args:
            installed: Native runtime names (``audio``…).
            omnia_infer: One of the schema's ``OMNIA_INFER_STATES``; ``""`` leaves it real.

        Raises:
            ValueError: A name no native runtime is registered under.
        """
        if installed:
            self._installed(set(installed))
        if omnia_infer:
            self._omnia_infer(omnia_infer)

    def withdraw(self) -> None:
        """Let every instance answer for itself again."""
        for instance, name in self._patched:
            instance.__dict__.pop(name, None)
        self._patched.clear()

    def _installed(self, names: set[str]) -> None:
        from omnia.core.system.native_runtimes.venvs import default_manager
        from omnia.core.system.native_runtimes.venvs.spec import native_runtime

        unknown = sorted(name for name in names if native_runtime(name) is None)
        if unknown:
            raise ValueError(f"no native runtime is called {unknown}")
        manager = default_manager()
        real = manager.is_installed
        self._patch(
            manager, "is_installed", lambda spec: spec.name in names or real(spec)
        )

    def _omnia_infer(self, state: str) -> None:
        from omnia.core.system.native_runtimes.omnia_infer import (
            OmniaInferSettings,
            OmniaInferSetup,
            RuntimeStatus,
            ServedEndpoints,
            SetupState,
            default_runtime,
        )

        repo = self._manager.config
        setup = SetupState(state)
        # Installed, whether or not it runs now: the row shows where to reach it.
        installed = state in ("idle", "running", "stopped")
        status = RuntimeStatus(
            state=setup,
            allowed=OmniaInferSetup(setup).allowed(),
            desired=_DESIRED[state],
            port=OmniaInferSettings(repo).read().port,
            address=_ADDRESS if installed else "",
            key=_KEY if installed else "",
            platform=_PLATFORM,
        )
        runtime = default_runtime(repo)
        self._patch(runtime, "status", lambda: status)
        if installed:
            # An endpoint at its address is this computer's omnia-infer (ADR-068).
            port = urlsplit(_ADDRESS).port or 0
            self._patch(
                runtime, "serves", lambda url: ServedEndpoints.points_at(url, port)
            )

    def _patch(self, instance: Any, name: str, answer: Any) -> None:
        """Answer ``name`` on ``instance`` alone (its class is untouched)."""
        setattr(instance, name, answer)
        self._patched.append((instance, name))
