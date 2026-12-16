"""``InferAdmin``: typed ``/admin`` calls for one omnia-infer 0.8 endpoint, built one way
(:meth:`InferAdmin.for_endpoint`).

The admin surface every GUI piece needs: the model library (the Local models catalog, §5.5),
prepare (a Download's first step on the card in 🔑 Keys: this computer's, or a remote server's
once the learner confirmed it: ADR-100, amending D7), installing and removing a model in a mode
(an admin key, from the card), which installed models use which engine (:meth:`usage`), the
card's catalog, idle timeouts and Stop GPU.
``config`` is the same flattened endpoint dict every ``core/intelligence/providers/infer`` class takes
(``base_url``, ``api_key``, ``runtime``).

Omnia speaks omnia-infer 0.8 or newer only (its ``/v1`` and ``/admin``). Before its first
``/admin`` call to an endpoint, an ``InferAdmin`` reads the server's version from its open
``/health`` (:class:`ServerHealth`): an older omnia-infer is said plainly
(:class:`ServerTooOldError`), and a server that is not an omnia-infer at all (vLLM, Ollama) is
:class:`NotInferServerError`, which its callers treat as a plain OpenAI-compatible endpoint.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any, Optional, TypeVar

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.admin.errors import (
    InferRefusedError,
    NotInferServerError,
    ServerTooOldError,
)
from omnia.core.intelligence.providers.infer.admin.server_health import ServerHealth
from omnia.core.intelligence.providers.infer.client_factory import InferClientFactory
from omnia.core.language.i18n import Text

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer.contract import (
        AdminClient,
        InferError,
        Job,
        LibraryListing,
        LibraryModel,
        MachineReport,
        ServerSettings,
    )
    from omnia.core.system.native_runtimes.omnia_infer.report import (
        RuntimeUsage,
        ServerCapabilities,
    )
    from omnia.core.system.network.transport import HttpClient

_T = TypeVar("_T")

#: Said when `prepare` is asked of any endpoint `ServedEndpoints` does not recognise as this
#: computer's own runtime and the card's confirmation was not given (D7, ADR-100: a remote
#: server is prepared only from its card, after the learner confirmed it).
_REMOTE_PREPARE_REFUSED = Text(
    "Omnia only prepares models on this computer's own omnia-infer. A remote server's "
    "operator prepares its models there.",
    "Omnia chỉ chuẩn bị model trên omnia-infer của chính máy này. Với server từ xa, người "
    "quản trị server đó sẽ chuẩn bị model ở phía họ.",
)
_TOO_OLD = Text(
    "This server's omnia-infer is too old: Omnia needs omnia-infer 0.8 or newer.",
    "omnia-infer trên server này đã cũ: Omnia cần omnia-infer 0.8 trở lên.",
)
_NOT_INFER = Text(
    "This server is not an omnia-infer: it has no model setup to read.",
    "Server này không phải omnia-infer: không có thiết lập model để đọc.",
)
#: ``409 model_not_prepared`` on an install: where its runtime is prepared (D7).
_NOT_PREPARED_HERE = Text(
    "{model}'s runtime is not on this computer yet: press its Download again in AI "
    "settings → 🔑 Keys (it prepares the runtime first).",
    "Runtime của {model} chưa có trên máy tính này: hãy bấm Tải về của nó lần nữa trong "
    "Cài đặt AI → 🔑 Key (nó chuẩn bị runtime trước).",
)
_NOT_PREPARED_THERE = Text(
    "{model} is not prepared on this server: its operator prepares models on the server.",
    "{model} chưa được chuẩn bị trên server này: người quản trị server sẽ chuẩn bị model ở "
    "phía server.",
)


class InferAdmin:
    """One endpoint's ``/admin`` surface, with the guard on ``prepare`` (D7, ADR-100).

    Args:
        repo: A :class:`~omnia.core.components.config.repository.ConfigRepository`-like object, used only
            to recognise THIS computer's own runtime (:class:`~omnia.core.system.native_runtimes.omnia_infer.
            served_endpoints.ServedEndpoints`); ``None`` (a snapshot hub, a test) means no
            endpoint is ever recognised as local, so :meth:`prepare` always refuses. Typed
            ``Any`` to avoid a hard import cycle with ``omnia.core.components.config``.
        http: The HTTP client calls go through.
        factory: Builds the endpoint's typed clients (DIP; tests inject a fake one).
    """

    def __init__(
        self,
        repo: Any = None,
        http: Optional[HttpClient] = None,
        factory: Optional[InferClientFactory] = None,
    ) -> None:
        self._repo = repo
        self._factory = factory or InferClientFactory(http)
        #: Endpoints whose ``/health`` already said a supported omnia-infer.
        self._supported: set[str] = set()

    @classmethod
    def for_endpoint(
        cls,
        repo: Any = None,
        *,
        wake: bool = False,
        timeout: int = 30,
        http: Optional[HttpClient] = None,
    ) -> InferAdmin:
        """The admin calls a page or a picker makes, built ONE way.

        Args:
            repo: Recognises this computer's own runtime (:meth:`is_local`); ``None`` falls
                back to the runtime's registered waker, which knows its address too.
            wake: Start this computer's runtime before a call; drawing a page never does.
            timeout: Seconds to wait for an answer (one attempt: a page says why and offers
                Try again rather than waiting twice).
            http: The HTTP client to use instead (a caller that already holds one, a test).
        """
        if http is None:
            from omnia.core.system.network.transport import (
                RetryPolicy,
                UrllibHttpClient,
            )

            http = UrllibHttpClient(timeout=timeout, retry=RetryPolicy(max_attempts=1))
        return cls(repo, factory=InferClientFactory(http, wake=wake))

    # --- read-only -------------------------------------------------------------------------
    def machine(self, config: Mapping[str, Any]) -> MachineReport:
        return self._call(lambda client: client.machine(), config)

    def models(
        self,
        config: Mapping[str, Any],
        *,
        kind: str = "",
        mode: str = "",
        prepared: Optional[bool] = None,
        diagnostics: bool = False,
    ) -> LibraryListing:
        """The model library: every model for an admin key, only what is installed for a key
        that may only use the server (the server filters it; ``can_manage`` says which).
        ``diagnostics`` (an admin key) adds each mode's engine (``backend``).
        """
        return self._call(
            lambda client: client.models(
                kind=kind, mode=mode, prepared=prepared, diagnostics=diagnostics
            ),
            config,
        )

    def model(self, config: Mapping[str, Any], model_id: str) -> LibraryModel:
        return self._call(lambda client: client.model(model_id), config)

    def jobs(self, config: Mapping[str, Any]) -> list[Job]:
        return self._call(lambda client: client.jobs(), config)

    def job(self, config: Mapping[str, Any], job_id: str) -> Job:
        return self._call(lambda client: client.job(job_id), config)

    def settings(self, config: Mapping[str, Any]) -> ServerSettings:
        return self._call(lambda client: client.settings(), config)

    def catalog(
        self, config: Mapping[str, Any], *, engines: bool = False
    ) -> ServerCapabilities:
        """What the endpoint can run (its supported models, each installed or not), and
        whether this key may install and remove them (the listing's ``can_manage``).

        The whole listing is read, not ``?prepared=true``: that filter drops a runtime with an
        update out, which still runs (``ServerCapabilities`` keeps what is supported).

        Args:
            engines: The Keys card's reading: asked with ``diagnostics`` so a Download's ⓘ
                names the runtime it installs (a key that may only use the server is refused
                that, ``403``, and read plainly). A picker never asks (D6).
        """
        from omnia.core.system.native_runtimes.omnia_infer.report import (
            ServerCapabilities,
        )

        if not engines:
            return ServerCapabilities.read(self.machine(config), self.models(config))
        try:
            listing = self.models(config, diagnostics=True)
        except InferRefusedError as exc:
            if exc.status_code != 403:
                raise
            listing = self.models(config)
            engines = False
        return ServerCapabilities.read(self.machine(config), listing, engines=engines)

    def usage(self, config: Mapping[str, Any]) -> RuntimeUsage:
        """Which installed models use which engine and files (an admin key): what removing
        one model from one mode deletes (:meth:`RuntimeUsage.plan`)."""
        from omnia.core.system.native_runtimes.omnia_infer.report import RuntimeUsage

        return RuntimeUsage.read(self.models(config, diagnostics=True))

    # --- writes --------------------------------------------------------------------------
    def prepare(
        self,
        config: Mapping[str, Any],
        model_id: str,
        modes: tuple[str, ...],
        *,
        remote_confirmed: bool = False,
    ) -> Job:
        """Install ``model_id``'s environment in ``modes`` (D4) on this computer's omnia-infer,
        or on a remote one when ``remote_confirmed`` (the learner confirmed it on the card,
        ADR-100). The server still decides: a key it does not let manage models is refused
        there (``403``), never here.

        Raises:
            ProviderError: ``config`` is a remote server and ``remote_confirmed`` is False;
                nothing is sent.
        """
        if not (remote_confirmed or self.is_local(config)):
            raise ProviderError(_REMOTE_PREPARE_REFUSED)
        return self._call(lambda client: client.prepare_model(model_id, modes), config)

    def remove_model(
        self,
        config: Mapping[str, Any],
        model_id: str,
        *,
        mode: str = "",
        part: str = "all",
    ) -> Job:
        return self._call(
            lambda client: client.remove_model(model_id, mode=mode, part=part), config
        )

    def install(self, config: Mapping[str, Any], model_id: str, mode: str) -> Job:
        """Download ``model_id``'s weights for ``mode`` (an admin key): once done, a request
        naming it in that mode loads it. An install never prepares (D7).

        Raises:
            InferRefusedError: Refused before anything changed — ``model_not_prepared`` says
                to download it again (it prepares the runtime here; the operator elsewhere).
        """
        return self._call(lambda client: client.fetch_model(model_id, mode), config)

    def remove_weights(self, config: Mapping[str, Any], model_id: str) -> Job:
        """Remove ``model_id``'s weights, for every mode (an admin key): the server stops it
        wherever it is loaded first, and the job says what it freed (``freed_mib``)."""
        return self.remove_model(config, model_id, part="weights")

    def cancel_job(self, config: Mapping[str, Any], job_id: str) -> Job:
        return self._call(lambda client: client.cancel_job(job_id), config)

    def set_idle_timeout(
        self, config: Mapping[str, Any], minutes: int, device: str = ""
    ) -> ServerSettings:
        """Keep an idle model loaded for ``minutes`` — on ``device`` only (``gpu``), or on
        every device; every other setting is kept as the server has it."""
        from dataclasses import replace

        from omnia.core.intelligence.providers.infer.contract import IdlePolicy

        current = self.settings(config)
        idle = current.idle
        if device:
            idle = IdlePolicy(idle.minutes, {**idle.by_device, device: float(minutes)})
        else:
            idle = IdlePolicy(float(minutes), dict(idle.by_device))
        updated = replace(current, idle=idle)
        return self._call(lambda client: client.update_settings(updated), config)

    def stop(self, config: Mapping[str, Any], device: str = "") -> dict[str, Any]:
        """Stop the models running now — on ``device`` only (``gpu``), or every one."""
        from omnia.core.intelligence.providers.infer.contract import StopRequest

        return self._call(
            lambda client: client.stop(StopRequest(device=device or None)), config
        )

    # --- internals -------------------------------------------------------------------------
    def is_local(self, config: Mapping[str, Any]) -> bool:
        """Whether ``config`` is THIS computer's own omnia-infer (D7).

        Its ``runtime`` mark, else its address: :class:`ServedEndpoints` with a repository,
        else the runtime's registered waker (which serves at that address).
        """
        from omnia.core.system.native_runtimes.omnia_infer.served_endpoints import (
            ServedEndpoints,
        )
        from omnia.core.system.native_runtimes.omnia_infer.spec import LEGACY_NAME, NAME
        from omnia.core.system.native_runtimes.wakers import endpoint_waker

        runtime = str(config.get("runtime", "") or "")
        if runtime in (NAME, LEGACY_NAME):
            return True
        base_url = str(config.get("base_url", "") or "")
        if self._repo is not None:
            return ServedEndpoints(self._repo).serves(base_url)
        return bool(base_url) and endpoint_waker("", base_url) is not None

    def _call(
        self, action: Callable[[AdminClient], _T], config: Mapping[str, Any]
    ) -> _T:
        from omnia.core.intelligence.providers.infer.contract import InferError

        client = self._factory.admin(config)  # wakes a local runtime first
        self._require_supported(config)
        try:
            return action(client)
        except InferError as exc:
            raise self._refused(exc, config) from exc

    def _require_supported(self, config: Mapping[str, Any]) -> None:
        """Read the server's ``/health`` once: refuse an older omnia-infer, or a server that
        is not one at all, before any ``/admin`` call reaches it."""
        base_url = str(config.get("base_url", "") or "")
        if base_url in self._supported:
            return
        health = ServerHealth.read(self._factory.health(config))
        if not health.is_infer:
            raise NotInferServerError(_NOT_INFER, status_code=404)
        if not health.supported:
            raise ServerTooOldError(_TOO_OLD)
        self._supported.add(base_url)

    def _refused(self, exc: InferError, config: Mapping[str, Any]) -> InferRefusedError:
        """``exc`` in Omnia's words for its code (see :func:`refusal_text`)."""
        from omnia.core.system.native_runtimes.omnia_infer.report import refusal_text

        if exc.code == "model_not_prepared":
            words = _NOT_PREPARED_HERE if self.is_local(config) else _NOT_PREPARED_THERE
            message = words.format(model=str(exc.extra.get("model") or ""))
        else:
            message = refusal_text(exc.code)
        return InferRefusedError(message, status_code=exc.status, code=exc.code)
