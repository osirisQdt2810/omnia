"""omnia-infer's command line, run in its venv: one method per command Omnia uses.

Every command is ``{python} -m omnia_infer <command> … --home {home}`` through
:meth:`NativeRuntimeManager.run_tool`, which streams the output lines and can kill a command the
learner cancelled. The contract is omnia-infer 0.3.0's:

* exit 0 done; 1 refused or failed (the reason on stderr as ``omnia-infer: …``, and for the
  fetch commands also a JSON ``{"event": "error", "message"}`` line); 2 a usage mistake;
* ``engines fetch`` / ``models fetch`` print ``{"event": "download", "name", "done", "total"}``
  at most every 0.25 s and at the end of each file, then ``{"event": "ready", "path"}``;
* ``init`` prints one ``{"event": "ready", …, "port", "engine_port", "backend"}``;
* ``capabilities --json`` prints the report (indented, over several lines);
* ``token adopt omnia --stdin`` reads the token from stdin and prints nothing.

The token only ever travels on stdin: an argument is visible to every process on the machine,
and nothing here logs a command's argv, stdin or output.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from omnia.core.i18n import Text
from omnia.core.logging import get_logger
from omnia.core.providers.errors import ProviderError
from omnia.core.runtime.native_runtime import NativeRuntimeManager, NativeRuntimeSpec
from omnia.core.runtime.omnia_infer.capabilities import ServerCapabilities
from omnia.core.runtime.omnia_infer.spec import SPEC, TOKEN_NAME

_logger = get_logger("omnia_infer")

#: The prefix omnia-infer puts on the line that says why a command failed.
_REFUSAL = "omnia-infer: "


class InstallCancelledError(ProviderError):
    """The learner pressed Cancel while a command ran; it was killed, nothing is kept."""

    def __init__(self) -> None:
        super().__init__(Text("The install was cancelled.", "Đã hủy việc cài đặt."))


@dataclass(frozen=True)
class Download:
    """One progress line of a fetch: ``done`` of ``total`` bytes of ``name``."""

    name: str
    done: int
    total: int

    @property
    def percent(self) -> int:
        """Whole percent done (0 while the size is unknown)."""
        return min(100, self.done * 100 // self.total) if self.total > 0 else 0


@dataclass(frozen=True)
class InitReport:
    """What ``init`` wrote: the mode, its llama.cpp backend, the model and both ports."""

    mode: str
    backend: str
    model: str
    port: int
    engine_port: int


class OmniaInferCli:
    """The omnia-infer commands Omnia runs, in the installed runtime's venv."""

    def __init__(
        self, manager: NativeRuntimeManager, spec: NativeRuntimeSpec = SPEC
    ) -> None:
        self._manager = manager
        self._spec = spec

    def capabilities(
        self, *, cancelled: Callable[[], bool] | None = None
    ) -> ServerCapabilities:
        """What this machine can run (needs no server, creates nothing)."""
        output = self._run(
            ["capabilities", "--json"],
            Text("read what this computer can run", "đọc khả năng của máy tính này"),
            cancelled=cancelled,
        )
        text = output.decode("utf-8", "replace")
        start = text.find("{")
        try:
            report, _ = json.JSONDecoder().raw_decode(
                text[start:] if start >= 0 else ""
            )
        except ValueError as exc:
            raise ProviderError(
                Text(
                    "omnia-infer answered with no capability report.",
                    "omnia-infer không trả về báo cáo khả năng của máy.",
                )
            ) from exc
        return ServerCapabilities.parse(report if isinstance(report, dict) else {})

    def init(
        self,
        *,
        mode: str,
        model: str,
        port: int,
        cancelled: Callable[[], bool] | None = None,
    ) -> InitReport:
        """Write the home's config for ``mode`` and ``model``, the gateway on ``port``.

        Re-running it is how a mode or model is switched, and how an engine port a dead
        gateway's engine still holds is replaced (``init`` picks a free one each time).
        """
        output = self._run(
            ["init", "--mode", mode, "--model", model, "--port", str(port)],
            Text("set up {mode} mode", "thiết lập chế độ {mode}").format(
                mode=mode.upper()
            ),
            cancelled=cancelled,
        )
        ready = _last_event(output, "ready")
        return InitReport(
            mode=str(ready.get("mode") or mode),
            backend=str(ready.get("backend") or ""),
            model=str(ready.get("model") or model),
            port=_int(ready.get("port")) or port,
            engine_port=_int(ready.get("engine_port")),
        )

    def fetch_engine(
        self,
        backend: str,
        *,
        progress: Callable[[Download], None],
        cancelled: Callable[[], bool] | None = None,
    ) -> None:
        """Download (or confirm) the pinned llama.cpp build for ``backend``."""
        self._run(
            ["engines", "fetch", "llamacpp", "--backend", backend],
            Text("download the llama.cpp engine", "tải engine llama.cpp"),
            progress=progress,
            cancelled=cancelled,
        )

    def fetch_model(
        self,
        model: str,
        *,
        progress: Callable[[Download], None],
        cancelled: Callable[[], bool] | None = None,
    ) -> None:
        """Download (or confirm) the pinned model ``model``."""
        self._run(
            ["models", "fetch", model],
            Text("download the model {model}", "tải model {model}").format(model=model),
            progress=progress,
            cancelled=cancelled,
        )

    def adopt_token(self, token: str) -> None:
        """Hand omnia-infer the token Omnia generated, on stdin (never argv)."""
        self._run(
            ["token", "adopt", TOKEN_NAME, "--stdin"],
            Text("set up the access key", "thiết lập key truy cập"),
            stdin=token.encode("utf-8"),
        )

    def revoke_token(self) -> bool:
        """Revoke the ``omnia`` token; False when there was none (not an error)."""
        code, _ = self._manager.run_tool(
            self._spec, self._argv(["token", "revoke", TOKEN_NAME])
        )
        return code == 0

    def _argv(self, command: Sequence[str]) -> list[str]:
        return ["{python}", "-m", "omnia_infer", *command, "--home", "{home}"]

    def _run(
        self,
        command: Sequence[str],
        action: Text,
        *,
        stdin: bytes | None = None,
        progress: Callable[[Download], None] | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> bytes:
        """Run ``command``; its output on success, else a :class:`ProviderError` saying why.

        Raises:
            InstallCancelledError: ``cancelled`` answered True while it ran.
            ProviderError: The command failed; omnia-infer's own reason is in the message.
        """

        def on_line(line: str) -> None:
            if progress is None or not line.startswith("{"):
                return
            event = _event(line)
            if event.get("event") == "download":
                progress(
                    Download(
                        name=str(event.get("name") or ""),
                        done=_int(event.get("done")),
                        total=_int(event.get("total")),
                    )
                )

        code, output = self._manager.run_tool(
            self._spec,
            self._argv(command),
            stdin=stdin,
            on_line=on_line,
            cancelled=cancelled,
        )
        if cancelled is not None and cancelled():
            raise InstallCancelledError()
        if code != 0:
            _logger.info("omnia_infer: `%s` exited %s", command[0], code)
            raise ProviderError(
                Text(
                    "omnia-infer could not {action} (exit code {code}): {reason}",
                    "omnia-infer không {action} được (mã thoát {code}): {reason}",
                ).format(action=action, code=code, reason=_reason(output))
            )
        return output


def _event(line: str) -> dict[str, Any]:
    """One JSON line as a dict (``{}`` when it is not one)."""
    try:
        value = json.loads(line)
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}


def _last_event(output: bytes, name: str) -> dict[str, Any]:
    """The last ``{"event": name}`` line of ``output`` (``{}`` when there is none)."""
    found: dict[str, Any] = {}
    for line in output.decode("utf-8", "replace").splitlines():
        event = _event(line.strip()) if line.strip().startswith("{") else {}
        if event.get("event") == name:
            found = event
    return found


def _reason(output: bytes) -> str:
    """Why a command failed: its JSON ``error`` line, else its ``omnia-infer:`` line, else the
    last line it printed."""
    error = _last_event(output, "error")
    if error.get("message"):
        return str(error["message"])
    lines = [
        line.strip()
        for line in output.decode("utf-8", "replace").splitlines()
        if line.strip()
    ]
    for line in reversed(lines):
        if line.startswith(_REFUSAL):
            return line[len(_REFUSAL) :]
    return lines[-1][-300:] if lines else "no output"


def _int(value: Any) -> int:
    if isinstance(value, bool):
        return 0
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0
