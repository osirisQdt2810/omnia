"""An engine a dead gateway left behind on macOS/Linux, found and cleared before the next start.

omnia-infer starts each model's ``llama-server`` in a process group of its own. When the gateway
stops normally — Stop, Restart, Anki quitting (stdin closes) — it stops them first. When it is
killed outright (SIGKILL, a crash), the engine keeps running, holding the model's memory and its
engine port, and the next gateway refuses to start a model there: "port E is in use (a leftover
engine?)". The learner would see every request fail, from a process nothing on screen accounts
for. On Windows the gateway's job object ends the engines with it, but a moment AFTER the gateway
(the job closes as the gateway goes, and its engines end asynchronously), so for a short while
after a crash or a stop the engine port can still be held; nothing here can stop that listener,
and a start that finds it gives the engine a fresh port.

:class:`LeftoverEngine` runs before each start. It reads the engine port from the home's
``config.toml``; when something listens there, it looks up the listener and stops it — but only
when its command line runs a binary from THIS home (``<home>/bin/llama.cpp/…``), so a process
that is not ours is never touched. When it cannot clear the port (no ``lsof``, another
program's listener), the caller re-runs ``init``, which gives the engine a fresh free port.

:meth:`LeftoverEngine.released` waits for that port to be let go, which is how an uninstall knows
the engine has ended and no longer holds its files.
"""

from __future__ import annotations

import os
import signal
import time
from collections.abc import Callable
from pathlib import Path

from omnia.core.components.config.storage.loader import read_toml
from omnia.core.components.logs import get_logger
from omnia.core.system.native_runtimes.venvs import ProcessRunner

_logger = get_logger("omnia_infer")

_HOST = "127.0.0.1"
#: How long a leftover gets to exit on SIGTERM before it is killed, and the poll in between.
_GRACE_SECONDS = 5.0
_POLL_SECONDS = 0.1


class LeftoverEngine:
    """The engine port of one omnia-infer home, and whatever a dead gateway left on it."""

    def __init__(
        self,
        home: Path,
        runner: ProcessRunner,
        *,
        kill: Callable[[int, int], None] = os.kill,
        posix: bool = os.name != "nt",
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._home = home
        self._runner = runner
        self._kill = kill
        self._posix = posix
        self._clock = clock
        self._sleep = sleep

    def engine_port(self) -> int:
        """The first model's engine port in the home's config (0 when there is none)."""
        try:
            models = read_toml(self._home / "config.toml").get("models")
        except (OSError, ValueError):
            return 0
        if not isinstance(models, list) or not models:
            return 0
        port = models[0].get("port") if isinstance(models[0], dict) else None
        return port if isinstance(port, int) and not isinstance(port, bool) else 0

    def present(self) -> bool:
        """Whether something listens on the engine port while no gateway of ours runs."""
        port = self.engine_port()
        return port > 0 and self._runner.is_listening(_HOST, port)

    def released(self, within: float) -> bool:
        """Whether the engine port is free within ``within`` seconds (True with no engine port).

        A stop returns once the process the manager started is gone; on Windows that is the
        venv launcher, and the gateway and its engine end a moment later through their job
        objects, still holding the engine's binary and its DLLs until they do.
        """
        port = self.engine_port()
        return port <= 0 or self._freed(port, within)

    def clear(self) -> bool:
        """Stop a leftover engine that is provably this home's; True once the port is free.

        False when there is nothing it may stop (Windows, no ``lsof``, a listener that is not
        ours) — the caller then gives the engine a new port instead.
        """
        port = self.engine_port()
        if not self._posix or port <= 0:
            return False
        ours = [pid for pid in self._listeners(port) if self._is_ours(pid)]
        if not ours:
            return False
        _logger.info("omnia_infer: stopping a leftover engine on port %s", port)
        for sig in (signal.SIGTERM, getattr(signal, "SIGKILL", signal.SIGTERM)):
            for pid in ours:
                try:
                    self._kill(pid, sig)
                except ProcessLookupError:
                    continue
                except PermissionError:
                    return False
            if self._freed(port, _GRACE_SECONDS):
                return True
        return False

    def _listeners(self, port: int) -> list[int]:
        """The ids of the processes listening on ``port`` (``lsof``; none without it)."""
        lsof = self._runner.which("lsof")
        if not lsof:
            return []
        code, out = self._runner.run_capture(
            [lsof, "-nP", f"-iTCP:{port}", "-sTCP:LISTEN", "-t"]
        )
        if code != 0:
            return []
        return [int(word) for word in out.split() if word.isdigit()]

    def _is_ours(self, pid: int) -> bool:
        """Whether ``pid`` runs a binary from this home's ``bin`` folder."""
        code, out = self._runner.run_capture(
            ["ps", "-ww", "-o", "command=", "-p", str(pid)]
        )
        if code != 0:
            return False
        return str(self._home / "bin") in out.decode("utf-8", "replace")

    def _freed(self, port: int, within: float) -> bool:
        deadline = self._clock() + within
        while self._runner.is_listening(_HOST, port):
            if self._clock() >= deadline:
                return False
            self._sleep(_POLL_SECONDS)
        return True
