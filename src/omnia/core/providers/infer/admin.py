"""``InferAdmin``: typed ``/admin`` calls for one endpoint, with a 0.5-server fallback.

The admin surface every GUI piece needs: the model library (Native runtimes, §5.5), prepare
(local only, D7), and a pick (weights + load, D4) that falls back to 0.5's ``PUT /setup`` for one
release when the endpoint has not been upgraded yet. ``config`` is the same flattened endpoint
dict every ``core/providers/infer`` class takes (``base_url``, ``api_key``, ``runtime``).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any, Optional, TypeVar

from omnia.core.i18n import Text
from omnia.core.providers.errors import ProviderError
from omnia.core.providers.infer.client_factory import InferClientFactory

if TYPE_CHECKING:
    from omnia_infer_client import AdminClient
    from omnia_infer_client.schemas.admin.engines import EngineInfo
    from omnia_infer_client.schemas.admin.jobs import Job
    from omnia_infer_client.schemas.admin.library import LibraryListing, LibraryModel
    from omnia_infer_client.schemas.admin.machine import MachineReport
    from omnia_infer_client.schemas.admin.selection import Selection, SelectionUpdate

    from omnia.core.network.http import HttpClient

_T = TypeVar("_T")

#: Said when `prepare` is asked of any endpoint `ServedEndpoints` does not recognise as this
#: computer's own runtime (D7: Omnia never prepares an environment on a remote server).
_REMOTE_PREPARE_REFUSED = Text(
    "Omnia only prepares models on this computer's own omnia-infer. A remote server's "
    "operator prepares its models there.",
    "Omnia chỉ chuẩn bị model trên omnia-infer của chính máy này. Với server từ xa, người "
    "quản trị server đó sẽ chuẩn bị model ở phía họ.",
)


class InferAdmin:
    """One endpoint's ``/admin`` surface, with the local-only guard on ``prepare`` (D7).

    Args:
        repo: A :class:`~omnia.core.config.repository.ConfigRepository`-like object, used only
            to recognise THIS computer's own runtime (:class:`~omnia.core.runtime.omnia_infer.
            served_endpoints.ServedEndpoints`); ``None`` (a snapshot hub, a test) means no
            endpoint is ever recognised as local, so :meth:`prepare` always refuses. Typed
            ``Any`` to avoid a hard import cycle with ``omnia.core.config``.
        http: The HTTP client calls go through, for both the typed client and the 0.5 fallback.
        factory: Builds the endpoint's typed clients (DIP; tests inject a fake one).
    """

    def __init__(
        self,
        repo: Any = None,
        http: Optional[HttpClient] = None,
        factory: Optional[InferClientFactory] = None,
    ) -> None:
        self._repo = repo
        self._http = http
        self._factory = factory or InferClientFactory(http)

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
        all: bool = False,
        diagnostics: bool = False,
    ) -> LibraryListing:
        return self._call(
            lambda client: client.models(
                kind=kind,
                mode=mode,
                prepared=prepared,
                all=all,
                diagnostics=diagnostics,
            ),
            config,
        )

    def model(self, config: Mapping[str, Any], model_id: str) -> LibraryModel:
        return self._call(lambda client: client.model(model_id), config)

    def engines(self, config: Mapping[str, Any]) -> list[EngineInfo]:
        """Read-only diagnostics (D6): never shown to the learner."""
        return self._call(lambda client: client.engines(), config)

    def selection(self, config: Mapping[str, Any]) -> Selection:
        return self._call(lambda client: client.selection(), config)

    def jobs(self, config: Mapping[str, Any]) -> list[Job]:
        return self._call(lambda client: client.jobs(), config)

    def job(self, config: Mapping[str, Any], job_id: str) -> Job:
        return self._call(lambda client: client.job(job_id), config)

    def cancel_job(self, config: Mapping[str, Any], job_id: str) -> Job:
        return self._call(lambda client: client.cancel_job(job_id), config)

    # --- writes --------------------------------------------------------------------------
    def prepare(
        self, config: Mapping[str, Any], model_id: str, modes: tuple[str, ...]
    ) -> Job:
        """Install ``model_id``'s environment in ``modes`` (D4): local endpoints only (D7).

        Raises:
            ProviderError: ``config`` is not this computer's own omnia-infer.
        """
        if not self._is_local(config):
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

    def pick(self, config: Mapping[str, Any], update: SelectionUpdate) -> Optional[Job]:
        """Fetch ``update``'s missing weights and load it (D4): a pick never prepares (D7).

        Falls back to 0.5's ``PUT /setup`` (:class:`~omnia.core.providers.endpoints.
        server_control.ServerControl`) when the endpoint has no typed ``/admin/selection``
        (an older omnia-infer, still served for one release). Returns ``None`` in that case —
        there is no typed :class:`Job` to report, and the caller follows 0.5's own
        ``GET /setup`` polling instead, exactly as it already does for a 0.5 server today.
        """
        from omnia_infer_client.errors import InferError

        try:
            return self._factory.admin(config).update_selection(update)
        except InferError as exc:
            if exc.status != 404:
                raise ProviderError(exc.message, status_code=exc.status) from exc
        self._legacy_pick(config, update)
        return None

    # --- internals -------------------------------------------------------------------------
    def _legacy_pick(self, config: Mapping[str, Any], update: SelectionUpdate) -> None:
        """0.5's ``PUT /setup``, for a server without ``/admin/selection`` (one release, §2.8).

        Only ``text``/``stt``/``image`` have a 0.5 shape — ``tts``/``embeddings`` endpoint
        choices are new in 0.6 and a 0.5 server has nothing to receive them on, so they are
        silently left out rather than sent somewhere that cannot use them.
        """
        from omnia.core.providers.endpoints.server_control import ServerControl

        self._factory.wake(config)
        control = ServerControl(
            str(config.get("base_url", "") or ""),
            str(config.get("api_key", "") or ""),
            self._http_or_default(),
        )
        control.select_models(_legacy_selection(update), load=update.load)

    def _is_local(self, config: Mapping[str, Any]) -> bool:
        """Whether ``config`` is THIS computer's own omnia-infer (D7; :class:`ServedEndpoints`)."""
        if self._repo is None:
            return False
        from omnia.core.runtime.omnia_infer.served_endpoints import ServedEndpoints
        from omnia.core.runtime.omnia_infer.spec import LEGACY_NAME, NAME

        runtime = str(config.get("runtime", "") or "")
        if runtime in (NAME, LEGACY_NAME):
            return True
        return ServedEndpoints(self._repo).serves(str(config.get("base_url", "") or ""))

    def _http_or_default(self) -> HttpClient:
        from omnia.core.network.http import DEFAULT_HTTP_CLIENT

        return self._http or DEFAULT_HTTP_CLIENT

    def _call(
        self, action: Callable[[AdminClient], _T], config: Mapping[str, Any]
    ) -> _T:
        from omnia_infer_client.errors import InferError

        try:
            return action(self._factory.admin(config))
        except InferError as exc:
            raise ProviderError(exc.message, status_code=exc.status) from exc


def _legacy_selection(update: SelectionUpdate) -> dict[str, Any]:
    """``SelectionUpdate`` as 0.5's ``PUT /setup`` body (``ServerControl.select_models``)."""
    body: dict[str, Any] = {}
    if update.text is not None:
        body["text"] = {"model": update.text.model, "mode": update.text.mode}
    if update.stt is not None:
        body["stt"] = [
            {"model": choice.model, "mode": choice.mode} for choice in update.stt
        ]
    if update.image is not None:
        body["image"] = {"model": update.image.model, "mode": update.image.mode}
    return body
