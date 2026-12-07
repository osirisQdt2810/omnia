"""Making an endpoint serve a model in the mode a choice names, or saying why it cannot.

A model choice on an omnia-infer endpoint names where the model runs (``Remote ▸ endpoint ▸ GPU ▸
model``, ADR-067). A request to the endpoint names only the model (it stays OpenAI-compatible):
the mode is the server's selection. So when the learner picks a model in a mode the server is not
serving it in, :class:`EndpointModeSwitch` asks the server to load it there — only when the key
on the endpoint's card may change the server (an admin key, ``PUT /admin/selection``, which
downloads missing weights first) — and otherwise says plainly what the server runs and what to
do ("this server runs <model> on CPU; ask its admin or pick CPU"). It never picks another mode
or model instead, and never prepares a runtime (D7): a model the server has not prepared is
refused with where it is prepared.

A server that is not an omnia-infer (a stock OpenAI-compatible one) has no modes: nothing to
do. An omnia-infer older than 0.6 is said plainly.

Pure, apart from the HTTP client it builds or is handed: no ``aqt``/``anki``. Blocking — call it
off the Qt main thread.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.i18n import Text, tr
from omnia.core.logging import get_logger
from omnia.core.network.http import HttpClient, RetryPolicy, UrllibHttpClient
from omnia.core.providers.endpoints.model_listing import EndpointModelLister
from omnia.core.providers.errors import ProviderError

if TYPE_CHECKING:
    from omnia.core.providers.infer import InferAdmin
    from omnia.core.runtime.omnia_infer.report import ServerCapabilities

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
_NOT_OFFERED = Text(
    "This server has not prepared {model} for {mode}: pick a model it offers there.",
    "Server này chưa chuẩn bị {model} cho {mode}: hãy chọn một model nó có ở chế độ đó.",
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
        from omnia.core.providers.infer import NotInferServerError, ServerTooOldError
        from omnia.core.runtime.omnia_infer.report import MODES

        settings = self._llm.subsection(provider) if self._llm is not None else None
        base_url = str(getattr(settings, "base_url", "") or "").strip()
        if mode not in MODES or not model or not base_url:
            return ModeAnswer()
        api_key = str(getattr(settings, "api_key", "") or "none")
        admin_key = str(getattr(settings, "admin_token", "") or "") or api_key
        config = {"base_url": base_url, "api_key": admin_key}
        admin = self._admin()
        words = {"model": model, "mode": mode.upper()}
        try:
            caps = admin.catalog(config)
        except NotInferServerError:
            return ModeAnswer()  # not an omnia-infer: no modes to choose
        except ServerTooOldError as exc:
            return ModeAnswer("refused", exc.args[0])
        except ProviderError as exc:
            _logger.info("providers: could not read %s's modes: %s", provider, exc)
            return ModeAnswer("refused", _UNREACHABLE.format(model=model, reason=exc))
        return self._settle(admin, config, caps, kind, words)

    def _admin(self) -> InferAdmin:
        from omnia.core.providers.infer import InferAdmin, InferClientFactory

        return InferAdmin(factory=InferClientFactory(self._http()))

    def _settle(
        self,
        admin: InferAdmin,
        config: dict[str, str],
        caps: ServerCapabilities,
        kind: str,
        words: dict[str, str],
    ) -> ModeAnswer:
        """Compare the server's selection with the choice; pick it there when this key may."""
        from omnia_infer_client.schemas.admin.selection import SelectionUpdate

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
        if not caps.can_setup:
            if served:
                return ModeAnswer(
                    "refused",
                    _RUNS_ELSEWHERE.format(model=model, served=served.upper()),
                )
            return ModeAnswer("refused", _NOT_SERVED.format(model=model))
        if caps.entry(model, mode, kind) is None:
            return ModeAnswer("refused", _NOT_OFFERED.format(**words))
        from omnia.core.providers.infer import InferRefusedError

        update = SelectionUpdate(**{kind: self._entry(caps, kind, model, mode)})
        try:
            admin.pick(config, update)
        except InferRefusedError as exc:
            # Omnia's own words for the refusal (``model_not_prepared`` says where).
            return ModeAnswer("refused", exc.args[0])
        except ProviderError as exc:
            return ModeAnswer("refused", _UNREACHABLE.format(model=model, reason=exc))
        # The server serves something else from now on: a list kept from before would go on
        # badging the old selection as served.
        EndpointModelLister.forget()
        return ModeAnswer("loading", _LOADING.format(**words))

    @staticmethod
    def _entry(caps: ServerCapabilities, kind: str, model: str, mode: str) -> Any:
        """The kind's new selection: the model in its mode; for a kind served as a list
        (speech, voices), every other model the server serves kept as it is."""
        from omnia_infer_client.schemas.admin.selection import ModelChoice

        from omnia.core.runtime.omnia_infer.report.selection import LIST_KINDS

        wanted = ModelChoice(model=model, mode=mode)
        if kind not in LIST_KINDS:
            return wanted
        kept = tuple(
            ModelChoice(model=served.model, mode=served.mode or mode)
            for served in caps.selection.served(kind)
            if served.model != model
        )
        return (wanted, *kept)
