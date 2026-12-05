"""The install pipeline: the omnia-infer commands that set up its home, in order — and no model.

An install asks the learner nothing and downloads no model (ADR-049, amended): the runtime venv
and the pinned package (with its speech-recognition extra), then ``init --mode cpu`` with no
model, then the token Omnia generated handed over on stdin as an admin one. Serving and
registering the endpoint are the runtime facade's: an install that fails before that leaves no
endpoint behind. The engine and the models are fetched later, by the running server itself,
when the learner picks a model or a mode on the endpoint's card in 🔑 Keys (its setup API).

Every step reports an :class:`InstallProgress` and honours Cancel: the standalone-Python
download and every omnia-infer command stop within a quarter of a second of the click.
``pip install`` is the one step that finishes first (it is not interrupted midway); the cancel
is honoured as soon as it returns.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from omnia.core.i18n import Text
from omnia.core.runtime.native_runtime import NativeRuntimeManager
from omnia.core.runtime.omnia_infer.setup_state import NO_TEXT
from omnia.core.runtime.omnia_infer.spec import SPEC
from omnia.core.runtime.omnia_infer.tools.cli import (
    InitReport,
    InstallCancelledError,
    OmniaInferCli,
)

#: What each step is called on the row, in the order an install (or the move from omnia-llm)
#: runs them.
STEP_LABELS: dict[str, Text] = {
    "setup": Text("Python and omnia-infer", "Python và omnia-infer"),
    "moving": Text(
        "Moving omnia-llm's files to omnia-infer",
        "Chuyển các tệp của omnia-llm sang omnia-infer",
    ),
    "token": Text("Access key", "Key truy cập"),
    "starting": Text("Starting", "Đang khởi động"),
}

#: The mode a new install starts in: CPU always works; GPU is chosen in Keys.
FIRST_MODE = "cpu"


@dataclass(frozen=True)
class InstallProgress:
    """Where a pipeline is: its step, how far through it (-1: unknown), and a detail line.

    ``detail`` is a pair, resolved by whatever shows it.
    """

    step: str
    percent: int = -1
    detail: Text = NO_TEXT


Feedback = Callable[[InstallProgress], None]


def _stop_if(cancelled: Callable[[], bool]) -> None:
    """Stop with :class:`InstallCancelledError` once Cancel was pressed."""
    if cancelled():
        raise InstallCancelledError()


class OmniaInferInstaller:
    """Runs the install pipeline through the runtime manager and the CLI."""

    def __init__(self, manager: NativeRuntimeManager, cli: OmniaInferCli) -> None:
        self._manager = manager
        self._cli = cli

    def install(
        self,
        *,
        token: str,
        port: int,
        feedback: Feedback,
        cancelled: Callable[[], bool],
    ) -> InitReport:
        """Install the runtime and set up its home in CPU mode with no model, ``token`` adopted.

        Raises:
            InstallCancelledError: The learner pressed Cancel (nothing is cleaned up here; the
                facade removes the venv).
            DownloadCancelledError: The same, during the standalone-Python download.
            ProviderError: A step failed; the message names it and gives omnia-infer's reason.
        """
        self.setup(feedback, cancelled)
        report = self._cli.init(mode=FIRST_MODE, port=port, cancelled=cancelled)
        _stop_if(cancelled)
        feedback(InstallProgress("token"))
        self.replace_token(token)
        # The last moment Cancel is honoured: after this the gateway starts.
        _stop_if(cancelled)
        return report

    def setup(self, feedback: Feedback, cancelled: Callable[[], bool]) -> None:
        """The venv and the pinned package (a no-op once installed).

        Raises:
            InstallCancelledError: Cancel was pressed; DownloadCancelledError during the
                standalone-Python download.
            ProviderError: The venv or pip failed.
        """
        feedback(InstallProgress("setup"))
        self._manager.ensure_installed(
            SPEC,
            # The manager's lines arrive already in Omnia's language.
            on_progress=lambda line: feedback(
                InstallProgress("setup", detail=Text(line, line))  # i18n: keep
            ),
            cancelled=cancelled,
        )
        if cancelled():
            raise InstallCancelledError()

    def reinit(self, *, port: int) -> InitReport:
        """Write the config again as it is (mode and models kept); fresh engine ports."""
        return self._cli.init(port=port)

    def replace_token(self, token: str) -> None:
        """Make ``token`` the one ``omnia`` key (admin): revoke whatever was there, adopt it."""
        self._cli.revoke_token()
        self._cli.adopt_token(token)
