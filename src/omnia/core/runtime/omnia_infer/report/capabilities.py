"""What an omnia-infer server can run, and whether the asking key may change it.

omnia-infer reports this itself, at ``GET /capabilities`` (and ``omnia-infer capabilities --json``
before any server runs). :class:`ServerCapabilities` is the one reading of that report, for the
managed local server and a remote one alike:

* its modes (CPU, GPU), each with its backend or the reason it cannot run;
* per kind (``text``, ``stt``) and per mode, every pinned model: its size, whether it fits and
  is worth running there (``viable``), the ones recommended, the one default, and which are
  downloaded already;
* what it serves now (``selection``: :class:`ServedSelection`, each model with its mode from
  0.5 on), whether the key asking may change that (``control``), and why the configured mode
  fell back to the CPU (``mode_error``).

A 0.3 server (omnia-llm) has no ``models``, ``selection`` or ``control``: its text models are
read from ``recommended_models``, and with no ``control`` the row is shown read-only, as before.

A reason comes with a code and omnia-infer's English sentence. The codes this build knows are
shown in Vietnamese too; an unknown one (a newer omnia-infer) keeps the English, which is better
than a guess. A reason's specifics — the driver version a GPU needs — live in the English
sentence, so the Vietnamese one repeats it rather than dropping it.

Pure: no ``aqt``/``anki``, no I/O.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.core.i18n import Text, tr
from omnia.core.runtime.omnia_infer.report.selection import ServedSelection

#: No reason: the empty pair.
_EMPTY = Text("", "")  # i18n: keep (empty)

#: The two modes, CPU first: CPU always works, and is what an install starts in.
MODES = ("cpu", "gpu")
#: The kinds of model the Keys card offers, in its order: text and speech always, an image
#: model only on a server that lists image models (an image engine).
KINDS = ("text", "image", "stt")
#: The kinds read even when the report lists none (an older server has no image engine).
_ALWAYS = ("text", "stt")
#: The first omnia-infer release that runs each model in a mode of its own (ADR-067).
PER_MODEL_VERSION = (0, 5, 0)

#: A sentence for each reason code omnia-infer gives, in both languages. ``{reason}`` is
#: omnia-infer's own English sentence, kept where it carries a detail (the driver version needed).
_REASONS = {
    "no_gpu": Text("No GPU was found.", "Không tìm thấy GPU."),
    "driver_missing": Text(
        "The GPU's driver is missing. Install the driver from the GPU's maker.",
        "Chưa cài driver cho GPU. Hãy cài driver của hãng sản xuất GPU.",
    ),
    "driver_too_old": Text(
        "The GPU's driver is too old: {reason}",
        "Driver của GPU đã cũ: {reason}",
    ),
    "unsupported_os": Text(
        "Not supported on this system: {reason}",
        "Hệ điều hành này chưa hỗ trợ: {reason}",
    ),
    "unsupported_hardware": Text(
        "This computer has no GPU build (an Intel Mac): use the CPU.",
        "Máy này không có bản dựng GPU (Mac chip Intel): hãy dùng CPU.",
    ),
    "vulkan_missing": Text(
        "No Vulkan driver. Install the Vulkan loader and your GPU's Vulkan driver.",
        "Thiếu driver Vulkan. Hãy cài Vulkan loader và driver Vulkan của GPU.",
    ),
    "no_build": Text(
        "omnia-infer has no llama.cpp build for this computer.",
        "omnia-infer chưa có bản dựng llama.cpp cho máy tính này.",
    ),
    "glibc_too_old": Text(
        "This system's C library (glibc) is too old for the engine: {reason}",
        "Thư viện C (glibc) của hệ thống này quá cũ cho engine: {reason}",
    ),
    "engine_unusable": Text(
        "The engine cannot run on this computer: {reason}",
        "Engine không chạy được trên máy tính này: {reason}",
    ),
    "probe_failed": Text(
        "The GPU could not be used, so the server runs on the CPU for now: {reason}",
        "Không dùng được GPU nên server tạm chạy trên CPU: {reason}",
    ),
    "not_admin": Text(
        "This key cannot change the server; paste an admin key.",
        "Key này không đổi được server; hãy dán một admin key.",
    ),
    "not_managed": Text(
        "This server runs a hand-written config; its models are read-only here.",
        "Server này chạy theo tệp cấu hình viết tay; model của nó chỉ xem được ở đây.",
    ),
    "engine_missing": Text(
        "Speech recognition is not installed on this server.",
        "Server này chưa cài phần nhận dạng giọng nói.",
    ),
}


def reason_text(code: str, english: str) -> Text:
    """The reason for ``code`` as a pair; omnia-infer's ``english`` as is for an unknown code."""
    known = _REASONS.get(code)
    if known is None:
        return Text(english, english)  # i18n: keep (omnia-infer's own sentence)
    return known.format(reason=english)


@dataclass(frozen=True)
class ModeSupport:
    """Whether one mode can run on the machine, on which llama.cpp backend, or why not."""

    name: str
    supported: bool
    backend: str = ""
    engine_ready: bool = False
    reason_code: str = ""
    reason: Text = _EMPTY


@dataclass(frozen=True)
class RecommendedModel:
    """One pinned model offered in a mode: what it costs, whether it fits, where it runs.

    ``fits`` is None when the server cannot tell (a Vulkan GPU says nothing of its memory).
    ``viable`` False: it runs here, but too slowly to recommend (a large model on a CPU).
    """

    id: str
    kind: str = "text"
    size_mb: int = 0
    needs_mib: int = 0
    fits: Optional[bool] = True
    viable: bool = True
    recommended: bool = False
    default: bool = False
    present: bool = False
    runs_on: str = ""
    licence: str = ""
    language: str = ""


@dataclass(frozen=True)
class SetupControl:
    """Whether the key that asked may change the server (``PUT /setup``), and why not."""

    can_setup: bool
    reason_code: str = ""
    reason: Text = _EMPTY


@dataclass(frozen=True)
class ServerCapabilities:
    """One reading of omnia-infer's capability report.

    Tolerant by construction: a key a newer omnia-infer adds is ignored, a missing one reads as
    "not supported" or empty, so an unexpected report never raises past :meth:`parse`.
    """

    version: str = ""
    managed: bool = False
    os: str = ""
    arch: str = ""
    current_mode: str = ""
    modes: Mapping[str, ModeSupport] = field(default_factory=dict)
    #: ``{kind: {mode: models}}``.
    models: Mapping[str, Mapping[str, tuple[RecommendedModel, ...]]] = field(
        default_factory=dict
    )
    models_present: frozenset[str] = frozenset()
    #: What the server serves now, each model with its mode.
    selection: ServedSelection = field(default_factory=ServedSelection)
    #: None for a server that does not say (omnia-llm 0.3): it cannot be changed from here.
    control: Optional[SetupControl] = None
    mode_error: Optional[Text] = None
    speech_installed: bool = False
    disk_free_mib: Optional[int] = None

    @classmethod
    def parse(cls, raw: Mapping[str, Any]) -> ServerCapabilities:
        """Read a report; anything not shaped as expected reads as absent."""
        modes_raw = _dict(raw.get("modes"))
        present_raw = raw.get("models_present")
        present = (
            frozenset(str(item) for item in present_raw if isinstance(item, str))
            if isinstance(present_raw, list)
            else frozenset()
        )
        engines = _dict(raw.get("engines"))
        disk = _dict(raw.get("disk")).get("free_mib")
        return cls(
            version=str(raw.get("version") or ""),
            managed=bool(raw.get("managed")),
            os=str(raw.get("os") or ""),
            arch=str(raw.get("arch") or ""),
            current_mode=str(raw.get("current_mode") or ""),
            modes={name: cls._mode(name, modes_raw.get(name)) for name in MODES},
            models=cls._all_models(raw, present),
            models_present=present,
            selection=ServedSelection.parse(raw.get("selection")),
            control=cls._control(raw.get("control")),
            mode_error=cls._mode_error(raw.get("mode_error")),
            speech_installed=bool(
                _dict(engines.get("faster_whisper")).get("installed")
            ),
            disk_free_mib=_int(disk) if isinstance(disk, (int, float)) else None,
        )

    @staticmethod
    def _mode(name: str, raw: Any) -> ModeSupport:
        if not isinstance(raw, dict):
            return ModeSupport(name=name, supported=False)
        code = str(raw.get("reason_code") or "")
        return ModeSupport(
            name=name,
            supported=bool(raw.get("supported")),
            backend=str(raw.get("backend") or ""),
            engine_ready=bool(raw.get("engine_ready")),
            reason_code=code,
            reason=reason_text(code, str(raw.get("reason") or "")),
        )

    @classmethod
    def _all_models(
        cls, raw: Mapping[str, Any], present: frozenset[str]
    ) -> dict[str, dict[str, tuple[RecommendedModel, ...]]]:
        """``models[kind][mode]``; from 0.3's ``recommended_models`` (text) when absent."""
        by_kind = raw.get("models")
        if isinstance(by_kind, dict):
            return {
                kind: {
                    mode: cls._models(_dict(by_kind.get(kind)).get(mode), kind, present)
                    for mode in MODES
                }
                for kind in KINDS
                if kind in _ALWAYS or isinstance(by_kind.get(kind), dict)
            }
        legacy = _dict(raw.get("recommended_models"))
        return {
            "text": {
                mode: cls._models(legacy.get(mode), "text", present) for mode in MODES
            }
        }

    @staticmethod
    def _models(
        raw: Any, kind: str, present: frozenset[str]
    ) -> tuple[RecommendedModel, ...]:
        if not isinstance(raw, list):
            return ()
        found: list[RecommendedModel] = []
        for item in raw:
            if not isinstance(item, dict) or not item.get("id"):
                continue
            model_id = str(item["id"])
            fits = item.get("fits", True)
            found.append(
                RecommendedModel(
                    id=model_id,
                    kind=str(item.get("kind") or kind),
                    size_mb=_int(item.get("size_mb")),
                    needs_mib=_int(item.get("needs_mib")),
                    fits=None if fits is None else bool(fits),
                    viable=bool(item.get("viable", True)),
                    recommended=bool(item.get("recommended")),
                    default=bool(item.get("default", item.get("recommended"))),
                    present=bool(item.get("present", model_id in present)),
                    runs_on=str(item.get("runs_on") or ""),
                    licence=str(item.get("licence") or ""),
                    language=str(item.get("language") or ""),
                )
            )
        return tuple(found)

    @staticmethod
    def _control(raw: Any) -> Optional[SetupControl]:
        if not isinstance(raw, dict):
            return None
        code = str(raw.get("reason_code") or "")
        return SetupControl(
            can_setup=bool(raw.get("can_setup")),
            reason_code=code,
            reason=reason_text(code, str(raw.get("reason") or "")) if code else _EMPTY,
        )

    @staticmethod
    def _mode_error(raw: Any) -> Optional[Text]:
        if not isinstance(raw, dict):
            return None
        return reason_text(
            str(raw.get("reason_code") or ""), str(raw.get("reason") or "")
        )

    def mode(self, name: str) -> ModeSupport:
        """The support of mode ``name`` (an unknown mode is unsupported)."""
        return self.modes.get(name) or ModeSupport(name=name, supported=False)

    def recommended(
        self, mode: str, kind: str = "text"
    ) -> tuple[RecommendedModel, ...]:
        """Every model of ``kind`` offered in ``mode``, in omnia-infer's order."""
        return tuple(self.models.get(kind, {}).get(mode, ()))

    def entry(self, model_id: str, mode: str, kind: str) -> Optional[RecommendedModel]:
        """The listing of ``model_id`` among ``kind``'s models in ``mode``, or None."""
        for model in self.recommended(mode, kind):
            if model.id == model_id:
                return model
        return None

    @property
    def can_setup(self) -> bool:
        """Whether this report says the asking key may change the server."""
        return self.control is not None and self.control.can_setup

    @property
    def per_model(self) -> bool:
        """Whether the server runs each model in a mode of its own (omnia-infer 0.5+).

        An older one runs every model in one mode: switching one kind moves them all.
        """
        return self.selection.per_model or _version(self.version) >= PER_MODEL_VERSION

    def served_mode(self, kind: str, model: str) -> str:
        """The mode ``model`` is served in as ``kind``: its own (0.5), else the server's one
        mode; ``""`` when it is not served."""
        if not self.selection.is_served(kind, model):
            return ""
        return (
            self.selection.mode_of(kind, model)
            or self.selection.mode
            or self.current_mode
            or "cpu"
        )

    def runs_on(self, kind: str, model: str, mode: str) -> str:
        """Where ``model`` runs in ``mode``: its listing's ``runs_on`` (a speech model stays on
        the CPU in GPU mode on a Mac), else the mode itself."""
        entry = self.entry(model, mode, kind)
        return (entry.runs_on if entry is not None else "") or mode

    @property
    def gpu_in_use(self) -> bool:
        """Whether any model the server serves computes on its GPU (what Stop GPU would free):
        the server's own ``on_gpu`` (0.5), else worked out from each model's mode."""
        if self.selection.on_gpu is not None:
            return bool(self.selection.on_gpu)
        return any(
            (
                served.runs_on
                or self.runs_on(
                    kind, served.model, self.served_mode(kind, served.model)
                )
            )
            == "gpu"
            for kind in KINDS
            for served in self.selection.served(kind)
        )

    def payload(self) -> dict[str, Any]:
        """The report as the page shows it, every reason in Omnia's current language."""
        control = None
        if self.control is not None:
            control = {
                "can_setup": self.control.can_setup,
                "reason_code": self.control.reason_code,
                "reason": tr(self.control.reason),
            }
        return {
            "version": self.version,
            "os": self.os,
            "arch": self.arch,
            "current_mode": self.current_mode,
            "modes": {
                name: {
                    "supported": support.supported,
                    "backend": support.backend,
                    "engine_ready": support.engine_ready,
                    "reason_code": support.reason_code,
                    "reason": tr(support.reason),
                }
                for name, support in ((n, self.mode(n)) for n in MODES)
            },
            "kinds": [kind for kind in KINDS if kind in self.models],
            "models": {
                kind: {
                    mode: [self._entry_payload(m) for m in self.recommended(mode, kind)]
                    for mode in MODES
                }
                for kind in KINDS
                if kind in self.models
            },
            "selection": self.selection.payload(),
            "per_model": self.per_model,
            "gpu_in_use": self.gpu_in_use,
            "control": control,
            "mode_error": tr(self.mode_error) if self.mode_error is not None else "",
            "speech_installed": self.speech_installed,
            "disk_free_mib": self.disk_free_mib,
        }

    @staticmethod
    def _entry_payload(model: RecommendedModel) -> dict[str, Any]:
        return {
            "id": model.id,
            "size_mb": model.size_mb,
            "needs_mib": model.needs_mib,
            "fits": model.fits,
            "viable": model.viable,
            "recommended": model.recommended,
            "default": model.default,
            "present": model.present,
            "runs_on": model.runs_on,
            "language": model.language,
        }


def _dict(value: Any) -> dict[str, Any]:
    """``value`` when it is a dict, else an empty one."""
    return value if isinstance(value, dict) else {}


def _version(text: str) -> tuple[int, int, int]:
    """``"0.5.1"`` as ``(0, 5, 1)``; what is not a number reads as 0 (``""``: ``(0, 0, 0)``).

    Always three parts, so ``"0.5"`` is ``"0.5.0"``: a shorter tuple sorts before a longer one
    it starts, and ``(0, 5)`` would read as older than :data:`PER_MODEL_VERSION`.
    """
    parts: list[int] = []
    for part in text.split(".")[:3]:
        digits = "".join(c for c in part if c.isdigit())
        parts.append(int(digits) if digits else 0)
    parts += [0] * (3 - len(parts))
    return parts[0], parts[1], parts[2]


def _int(value: Any) -> int:
    """``value`` as a whole number, or 0 when it is not one."""
    if isinstance(value, bool):
        return 0
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0
