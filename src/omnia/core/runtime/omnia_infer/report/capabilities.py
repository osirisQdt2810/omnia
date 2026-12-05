"""What a machine can run as an omnia-infer install: its CPU and GPU modes, and the models for each.

omnia-infer reports this itself, the same report two ways: ``omnia-infer capabilities --json``
before any server runs (the install reads it), and ``GET /capabilities`` from a running gateway
(the endpoint's GPU row reads it). :class:`ServerCapabilities` is the one reading of that report.

A mode that cannot run comes with a reason code and omnia-infer's English sentence. The codes this
build knows are shown in Vietnamese too; an unknown one (a newer omnia-infer) keeps the English,
which is better than a guess. A reason's specifics — the driver version a GPU needs — live in the
English sentence, so the Vietnamese one repeats it rather than dropping it.

Pure: no ``aqt``/``anki``, no I/O.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from omnia.core.i18n import Text, tr

#: The two modes, CPU first: CPU always works, and is what an install starts in.
MODES = ("cpu", "gpu")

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
}


def _reason(code: str, english: str) -> Text:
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
    reason: Text = Text("", "")  # noqa: RUF009  # i18n: keep (empty)


@dataclass(frozen=True)
class RecommendedModel:
    """One pinned model offered for a mode, with what it costs and whether it fits."""

    id: str
    size_mb: int = 0
    needs_mib: int = 0
    fits: bool = True
    licence: str = ""
    recommended: bool = False


@dataclass(frozen=True)
class ServerCapabilities:
    """One reading of omnia-infer's capability report (``capabilities --json`` or ``/capabilities``).

    Tolerant by construction: a key a newer omnia-infer adds is ignored, a missing one reads as
    "not supported" or empty, so an unexpected report never raises past :meth:`parse`.
    """

    version: str = ""
    managed: bool = False
    os: str = ""
    arch: str = ""
    current_mode: str = ""
    modes: Mapping[str, ModeSupport] = field(default_factory=dict)
    models: Mapping[str, tuple[RecommendedModel, ...]] = field(default_factory=dict)
    models_present: frozenset[str] = frozenset()

    @classmethod
    def parse(cls, raw: Mapping[str, Any]) -> ServerCapabilities:
        """Read a report; anything not shaped as expected reads as absent."""
        modes_raw = raw.get("modes")
        if not isinstance(modes_raw, dict):
            modes_raw = {}
        models_raw = raw.get("recommended_models")
        if not isinstance(models_raw, dict):
            models_raw = {}
        present = raw.get("models_present")
        return cls(
            version=str(raw.get("version") or ""),
            managed=bool(raw.get("managed")),
            os=str(raw.get("os") or ""),
            arch=str(raw.get("arch") or ""),
            current_mode=str(raw.get("current_mode") or ""),
            modes={name: cls._mode(name, modes_raw.get(name)) for name in MODES},
            models={name: cls._models(models_raw.get(name)) for name in MODES},
            models_present=(
                frozenset(str(item) for item in present if isinstance(item, str))
                if isinstance(present, list)
                else frozenset()
            ),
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
            reason=_reason(code, str(raw.get("reason") or "")),
        )

    @staticmethod
    def _models(raw: Any) -> tuple[RecommendedModel, ...]:
        if not isinstance(raw, list):
            return ()
        found: list[RecommendedModel] = []
        for item in raw:
            if not isinstance(item, dict) or not item.get("id"):
                continue
            found.append(
                RecommendedModel(
                    id=str(item["id"]),
                    size_mb=_int(item.get("size_mb")),
                    needs_mib=_int(item.get("needs_mib")),
                    fits=bool(item.get("fits", True)),
                    licence=str(item.get("licence") or ""),
                    recommended=bool(item.get("recommended")),
                )
            )
        return tuple(found)

    def mode(self, name: str) -> ModeSupport:
        """The support of mode ``name`` (an unknown mode is unsupported)."""
        return self.modes.get(name) or ModeSupport(name=name, supported=False)

    def recommended(self, mode: str) -> tuple[RecommendedModel, ...]:
        """The models offered for ``mode``, in omnia-infer's order of preference."""
        return tuple(self.models.get(mode, ()))

    def first_choice(self, mode: str) -> str:
        """The model omnia-infer recommends for ``mode``, else its first; ``""`` when none."""
        offered = self.recommended(mode)
        for model in offered:
            if model.recommended:
                return model.id
        return offered[0].id if offered else ""

    def payload(self) -> dict[str, Any]:
        """The report as the page shows it, its reasons in Omnia's current language."""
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
            "models": {
                name: [
                    {
                        "id": model.id,
                        "size_mb": model.size_mb,
                        "fits": model.fits,
                        "recommended": model.recommended,
                        "present": model.id in self.models_present,
                    }
                    for model in self.recommended(name)
                ]
                for name in MODES
            },
        }


def _int(value: Any) -> int:
    """``value`` as a whole number, or 0 when it is not one."""
    if isinstance(value, bool):
        return 0
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0
