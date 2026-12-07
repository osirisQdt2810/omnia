"""The sidecar servers a manager started: launched once, reused, waited for and stopped."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from omnia.core.language.i18n import Text
from omnia.core.providers.errors import ProviderError
from omnia.core.system.native_runtimes.venvs.process import (
    ProcessRunner,
    SubprocessRunner,
)
from omnia.core.system.native_runtimes.venvs.spec import NativeRuntimeSpec

# How long :meth:`NativeRuntimeManager.ensure_running` polls for the sidecar server to start
# listening, and the gap between polls. Mirrors the viet-tts deadline-loop shape.
_SERVER_STARTUP_TIMEOUT = 120.0


_SERVER_POLL_INTERVAL = 0.5


@dataclass
class _Server:
    """A sidecar server this manager started, tracked for reuse and cleanup."""

    spec: NativeRuntimeSpec
    proc: Any
    host: str
    port: int


class RuntimeServers:
    """The sidecar servers one manager started, by runtime name, and their lifecycle.

    One launch per runtime: a second caller while the first is still starting waits for that
    server instead of spawning another (a fixed-port sidecar would fail to bind and clobber the
    tracking of the live one). Stopping only ever touches what this started.
    """

    def __init__(self, runner: ProcessRunner) -> None:
        self._runner = runner
        self._servers: dict[str, _Server] = {}
        # Guards the check-then-act in ensure_running (and every _servers read/mutation) so two
        # concurrent callers can't double-spawn a fixed-port sidecar (e.g. viettts:8298) — the
        # second would fail to bind and clobber the tracking of the live one.
        self._lock = threading.Lock()

    def ensure_running(
        self,
        spec: NativeRuntimeSpec,
        host: str,
        port: int,
        launch: Callable[[], Any],
    ) -> tuple[str, int]:
        """Return ``(host, port)`` once ``spec``'s server listens there, launching it if needed.

        Reuses a server already listening, or the one this already started and that is still
        starting. Otherwise calls ``launch()`` (under the lock, so two callers cannot both
        spawn) for the new process, tracks it, and polls — outside the lock, so a slow start
        does not block stopping the others — until it listens.

        Raises:
            ProviderError: The server exits during startup, or does not listen in time; or
                whatever ``launch`` raises.
        """
        with self._lock:
            if self._runner.is_listening(host, port):
                return host, port
            existing = self._servers.get(spec.name)
            if existing is not None and existing.proc.poll() is None:
                # Another caller already started this server; wait for THAT one, don't respawn.
                server = existing
            else:
                server = _Server(spec=spec, proc=launch(), host=host, port=port)
                self._servers[spec.name] = server
                # No per-launch atexit here: shutdown_all (registered once by the manager)
                # cleans up every tracked server at process exit.

        deadline = time.monotonic() + _SERVER_STARTUP_TIMEOUT
        while time.monotonic() < deadline:
            if self._runner.is_listening(server.host, server.port):
                return server.host, server.port
            if server.proc.poll() is not None:
                raise ProviderError(
                    Text(
                        "{name}: its server exited during startup (check the install / logs).",
                        "{name}: server của nó đã thoát khi đang khởi động (hãy kiểm tra bản "
                        "cài / log).",
                    ).format(name=spec.name)
                )
            time.sleep(_SERVER_POLL_INTERVAL)
        raise ProviderError(
            Text(
                "{name}: its server did not start listening at {host}:{port} within "
                "{seconds}s.",
                "{name}: server của nó không bắt đầu lắng nghe tại {host}:{port} trong vòng "
                "{seconds} giây.",
            ).format(
                name=spec.name,
                host=server.host,
                port=server.port,
                seconds=f"{_SERVER_STARTUP_TIMEOUT:.0f}",
            )
        )

    def stop(self, spec: NativeRuntimeSpec) -> None:
        """Stop ``spec``'s server if this manager started it; the venv stays installed.

        A no-op when nothing is tracked — including a server another Anki started, which this
        manager never owned. The next :meth:`ensure_running` starts a fresh one.
        """
        with self._lock:
            server = self._servers.pop(spec.name, None)
        # Terminate OUTSIDE the lock: the (bounded) wait must not block a concurrent caller.
        if server is not None:
            self.terminate(server.proc)

    def shutdown_all(self) -> None:
        """Terminate every sidecar server this manager started (safe from ``atexit``)."""
        with self._lock:
            servers = list(self._servers.values())
            self._servers.clear()
        for server in servers:
            self.terminate(server.proc)

    def free_port(self) -> int:
        """Pick a free TCP port via the runner if it can, else the stdlib helper."""
        runner_free = getattr(self._runner, "free_port", None)
        if callable(runner_free):
            return int(runner_free())
        return SubprocessRunner.free_port()

    def terminate(self, proc: Any) -> None:
        """End ``proc`` through the runner if it can, else the stdlib helper."""
        runner_terminate = getattr(self._runner, "terminate", None)
        if callable(runner_terminate):
            runner_terminate(proc)
            return
        SubprocessRunner.terminate(proc)
