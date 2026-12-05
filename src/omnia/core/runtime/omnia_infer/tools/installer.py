"""The install and switch pipelines: the omnia-infer commands that set up its home, in order.

An install asks the learner nothing (ADR-049): the runtime venv and the pinned package, then
``capabilities``, then ``init`` in CPU mode with the model omnia-infer recommends for this
machine's memory, then the pinned llama.cpp build and the model, fetched and verified by
omnia-infer itself inside ``{home}`` (ADR-029), then the token Omnia generated handed over on stdin.
Serving and registering the endpoint are the runtime facade's: an install that fails before
that leaves no endpoint behind.

A switch (the GPU row's Mode or model) downloads only what is missing, then re-runs ``init``;
the facade restarts the gateway after it. A mode this machine cannot run is refused with
omnia-infer's reason before anything is downloaded.

Every step reports an :class:`InstallProgress` and, during an install, honours Cancel: the
standalone-Python download and every omnia-infer command stop within a quarter of a second of the
click. ``pip install`` is the one step that finishes first (it is not interrupted midway); the
cancel is honoured as soon as it returns.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from omnia.core.i18n import Text
from omnia.core.providers.errors import ProviderError
from omnia.core.runtime.native_runtime import NativeRuntimeManager
from omnia.core.runtime.omnia_infer.capabilities import ServerCapabilities
from omnia.core.runtime.omnia_infer.setup_state import NO_TEXT
from omnia.core.runtime.omnia_infer.spec import SPEC
from omnia.core.runtime.omnia_infer.tools.cli import (
    Download,
    InitReport,
    InstallCancelledError,
    OmniaInferCli,
)

#: What each step is called on the row, in the order an install runs them.
STEP_LABELS: dict[str, Text] = {
    "setup": Text("Python and omnia-infer", "Python và omnia-infer"),
    "capabilities": Text("Checking this computer", "Kiểm tra máy tính"),
    "engine": Text("llama.cpp engine", "Engine llama.cpp"),
    "model": Text("Model", "Model"),
    "token": Text("Access key", "Key truy cập"),
    "starting": Text("Starting", "Đang khởi động"),
}


@dataclass(frozen=True)
class InstallProgress:
    """Where a pipeline is: its step, how far through it (-1: unknown), and a detail line.

    ``detail`` is a pair, resolved by whatever shows it.
    """

    step: str
    percent: int = -1
    detail: Text = NO_TEXT


Feedback = Callable[[InstallProgress], None]


class OmniaInferInstaller:
    """Runs the install and switch pipelines through the runtime manager and the CLI."""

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
        """Install the runtime and set its home up for CPU mode, ``token`` adopted.

        Raises:
            InstallCancelledError: The learner pressed Cancel (nothing is cleaned up here; the
                facade removes the venv).
            DownloadCancelledError: The same, during the standalone-Python download.
            ProviderError: A step failed; the message names it and gives omnia-infer's reason.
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

        feedback(InstallProgress("capabilities"))
        capabilities = self._cli.capabilities(cancelled=cancelled)
        cpu = capabilities.mode("cpu")
        if not cpu.supported:
            raise ProviderError(
                Text(
                    "omnia-infer cannot run on this computer: {reason}",
                    "omnia-infer không chạy được trên máy tính này: {reason}",
                ).format(reason=cpu.reason)
            )
        model = self._offered(capabilities, "cpu", "")
        report = self._cli.init(mode="cpu", model=model, port=port, cancelled=cancelled)

        self._fetch_engine(cpu.backend, feedback, cancelled)
        self._fetch_model(model, feedback, cancelled)

        feedback(InstallProgress("token"))
        self.replace_token(token)
        return report

    def switch(
        self, *, mode: str, model: str, port: int, feedback: Feedback
    ) -> InitReport:
        """Set the home up for ``mode`` and ``model`` (``""``: the one recommended for it).

        Raises:
            ProviderError: The mode cannot run here, the model is not offered for it, or a
                download or ``init`` failed. The home's config is unchanged in every case:
                ``init`` writes it only once it validates.
        """
        feedback(InstallProgress("capabilities"))
        capabilities = self._cli.capabilities()
        support = capabilities.mode(mode)
        if not support.supported:
            raise ProviderError(
                Text(
                    "{mode} mode is not supported on this computer: {reason}",
                    "Máy tính này không hỗ trợ chế độ {mode}: {reason}",
                ).format(mode=mode.upper(), reason=support.reason)
            )
        model = self._offered(capabilities, mode, model)
        if not support.engine_ready:
            self._fetch_engine(support.backend, feedback, None)
        if model not in capabilities.models_present:
            self._fetch_model(model, feedback, None)
        return self._cli.init(mode=mode, model=model, port=port)

    def reinit(self, *, mode: str, model: str, port: int) -> InitReport:
        """Write the config again as it is; ``init`` picks a fresh engine port each time."""
        return self._cli.init(mode=mode, model=model, port=port)

    def replace_token(self, token: str) -> None:
        """Make ``token`` the one ``omnia`` key: revoke whatever was there, adopt this one."""
        self._cli.revoke_token()
        self._cli.adopt_token(token)

    @staticmethod
    def _offered(capabilities: ServerCapabilities, mode: str, model: str) -> str:
        """``model`` when omnia-infer offers it for ``mode``; its first choice when ``""``."""
        offered = [entry.id for entry in capabilities.recommended(mode)]
        chosen = model or capabilities.first_choice(mode)
        if chosen and chosen in offered:
            return chosen
        raise ProviderError(
            Text(
                "omnia-infer offers no model “{model}” for {mode} mode.",
                "omnia-infer không có model “{model}” cho chế độ {mode}.",
            ).format(model=chosen or "?", mode=mode.upper())
        )

    def _fetch_engine(
        self, backend: str, feedback: Feedback, cancelled: Callable[[], bool] | None
    ) -> None:
        feedback(InstallProgress("engine", 0))
        self._cli.fetch_engine(
            backend, progress=_reporting("engine", feedback), cancelled=cancelled
        )

    def _fetch_model(
        self, model: str, feedback: Feedback, cancelled: Callable[[], bool] | None
    ) -> None:
        feedback(InstallProgress("model", 0, Text(model, model)))  # i18n: keep
        self._cli.fetch_model(
            model, progress=_reporting("model", feedback), cancelled=cancelled
        )


def _reporting(step: str, feedback: Feedback) -> Callable[[Download], None]:
    """A fetch's progress lines, as the step's percent and a "name — x of y MB" detail."""

    def report(download: Download) -> None:
        detail = Text(
            "{name} — {done} of {total} MB", "{name} — {done}/{total} MB"
        ).format(
            name=download.name,
            done=download.done // 1_000_000,
            total=download.total // 1_000_000,
        )
        feedback(InstallProgress(step, download.percent, detail))

    return report
