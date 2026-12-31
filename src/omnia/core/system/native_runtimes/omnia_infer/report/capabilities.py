"""What an omnia-infer endpoint can run, what it has installed, and whether the key may change
it (pure).

One reading, for the endpoint card in 🔑 Keys and every model picker, of two typed answers of
omnia-infer 0.8:

* ``GET /admin/machine``: the server's modes (CPU, GPU), each supported or not, with why;
* ``GET /admin/models``: per kind, every model the server **supports** in each mode (offered,
  available here, its runtime prepared), each **installed** (its weights there: a request
  naming it loads it) or not (what installing it downloads), and **loaded** now or not. A
  runtime is its engine's, so every size of a family on it is listed once one is prepared; the
  sizes of a family are listed together, smallest first. ``can_manage`` says whether the key
  that asked may install and remove (an admin key); a key that may only use the server is
  answered with the installed models alone, and this reading keeps only those too.

Omnia never widens that list (D7, D8): a model the server does not support in a mode is not
offered there. A model is its id, name, size and mode; its runtime's name (the engine, read
from an admin key's ``diagnostics`` listing) is named only in a Download's ⓘ, as the size it
adds (D6 amended: the maintainer asked to see which runtime a Download installs).

Since omnia-infer 1.1 (ADR-100): for a key that may manage models, a model **available** in a
mode whose runtime is **not prepared** yet is offered too, marked ``preparable``: its ONE
Download prepares its runtime, then fetches its weights, and says one size for both ("Download ·
1.6 GB", the parts in its tooltip). And a text model says how fast it runs there ("about 31
tokens/s here", "measured …" once the server calibrated it); a server older than 1.1 says no
speed, and none is shown.

A sounds model (``phonemes``, ADR-101) is listed among the speech models, marked ``sounds``,
so the card can download and remove it; it is never a speech-to-text choice there.

Pure: no ``aqt``/``anki``, no I/O.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.language.i18n import Text, tr
from omnia.core.system.native_runtimes.omnia_infer.report.reasons import (
    breakdown_text,
    download_text,
    reason_text,
    size_text,
    speed_text,
    weights_text,
)

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer.client import (
        LibraryListing,
        LibraryModel,
        MachineReport,
    )

#: No reason: the empty pair.
_EMPTY = Text("", "")  # i18n: keep (empty)

#: The two modes, CPU first: CPU always works.
MODES = ("cpu", "gpu")
#: The kinds of model the Keys card offers, in its order.
KINDS = ("text", "image", "stt", "tts", "embeddings", "ocr", "vad")
#: A runtime the server is preparing now (a Download under way).
_PREPARING = frozenset({"queued", "preparing"})
#: A runtime a Download prepares first.
_UNPREPARED = frozenset({"not_prepared", "failed"})


@dataclass(frozen=True)
class ModeSupport:
    """Whether one mode can run on the server's machine, or why not."""

    name: str
    supported: bool
    reason_code: str = ""
    reason: Text = _EMPTY


@dataclass(frozen=True)
class CatalogModel:
    """One model the server supports in a mode: installed there or not, loaded or not.

    ``weights_mib`` is what installing it downloads; ``installed_mib`` what its weights folder
    holds now (what removing it frees; ``weights_mib`` when the server says none). ``viable``
    False: it runs here, but the server does not recommend it (too slow). ``preparable``: its
    runtime is not prepared yet and the key may prepare it (``runtime_mib`` downloads first).
    ``tokens_per_second``: a text model's speed there (0: the server said none).
    """

    id: str
    name: str = ""
    kind: str = "text"
    weights_mib: int = 0
    installed: bool = False
    downloading: bool = False
    loaded: bool = False
    installed_mib: int = 0
    viable: bool = True
    recommended: bool = False
    default: bool = False
    language: str = ""
    #: Its family ("Whisper"), ``""`` for a model with none: a picker lists a family's sizes
    #: together.
    family: str = ""
    tokens_per_second: float = 0.0
    #: Whether the server measured that speed (calibrated) rather than estimated it.
    speed_measured: bool = False
    preparable: bool = False
    runtime_mib: int = 0
    #: What a request to it can use (``prompt``, ``word_timestamps``, ``phonemes``; omnia-infer
    #: 1.2; ``score``, 1.3; ``stream``, 1.5); empty from an older server.
    capabilities: tuple[str, ...] = ()
    #: The runtime serving it in this mode, when the listing said (an admin key's, asked with
    #: ``diagnostics``); named only in a Download's ⓘ.
    engine: str = ""

    @property
    def hears_phonemes(self) -> bool:
        """Whether it hears sounds rather than words (a sounds model, ADR-101)."""
        return "phonemes" in self.capabilities

    @property
    def streams(self) -> bool:
        """Whether it transcribes live (omnia-infer 1.5's ``stream``): the Assistant's
        microphone shows its words while the learner speaks (ADR-120)."""
        return "stream" in self.capabilities

    @property
    def scores(self) -> bool:
        """Whether it scores candidate transcripts of a clip (a Whisper model, omnia-infer
        1.3's ``score``): Voice Answer's Acoustic check asks it."""
        return "score" in self.capabilities

    @property
    def translates(self) -> bool:
        """Whether the server says it is made for translation (``translate``, ADR-176)."""
        return "translate" in self.capabilities

    @property
    def size_mib(self) -> int:
        """The size its mark says: what it holds once installed, else what it downloads."""
        return (self.installed_mib or self.weights_mib) if self.installed else 0

    def mark(self) -> Text:
        """ "Installed · 1.5 GB", "Downloading" (:func:`weights_text`), or "Download · 1.6 GB":
        its runtime, when it is not prepared yet, and its weights as one size
        (:func:`download_text`)."""
        if self.installed:
            return weights_text("present", self.installed_mib or self.weights_mib)
        if self.downloading:
            return weights_text("downloading", self.weights_mib)
        return download_text(self.runtime_mib, self.weights_mib)

    def breakdown(self) -> Text:
        """A Download's size in its parts, "Runtime faster_whisper 120 MB + weights 2.5 GB"
        (its ⓘ)."""
        return breakdown_text(self.runtime_mib, self.weights_mib, self.engine)

    def speed(self) -> Text:
        """ "about 31 tokens/s here" (:func:`speed_text`); empty when the server said none."""
        if self.tokens_per_second <= 0:
            return _EMPTY
        return speed_text(self.tokens_per_second, self.speed_measured)


@dataclass(frozen=True)
class ServerCapabilities:
    """One reading of an omnia-infer endpoint's machine and supported models."""

    modes: Mapping[str, ModeSupport] = field(default_factory=dict)
    #: ``{kind: {mode: models}}``: only kinds the server lists a model of.
    models: Mapping[str, Mapping[str, tuple[CatalogModel, ...]]] = field(
        default_factory=dict
    )
    #: Whether the key that asked may install and remove models (an admin key).
    can_setup: bool = False

    @classmethod
    def read(
        cls,
        machine: Optional[MachineReport],
        listing: LibraryListing,
        *,
        engines: bool = False,
    ) -> ServerCapabilities:
        """Read the two typed answers (``machine`` None: its modes could not be read).
        ``engines``: name each mode's runtime (the Keys card's ⓘ); else never read (D6).
        """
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
        can_setup = bool(listing.can_manage)
        by_kind: dict[str, dict[str, list[CatalogModel]]] = {}
        for model in cls._by_family(listing.models):
            if model.kind not in KINDS:
                continue
            for mode in MODES:
                entry = cls._entry(model, mode, can_setup, engines)
                if entry is None or not (can_setup or entry.installed):
                    continue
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
    def _entry(
        model: LibraryModel, mode: str, can_setup: bool = False, engines: bool = False
    ) -> Optional[CatalogModel]:
        """``model`` as offered in ``mode``: None unless the server supports it there, or (a
        key that may set up) it is available there with its runtime not prepared yet (or
        being prepared, by a Download under way)."""
        state = model.modes.get(mode)
        if state is None:
            return None
        settable = (
            can_setup and not state.supported and state.availability == "available"
        )
        preparable = settable and state.env in _UNPREPARED
        preparing = settable and state.env in _PREPARING
        if not (state.supported or preparable or preparing):
            return None
        # A server older than 1.1 has no ``speed`` (its client drops what it does not know).
        speed = getattr(state, "speed", None)
        return CatalogModel(
            id=model.id,
            name=model.name,
            kind=model.kind,
            weights_mib=state.weights_mib or model.size_mib,
            # Weights on disk are not usable before their runtime is prepared.
            installed=state.installed and state.supported,
            downloading=state.weights == "downloading" or preparing,
            loaded=state.loaded,
            installed_mib=model.installed_mib,
            viable=state.viable,
            recommended=state.recommended,
            default=state.default,
            language=model.language,
            family=model.family,
            tokens_per_second=float(speed.tokens_per_second) if speed else 0.0,
            speed_measured=speed is not None and speed.source == "measured",
            preparable=preparable,
            runtime_mib=state.env_mib if (preparable or preparing) else 0,
            # A server older than 1.2 says none (its client drops what it does not know).
            capabilities=tuple(getattr(model, "capabilities", ()) or ()),
            engine=str(getattr(state.backend, "engine", "") or "") if engines else "",
        )

    def mode(self, name: str) -> ModeSupport:
        """The support of mode ``name`` (an unknown mode is unsupported)."""
        return self.modes.get(name) or ModeSupport(name=name, supported=False)

    def offered(self, mode: str, kind: str) -> tuple[CatalogModel, ...]:
        """Every model of ``kind`` the server supports in ``mode``, in the server's order."""
        return tuple(self.models.get(kind, {}).get(mode, ()))

    def entry(self, model_id: str, mode: str, kind: str) -> Optional[CatalogModel]:
        """The listing of ``model_id`` among ``kind``'s models in ``mode``, or None."""
        for model in self.offered(mode, kind):
            if model.id == model_id:
                return model
        return None

    def installed_modes(self, model_id: str) -> tuple[str, ...]:
        """The modes ``model_id`` is installed in, CPU first (any kind)."""
        return tuple(
            mode
            for mode in MODES
            if any(
                model.id == model_id and model.installed
                for kinds in self.models.values()
                for model in kinds.get(mode, ())
            )
        )

    @property
    def loaded(self) -> tuple[tuple[str, str], ...]:
        """``(model, mode)`` of every model running now, once each, in the server's order."""
        found: list[tuple[str, str]] = []
        for kinds in self.models.values():
            for mode in MODES:
                for model in kinds.get(mode, ()):
                    if model.loaded and (model.id, mode) not in found:
                        found.append((model.id, mode))
        return tuple(found)

    @property
    def gpu_loaded(self) -> tuple[str, ...]:
        """The models loaded on the GPU now (what Stop GPU would free)."""
        return tuple(model for model, mode in self.loaded if mode == "gpu")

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
            "loaded": [{"model": model, "mode": mode} for model, mode in self.loaded],
            "gpu_in_use": bool(self.gpu_loaded),
            "gpu_loaded": list(self.gpu_loaded),
            "control": {"can_setup": self.can_setup},
        }

    @staticmethod
    def _entry_payload(model: CatalogModel) -> dict[str, Any]:
        return {
            "mark": tr(model.mark()),
            "title": "" if model.installed else tr(model.breakdown()),
            "sounds": model.hears_phonemes,
            "id": model.id,
            "name": model.name,
            "size_mb": model.weights_mib,
            "size": size_text(model.size_mib or model.weights_mib),
            "installed": model.installed,
            "downloading": model.downloading,
            "loaded": model.loaded,
            "viable": model.viable,
            "recommended": model.recommended,
            "default": model.default,
            "language": model.language,
            "family": model.family,
            "tokens_per_second": model.tokens_per_second,
            "speed_measured": model.speed_measured,
            "speed": tr(model.speed()),
            "preparable": model.preparable,
            "runtime_mib": model.runtime_mib,
        }
