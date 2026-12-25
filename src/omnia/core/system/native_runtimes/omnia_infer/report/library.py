"""The Local models catalog of this computer's omnia-infer (§5.5), read for the page (pure).

The catalog is read only: every model this computer can run, its sizes, languages, licence,
CPU / GPU badges and whether it is installed. Models are downloaded and removed in 🔑 Keys.

:class:`ModelLibraryView` turns what the local server answered — ``/admin/machine`` and
``/admin/models`` — and the runtime's own state into the page's payload: the page state, the machine and disk lines, a tab per kind this computer lists
a model of (Text, Image, Speech, Voices, Sentence embedding, Text in pictures), and the models of the
kind shown, one card per
:class:`~omnia.core.system.native_runtimes.omnia_infer.report.model_family.ModelFamily` (its
sizes, each a
:class:`~omnia.core.system.native_runtimes.omnia_infer.report.model_row.LibraryRow`).

Page states:

* ``not_installed``: no omnia-infer yet; the page is one card that says how to install it;
* ``installing``: the runtime row shows the install's progress;
* ``probing``: the server is starting, or being read ("Looking at this computer…");
* ``running``: the list;
* ``stopped``: the server is not running; the page keeps its last list, greyed, with Start;
* ``probe_failed``: the machine could not be read: why, Retry, Show log, and CPU chips only.

The kind shown is the page's own state, applied here so it tests headless. There is no "all
kinds" view: a page that names no kind, or one this computer lists no model of, shows the first
kind that has one. No engine name is read or shown anywhere (D6).

Pure: no ``aqt``/``anki``, no I/O.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.language.i18n import Text, tr
from omnia.core.system.native_runtimes.omnia_infer.report.model_family import (
    ModelFamily,
)
from omnia.core.system.native_runtimes.omnia_infer.report.model_row import LibraryRow
from omnia.core.system.native_runtimes.omnia_infer.report.reasons import size_text

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer.client import (
        LibraryListing,
        MachineReport,
    )

#: The page states, in the order a fresh machine goes through them.
PAGES = ("not_installed", "installing", "probing", "running", "stopped", "probe_failed")

#: The kinds of model, in the order their tabs show.
GROUPS: tuple[tuple[str, Text], ...] = (
    ("text", Text("Text", "Văn bản")),
    ("image", Text("Image", "Hình ảnh")),
    ("stt", Text("Speech", "Giọng nói")),
    ("tts", Text("Voices", "Giọng đọc")),
    ("embeddings", Text("Sentence embedding", "Nhúng câu (sentence embedding)")),
    ("ocr", Text("Text in pictures", "Chữ trong ảnh")),
    ("vad", Text("Voice activity", "Nhận biết giọng nói")),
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
        "Every model this computer can run. Download and remove them on an omnia-infer "
        "card in 🔑 Keys.",
        "Mọi model máy tính này chạy được. Tải về và gỡ chúng trên một thẻ omnia-infer trong "
        "🔑 Key.",
    ),
    "stopped": Text(
        "Start omnia-infer to see what this computer can run.",
        "Hãy chạy omnia-infer để xem máy tính này chạy được gì.",
    ),
    "probe_failed": Text(
        "omnia-infer could not read this computer.",
        "omnia-infer không đọc được máy tính này.",
    ),
}

#: Who reads the text in pictures on this computer: a line above that tab's models.
_PICTURES_MAC = Text(
    "On this Mac, macOS's own text recognition does the reading, in English and Vietnamese. "
    "Install the model below once to turn it on; its own files are only the fallback.",
    "Trên máy Mac này, phần nhận dạng chữ có sẵn của macOS sẽ đọc, cả tiếng Anh lẫn tiếng "
    "Việt. Hãy cài model bên dưới một lần để bật; tệp riêng của nó chỉ để dự phòng.",
)
_PICTURES_ELSEWHERE = Text(
    "On this computer the model below does the reading, on the CPU, in English only.",
    "Trên máy tính này, model bên dưới sẽ đọc, chạy trên CPU, chỉ tiếng Anh.",
)

#: What the voice-activity models are for: a line above that tab's models.
_ACTIVITY = Text(
    "Tells speech from any other sound while you talk. Voice Answer uses it when How noise is "
    "handled is on AI.",
    "Phân biệt lời nói với mọi âm thanh khác trong lúc bạn nói. Voice Answer dùng nó khi Cách "
    "xử lý tiếng ồn đặt ở AI.",
)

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
    "~200 MB to install omnia-infer; you download models after.",
    "~200 MB để cài omnia-infer; bạn tải model về sau đó.",
)
_INSTALL_HOW = Text(
    "Press Install omnia-infer. Then add omnia-infer in 🔑 Keys as an endpoint, and "
    "download a model on its card.",
    "Bấm Cài omnia-infer. Sau đó thêm omnia-infer làm endpoint trong 🔑 Key, rồi tải một "
    "model về trên thẻ của nó.",
)


@dataclass(frozen=True)
class LibraryFilter:
    """The page's filter: one kind (``""``: the first one listed)."""

    kind: str = ""

    @classmethod
    def read(cls, data: Any) -> LibraryFilter:
        """The filter a page sent (anything unknown reads as no filter)."""
        data = data if isinstance(data, dict) else {}
        kind = str(data.get("kind") or "")
        return cls(kind=kind if kind in dict(GROUPS) else "")


@dataclass(frozen=True)
class ModelLibraryView:
    """The model list page, read for one draw.

    Args:
        page: One of :data:`PAGES`.
        machine: ``/admin/machine`` (None: not read, or it failed).
        listing: ``/admin/models`` (None: not read).
        reason: Why the page is in ``probe_failed`` (the failure, in both languages).
        filter: The page's filter (the kind shown).
        platform: This computer, as the runtime reads it before omnia-infer is installed.
    """

    page: str
    machine: Optional[MachineReport] = None
    listing: Optional[LibraryListing] = None
    reason: Text = field(default_factory=lambda: Text("", ""))  # i18n: keep (empty)
    filter: LibraryFilter = field(default_factory=LibraryFilter)
    platform: str = ""

    def rows(self) -> list[LibraryRow]:
        """Every listed model's row (one with no build here is not listed)."""
        if self.listing is None:
            return []
        rows = [
            LibraryRow(
                model,
                in_use=any(state.loaded for state in model.modes.values()),
                gpu_unread=self.page == "probe_failed",
            )
            for model in self.listing.models
        ]
        return [row for row in rows if row.visible]

    def payload(self) -> dict[str, Any]:
        """The page as it draws it, every word in Omnia's current language."""
        payload: dict[str, Any] = {
            "page": self.page,
            "headline": tr(_HEADLINES.get(self.page, _HEADLINES["running"])),
            "reason": tr(self.reason),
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
    def _kinds(self, rows: list[LibraryRow]) -> list[str]:
        """The kinds this computer lists a model of, in :data:`GROUPS` order."""
        listed = {row.model.kind for row in rows}
        return [kind for kind, _ in GROUPS if kind in listed]

    def _kind(self, rows: list[LibraryRow]) -> str:
        """The kind shown: the page's own when this computer lists a model of it, else the
        first kind that has one (``""``: none at all)."""
        kinds = self._kinds(rows)
        if self.filter.kind in kinds:
            return self.filter.kind
        return kinds[0] if kinds else ""

    def _groups(self, rows: list[LibraryRow]) -> list[dict[str, Any]]:
        """The kind shown, its models one card per family (none when nothing is listed)."""
        kind = self._kind(rows)
        if not kind:
            return []
        families = ModelFamily.group(row for row in rows if row.model.kind == kind)
        return [
            {
                "kind": kind,
                "title": tr(dict(GROUPS)[kind]),
                "note": self._note(kind),
                "families": [family.payload() for family in families],
            }
        ]

    def _note(self, kind: str) -> str:
        """A line above a kind's models ("" for none): who reads the text in pictures here, what
        a voice-activity model is for."""
        if kind == "vad":
            return tr(_ACTIVITY)
        if kind != "ocr" or self.machine is None:
            return ""
        mac = self.machine.os == "macos"
        return tr(_PICTURES_MAC if mac else _PICTURES_ELSEWHERE)

    def _filters(self, rows: list[LibraryRow]) -> dict[str, Any]:
        """The kind tabs (only kinds this computer lists a model of) and the one shown."""
        titles = dict(GROUPS)
        return {
            "kinds": [{"id": k, "label": tr(titles[k])} for k in self._kinds(rows)],
            "kind": self._kind(rows),
        }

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
