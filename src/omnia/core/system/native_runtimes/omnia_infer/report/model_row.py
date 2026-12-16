"""One model of this computer's omnia-infer, as a row of the Local models catalog (pure).

:class:`LibraryRow` reads one typed ``LibraryModel`` (``GET /admin/models``) and whether it is
loaded now into what its row shows, read only:

* its name, size, licence and language;
* a CPU / GPU badge per mode this computer has a build for: supported here or greyed with its
  reason (a mode with no build has no badge), and installed there or not;
* its state: "Installed (CPU, GPU)", "Not installed", or why it cannot run here.

Nothing is done from the catalog: a model is downloaded (its runtime prepared on the way) and
removed in a mode on its endpoint's card in 🔑 Keys. "Runtime" is the learner's word for an
environment; no engine name is read or shown (D6).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from omnia.core.language.i18n import Text, join, tr
from omnia.core.system.native_runtimes.omnia_infer.report.reasons import (
    reason_text,
    size_text,
)

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer.contract import (
        LibraryModel,
        ModelModeState,
    )

#: The two modes, in the order their badges show.
MODES = ("cpu", "gpu")
#: The availabilities a badge is drawn for (``no_build`` and ``filtered`` have none).
_SHOWN = frozenset({"available", "blocked"})

_GPU_UNREAD = Text("The GPU could not be read.", "Không đọc được GPU.")
_NOT_INSTALLED = Text(
    "Not installed · download it on an omnia-infer card in 🔑 Keys",
    "Chưa cài · tải nó về trên thẻ omnia-infer trong 🔑 Key",
)


@dataclass(frozen=True)
class LibraryRow:
    """One model's row: read it, draw it with :meth:`size_payload`.

    Args:
        model: The typed model, as ``/admin/models`` lists it.
        in_use: Whether the server runs it now, in any mode (it is loaded).
        gpu_unread: The machine's report could not be read: only CPU badges are shown.
    """

    model: LibraryModel
    in_use: bool = False
    gpu_unread: bool = False

    # --- reading --------------------------------------------------------------------------
    def chips(self) -> list[tuple[str, ModelModeState]]:
        """``(mode, state)`` per mode with a badge, CPU first."""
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
        """Whether the row is listed at all: a model with no build here has no badge."""
        return bool(self.chips())

    @property
    def blocked(self) -> bool:
        """Every mode it has a badge for is blocked: listed, greyed."""
        return all(state.availability == "blocked" for _, state in self.chips())

    @property
    def recommended(self) -> bool:
        """The server recommends it in a mode this computer can run."""
        return any(
            s.recommended for _, s in self.chips() if s.availability == "available"
        )

    def installed_modes(self) -> list[str]:
        """The modes a request naming it loads it in (its runtime and its files there)."""
        return [m for m, s in self.chips() if s.supported and s.installed]

    @property
    def installed(self) -> bool:
        """Whether it is installed in at least one mode."""
        return bool(self.installed_modes())

    # --- words ------------------------------------------------------------------------------
    def status(self) -> Text:
        """Its state: "Installed (CPU, GPU) · Loaded now", "Not installed · …", or why it
        cannot run here, per mode."""
        modes = self.installed_modes()
        if modes:
            words = Text("Installed ({modes})", "Đã cài ({modes})").format(
                modes=", ".join(m.upper() for m in modes)
            )
            if self.in_use:
                return Text("{words} · Loaded now", "{words} · Đã nạp").format(
                    words=words
                )
            return words
        if self.blocked:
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
        return _NOT_INSTALLED

    # --- the payload ------------------------------------------------------------------------
    def size_payload(self) -> dict[str, Any]:
        """The row: name, size, licence, language, state and badges."""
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
            "in_use": self.in_use,
            "installed": self.installed,
            "status": tr(self.status()),
        }

    # --- helpers ----------------------------------------------------------------------------
    @staticmethod
    def _chip(mode: str, state: ModelModeState) -> dict[str, Any]:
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
            "installed": bool(state.supported and state.installed),
            "reason": tr(reason),
        }

    @staticmethod
    def gpu_unread_reason() -> str:
        """What a page says when the machine's report could not be read."""
        return tr(_GPU_UNREAD)
