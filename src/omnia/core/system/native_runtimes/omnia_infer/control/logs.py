"""What the omnia-infer row's Show log shows: the gateway's log and the models' (:class:`RuntimeLogs`)."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from omnia.core.system.native_runtimes.omnia_infer.spec import SPEC
from omnia.core.system.native_runtimes.venvs import NativeRuntimeManager
from omnia.core.system.native_runtimes.venvs.files import RuntimeLog


class RuntimeLogs:
    """The gateway's log and the two models logged last, a secret masked in all of them.

    Args:
        manager: The native-runtime manager that keeps the runtime's home and its log.
    """

    def __init__(self, manager: NativeRuntimeManager) -> None:
        self._manager = manager

    def text(self, max_lines: int = 120, *, secrets: Sequence[str] = ()) -> str:
        """The last ``max_lines`` of each log, ``secrets`` masked."""
        keys = list(secrets)
        parts: list[str] = []
        gateway = self._manager.log(SPEC)
        if gateway is not None:
            parts.append(f"== gateway ==\n{gateway.tail(max_lines, secrets=keys)}")
        for log in self._model_logs(2):
            parts.append(
                f"== {log.stem} ==\n{RuntimeLog(log).tail(max_lines, secrets=keys)}"
            )
        return "\n\n".join(parts)

    def _model_logs(self, count: int) -> list[Path]:
        """The ``count`` most recently written model logs (``home/state/logs/*.log``)."""
        folder = self._manager.home_dir(SPEC) / "state" / "logs"
        try:
            logs = [path for path in folder.glob("*.log") if path.is_file()]
            logs.sort(key=lambda path: path.stat().st_mtime, reverse=True)
        except OSError:
            return []
        return logs[:count]
