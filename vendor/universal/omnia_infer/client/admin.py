"""``AdminClient``: one omnia-infer endpoint's ``/admin`` surface, over an injected
:class:`~omnia_infer.client.transport.Transport`. Calls needing the ``admin`` scope are refused by
the server itself (403); this client sends whatever token it was built with."""

from __future__ import annotations

from typing import Optional

from omnia_infer.client.api_paths import ApiPaths
from omnia_infer.client.codec import Codec
from omnia_infer.client.schemas.admin.engines import EngineInfo
from omnia_infer.client.schemas.admin.jobs import Job
from omnia_infer.client.schemas.admin.library import LibraryListing, LibraryModel, PrepareRequest
from omnia_infer.client.schemas.admin.machine import MachineReport
from omnia_infer.client.schemas.admin.selection import Selection, SelectionUpdate
from omnia_infer.client.schemas.admin.settings import ServerSettings
from omnia_infer.client.schemas.admin.status import ServerStatus, StopRequest, WarmRequest
from omnia_infer.client.transport import JsonExchange, Transport, UrllibTransport


class AdminClient:
    """One endpoint's ``/admin`` surface: machine, the model library, engines, selection, jobs,
    settings and status."""

    def __init__(self, base_url: str, api_key: str = "", *,
                transport: Optional[Transport] = None, timeout: float = 60.0) -> None:
        self._http = JsonExchange(base_url, api_key, transport or UrllibTransport(), timeout)

    def machine(self) -> MachineReport:
        return Codec.decode(MachineReport, self._http.get(ApiPaths.ADMIN_MACHINE))

    # --- the model library -------------------------------------------------------------------
    def models(self, *, kind: str = "", mode: str = "", prepared: Optional[bool] = None,
              all: bool = False, diagnostics: bool = False) -> LibraryListing:
        query = self._query({"kind": kind, "mode": mode,
                             "prepared": "true" if prepared else ("" if prepared is None
                                                                  else "false"),
                             "all": "true" if all else "", "diagnostics": "true" if diagnostics
                             else ""})
        return Codec.decode(LibraryListing, self._http.get(ApiPaths.ADMIN_MODELS + query))

    def model(self, model_id: str) -> LibraryModel:
        return Codec.decode(LibraryModel, self._http.get(ApiPaths.admin_model(model_id)))

    def prepare_model(self, model_id: str, modes: tuple[str, ...]) -> Job:
        return Codec.decode(Job, self._http.post(ApiPaths.admin_model_prepare(model_id),
                                                 PrepareRequest(modes)))

    def remove_model(self, model_id: str, *, mode: str = "", part: str = "all") -> Job:
        query = self._query({"mode": mode, "part": part})
        return Codec.decode(Job, self._http.delete(ApiPaths.admin_model(model_id) + query))

    # --- engines (read-only diagnostics, D6) ------------------------------------------------
    def engines(self) -> list[EngineInfo]:
        data = self._http.get(ApiPaths.ADMIN_ENGINES)
        return [Codec.decode(EngineInfo, item) for item in data]

    # --- selection -----------------------------------------------------------------------------
    def selection(self) -> Selection:
        return Codec.decode(Selection, self._http.get(ApiPaths.ADMIN_SELECTION))

    def update_selection(self, update: SelectionUpdate) -> Job:
        return Codec.decode(Job, self._http.put(ApiPaths.ADMIN_SELECTION, update))

    # --- jobs ------------------------------------------------------------------------------------
    def jobs(self) -> list[Job]:
        data = self._http.get(ApiPaths.ADMIN_JOBS)
        return [Codec.decode(Job, item) for item in data]

    def job(self, job_id: str) -> Job:
        return Codec.decode(Job, self._http.get(ApiPaths.admin_job(job_id)))

    def cancel_job(self, job_id: str) -> Job:
        return Codec.decode(Job, self._http.delete(ApiPaths.admin_job(job_id)))

    # --- settings / status -----------------------------------------------------------------------
    def settings(self) -> ServerSettings:
        return Codec.decode(ServerSettings, self._http.get(ApiPaths.ADMIN_SETTINGS))

    def update_settings(self, settings: ServerSettings) -> ServerSettings:
        return Codec.decode(ServerSettings, self._http.put(ApiPaths.ADMIN_SETTINGS, settings))

    def status(self) -> ServerStatus:
        return Codec.decode(ServerStatus, self._http.get(ApiPaths.ADMIN_STATUS))

    def warm(self, request: Optional[WarmRequest] = None) -> dict:
        return self._http.post(ApiPaths.ADMIN_WARM, request or WarmRequest())

    def stop(self, request: Optional[StopRequest] = None) -> dict:
        return self._http.post(ApiPaths.ADMIN_STOP, request or StopRequest())

    @staticmethod
    def _query(params: dict) -> str:
        parts = [f"{key}={value}" for key, value in params.items() if value]
        return f"?{'&'.join(parts)}" if parts else ""
