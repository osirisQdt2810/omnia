"""Making an endpoint serve a model in the mode a choice names, or saying why it cannot.

A model choice on an omnia-infer endpoint names where the model runs (``Remote ▸ endpoint ▸ GPU ▸
model``, ADR-067). A request to the endpoint names only the model (it stays OpenAI-compatible):
the mode is the server's selection. So when the learner picks a model in a mode the server is not
serving it in, :class:`EndpointModeSwitch` asks the server to load it there — only when the key
on the endpoint's card may change the server (an admin key, ``PUT /setup``) — and otherwise says
plainly what the server runs and what to do ("this server runs <model> on CPU; ask its admin or
pick CPU"). It never picks another mode or model instead.

A server without a capability report (a stock OpenAI-compatible one) has no modes: nothing to
do. An omnia-infer before 0.5 runs every model in one mode, so a choice that differs from it is
refused with where to switch the whole server (🔑 Keys).

Pure, apart from the HTTP client it builds or is handed: no ``aqt``/``anki``. Blocking — call it
off the Qt main thread.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.i18n import Text, tr
from omnia.core.logging import get_logger
from omnia.core.network.http import HttpClient, RetryPolicy, UrllibHttpClient
from omnia.core.providers.endpoints.model_listing import EndpointModelLister
from omnia.core.providers.endpoints.server_control import (
    ServerControl,
    ServerRefusedError,
)
from omnia.core.providers.errors import ProviderError

_logger = get_logger("providers")

_NONE = Text("", "")  # i18n: keep (empty)

_UNREACHABLE = Text(
    "Could not ask the server where it runs {model}: {reason}",
    "Không hỏi được server đang chạy {model} ở đâu: {reason}",
)
_UNSUPPORTED = Text(
    "This server cannot run {mode}: {reason}",
    "Server này không chạy được {mode}: {reason}",
)
_RUNS_ELSEWHERE = Text(
    "This server runs {model} on {served}; ask its admin or pick {served}.",
    "Server này chạy {model} trên {served}; hãy nhờ admin của nó hoặc chọn {served}.",
)
_NOT_SERVED = Text(
    "This server does not serve {model} yet; ask its admin to load it, or pick a model it "
    "serves.",
    "Server này chưa phục vụ {model}; hãy nhờ admin của nó nạp model này, hoặc chọn một "
    "model nó đang phục vụ.",
)
_ONE_MODE = Text(
    "This server runs every model in one mode ({served} now; omnia-infer before 0.5): switch "
    "it in AI settings → 🔑 Keys, or pick {served}.",
    "Server này chạy mọi model ở cùng một chế độ (đang là {served}; omnia-infer trước 0.5): "
    "hãy chuyển trong Cài đặt AI → 🔑 Key, hoặc chọn {served}.",
)
_NO_SETUP = Text(
    "This server's models cannot be changed from Omnia.",
    "Không đổi được model của server này từ Omnia.",
)
_LOADING = Text(
    "The server is loading {model} on {mode}; its progress shows in AI settings → 🔑 Keys.",
    "Server đang nạp {model} trên {mode}; tiến độ hiện trong Cài đặt AI → 🔑 Key.",
)


@dataclass(frozen=True)
class ModeAnswer:
    """What came of asking: ``ok`` (served there already, or no modes), ``loading`` (the
    server was asked to load it there) or ``refused`` (it was not; ``message`` says why).
    """

    state: str = "ok"
    message: Text = _NONE

    def payload(self) -> dict[str, Any]:
        """The answer as a picker shows it, in Omnia's current language."""
        return {"ensured": self.state, "message": tr(self.message)}


class EndpointModeSwitch:
    """Asks an endpoint to serve a model in a mode (see the module docstring).

    Args:
        llm: The LLM settings (``LLMSettings``), where the endpoints and their keys live.
        http: Builds the HTTP client; the default gives up after 30 seconds, without a retry.
    """

    def __init__(
        self, llm: Any, http: Optional[Callable[[], HttpClient]] = None
    ) -> None:
        self._llm = llm
        self._http = http or (
            lambda: UrllibHttpClient(timeout=30, retry=RetryPolicy(max_attempts=1))
        )

    def ensure(self, provider: str, kind: str, model: str, mode: str) -> ModeAnswer:
        """Make ``provider`` serve ``model`` as ``kind`` in ``mode``, or say why it cannot."""
        from omnia.core.runtime.omnia_infer.report import MODES

        settings = self._llm.subsection(provider) if self._llm is not None else None
        base_url = str(getattr(settings, "base_url", "") or "").strip()
        if mode not in MODES or not model or not base_url:
            return ModeAnswer()
        api_key = str(getattr(settings, "api_key", "") or "none")
        admin = str(getattr(settings, "admin_token", "") or "") or api_key
        control = ServerControl(base_url, admin, self._http())
        words = {"model": model, "mode": mode.upper()}
        try:
            report = control.capabilities()
        except ProviderError as exc:
            _logger.info("providers: could not read %s's modes: %s", provider, exc)
            return ModeAnswer("refused", _UNREACHABLE.format(model=model, reason=exc))
        if report is None:
            return ModeAnswer()  # not an omnia-infer: no modes to choose
        return self._settle(control, report, kind, words)

    def _settle(
        self,
        control: ServerControl,
        report: dict[str, Any],
        kind: str,
        words: dict[str, str],
    ) -> ModeAnswer:
        """Compare the report with the choice; load it there when this key may."""
        from omnia.core.runtime.omnia_infer.report import (
            ServerCapabilities,
            setup_error_text,
        )

        caps = ServerCapabilities.parse(report)
        model, mode = words["model"], words["mode"].lower()
        served = caps.served_mode(kind, model)
        if served == mode:
            return ModeAnswer()
        support = caps.mode(mode)
        if not support.supported:
            return ModeAnswer(
                "refused",
                _UNSUPPORTED.format(mode=words["mode"], reason=support.reason),
            )
        whole = caps.selection.mode or caps.current_mode or "cpu"
        if not caps.per_model and whole != mode:
            return ModeAnswer("refused", _ONE_MODE.format(served=whole.upper()))
        if not caps.can_setup:
            if served:
                return ModeAnswer(
                    "refused",
                    _RUNS_ELSEWHERE.format(model=model, served=served.upper()),
                )
            return ModeAnswer("refused", _NOT_SERVED.format(model=model))
        try:
            if caps.per_model:
                answer = control.select_models(
                    {kind: self._entry(caps, kind, model, mode)}
                )
            elif kind == "stt":
                answer = control.request_setup(stt=[model])
            elif kind == "text":
                answer = control.request_setup(text=model)
            else:  # an older server selects no other kind
                answer = None
        except ServerRefusedError as exc:
            return ModeAnswer("refused", setup_error_text(exc.code, str(exc)))
        except ProviderError as exc:
            return ModeAnswer("refused", _UNREACHABLE.format(model=model, reason=exc))
        if answer is None:
            return ModeAnswer("refused", _NO_SETUP)
        # The server serves something else from now on: a list kept from before would go on
        # badging the old selection as served.
        EndpointModelLister.forget()
        return ModeAnswer("loading", _LOADING.format(**words))

    @staticmethod
    def _entry(caps: Any, kind: str, model: str, mode: str) -> Any:
        """The kind's new selection: the model in its mode; for speech, every other model the
        server serves kept as it is (a model is selected at most once per kind)."""
        wanted = {"model": model, "mode": mode}
        if kind != "stt":
            return wanted
        kept = [
            {"model": served.model, "mode": served.mode or mode}
            for served in caps.selection.served("stt")
            if served.model != model
        ]
        return [wanted, *kept]
