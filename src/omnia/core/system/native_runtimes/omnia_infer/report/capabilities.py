"""What an omnia-infer endpoint offers to pick, and whether the asking key may pick (pure).

One reading, for the endpoint card in 🔑 Keys and every model picker, of three typed answers of
omnia-infer 0.7:

* ``GET /admin/machine``: the server's modes (CPU, GPU), each supported or not, with why;
* ``GET /admin/models``: per kind, the models the server **offers and has prepared** (its
  runtime ready, or with an update out: the old one still serves), each with its weights' state
  (present: "Ready"; absent: what its pick downloads). A runtime is its engine's (omnia-infer
  0.7.5), so every size of a family on it is listed once one is prepared; the sizes of a family
  are listed together, smallest first;
* ``GET /admin/selection``: what it serves now, each model with its mode.

Omnia never widens that list (D7, D8): a model the server has not prepared in a mode is not
offered there, and a key that may only use the server (``can_setup`` False) offers only what is
served. No engine name is read (D6): a model is its id, name, size and mode.

Pure: no ``aqt``/``anki``, no I/O.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.language.i18n import Text, tr
from omnia.core.system.native_runtimes.omnia_infer.report.reasons import (
    reason_text,
    weights_text,
)
from omnia.core.system.native_runtimes.omnia_infer.report.selection import (
    SELECTED_KINDS,
    ServedSelection,
)

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer.contract import (
        LibraryListing,
        LibraryModel,
        MachineReport,
        Selection,
    )

#: No reason: the empty pair.
_EMPTY = Text("", "")  # i18n: keep (empty)

#: The two modes, CPU first: CPU always works.
MODES = ("cpu", "gpu")
#: The kinds of model the Keys card offers, in its order.
KINDS = SELECTED_KINDS
#: The environment states a model can be picked in: prepared (an update only means a newer
#: runtime is out; the old one still serves).
_PICKABLE = frozenset({"prepared", "update_available"})


@dataclass(frozen=True)
class ModeSupport:
    """Whether one mode can run on the server's machine, or why not."""

    name: str
    supported: bool
    reason_code: str = ""
    reason: Text = _EMPTY


@dataclass(frozen=True)
class CatalogModel:
    """One prepared model offered in a mode: its size, and whether its weights are there.

    ``weights_mib`` is what a pick downloads when ``ready`` is False ("downloads N MB").
    ``viable`` False: it runs here, but the server does not recommend it (too slow).
    """

    id: str
    name: str = ""
    kind: str = "text"
    weights_mib: int = 0
    ready: bool = False
    downloading: bool = False
    viable: bool = True
    recommended: bool = False
    default: bool = False
    language: str = ""
    #: Its family ("Whisper"), ``""`` for a model with none: a picker lists a family's sizes
    #: together.
    family: str = ""

    def mark(self) -> Text:
        """ "Ready", "Downloading", or "Downloads 1.1 GB" (:func:`weights_text`)."""
        state = (
            "present" if self.ready else "downloading" if self.downloading else "absent"
        )
        return weights_text(state, self.weights_mib)


@dataclass(frozen=True)
class ServerCapabilities:
    """One reading of an omnia-infer endpoint's machine, prepared models and selection."""

    modes: Mapping[str, ModeSupport] = field(default_factory=dict)
    #: ``{kind: {mode: models}}``: only kinds the server lists a model of.
    models: Mapping[str, Mapping[str, tuple[CatalogModel, ...]]] = field(
        default_factory=dict
    )
    #: What the server serves now, each model with its mode.
    selection: ServedSelection = field(default_factory=ServedSelection)
    #: Whether the key that asked may change what the server serves (an admin key).
    can_setup: bool = False

    @classmethod
    def read(
        cls,
        machine: Optional[MachineReport],
        listing: LibraryListing,
        selection: Optional[Selection],
        *,
        can_setup: bool,
    ) -> ServerCapabilities:
        """Read the three typed answers (``machine`` None: its modes could not be read)."""
        support = machine.mode_support if machine is not None else {}
        modes = {}
        for name in MODES:
            info = support.get(name)
            code = info.reason_code if info is not None else ""
            modes[name] = ModeSupport(
                name=name,
                supported=bool(info is not None and info.supported)
                or (name == "cpu" and info is None),
                reason_code=code,
                reason=reason_text(code) if info is not None and code else _EMPTY,
            )
        by_kind: dict[str, dict[str, list[CatalogModel]]] = {}
        for model in cls._by_family(listing.models):
            if model.kind not in KINDS:
                continue
            for mode in MODES:
                entry = cls._entry(model, mode)
                if entry is not None:
                    by_kind.setdefault(model.kind, {m: [] for m in MODES})[mode].append(
                        entry
                    )
        return cls(
            modes=modes,
            models={
                kind: {mode: tuple(by_kind[kind][mode]) for mode in MODES}
                for kind in KINDS
                if kind in by_kind
            },
            selection=ServedSelection.read(selection),
            can_setup=can_setup,
        )

    @staticmethod
    def _by_family(models: Sequence[LibraryModel]) -> list[LibraryModel]:
        """``models`` with each family's sizes together where the family first appears,
        smallest first; a model with no family keeps its place."""
        first: dict[str, int] = {}
        for index, model in enumerate(models):
            first.setdefault(model.family or f"model:{model.id}", index)
        return sorted(
            models,
            key=lambda m: (first[m.family or f"model:{m.id}"], m.size_mib),
        )

    @staticmethod
    def _entry(model: LibraryModel, mode: str) -> Optional[CatalogModel]:
        """``model`` as offered in ``mode``: None unless it is available and prepared there."""
        state = model.modes.get(mode)
        if (
            state is None
            or state.availability != "available"
            or state.env not in _PICKABLE
        ):
            return None
        return CatalogModel(
            id=model.id,
            name=model.name,
            kind=model.kind,
            weights_mib=state.weights_mib or model.size_mib,
            ready=state.weights == "present",
            downloading=state.weights == "downloading",
            viable=state.viable,
            recommended=state.recommended,
            default=state.default,
            language=model.language,
            family=model.family,
        )

    def mode(self, name: str) -> ModeSupport:
        """The support of mode ``name`` (an unknown mode is unsupported)."""
        return self.modes.get(name) or ModeSupport(name=name, supported=False)

    def offered(self, mode: str, kind: str) -> tuple[CatalogModel, ...]:
        """Every prepared model of ``kind`` offered in ``mode``, in the server's order."""
        return tuple(self.models.get(kind, {}).get(mode, ()))

    def entry(self, model_id: str, mode: str, kind: str) -> Optional[CatalogModel]:
        """The listing of ``model_id`` among ``kind``'s models in ``mode``, or None."""
        for model in self.offered(mode, kind):
            if model.id == model_id:
                return model
        return None

    def served_mode(self, kind: str, model: str) -> str:
        """The mode ``model`` is served in as ``kind``; ``""`` when it is not served."""
        return self.selection.mode_of(kind, model)

    def payload(self) -> dict[str, Any]:
        """The reading as the card shows it, every reason in Omnia's current language."""
        return {
            "modes": {
                name: {
                    "supported": support.supported,
                    "reason_code": support.reason_code,
                    "reason": tr(support.reason),
                }
                for name, support in ((n, self.mode(n)) for n in MODES)
            },
            "kinds": [kind for kind in KINDS if kind in self.models],
            "models": {
                kind: {
                    mode: [self._entry_payload(m) for m in self.offered(mode, kind)]
                    for mode in MODES
                }
                for kind in KINDS
                if kind in self.models
            },
            "selection": self.selection.payload(),
            "gpu_in_use": self.selection.gpu_in_use,
            "gpu_loaded": list(self.selection.gpu_loaded),
            "control": {"can_setup": self.can_setup},
        }

    @staticmethod
    def _entry_payload(model: CatalogModel) -> dict[str, Any]:
        return {
            "mark": tr(model.mark()),
            "id": model.id,
            "name": model.name,
            "size_mb": model.weights_mib,
            "ready": model.ready,
            "downloading": model.downloading,
            "viable": model.viable,
            "recommended": model.recommended,
            "default": model.default,
            "language": model.language,
            "family": model.family,
        }
