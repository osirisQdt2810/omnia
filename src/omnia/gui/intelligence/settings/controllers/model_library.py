"""The AI settings window's model catalog controller: Local models → Models (§5.5).

This computer's omnia-infer lists every model the machine can run (``GET /admin/models``),
grouped by kind. The page is a read-only catalog: sizes, languages, licences, CPU / GPU badges
and whether each model is installed. A model is downloaded (its runtime prepared on the way)
and removed in a mode on an omnia-infer card in 🔑 Keys, never here. This controller is the
page's door to the server, through
:class:`~omnia.core.intelligence.providers.infer.InferAdmin` with the key saved at install
(ADR-068); the words are
:class:`~omnia.core.system.native_runtimes.omnia_infer.report.ModelLibraryView`'s:

* ``model_library`` reads the page: the runtime's state, then — when it runs — the machine and
  the models; the kind shown rides along (``kind``).

Drawing the page never starts the runtime (the lifecycle rule of ADR-049): a stopped, idle or
stale (``update_needed``) one shows its last list greyed, with Start (the runtime row's own
Restart) — the only thing that wakes it is an explicit click there, or the profile-open hook's
own :meth:`~omnia.core.system.native_runtimes.omnia_infer.control.OmniaInferRuntime.resume`. Every call runs
off the Qt thread (``uses_collection=False``); each answer is pushed to
``window.__snModelLibrary``. Only loaded inside Anki.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import Text, text_of
from omnia.core.system import anki_compat
from omnia.gui.intelligence.settings.context import AiSettingsContext

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer import InferAdmin
    from omnia.core.intelligence.providers.infer.contract import (
        LibraryListing,
        MachineReport,
    )
    from omnia.core.system.native_runtimes.omnia_infer import (
        LibraryFilter,
        ModelLibraryView,
        OmniaInferRuntime,
    )

logger = get_logger("ai_settings")

#: The runtime's states, as the model list reads them (``running`` is read from the server).
#: ``idle`` is a runtime the learner left running that has not woken yet (the profile-open
#: hook wakes it on its own thread; the list only waits and reads again) and reads as probing
#: meanwhile; ``failed`` says why, with Show log.
_PAGE_OF_STATE = {
    "not_installed": "not_installed",
    "installing": "installing",
    "uninstalling": "installing",
    # An update reuses "installing"'s page (busy, no Start offered, polls again): the row
    # above already shows its own progress; the list has nothing new to say until it ends.
    "updating": "installing",
    "idle": "probing",
    "starting": "probing",
    "restarting": "probing",
    "running": "running",
    "stopping": "stopped",
    "stopped": "stopped",
    "failed": "probe_failed",
}

#: Transient ``/admin/machine`` or ``/admin/models`` misses tolerated, in a row, before the page
#: gives up and shows why — the same budget the endpoint card's own setup poll uses
#: (``SETUP_MISSES_MAX``, ``04-omnia-infer.js``): one blip (a timeout, a 502) must not flip a
#: running page to ``probe_failed`` when the very next read would have answered fine.
_MISS_BUDGET = 5


class ModelLibraryController:
    """Local models → Models: the read-only catalog's one op.

    Args:
        ctx: The shared AI settings context (the page push, the repository).
        runtime: Returns the process-wide omnia-infer runtime; injected by tests.
        admin: Builds the :class:`InferAdmin` the page's calls go through; injected by tests
            (a mocked ``Transport``).
    """

    def __init__(
        self,
        ctx: AiSettingsContext,
        runtime: Optional[Callable[[], OmniaInferRuntime]] = None,
        admin: Optional[Callable[[], InferAdmin]] = None,
    ) -> None:
        self._ctx = ctx
        self._runtime_factory = runtime
        self._admin_factory = admin
        # Guards the fields below: two reads may run on their own background threads.
        self._lock = threading.Lock()
        # The machine, read once per page: ``/admin/machine`` probes the GPU (nvidia-smi).
        self._machine: Optional[MachineReport] = None
        # Consecutive misses reading it (reset once it answers): see _MISS_BUDGET.
        self._machine_misses = 0
        # The last listing, drawn again through a blip, and the misses in a row reading it.
        self._last: Optional[LibraryListing] = None
        self._listing_misses = 0
        # Pages are numbered as their read starts; one older than a page already drawn is
        # dropped (a slow read landing after a newer one). `_drawn` is the Qt thread's own.
        self._seq_lock = threading.Lock()
        self._seq = 0
        self._drawn = 0

    def ops(self) -> dict[str, Callable[..., Any]]:
        """The ``{op_name: handler}`` map this controller owns."""
        return {"model_library": self.on_library}

    # --- ops --------------------------------------------------------------------------------
    def on_library(self, data: dict[str, Any]) -> None:
        """Read the page (off-thread) and push it."""
        self._in_background(lambda: self._read(data))

    # --- reading ----------------------------------------------------------------------------
    def _read(self, data: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        """The page as it is now, with the number it was read under (see :meth:`_draw`)."""
        from omnia.core.system.native_runtimes.omnia_infer import (
            UPDATE_NEEDED,
            LibraryFilter,
            ModelLibraryView,
        )

        with self._seq_lock:
            self._seq += 1
            seq = self._seq
        filters = LibraryFilter.read(data)
        runtime = self._runtime()
        status = runtime.status()
        if status.update_needed:
            # Checked before the state → page mapping: an install older than this Omnia's
            # pin never wakes from a request (``wake()`` refuses before the state machine
            # moves), so IDLE would otherwise stay "probing" forever — re-asking every
            # second with nothing to show for it. Read like a stopped one (no polling, no
            # wake) and say why; the runtime row's own Update is what fixes it.
            page, reason = "stopped", UPDATE_NEEDED
        else:
            page = _PAGE_OF_STATE.get(status.state.value, "stopped")
            reason = Text("", "")  # i18n: keep (empty)
            if status.failure is not None:
                reason = status.failure.reason
        endpoint = runtime.endpoint() if page == "running" else None
        if endpoint is not None:
            view = self._from_server(endpoint, filters)
        else:
            if page == "running":
                page = "stopped"
            view = ModelLibraryView(
                page, filter=filters, platform=status.platform, reason=reason
            )
        return seq, view.payload()

    def _from_server(
        self, endpoint: tuple[str, str], filters: LibraryFilter
    ) -> ModelLibraryView:
        """Read the running server: a listing or machine read that misses too many times in a
        row (:data:`_MISS_BUDGET`) is ``probe_failed``, its list still shown with CPU badges
        only then. One blip alone is tolerated quietly, drawing the last listing known.
        """
        from omnia.core.system.native_runtimes.omnia_infer import ModelLibraryView

        admin, config = self._admin(), self._config(endpoint)
        with self._lock:
            try:
                listing = admin.models(config)
            except ProviderError as exc:
                self._listing_misses += 1
                if self._listing_misses < _MISS_BUDGET and self._last is not None:
                    logger.info(
                        "ai_settings: omnia-infer did not answer /admin/models "
                        "(miss %d/%d): %s",
                        self._listing_misses,
                        _MISS_BUDGET,
                        exc,
                    )
                    listing = self._last
                else:
                    logger.info(
                        "ai_settings: omnia-infer did not answer /admin/models: %s", exc
                    )
                    return ModelLibraryView(
                        "probe_failed",
                        listing=self._last,
                        reason=self._pair(exc),
                        filter=filters,
                    )
            else:
                self._listing_misses = 0
                self._last = listing
            if self._machine is None:
                try:
                    machine = admin.machine(config)
                except ProviderError as exc:
                    self._machine_misses += 1
                    if self._machine_misses >= _MISS_BUDGET:
                        logger.info(
                            "ai_settings: omnia-infer could not read this computer: %s",
                            exc,
                        )
                        return ModelLibraryView(
                            "probe_failed",
                            listing=listing,
                            reason=self._pair(exc),
                            filter=filters,
                        )
                    logger.info(
                        "ai_settings: omnia-infer did not answer /admin/machine "
                        "(miss %d/%d): %s",
                        self._machine_misses,
                        _MISS_BUDGET,
                        exc,
                    )
                else:
                    self._machine = machine
                    self._machine_misses = 0
            return ModelLibraryView(
                "running",
                machine=self._machine,
                listing=listing,
                filter=filters,
            )

    # --- helpers ----------------------------------------------------------------------------
    def _in_background(self, work: Callable[[], tuple[int, dict[str, Any]]]) -> None:
        anki_compat.run_in_background(
            work,
            on_success=self._draw,
            on_failure=lambda exc: self._push(self._failed(exc)),
            uses_collection=False,
        )

    def _draw(self, page: tuple[int, dict[str, Any]]) -> None:
        """Push ``page`` unless a page read after it was drawn already (on the Qt thread)."""
        seq, payload = page
        if seq < self._drawn:
            return
        self._drawn = max(self._drawn, seq)
        self._push(payload)

    def _failed(self, exc: Exception) -> dict[str, Any]:
        """A read that failed outright: the page says why, with Retry and Show log."""
        if not isinstance(exc, ProviderError):
            logger.exception("ai_settings: reading the model list failed", exc_info=exc)
        from omnia.core.system.native_runtimes.omnia_infer import ModelLibraryView

        return ModelLibraryView("probe_failed", reason=self._pair(exc)).payload()

    @staticmethod
    def _config(endpoint: tuple[str, str]) -> dict[str, str]:
        """This computer's server as ``InferAdmin`` takes it: its address and the admin key
        saved at install (ADR-068); ``runtime`` marks it local (D7)."""
        from omnia.core.system.native_runtimes.omnia_infer import NAME

        base_url, key = endpoint
        return {"base_url": base_url, "api_key": key, "runtime": NAME}

    @staticmethod
    def _pair(exc: Exception) -> Text:
        """``exc``'s words as a pair (a :class:`Text` keeps its Vietnamese)."""
        reason = text_of(exc)
        if isinstance(reason, Text):
            return reason
        words = str(reason)
        return Text(words, words)  # i18n: keep (the failure's own words)

    def _runtime(self) -> OmniaInferRuntime:
        if self._runtime_factory is not None:
            return self._runtime_factory()
        from omnia.core.system.native_runtimes.omnia_infer import default_runtime

        return default_runtime(self._ctx.repo)

    def _admin(self) -> InferAdmin:
        """The admin calls, built with ``wake=False``: its client's own wake step is a no-op,
        so drawing the page never starts a runtime — every read is already gated on a
        running one via ``endpoint() is not None``."""
        if self._admin_factory is not None:
            return self._admin_factory()
        from omnia.core.intelligence.providers.infer import InferAdmin

        return InferAdmin.for_endpoint(self._ctx.repo, wake=False, timeout=15)

    def _push(self, payload: dict[str, Any]) -> None:
        self._ctx.eval_js(f"window.__snModelLibrary({json.dumps(payload)});")
