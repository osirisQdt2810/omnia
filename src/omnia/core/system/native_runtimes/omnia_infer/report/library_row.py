"""One model of this computer's omnia-infer, as a row of the Native runtimes model list (pure).

:class:`LibraryRow` reads one typed ``LibraryModel`` (``GET /admin/models``), the jobs that act on
it (``GET /admin/jobs``) and whether it is served now, into what its row shows:

* its name, size, licence and language, and a CPU / GPU chip per mode this computer has a build
  for (a mode the hardware blocks is greyed with its reason; a mode with no build has no chip);
* its **runtime** state (D4: the environment a model needs, prepared per mode) and its
  **weights** state (downloaded when the model is picked on its endpoint in 🔑 Keys);
* what may be done now: Prepare (each mode with what it downloads), Update, Cancel, Retry,
  Remove (the weights, or one mode's runtime).

A runtime is its ENGINE's (omnia-infer 0.7.5), shared per mode by every model on it: a row's
runtime part (:meth:`~LibraryRow.runtime_payload`, its :attr:`~LibraryRow.modes`) is drawn per
family (``ModelFamily``); its size part (:meth:`~LibraryRow.size_payload`) is the model's own.

The jobs are read as ``/admin/jobs`` lists them: the running and queued ones first, then the
finished ones, newest first. A finished job carries no time, so that order is what says which
Prepare or Remove of a model came last.

"Runtime" is the learner's word for an environment; no engine name is read or shown (D6).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.language.i18n import Text, join, tr
from omnia.core.system.native_runtimes.omnia_infer.report.job import JobStatus
from omnia.core.system.native_runtimes.omnia_infer.report.reasons import (
    reason_text,
    refusal_text,
    size_text,
    weights_present_text,
    weights_text,
)

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer.contract import (
        Job,
        LibraryModel,
        ModelModeState,
    )

#: The two modes, in the order their chips show.
MODES = ("cpu", "gpu")
#: The environment states a model is usable in.
_PREPARED = frozenset({"prepared", "update_available"})
#: The availabilities a chip is drawn for (``no_build`` and ``filtered`` have none).
_SHOWN = frozenset({"available", "blocked"})
#: The job kinds a row's own buttons start (a ``fetch`` is a pick's, made in 🔑 Keys).
_ROW_JOBS = frozenset({"prepare", "remove"})
_ENDED = frozenset({"done", "failed", "cancelled"})
#: What a running job of each kind is doing to the row (any other kind: preparing).
_RUNNING_STATE = {"remove": "removing", "fetch": "downloading"}

_GPU_UNREAD = Text("The GPU could not be read.", "Không đọc được GPU.")
_REMOVE_WEIGHTS = Text(
    "Remove the weights (keeps it prepared)", "Gỡ trọng số (vẫn giữ phần đã chuẩn bị)"
)
_REMOVE_RUNTIME = Text("Remove the {mode} runtime", "Gỡ runtime {mode}")
#: What a runtime's Remove also does: the runtime is its engine's, shared by other models.
_SHARED_RUNTIME = Text(
    "Every model that uses this runtime will need preparing again.",
    "Mọi model dùng runtime này sẽ cần được chuẩn bị lại.",
)


@dataclass(frozen=True)
class LibraryRow:
    """One model's row: read it with :meth:`read`, draw it with :meth:`payload`.

    Args:
        model: The typed model, as ``/admin/models`` lists it.
        jobs: Every job the server reports, in its order (see the module docstring); those
            targeting this model count.
        in_use: Whether the server serves it now (as any kind).
        gpu_unread: The machine's report could not be read: only CPU chips are shown.
        cancelling: The jobs Omnia asked the server to cancel that may still be running (a
            cancel can take half a minute; the server's job says nothing of it).
        job_modes: The modes a Prepare job was submitted for, by its job id (the server's
            own ``Job`` carries no mode of its own) — the controller's memory of what the
            learner actually chose, so Retry retries that rather than guessing; empty once
            it no longer knows (e.g. after a restart).
        pending: A Prepare or Remove was clicked for it and has not reached the server yet:
            no button is offered, so a second click cannot send it twice.
        modes: The modes whose runtime this row reads and acts on (chips show every mode).
        family_ids: The models sharing that runtime, whose Prepare and Remove are its own.
    """

    model: LibraryModel
    jobs: tuple[Job, ...] = ()
    in_use: bool = False
    gpu_unread: bool = False
    cancelling: frozenset[str] = frozenset()
    job_modes: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    pending: bool = False
    modes: tuple[str, ...] = MODES
    family_ids: frozenset[str] = frozenset()

    # --- reading --------------------------------------------------------------------------
    def chips(self) -> list[tuple[str, ModelModeState]]:
        """``(mode, state)`` per mode with a chip, CPU first."""
        found = []
        for mode in MODES:
            state = self.model.modes.get(mode)
            if state is None or state.availability not in _SHOWN:
                continue
            if self.gpu_unread and mode == "gpu":
                continue
            found.append((mode, state))
        return found

    @property
    def visible(self) -> bool:
        """Whether the row is listed at all: a model with no build here has no chip."""
        return bool(self.chips())

    @property
    def blocked(self) -> bool:
        """Every mode it has a chip for is blocked: listed, greyed."""
        return all(state.availability == "blocked" for _, state in self.chips())

    @property
    def prepared(self) -> bool:
        """Its runtime is prepared for at least one mode."""
        return bool(self.prepared_modes())

    @property
    def recommended(self) -> bool:
        """The server recommends it in a mode this computer can run."""
        return any(s.recommended for _, s in self._available())

    def runtime_chips(self) -> list[tuple[str, ModelModeState]]:
        """:meth:`chips` of the modes whose runtime this row reads (:attr:`modes`)."""
        return [(m, s) for m, s in self.chips() if m in self.modes]

    def prepared_modes(self) -> list[str]:
        return [m for m, s in self.runtime_chips() if s.env in _PREPARED]

    def _available(self) -> list[tuple[str, ModelModeState]]:
        return [
            (m, s) for m, s in self.runtime_chips() if s.availability == "available"
        ]

    def _missing_modes(self) -> list[tuple[str, ModelModeState]]:
        """Available modes not prepared yet, each with its state (what Prepare offers, and
        the mode a stale Prepare job's own silence about its mode is told apart by)."""
        return [(m, s) for m, s in self._available() if s.env not in _PREPARED]

    def job(self) -> Optional[Job]:
        """The job working on this model now (a prepare, a remove, a fetch): a running one,
        else a queued one, else None.

        A running job is chosen by its state, never by where the list puts it; what is on
        disk (the listing's ``env``) says what a finished job left.
        """
        mine = self._mine()
        for state in ("running", "queued"):
            found = next((job for job in mine if job.state == state), None)
            if found is not None:
                return found
        return None

    def last_ended(self) -> Optional[Job]:
        """This model's Prepare or Remove that ended last (the first the server lists)."""
        return next(
            (j for j in self._mine() if j.kind in _ROW_JOBS and j.state in _ENDED), None
        )

    def _submitted_modes(self) -> Optional[tuple[str, ...]]:
        """The modes :meth:`last_ended`'s Prepare was actually submitted for, when the
        controller still remembers them (:attr:`job_modes`, keyed by job id); ``None`` once
        it does not — a restart forgets, and a stored mode no longer offered or built here
        is not trusted either.
        """
        last = self.last_ended()
        if last is None or last.kind != "prepare":
            return None
        modes = self.job_modes.get(last.id)
        if modes is None or any(m not in self.model.modes for m in modes):
            return None
        return modes

    def _raw_failure(self) -> Optional[Text]:
        """The Prepare that ended last having failed — unless the mode it targeted is now
        prepared (a Retry superseded it; the Job payload carries no mode of its own, so a
        stale one is told apart only by every available mode now being prepared) — else
        the server's own per-mode state when it says ``failed`` (never stale: read fresh,
        so always reported).
        """
        last = self.last_ended()
        if (
            last is not None
            and last.kind == "prepare"
            and last.state == "failed"
            and self._missing_modes()
        ):
            return JobStatus.read(last).error
        if any(s.env == "failed" for _, s in self.runtime_chips()):
            return refusal_text("engine_error")
        return None

    def failure(self) -> Optional[Text]:
        """Why its Prepare failed, while nothing at all is prepared and that is still the
        news; else None — see :meth:`mode_failure` once another mode already is.
        """
        return None if self.prepared else self._raw_failure()

    def mode_failure(self) -> Optional[tuple[str, Text]]:
        """``(mode, reason)`` of a Prepare that failed for the one mode still missing,
        while another is already prepared (:meth:`failure` covers the row's own state when
        nothing is ready at all). None when more than one mode is still missing — which one
        failed cannot be told — or none is (every failure like this has been superseded).
        """
        if not self.prepared:
            return None
        missing = self._missing_modes()
        reason = self._raw_failure()
        if reason is None or len(missing) != 1:
            return None
        return missing[0][0], reason

    def cancelled(self) -> bool:
        """Its Prepare or Remove was cancelled last and nothing is prepared: said until the
        next action, rather than silently going back to "Not prepared"."""
        if self.prepared:
            return False
        last = self.last_ended()
        return last is not None and last.state == "cancelled"

    def mode_cancelled(self) -> Optional[str]:
        """The one mode still missing whose Prepare was cancelled last, while another mode
        is already prepared (:meth:`cancelled` covers the row's own state when nothing is
        ready at all). None when more than one mode is still missing or none is.
        """
        if not self.prepared:
            return None
        last = self.last_ended()
        if last is None or last.kind != "prepare" or last.state != "cancelled":
            return None
        missing = self._missing_modes()
        return missing[0][0] if len(missing) == 1 else None

    def state(self) -> str:
        """``queued`` | ``cancelling`` | ``preparing`` | ``downloading`` | ``removing`` |
        ``failed`` | ``cancelled`` | ``update_available`` | ``prepared`` | ``not_prepared``:
        what its runtime is doing or holds now."""
        job = self.job()
        if job is not None and job.id in self.cancelling:
            return "cancelling"
        if job is not None and job.state == "queued":
            return "queued"
        if job is not None and job.state == "running":
            return _RUNNING_STATE.get(job.kind, "preparing")
        if self.failure() is not None:
            return "failed"
        if self.cancelled():
            return "cancelled"
        envs = {s.env for _, s in self.runtime_chips()}
        if "update_available" in envs:
            return "update_available"
        return "prepared" if envs & _PREPARED else "not_prepared"

    @property
    def weights(self) -> str:
        """``present`` | ``downloading`` | ``absent`` (the model's weights, any mode)."""
        states = {s.weights for s in self.model.modes.values()}
        for state in ("downloading", "present"):
            if state in states:
                return state
        return "absent"

    def remove_failure(self) -> Optional[Text]:
        """Why this model's Remove failed, while it is what ended last and no job works on
        the model now; else None. The row keeps what the Remove could not take away, so it
        is said beside the row's own state rather than as a state of its own."""
        if self.job() is not None:
            return None
        last = self.last_ended()
        if last is None or last.kind != "remove" or last.state != "failed":
            return None
        return JobStatus.read(last).error

    # --- words ------------------------------------------------------------------------------
    def status(self) -> Text:
        """The runtime's line (:meth:`_state_line`), and a failed Remove after it."""
        line = self._state_line()
        reason = self.remove_failure()
        if reason is None:
            return line
        return Text(
            "{line} · Remove failed: {reason}", "{line} · Gỡ không thành công: {reason}"
        ).format(line=line, reason=reason)

    def _state_line(self) -> Text:
        """The runtime's state: "Ready · GPU (runtime 45 MB)", "Preparing · 42%"…"""
        state = self.state()
        if state == "queued":
            return Text("Waiting for an earlier job", "Đang chờ một việc trước đó")
        if state == "cancelling":
            return Text("Cancelling…", "Đang hủy…")
        if state in ("preparing", "downloading"):
            percent = JobStatus.read(self.job()).percent
            words = (
                Text(
                    "Preparing the runtime · {percent}%",
                    "Đang chuẩn bị runtime · {percent}%",
                )
                if state == "preparing"
                else Text(
                    "Downloading weights · {percent}%", "Đang tải trọng số · {percent}%"
                )
            )
            return words.format(percent=max(percent, 0))
        if state == "removing":
            return Text("Removing…", "Đang gỡ…")
        if state == "failed":
            return self.failure() or refusal_text("engine_error")
        if state == "cancelled":
            return Text("Cancelled", "Đã hủy")
        if state == "update_available":
            return Text(
                "Update available: a newer runtime for it is out",
                "Có bản cập nhật: đã có runtime mới hơn cho nó",
            )
        if state == "prepared":
            modes = self.prepared_modes()
            runtime = sum(self._state(m).env_mib for m in modes)
            ready = Text(
                "Ready · {modes} (runtime {size})",
                "Sẵn sàng · {modes} (runtime {size})",
            ).format(modes=", ".join(m.upper() for m in modes), size=size_text(runtime))
            if self.in_use:
                ready = Text("{ready} · In use", "{ready} · Đang dùng").format(
                    ready=ready
                )
            failed = self.mode_failure()
            if failed is not None:
                mode, reason = failed
                return Text(
                    "{ready} · {mode} failed: {reason}",
                    "{ready} · {mode} lỗi: {reason}",
                ).format(ready=ready, mode=mode.upper(), reason=reason)
            cancelled_mode = self.mode_cancelled()
            if cancelled_mode is not None:
                return Text(
                    "{ready} · {mode} cancelled", "{ready} · {mode} đã hủy"
                ).format(ready=ready, mode=cancelled_mode.upper())
            return ready
        main = self._main_mode()
        if main is None:
            # Greyed in every mode: why, per mode ("CPU: too slow · GPU: needs 19000 MB…").
            return join(
                " · ",
                (
                    Text("{mode}: {reason}", "{mode}: {reason}").format(
                        mode=mode.upper(),
                        reason=reason_text(
                            state.reason_code, needs_mib=state.needs_mib
                        ),
                    )
                    for mode, state in self.runtime_chips()
                ),
            )
        return Text(
            "Not prepared · runtime {size}", "Chưa chuẩn bị · runtime {size}"
        ).format(size=size_text(self._state(main).env_mib))

    def weights_line(self, pick_percent: int = -1) -> Text:
        """The weights' line: downloaded, downloading (a pick in Keys), or when they will be;
        nothing for a model this computer cannot run."""
        if self.blocked and self.weights == "absent":
            return Text("", "")  # i18n: keep (empty)
        if self.weights == "present":
            return weights_present_text(self._weights_mib())
        if self.weights == "downloading":
            if pick_percent >= 0:
                return Text(
                    "Downloading weights {percent}% (picked in 🔑 Keys)",
                    "Đang tải trọng số {percent}% (đã chọn trong 🔑 Key)",
                ).format(percent=pick_percent)
            return Text(
                "Downloading weights (picked in 🔑 Keys)",
                "Đang tải trọng số (đã chọn trong 🔑 Key)",
            )
        return Text(
            "{mark} when you pick it in 🔑 Keys", "{mark} khi bạn chọn nó trong 🔑 Key"
        ).format(mark=weights_text("absent", self._weights_mib()))

    # --- actions ----------------------------------------------------------------------------
    def prepare_options(self) -> list[dict[str, Any]]:
        """Prepare per available mode not prepared yet, each with what it downloads, then
        both when two are left: ``[{modes, label, mib}]``, the recommended mode first.
        """
        missing = self._missing_modes()
        main = self._main_mode()
        missing.sort(key=lambda item: item[0] != main)
        options = [
            self._option(
                (mode,),
                Text("Prepare for {mode} · {size}", "Chuẩn bị cho {mode} · {size}"),
                state.env_mib,
                mode=mode.upper(),
            )
            for mode, state in missing
        ]
        if len(missing) > 1:
            options.append(
                self._option(
                    tuple(m for m in MODES if any(m == x for x, _ in missing)),
                    Text(
                        "Prepare for CPU and GPU · {size}",
                        "Chuẩn bị cho CPU và GPU · {size}",
                    ),
                    sum(state.env_mib for _, state in missing),
                )
            )
        return options

    def update_option(self) -> Optional[dict[str, Any]]:
        """Update the modes with a newer runtime out (prepares them again), or None."""
        stale = [(m, s) for m, s in self.runtime_chips() if s.env == "update_available"]
        if not stale:
            return None
        return self._option(
            tuple(m for m, _ in stale),
            Text("Update · {size}", "Cập nhật · {size}"),
            sum(s.env_mib for _, s in stale),
        )

    def remove_weights_option(self) -> Optional[dict[str, Any]]:
        """Remove this model's own weights, while they are downloaded; else None."""
        if self.weights != "present":
            return None
        return {"mode": "", "part": "weights", "label": tr(_REMOVE_WEIGHTS)}

    def remove_runtime_options(self) -> list[dict[str, Any]]:
        """Each prepared mode's runtime to remove; ``note`` says every model sharing it
        needs preparing again."""
        note = tr(_SHARED_RUNTIME)
        return [
            {
                "mode": m,
                "part": "env",
                "label": tr(_REMOVE_RUNTIME.format(mode=m.upper())),
                "note": note,
            }
            for m in self.prepared_modes()
        ]

    # --- the payload ------------------------------------------------------------------------
    def size_payload(self, pick_percent: int = -1) -> dict[str, Any]:
        """This size's own part: name, size, chips, weights, and Remove the weights."""
        idle = self.job() is None and not self.pending
        return {
            "id": self.model.id,
            "kind": self.model.kind,
            "name": self.model.name or self.model.id,
            "size": size_text(self.model.size_mib),
            "licence": self.model.licence,
            "language": self.model.language,
            "recommended": self.recommended,
            "chips": [self._chip(mode, s) for mode, s in self.chips()],
            "blocked": self.blocked,
            "weights": self.weights,
            "weights_line": tr(self.weights_line(pick_percent)),
            "weights_size": (
                size_text(self._weights_mib()) if self.weights == "present" else ""
            ),
            "in_use": self.in_use,
            "remove_weights": self.remove_weights_option() if idle else None,
        }

    def runtime_payload(self) -> dict[str, Any]:
        """The runtime of :attr:`modes`: state, line, job and actions. ``model`` is the id
        they are sent for (any model on a runtime acts on all of them)."""
        job = self.job()
        running = job is not None and job.state in ("queued", "running")
        # A click on its way offers nothing more, as a running job does.
        idle = not running and not self.pending
        state = self.state()
        failed_mode = None if running else self.mode_failure()
        job_payload = JobStatus.read(job).payload() if running else None
        if job_payload is not None and state == "cancelling":
            job_payload["cancellable"] = False  # asked once; the server is stopping it
        retry: Optional[dict[str, Any]] = None
        if idle:
            if state == "failed":
                retry = self._retry()
            elif failed_mode is not None:
                retry = self._retry_mode(failed_mode[0])
        return {
            "model": self.model.id,
            "modes": [m for m, _ in self.runtime_chips()],
            "state": state,
            "status": tr(self.status()),
            "prepared": self.prepared,
            "in_use": self.in_use,
            "job": job_payload,
            # A failed Prepare is offered again as Retry, not as a second Prepare — UNLESS
            # Retry itself has nothing to offer (the modes it was submitted for are not, or
            # no longer, known): then the full Prepare menu is what is shown, rather than
            # leaving neither on the row.
            "prepare": (
                []
                if not idle or self.blocked or retry is not None
                else self.prepare_options()
            ),
            "update": self.update_option() if idle else None,
            "retry": retry,
            "remove": self.remove_runtime_options() if idle else [],
        }

    # --- helpers ----------------------------------------------------------------------------
    def _mine(self) -> list[Job]:
        """Its own jobs, and the Prepare and Remove jobs of the models sharing its runtime."""
        shared = self.family_ids
        return [
            j
            for j in self.jobs
            if j.target == self.model.id or (j.kind in _ROW_JOBS and j.target in shared)
        ]

    def _state(self, mode: str) -> ModelModeState:
        return self.model.modes[mode]

    def _main_mode(self) -> Optional[str]:
        """The mode Prepare's main action takes: the recommended available one, else the GPU
        when it is available, else the first available."""
        available = self._available()
        for mode, state in available:
            if state.recommended or state.default:
                return mode
        modes = [m for m, _ in available]
        if "gpu" in modes:
            return "gpu"
        return modes[0] if modes else None

    def _weights_mib(self) -> int:
        sizes = [s.weights_mib for s in self.model.modes.values() if s.weights_mib]
        return int(max(sizes) if sizes else self.model.size_mib)

    def _retry(self) -> Optional[dict[str, Any]]:
        """Retry the whole row's own failed Prepare — the modes it was actually submitted
        for, when the controller still remembers them (:meth:`_submitted_modes`); the one
        missing mode when there is only one to choose from anyway (no guess needed); else
        ``None``, so :meth:`payload` offers the full Prepare menu instead of a single button
        that would otherwise guess the recommended mode — never necessarily the one the
        learner chose: on a GPU machine with nothing prepared, that could start an unwanted
        multi-gigabyte CUDA download for a plain "Prepare for CPU" the learner asked for.
        """
        modes = self._submitted_modes()
        if modes is not None:
            mib = sum(self._state(m).env_mib for m in modes)
            return self._option(modes, Text("Retry", "Thử lại"), mib)
        options = self.prepare_options()
        if len(options) != 1:
            return None
        return {**options[0], "label": tr(Text("Retry", "Thử lại"))}

    def _retry_mode(self, mode: str) -> dict[str, Any]:
        """Retry a failed Prepare for the one mode already known (the half-prepared case;
        :meth:`_retry` covers the whole row's own Retry when nothing is prepared at all).
        """
        return self._option(
            (mode,), Text("Retry", "Thử lại"), self._state(mode).env_mib
        )

    def _chip(self, mode: str, state: ModelModeState) -> dict[str, Any]:
        available = state.availability == "available"
        reason = (
            Text("", "")  # i18n: keep (empty)
            if available
            else reason_text(state.reason_code, needs_mib=state.needs_mib)
        )
        return {
            "mode": mode,
            "label": mode.upper(),
            "available": available,
            "prepared": state.env in _PREPARED,
            "reason": tr(reason),
        }

    @staticmethod
    def _option(
        modes: tuple[str, ...], words: Text, mib: int, **params: str
    ) -> dict[str, Any]:
        return {
            "modes": list(modes),
            "label": tr(words.format(size=size_text(mib), **params)),
            "mib": mib,
        }

    @staticmethod
    def gpu_unread_reason() -> str:
        """What a page says when the machine's report could not be read."""
        return tr(_GPU_UNREAD)
