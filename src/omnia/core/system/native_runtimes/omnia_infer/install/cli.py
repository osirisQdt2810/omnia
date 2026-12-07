"""omnia-infer's command line, run in its venv: one method per command Omnia uses.

Every command is ``{python} -m omnia_infer <command> … --home {home}`` through
:meth:`NativeRuntimeManager.run_tool`, which streams the output lines and can kill a command the
learner cancelled. The contract is omnia-infer 0.7's (unchanged since 0.6):

* exit 0 done; 1 refused or failed; 2 a usage mistake. Every failure says why twice: one JSON
  line on stdout, ``{"event": "error", "code", "message"}``, and ``omnia-infer: …`` on stderr;
* ``init`` creates the home, or upgrades one an older omnia-infer (or omnia-llm) set up; it
  takes no mode, model or port: the port is ``serve``'s, and models are prepared on Native
  runtimes and picked on the running server (``/admin``);
* ``token adopt omnia --stdin [--admin]`` reads the token from stdin and prints nothing; the
  same token under the same name gains ``--admin``'s scope.

Nothing here fetches an engine or a model: a model's runtime is prepared, and its weights
fetched, on the running server, through its ``/admin`` API.

The token only ever travels on stdin: an argument is visible to every process on the machine,
and nothing here logs a command's argv, stdin or output.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text
from omnia.core.providers.errors import ProviderError
from omnia.core.system.native_runtimes.omnia_infer.spec import SPEC, TOKEN_NAME
from omnia.core.system.native_runtimes.venvs import (
    NativeRuntimeManager,
    NativeRuntimeSpec,
)

_logger = get_logger("omnia_infer")

#: The prefixes omnia-infer (and omnia-llm before it) put on the line that says why it failed.
_REFUSALS = ("omnia-infer: ", "omnia-llm: ")


class InstallCancelledError(ProviderError):
    """The learner pressed Cancel while a command ran; it was killed, nothing is kept."""

    def __init__(self) -> None:
        super().__init__(Text("The install was cancelled.", "Đã hủy việc cài đặt."))


@dataclass(frozen=True)
class InitReport:
    """What ``init`` set up: the home, served on ``port`` (``serve``'s, kept by Omnia)."""

    port: int


class OmniaInferCli:
    """The omnia-infer commands Omnia runs, in the installed runtime's venv."""

    def __init__(
        self, manager: NativeRuntimeManager, spec: NativeRuntimeSpec = SPEC
    ) -> None:
        self._manager = manager
        self._spec = spec

    def init(
        self, *, port: int, cancelled: Callable[[], bool] | None = None
    ) -> InitReport:
        """Create the home (or upgrade an older one in place); it will serve on ``port``.

        Args:
            port: The gateway's port (``serve --port``, which Omnia keeps; ``init`` takes none).
            cancelled: Polled while it runs.
        """
        self._run(
            ["init"],
            Text("set up its home", "thiết lập thư mục của nó"),
            cancelled=cancelled,
        )
        return InitReport(port=port)

    def adopt_token(self, token: str) -> None:
        """Hand omnia-infer the token Omnia generated, on stdin (never argv), as an admin one.

        Admin, because the managed server is this learner's own: its key may change the
        server's models and their modes (``/admin``), as the Keys card does.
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
