"""The Native runtimes model list of this computer's omnia-infer (§5.5), read for the page (pure).

:class:`ModelLibraryView` turns what the local server answered — ``/admin/machine``,
``/admin/models``, ``/admin/jobs``, ``/admin/selection`` — and the runtime's own state into the
page's payload: the page state, the machine and disk lines, and the models grouped by kind
(Text, Image, Speech recognition, Voices, Sentence vectors), each a
:class:`~omnia.core.system.native_runtimes.omnia_infer.report.library_row.LibraryRow`.

Page states:

* ``not_installed``: no omnia-infer yet; the page is one card that says how to install it;
* ``installing``: the runtime row shows the install's progress;
* ``probing``: the server is starting, or being read ("Looking at this computer…");
* ``running``: the list;
* ``stopped``: the server is not running; the page keeps its last list, read-only, with Start;
* ``probe_failed``: the machine could not be read: why, Retry, Show log, and CPU chips only.

The filters (by kind, "prepared only") are the page's own state, applied here so they test
headless. No engine name is read or shown anywhere (D6).

Pure: no ``aqt``/``anki``, no I/O.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.language.i18n import Text, tr
from omnia.core.system.native_runtimes.omnia_infer.report.library_row import LibraryRow
from omnia.core.system.native_runtimes.omnia_infer.report.reasons import size_text
from omnia.core.system.native_runtimes.omnia_infer.report.selection import (
    ServedSelection,
)

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer.contract import (
        Job,
        LibraryListing,
        MachineReport,
        Selection,
    )

#: The page states, in the order a fresh machine goes through them.
PAGES = ("not_installed", "installing", "probing", "running", "stopped", "probe_failed")

#: The groups of the list, in order, each a kind of model.
GROUPS: tuple[tuple[str, Text], ...] = (
    ("text", Text("Text", "Văn bản")),
    ("image", Text("Image", "Hình ảnh")),
    ("stt", Text("Speech recognition", "Nhận dạng giọng nói")),
    ("tts", Text("Voices", "Giọng đọc")),
    ("embeddings", Text("Sentence vectors", "Vector câu")),
)

#: What the page says above the list, per page state.
_HEADLINES: dict[str, Text] = {
    "not_installed": Text(
        "Run AI models on this computer", "Chạy model AI ngay trên máy tính này"
    ),
    "installing": Text(
        "The models this computer can run appear here once omnia-infer is installed.",
        "Các model máy tính này chạy được sẽ hiện ở đây khi cài xong omnia-infer.",
    ),
    "probing": Text("Looking at this computer…", "Đang xem máy tính này…"),
    "running": Text(
        "Prepare what you will use; its weights download when you pick it in 🔑 Keys.",
        "Hãy chuẩn bị model bạn sẽ dùng; trọng số của nó được tải khi bạn chọn nó trong "
        "🔑 Key.",
    ),
    "stopped": Text(
        "Start omnia-infer to prepare or remove models.",
        "Hãy chạy omnia-infer để chuẩn bị hoặc gỡ model.",
    ),
    "probe_failed": Text(
        "omnia-infer could not read this computer.",
        "omnia-infer không đọc được máy tính này.",
    ),
}

#: The install card's three reasons, and what it costs.
_BULLETS = (
    Text(
        "Offline: works with no internet once a model is downloaded.",
        "Ngoại tuyến: chạy không cần mạng sau khi đã tải model.",
    ),
    Text(
        "Private: your cards and recordings stay on this computer.",
        "Riêng tư: thẻ và bản ghi âm của bạn ở lại trên máy tính này.",
    ),
    Text("Free: no key, no bill.", "Miễn phí: không cần key, không tốn tiền."),
)
_INSTALL_SIZE = Text(
    "~200 MB to install omnia-infer; you prepare models after.",
    "~200 MB để cài omnia-infer; bạn chuẩn bị model sau đó.",
)
_INSTALL_HOW = Text(
    "Press Install omnia-infer. Then prepare a model here, add omnia-infer in 🔑 Keys as an "
    "endpoint, and pick the model on its card.",
    "Bấm Cài omnia-infer. Sau đó chuẩn bị một model ở đây, thêm omnia-infer làm endpoint "
    "trong 🔑 Key, rồi chọn model trên thẻ của nó.",
)
_NOTHING = Text(
    "No model of this kind runs on this computer.",
    "Không có model loại này chạy được trên máy tính này.",
)
_NONE_PREPARED = Text(
    "Nothing prepared yet: untick Prepared only to see every model.",
    "Chưa chuẩn bị model nào: bỏ chọn Chỉ đã chuẩn bị để xem mọi model.",
)


@dataclass(frozen=True)
class LibraryFilter:
    """The page's filters: one kind (``""``: all), and only the prepared models."""

    kind: str = ""
    prepared_only: bool = False

    @classmethod
    def read(cls, data: Any) -> LibraryFilter:
        """The filters a page sent (anything unknown reads as no filter)."""
        data = data if isinstance(data, dict) else {}
        kind = str(data.get("kind") or "")
        return cls(
            kind=kind if kind in dict(GROUPS) else "",
            prepared_only=bool(data.get("prepared_only")),
        )

    def keeps(self, row: LibraryRow) -> bool:
        """Whether ``row`` is listed under these filters."""
        if self.kind and row.model.kind != self.kind:
            return False
        return row.prepared or not self.prepared_only


@dataclass(frozen=True)
class ModelLibraryView:
    """The model list page, read for one draw.

    Args:
        page: One of :data:`PAGES`.
        machine: ``/admin/machine`` (None: not read, or it failed).
        listing: ``/admin/models`` (None: not read).
        jobs: ``/admin/jobs``, in the server's order: running and queued, then the finished
            ones newest first.
        selection: ``/admin/selection`` (None: not read).
        reason: Why the page is in ``probe_failed`` (the failure, in both languages).
        filter: The page's filters.
        platform: This computer, as the runtime reads it before omnia-infer is installed.
        cancelling: The jobs Omnia asked the server to cancel (see :class:`LibraryRow`).
        job_modes: The modes a Prepare was submitted for, by its job id — the controller's
            own memory of what the learner chose (see :class:`LibraryRow`); empty once it
            no longer knows (e.g. after a restart).
        pending: The models a Prepare or Remove was clicked for that has not reached the
            server yet: their rows offer no second click.
    """

    page: str
    machine: Optional[MachineReport] = None
    listing: Optional[LibraryListing] = None
    jobs: tuple[Job, ...] = ()
    selection: Optional[Selection] = None
    reason: Text = field(default_factory=lambda: Text("", ""))  # i18n: keep (empty)
    filter: LibraryFilter = field(default_factory=LibraryFilter)
    platform: str = ""
    cancelling: frozenset[str] = frozenset()
    job_modes: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    pending: frozenset[str] = frozenset()

    def rows(self) -> list[LibraryRow]:
        """Every listed model's row (one with no build here is not listed)."""
        if self.listing is None:
            return []
        served = ServedSelection.read(self.selection)
        rows = [
            LibraryRow(
                model,
                jobs=self.jobs,
                in_use=served.uses(model.id),
                gpu_unread=self.page == "probe_failed",
                cancelling=self.cancelling,
                job_modes=self.job_modes,
                pending=model.id in self.pending,
            )
            for model in self.listing.models
        ]
        return [row for row in rows if row.visible]

    @property
    def busy(self) -> bool:
        """Whether a job runs on the server: the page asks again in a second."""
        return any(job.state in ("queued", "running") for job in self.jobs)

    def payload(self) -> dict[str, Any]:
        """The page as it draws it, every word in Omnia's current language."""
        payload: dict[str, Any] = {
            "page": self.page,
            "headline": tr(_HEADLINES.get(self.page, _HEADLINES["running"])),
            "reason": tr(self.reason),
            "busy": self.busy,
        }
        if self.page == "not_installed":
            payload["install"] = {
                "bullets": [tr(bullet) for bullet in _BULLETS],
                "size": tr(_INSTALL_SIZE),
                "how": tr(_INSTALL_HOW),
                "platform": self.platform,
            }
            return payload
        if self.listing is None:
            return payload
        rows = self.rows()
        payload.update(
            machine=tr(self._machine_line()),
            disk=tr(self._disk_line()),
            filters=self._filters(rows),
            groups=self._groups(rows),
        )
        if self.page == "probe_failed":
            payload["gpu_note"] = LibraryRow.gpu_unread_reason()
        return payload

    # --- parts ------------------------------------------------------------------------------
    def _groups(self, rows: list[LibraryRow]) -> list[dict[str, Any]]:
        pick = self._pick_percent()
        groups = []
        for kind, title in GROUPS:
            if self.filter.kind and kind != self.filter.kind:
                continue
            mine = [row for row in rows if row.model.kind == kind]
            if not mine:
                continue
            kept = [row for row in mine if self.filter.keeps(row)]
            groups.append(
                {
                    "kind": kind,
                    "title": tr(title),
                    "rows": [row.payload(pick) for row in kept],
                    "empty": "" if kept else tr(_NONE_PREPARED),
                }
            )
        if self.filter.kind and not groups:
            title = dict(GROUPS)[self.filter.kind]
            groups.append(
                {
                    "kind": self.filter.kind,
                    "title": tr(title),
                    "rows": [],
                    "empty": tr(_NOTHING),
                }
            )
        return groups

    def _filters(self, rows: list[LibraryRow]) -> dict[str, Any]:
        """The kind chips (only kinds this computer lists a model of) and the filters on."""
        kinds = {row.model.kind for row in rows}
        return {
            "kinds": [{"id": "", "label": tr(Text("All", "Tất cả"))}]
            + [{"id": k, "label": tr(title)} for k, title in GROUPS if k in kinds],
            "kind": self.filter.kind,
            "prepared_only": self.filter.prepared_only,
        }

    def _pick_percent(self) -> int:
        """The percent of a pick (a selection job) downloading weights now, else -1."""
        running = [
            j for j in self.jobs if j.kind == "selection" and j.state == "running"
        ]
        return int(max(j.percent for j in running)) if running else -1

    def _machine_line(self) -> Text:
        """ "This computer: macos arm64 · 10 cores · 16 GB · GPU: Apple M4"."""
        machine = self.machine
        if machine is None:
            return Text("This computer: {platform}", "Máy tính này: {platform}").format(
                platform=self.platform or "?"
            )
        gpu = machine.gpus[0].name if machine.gpus else ""
        words = Text(
            "This computer: {os} {arch} · {cores} cores · {ram} RAM",
            "Máy tính này: {os} {arch} · {cores} nhân · {ram} RAM",
        ).format(
            os=machine.os,
            arch=machine.arch,
            cores=machine.cpu.cores,
            ram=size_text(machine.ram_mib),
        )
        if gpu:
            return Text("{line} · GPU: {gpu}", "{line} · GPU: {gpu}").format(
                line=words, gpu=gpu
            )
        return Text("{line} · no GPU", "{line} · không có GPU").format(line=words)

    def _disk_line(self) -> Text:
        """ "Runtimes 1.4 GB · model weights 3.1 GB · 112 GB free"."""
        if self.listing is None:
            return Text("", "")  # i18n: keep (empty)
        disk = self.listing.disk
        return Text(
            "Runtimes {envs} · model weights {weights} · {free} free",
            "Runtime {envs} · trọng số model {weights} · còn trống {free}",
        ).format(
            envs=size_text(disk.envs_mib),
            weights=size_text(disk.weights_mib),
            free=size_text(disk.free_mib),
        )
