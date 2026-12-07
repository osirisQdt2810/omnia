"""The AI settings window's model list controller: Native runtimes → Models (§5.5).

This computer's omnia-infer lists every model the machine can run (``GET /admin/models``),
grouped by kind, and prepares each one's runtime on the learner's click (D4: the environment
only, never the weights — those download when the model is picked in 🔑 Keys). This controller
is the page's door to it, through :class:`~omnia.core.intelligence.providers.infer.InferAdmin` with the key
saved at install (ADR-068); the words are
:class:`~omnia.core.system.native_runtimes.omnia_infer.report.ModelLibraryView`'s:

* ``model_library`` reads the page: the runtime's state, then — when it runs — the machine, the
  models, the jobs and what is served; the filters ride along (``kind``, ``prepared_only``);
* ``prepare_model`` (``model``, ``modes``), ``remove_model`` (``model``, ``mode``, ``part``) and
  ``cancel_model_job`` (``job_id``) start or stop a job, then read the page again;
* the page asks again every second while a job runs, and not at all otherwise.

Drawing the page never starts the runtime (the lifecycle rule of ADR-049): a stopped, idle or
stale (``update_needed``) one shows its last list read-only, with Start (the runtime row's own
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
from omnia.core.language.i18n import Text, t, text_of, tr
from omnia.core.system import anki_compat
from omnia.gui.intelligence.settings.context import AiSettingsContext

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer import InferAdmin
    from omnia.core.intelligence.providers.infer.contract import (
        Job,
        LibraryListing,
        MachineReport,
        Selection,
    )
    from omnia.core.system.native_runtimes.omnia_infer import (
        LibraryFilter,
        ModelLibraryView,
        OmniaInferRuntime,
    )

logger = get_logger("ai_settings")

_MODES = ("cpu", "gpu")
_PARTS = ("all", "env", "weights")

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

#: Transient ``/admin/machine`` or ``/admin/jobs`` misses tolerated, in a row, before the page
#: gives up and shows why — the same budget the endpoint card's own setup poll uses
#: (``SETUP_MISSES_MAX``, ``04-omnia-infer.js``): one blip (a timeout, a 502) must not flip a
#: running page to ``probe_failed`` — nor, for the once-a-second jobs read, stop the poll —
#: when the very next one would have answered fine.
_MISS_BUDGET = 5


class ModelLibraryController:
    """Native runtimes → Models ops.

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
        # Guards every field below: a poll and an action each run on their own background
        # thread (`anki_compat.run_in_background`), so `_last` and `_last_running_ids` must
        # never be read or written out of step with each other, nor `_cancelling` torn by an
        # action's write landing between a poll's read and its own write.
        self._lock = threading.Lock()
        # The machine, read once per page: ``/admin/machine`` probes the GPU (nvidia-smi).
        self._machine: Optional[MachineReport] = None
        # Consecutive misses reading it (reset once it answers): see _MISS_BUDGET.
        self._machine_misses = 0
        # The last jobs read and consecutive misses reading it (reset once it answers): a
        # per-second read tolerates the same budget as the machine, degrading onto this
        # instead of discarding the whole page (see _MISS_BUDGET).
        self._last_jobs: tuple[Job, ...] = ()
        self._jobs_misses = 0
        # The last listing and selection, re-drawn with fresh jobs while a job runs. Same
        # miss budget as the machine and the jobs read (see _MISS_BUDGET).
        self._last: Optional[tuple[LibraryListing, Selection]] = None
        self._listing_misses = 0
        # The running/queued job ids as of that listing: a poll refetches once this set
        # changes, not only once it empties (a second queued job would else hide a first
        # job's completion until it, too, is done).
        self._last_running_ids: frozenset[str] = frozenset()
        # The jobs asked to cancel and still running: "Cancelling…", with no second Cancel.
        self._cancelling: set[str] = set()
        # The modes submitted with a Prepare, by its job id (the Job payload carries none of
        # its own): lets Retry retry what the learner actually chose rather than guessing.
        self._job_modes: dict[str, tuple[str, ...]] = {}
        # The models a Prepare or Remove was clicked for and is still on its way to the
        # server: their rows offer no second click, whatever an older jobs read says. Its own
        # lock, never held across I/O: the Qt thread marks a click while a poll holds `_lock`
        # across HTTP.
        self._pending_lock = threading.Lock()
        self._pending: set[str] = set()
        # Pages are numbered as their read starts; one older than a page already drawn is
        # dropped (a slow poll landing after a newer read). `_drawn` is the Qt thread's own.
        self._seq_lock = threading.Lock()
        self._seq = 0
        self._drawn = 0

    def ops(self) -> dict[str, Callable[..., Any]]:
        """The ``{op_name: handler}`` map this controller owns."""
        return {
            "model_library": self.on_library,
            "prepare_model": self.on_prepare,
            "remove_model": self.on_remove,
            "cancel_model_job": self.on_cancel,
        }

    # --- ops --------------------------------------------------------------------------------
    def on_library(self, data: dict[str, Any]) -> None:
        """Read the page (off-thread) and push it.

        ``poll`` (the page's once-a-second ask while a job runs) reads ``/admin/jobs`` only,
        re-drawing the last listing with them, until no job runs any more.
        """
        self._in_background(lambda: self._read(data))

    def on_prepare(self, data: dict[str, Any]) -> None:
        """Prepare a model's runtime for ``modes`` (the environment only, D4)."""
        model = str(data.get("model", ""))
        raw = data.get("modes")
        modes = (
            tuple(str(m) for m in raw if m in _MODES) if isinstance(raw, list) else ()
        )
        if not model or not modes:
            self._push(self._refused())
            return

        def prepare(admin: InferAdmin, config: dict[str, str]) -> None:
            job = admin.prepare(config, model, modes)
            with self._lock:
                self._job_modes[job.id] = modes

        self._act(data, prepare, model)

    def on_remove(self, data: dict[str, Any]) -> None:
        """Remove a model's ``part`` (``weights``, ``env``, ``all``) for ``mode`` (``""``: all)."""
        model = str(data.get("model", ""))
        mode = str(data.get("mode") or "")
        part = str(data.get("part") or "all")
        if not model or part not in _PARTS or (mode and mode not in _MODES):
            self._push(self._refused())
            return
        self._act(
            data,
            lambda admin, config: admin.remove_model(
                config, model, mode=mode, part=part
            ),
            model,
        )

    def on_cancel(self, data: dict[str, Any]) -> None:
        """Cancel a running job (a prepare, a remove)."""
        job_id = str(data.get("job_id", ""))
        if not job_id:
            self._push(self._refused())
            return

        def cancel(admin: InferAdmin, config: dict[str, str]) -> None:
            # Only marked "Cancelling…" once the server has accepted the cancel: a refusal
            # (e.g. 409 engine_busy) must leave the Cancel button in place, not stick the row
            # on "Cancelling…" with no way to ask again.
            admin.cancel_job(config, job_id)
            with self._lock:
                self._cancelling.add(job_id)

        self._act(data, cancel)

    # --- reading ----------------------------------------------------------------------------
    def _read(
        self, data: dict[str, Any], notice: Text | None = None
    ) -> tuple[int, dict[str, Any]]:
        """The page as it is now, ``notice`` said above it (a refusal, a failure), with the
        number it was read under (see :meth:`_draw`)."""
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
            view = self._from_server(endpoint, filters, poll=bool(data.get("poll")))
        else:
            if page == "running":
                page = "stopped"
            view = ModelLibraryView(
                page, filter=filters, platform=status.platform, reason=reason
            )
        payload = view.payload()
        if notice is not None:
            payload["notice"] = tr(notice)
        return seq, payload

    def _from_server(
        self, endpoint: tuple[str, str], filters: LibraryFilter, *, poll: bool = False
    ) -> ModelLibraryView:
        """Read the running server: a machine, jobs or listing read that misses too many
        times in a row (:data:`_MISS_BUDGET`) is ``probe_failed``, its list still shown with
        CPU chips only then. One blip alone is tolerated quietly — degrading onto the last
        jobs/listing known instead, so the list and the poll both survive it (the listing
        is refetched only when a poll's own reuse does not already apply). A ``poll`` while
        a job runs otherwise reads the jobs alone.
        """
        from omnia.core.system.native_runtimes.omnia_infer import ModelLibraryView

        admin, config = self._admin(), self._config(endpoint)
        with self._lock:
            try:
                jobs = tuple(admin.jobs(config))
            except ProviderError as exc:
                self._jobs_misses += 1
                if self._jobs_misses >= _MISS_BUDGET:
                    logger.info(
                        "ai_settings: omnia-infer did not answer /admin/jobs: %s", exc
                    )
                    listing, selection = self._last or (None, None)
                    return ModelLibraryView(
                        "probe_failed",
                        listing=listing,
                        jobs=self._last_jobs,
                        selection=selection,
                        reason=self._pair(exc),
                        filter=filters,
                        cancelling=frozenset(self._cancelling),
                        job_modes=dict(self._job_modes),
                        pending=self._pending_now(),
                    )
                logger.info(
                    "ai_settings: omnia-infer did not answer /admin/jobs "
                    "(miss %d/%d): %s",
                    self._jobs_misses,
                    _MISS_BUDGET,
                    exc,
                )
                jobs = self._last_jobs
            else:
                self._jobs_misses = 0
                self._last_jobs = jobs
            running_ids = frozenset(
                j.id for j in jobs if j.state in ("queued", "running")
            )
            self._cancelling &= running_ids
            cancelling = frozenset(self._cancelling)
            if (
                poll
                and self._last is not None
                and running_ids == self._last_running_ids
            ):
                listing, selection = self._last
            else:
                try:
                    listing, selection = admin.models(config), admin.selection(config)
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
                        listing, selection = self._last
                    else:
                        logger.info(
                            "ai_settings: omnia-infer did not answer /admin/models: %s",
                            exc,
                        )
                        cached = self._last
                        return ModelLibraryView(
                            "probe_failed",
                            listing=cached[0] if cached else None,
                            jobs=jobs,
                            selection=cached[1] if cached else None,
                            reason=self._pair(exc),
                            filter=filters,
                            cancelling=cancelling,
                            job_modes=dict(self._job_modes),
                            pending=self._pending_now(),
                        )
                else:
                    self._listing_misses = 0
                    self._last = (listing, selection)
            self._last_running_ids = running_ids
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
                            jobs=jobs,
                            selection=selection,
                            reason=self._pair(exc),
                            filter=filters,
                            cancelling=cancelling,
                            job_modes=dict(self._job_modes),
                            pending=self._pending_now(),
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
                jobs=jobs,
                selection=selection,
                filter=filters,
                cancelling=cancelling,
                job_modes=dict(self._job_modes),
                pending=self._pending_now(),
            )

    # --- helpers ----------------------------------------------------------------------------
    def _act(
        self,
        data: dict[str, Any],
        action: Callable[[InferAdmin, dict[str, str]], Any],
        model: str = "",
    ) -> None:
        """Run ``action`` against this computer's server, then read the page again; a
        refusal is said above the list. ``model``'s row offers no second click while the
        action is on its way: a poll whose jobs read predates the job draws none for it.
        """
        if model:
            with self._pending_lock:
                self._pending.add(model)

        def work() -> tuple[int, dict[str, Any]]:
            notice: Text | None = None
            try:
                endpoint = self._runtime().endpoint()
                if endpoint is None:
                    notice = Text(
                        "Start omnia-infer to prepare or remove models.",
                        "Hãy chạy omnia-infer để chuẩn bị hoặc gỡ model.",
                    )
                else:
                    try:
                        action(self._admin(), self._config(endpoint))
                    except ProviderError as exc:
                        logger.info(
                            "ai_settings: the model list's action was refused: %s", exc
                        )
                        notice = self._pair(exc)
            finally:
                # Before the read after it: that read shows the job, or the refusal with
                # the row's buttons back.
                if model:
                    with self._pending_lock:
                        self._pending.discard(model)
            return self._read(data, notice)

        self._in_background(work)

    def _in_background(self, work: Callable[[], tuple[int, dict[str, Any]]]) -> None:
        anki_compat.run_in_background(
            work,
            on_success=self._draw,
            on_failure=lambda exc: self._push(self._failed(exc)),
            uses_collection=False,
        )

    def _pending_now(self) -> frozenset[str]:
        """The models with a click on its way, read under their own short lock."""
        with self._pending_lock:
            return frozenset(self._pending)

    def _draw(self, page: tuple[int, dict[str, Any]]) -> None:
        """Push ``page`` unless a page read after it was drawn already (on the Qt thread).

        A page that says something (a refusal) is always drawn: its words are news even if
        a newer read beat it to the page.
        """
        seq, payload = page
        if seq < self._drawn and not payload.get("notice"):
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
    def _refused() -> dict[str, Any]:
        """A request the page should never send (an unknown mode or part): said, not sent;
        the page reads the list again."""
        return {
            "notice": t(
                "That is not possible right now — the list has changed.",
                "Lúc này không làm được việc đó — danh sách đã thay đổi.",
            ),
            "refresh": True,
        }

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
        so drawing or acting on the page never starts a runtime — every caller already gated
        on a running one via ``endpoint() is not None``."""
        if self._admin_factory is not None:
            return self._admin_factory()
        from omnia.core.intelligence.providers.infer import InferAdmin

        return InferAdmin.for_endpoint(self._ctx.repo, wake=False, timeout=15)

    def _push(self, payload: dict[str, Any]) -> None:
        self._ctx.eval_js(f"window.__snModelLibrary({json.dumps(payload)});")
