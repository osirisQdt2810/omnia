"""A job on an omnia-infer server, as a page follows it (``GET /admin/jobs/{id}``).

Long work on the server is a typed ``Job``: a **fetch** (an install from 🔑 Keys: a model's weights
for a mode), a **prepare** (a model's runtime for a mode), a **remove** (a runtime, or a model's
weights, saying what it freed). The page asks
about it once a second while it runs and draws :meth:`JobStatus.payload`: what it is doing, the
percent, and Cancel (``DELETE /admin/jobs/{id}``). A failure's ``error_code`` is shown in
Omnia's own words (:func:`~omnia.core.system.native_runtimes.omnia_infer.report.reasons.refusal_text`).

One Download on the card may be two jobs, a prepare (the runtime) and then a fetch (the
weights): :class:`DownloadShare` draws them as ONE bar, each job filling its part by size.

Pure: no ``aqt``/``anki``, no I/O.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.language.i18n import Text, tr
from omnia.core.system.native_runtimes.omnia_infer.report.reasons import (
    refusal_text,
    size_text,
)

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer.contract import Job

#: No error: the empty pair.
_EMPTY = Text("", "")  # i18n: keep (empty)

#: The states a job is in while it works; the page polls while it shows one.
RUNNING_STATES = frozenset({"queued", "running"})
#: The states a job ends in.
ENDED_STATES = frozenset({"done", "failed", "cancelled"})

#: What each kind of job is doing, under its progress bar.
STEP_LABELS: dict[str, Text] = {
    "fetch": Text("Downloading", "Đang tải"),
    "prepare": Text("Preparing the runtime", "Đang chuẩn bị runtime"),
    "remove": Text("Removing", "Đang gỡ"),
    "migrate": Text("Moving the older setup over", "Đang chuyển thiết lập cũ sang"),
}
_QUEUED = Text("Waiting for an earlier job", "Đang chờ một việc trước đó")


@dataclass(frozen=True)
class JobStatus:
    """One reading of a typed ``Job``."""

    job_id: str = ""
    kind: str = ""
    target: str = ""
    state: str = "idle"
    percent: int = -1
    error: Text = _EMPTY
    error_code: str = ""
    #: The disk space a ``remove`` job freed, in MiB (0 for any other job).
    freed_mib: int = 0

    @classmethod
    def read(cls, job: Optional[Job]) -> JobStatus:
        """Read a ``Job`` (None: no job, an idle reading)."""
        if job is None:
            return cls()
        code = str(job.error_code or "")
        failed = job.state == "failed"
        return cls(
            job_id=job.id,
            kind=job.kind,
            target=job.target,
            state=job.state,
            percent=int(job.percent) if job.state == "running" else -1,
            error=refusal_text(code) if failed else _EMPTY,
            error_code=code,
            freed_mib=int(job.freed_mib or 0),
        )

    @property
    def running(self) -> bool:
        """Whether the job is still working (the page keeps polling)."""
        return self.state in RUNNING_STATES

    def payload(self) -> dict[str, Any]:
        """The job as a page draws it, its words in Omnia's current language."""
        label = _QUEUED if self.state == "queued" else STEP_LABELS.get(self.kind)
        return {
            "job_id": self.job_id,
            "kind": self.kind,
            "target": self.target,
            "state": self.state,
            "running": self.running,
            "step_label": tr(label) if label is not None else "",
            "percent": self.percent,
            "cancellable": self.running,
            "error": tr(self.error),
            "error_code": self.error_code,
            "freed": size_text(self.freed_mib) if self.freed_mib else "",
        }


@dataclass(frozen=True)
class DownloadShare:
    """One Download's two parts, as one bar: its runtime (``0``: prepared already) and its
    weights, each by its size."""

    runtime_mib: int = 0
    weights_mib: int = 0

    def overall(self, status: JobStatus, phase: str) -> JobStatus:
        """``status`` of the ``phase`` job (``prepare`` | ``fetch``) read as the whole
        Download: a "Downloading" step, its percent of the two parts together (``-1`` while
        the server says none)."""
        whole = dataclasses.replace(status, kind="fetch")
        total = max(self.runtime_mib, 0) + max(self.weights_mib, 0)
        if status.percent < 0 or total <= 0 or self.runtime_mib <= 0:
            return whole
        done = (
            status.percent * self.runtime_mib
            if phase == "prepare"
            else self.runtime_mib * 100 + status.percent * self.weights_mib
        )
        return dataclasses.replace(whole, percent=min(100, round(done / total)))
