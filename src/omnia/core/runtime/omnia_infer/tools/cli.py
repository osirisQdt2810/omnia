"""omnia-infer's command line, run in its venv: one method per command Omnia uses.

Every command is ``{python} -m omnia_infer <command> … --home {home}`` through
:meth:`NativeRuntimeManager.run_tool`, which streams the output lines and can kill a command the
learner cancelled. The contract is omnia-infer 0.4.0's:

* exit 0 done; 1 refused or failed; 2 a usage mistake. Every failure says why twice: one JSON
  line on stdout, ``{"event": "error", "code", "message"}``, and ``omnia-infer: …`` on stderr;
* ``init [--mode] [--text] [--stt]… [--port]`` prints one ``{"event": "ready", "mode", "backend",
  "text", "stt", "port", …}``. What is left out is kept, so ``init --port P`` alone re-writes a
  home as it is (fresh engine ports), and a home omnia-llm 0.3 set up is upgraded by it;
* ``capabilities --json`` prints the report (indented, over several lines);
* ``token adopt omnia --stdin [--admin]`` reads the token from stdin and prints nothing; the
  same token under the same name gains ``--admin``'s scope.

Nothing here fetches an engine or a model: those are chosen on the running server, through its
setup API, from the endpoint's card in Keys.

The token only ever travels on stdin: an argument is visible to every process on the machine,
and nothing here logs a command's argv, stdin or output.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

from omnia.core.i18n import Text
from omnia.core.logging import get_logger
from omnia.core.providers.errors import ProviderError
from omnia.core.runtime.native_runtime import NativeRuntimeManager, NativeRuntimeSpec
from omnia.core.runtime.omnia_infer.report import ServerCapabilities
from omnia.core.runtime.omnia_infer.spec import SPEC, TOKEN_NAME

_logger = get_logger("omnia_infer")

#: The prefixes omnia-infer (and omnia-llm before it) put on the line that says why it failed.
_REFUSALS = ("omnia-infer: ", "omnia-llm: ")


class InstallCancelledError(ProviderError):
    """The learner pressed Cancel while a command ran; it was killed, nothing is kept."""

    def __init__(self) -> None:
        super().__init__(Text("The install was cancelled.", "Đã hủy việc cài đặt."))


@dataclass(frozen=True)
class InitReport:
    """What ``init`` wrote: the mode, its llama.cpp backend, the models and the port."""

    mode: str
    backend: str
    port: int
    text: str = ""
    stt: tuple[str, ...] = field(default_factory=tuple)


class OmniaInferCli:
    """The omnia-infer commands Omnia runs, in the installed runtime's venv."""

    def __init__(
        self, manager: NativeRuntimeManager, spec: NativeRuntimeSpec = SPEC
    ) -> None:
        self._manager = manager
        self._spec = spec

    def capabilities(self) -> ServerCapabilities:
        """What this machine can run, and what its home holds (needs no server)."""
        output = self._run(
            ["capabilities", "--json"],
            Text("read what this computer can run", "đọc khả năng của máy tính này"),
        )
        report = _report(output.decode("utf-8", "replace"))
        if report is None:
            raise ProviderError(
                Text(
                    "omnia-infer answered with no capability report.",
                    "omnia-infer không trả về báo cáo khả năng của máy.",
                )
            )
        return ServerCapabilities.parse(report)

    def init(
        self,
        *,
        port: int,
        mode: str | None = None,
        text: str | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> InitReport:
        """Write the home's config, the gateway on ``port``.

        Args:
            port: The gateway's port.
            mode: ``cpu`` or ``gpu``; None keeps the home's (a new home needs one).
            text: The text model; ``""`` for none, None keeps the home's.
            cancelled: Polled while it runs.

        Re-running it with only ``port`` is how an engine port a dead gateway's engine still
        holds is replaced (``init`` picks free engine ports each time).
        """
        command = ["init"]
        if mode is not None:
            command += ["--mode", mode]
        if text is not None:
            command += ["--text", text]
        command += ["--port", str(port)]
        output = self._run(
            command,
            Text("set up its home", "thiết lập thư mục của nó"),
            cancelled=cancelled,
        )
        ready = _last_event(output, "ready")
        stt = ready.get("stt")
        return InitReport(
            mode=str(ready.get("mode") or mode or ""),
            backend=str(ready.get("backend") or ""),
            port=_int(ready.get("port")) or port,
            text=str(ready.get("text") or ""),
            stt=tuple(str(s) for s in stt) if isinstance(stt, list) else (),
        )

    def adopt_token(self, token: str) -> None:
        """Hand omnia-infer the token Omnia generated, on stdin (never argv), as an admin one.

        Admin, because the managed server is this learner's own: its key may change the
        server's mode and models through the setup API, as the Keys card does.
        """
        self._run(
            ["token", "adopt", TOKEN_NAME, "--stdin", "--admin"],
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
        cancelled: Callable[[], bool] | None = None,
    ) -> bytes:
        """Run ``command``; its output on success, else a :class:`ProviderError` saying why.

        Raises:
            InstallCancelledError: ``cancelled`` answered True while it ran.
            ProviderError: The command failed; omnia-infer's own message is in it (and in the
                log), never only its exit code.
        """
        code, output = self._manager.run_tool(
            self._spec, self._argv(command), stdin=stdin, cancelled=cancelled
        )
        if cancelled is not None and cancelled():
            raise InstallCancelledError()
        if code != 0:
            reason, error_code = _reason(output)
            # omnia-infer's own words: no command prints the token, so they are safe to keep.
            _logger.warning(
                "omnia_infer: `%s` exited %s [%s]: %s",
                command[0],
                code,
                error_code or "-",
                reason,
            )
            raise ProviderError(
                Text(
                    "omnia-infer could not {action}: {reason}",
                    "omnia-infer không {action} được: {reason}",
                ).format(action=action, reason=reason)
            )
        return output


def _report(text: str) -> dict[str, Any] | None:
    """The capability report in ``text``: the JSON object with ``modes``, wherever it starts
    (an event line printed before it is skipped); None when there is none."""
    decoder = json.JSONDecoder()
    start = text.find("{")
    while start >= 0:
        try:
            found, _ = decoder.raw_decode(text[start:])
        except ValueError:
            found = None
        if isinstance(found, dict) and "modes" in found:
            return found
        start = text.find("{", start + 1)
    return None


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


def _reason(output: bytes) -> tuple[str, str]:
    """Why a command failed, and its error code: its JSON ``error`` line, else its
    ``omnia-infer:`` line, else the last line it printed."""
    error = _last_event(output, "error")
    if error.get("message"):
        return str(error["message"]), str(error.get("code") or "")
    lines = [
        line.strip()
        for line in output.decode("utf-8", "replace").splitlines()
        if line.strip()
    ]
    for line in reversed(lines):
        for prefix in _REFUSALS:
            if line.startswith(prefix):
                return line[len(prefix) :], ""
    return (lines[-1][-300:] if lines else "no output"), ""


def _int(value: Any) -> int:
    if isinstance(value, bool):
        return 0
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0
