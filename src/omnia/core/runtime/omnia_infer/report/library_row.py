"""One model of this computer's omnia-infer, as a row of the Native runtimes model list (pure).

:class:`LibraryRow` reads one typed ``LibraryModel`` (``GET /admin/models``), the jobs that act on
it (``GET /admin/jobs``) and whether it is served now, into what its row shows:

* its name, size, licence and language, and a CPU / GPU chip per mode this computer has a build
  for (a mode the hardware blocks is greyed with its reason; a mode with no build has no chip);
* its **runtime** state (D4: the environment a model needs, prepared per mode) and its
  **weights** state (downloaded when the model is picked on its endpoint in 🔑 Keys);
* what may be done now: Prepare (each mode with what it downloads), Update, Cancel, Retry,
  Remove (the weights, one mode, or everything).

"Runtime" is the learner's word for an environment; no engine name is read or shown (D6).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.i18n import Text, join, tr
from omnia.core.runtime.omnia_infer.report.job import JobStatus
from omnia.core.runtime.omnia_infer.report.reasons import (
    reason_text,
    size_text,
    weights_text,
)

if TYPE_CHECKING:
    from omnia.core.providers.infer.contract import Job, LibraryModel, ModelModeState

#: The two modes, in the order their chips show.
MODES = ("cpu", "gpu")
#: The environment states a model is usable in.
_PREPARED = frozenset({"prepared", "update_available"})
#: The availabilities a chip is drawn for (``no_build`` and ``filtered`` have none).
_SHOWN = frozenset({"available", "blocked"})

_GPU_UNREAD = Text("The GPU could not be read.", "Không đọc được GPU.")


@dataclass(frozen=True)
class LibraryRow:
    """One model's row: read it with :meth:`read`, draw it with :meth:`payload`.

    Args:
        model: The typed model, as ``/admin/models`` lists it.
        jobs: Every job the server reports, oldest first; those targeting this model count.
        in_use: Whether the server serves it now (as any kind).
        gpu_unread: The machine's report could not be read: only CPU chips are shown.
    """

    model: LibraryModel
    jobs: tuple[Job, ...] = ()
    in_use: bool = False
    gpu_unread: bool = False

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

    def prepared_modes(self) -> list[str]:
        return [m for m, s in self.chips() if s.env in _PREPARED]

    def _available(self) -> list[tuple[str, ModelModeState]]:
        return [(m, s) for m, s in self.chips() if s.availability == "available"]

    def job(self) -> Optional[Job]:
        """The job working on this model now (a prepare, a remove, a fetch): a running one,
        else a queued one, else None.

        Never read from the list's order: the server sends no time with a job, and its
        ``/admin/jobs`` lists running jobs first, then the newest. What is on disk (the
        listing's ``env``) says what a finished job left; :meth:`failure` says whether a
        failure is still the news.
        """
        mine = [job for job in self.jobs if job.target == self.model.id]
        for state in ("running", "queued"):
            found = next((job for job in mine if job.state == state), None)
            if found is not None:
                return found
        return None

    def failure(self) -> Optional[Job]:
        """The failed Prepare still worth saying, or None.

        Only while nothing is prepared, and no Prepare or Remove of this model has finished
        since the server started: a Retry that succeeded, or a removal the learner asked for,
        supersedes it, whatever order the server lists its jobs in.
        """
        if self.prepared:
            return None
        mine = [job for job in self.jobs if job.target == self.model.id]
        if any(
            job.state == "done" for job in mine if job.kind in ("prepare", "remove")
        ):
            return None
        return next(
            (j for j in mine if j.kind == "prepare" and j.state == "failed"), None
        )

    def state(self) -> str:
        """``queued`` | ``preparing`` | ``removing`` | ``failed`` | ``update_available`` |
        ``prepared`` | ``not_prepared``: what its runtime is doing or holds now."""
        job = self.job()
        if job is not None and job.state == "queued":
            return "queued"
        if job is not None and job.state == "running":
            return "removing" if job.kind == "remove" else "preparing"
        if self.failure() is not None:
            return "failed"
        envs = {s.env for _, s in self.chips()}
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

    # --- words ------------------------------------------------------------------------------
    def status(self) -> Text:
        """The runtime's line: "Ready · GPU (runtime 45 MB)", "Preparing · 42%"…"""
        state = self.state()
        if state == "queued":
            return Text("Waiting for an earlier job", "Đang chờ một việc trước đó")
        if state == "preparing":
            percent = JobStatus.read(self.job()).percent
            return Text(
                "Preparing the runtime · {percent}%",
                "Đang chuẩn bị runtime · {percent}%",
            ).format(percent=max(percent, 0))
        if state == "removing":
            return Text("Removing…", "Đang gỡ…")
        if state == "failed":
            return JobStatus.read(self.failure()).error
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
                return Text("{ready} · In use", "{ready} · Đang dùng").format(
                    ready=ready
                )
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
                    for mode, state in self.chips()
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
            return Text("Weights downloaded", "Đã tải trọng số")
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
        missing = [(m, s) for m, s in self._available() if s.env not in _PREPARED]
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
        stale = [(m, s) for m, s in self.chips() if s.env == "update_available"]
        if not stale:
            return None
        return self._option(
            tuple(m for m, _ in stale),
            Text("Update · {size}", "Cập nhật · {size}"),
            sum(s.env_mib for _, s in stale),
        )

    def remove_options(self) -> list[dict[str, Any]]:
        """``[{mode, part, label}]``: the weights alone, one prepared mode, or everything."""
        options: list[dict[str, Any]] = []
        if self.weights == "present":
            options.append(
                {
                    "mode": "",
                    "part": "weights",
                    "label": tr(
                        Text(
                            "Remove the weights (keeps it prepared)",
                            "Gỡ trọng số (vẫn giữ phần đã chuẩn bị)",
                        )
                    ),
                }
            )
        modes = self.prepared_modes()
        if len(modes) > 1:
            options += [
                {
                    "mode": mode,
                    "part": "env",
                    "label": tr(
                        Text("Remove the {mode} runtime", "Gỡ runtime {mode}").format(
                            mode=mode.upper()
                        )
                    ),
                }
                for mode in modes
            ]
        if modes or self.weights == "present":
            options.append(
                {
                    "mode": "",
                    "part": "all",
                    "label": tr(
                        Text(
                            "Remove everything (runtime and weights)",
                            "Gỡ hết (runtime và trọng số)",
                        )
                    ),
                }
            )
        return options

    # --- the payload ------------------------------------------------------------------------
    def payload(self, pick_percent: int = -1) -> dict[str, Any]:
        """The row as the page draws it, in Omnia's current language."""
        job = self.job()
        running = job is not None and job.state in ("queued", "running")
        state = self.state()
        return {
            "id": self.model.id,
            "kind": self.model.kind,
            "name": self.model.name or self.model.id,
            "size": size_text(self.model.size_mib),
            "licence": self.model.licence,
            "language": self.model.language,
            "recommended": any(s.recommended for _, s in self._available()),
            "chips": [self._chip(mode, s) for mode, s in self.chips()],
            "blocked": self.blocked,
            "state": state,
            "status": tr(self.status()),
            "weights": self.weights,
            "weights_line": tr(self.weights_line(pick_percent)),
            "weights_size": (
                size_text(self._weights_mib()) if self.weights == "present" else ""
            ),
            "prepared": self.prepared,
            "in_use": self.in_use,
            "job": JobStatus.read(job).payload() if running else None,
            # A failed Prepare is offered again as Retry, not as a second Prepare.
            "prepare": (
                []
                if running or self.blocked or state == "failed"
                else self.prepare_options()
            ),
            "update": None if running else self.update_option(),
            "retry": self._retry() if state == "failed" else None,
            "remove": [] if running else self.remove_options(),
        }

    # --- helpers ----------------------------------------------------------------------------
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
        """Retry a failed Prepare: the modes still missing (the main one when none is known)."""
        options = self.prepare_options()
        if not options:
            return None
        return {**options[0], "label": tr(Text("Retry", "Thử lại"))}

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
