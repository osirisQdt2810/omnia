"""Per-feature AI presets: which provider and model one feature uses for one kind of AI work.

A feature declares what it needs (:class:`AINeed`, on ``FeaturePlugin.ai_needs``); the learner
may give it its own choice per kind in its own pane, beside the setting that uses it; whatever
is left alone follows Omnia's default — the ``[llm]`` / ``[stt]`` / ``[embeddings]`` provider and
that provider's model, exactly as every feature did before presets existed (ADR-034).

The choices live in ONE core-owned section of ``features.toml``, :data:`AI_PRESETS_SECTION`, so
they sync with the collection: ``{plugin_id: {kind: {provider, model}}}``. It is read raw and
parsed tolerantly — an entry this build cannot read is skipped, never an error — and written by
merging onto what is stored, so a plugin, a kind or a key another device wrote survives
(ADR-010, ADR-027).

Hardware stays out of it on purpose: a device or compute type belongs to the provider on one
machine, not a per-feature choice. The one exception is an endpoint with per-model modes
(omnia-infer, ADR-067): there a model may be installed for the CPU, the GPU or both, and a
choice names where to run it (``mode``), which every request then names in its
``X-Omnia-Mode`` header.

Pure: stdlib and :mod:`omnia.core.language.i18n` only — no ``aqt``/``anki`` and no provider package, so
the config repository and the provider hub can both import it without closing a cycle.
"""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, ClassVar, Optional

from omnia.core.language.i18n import Text

#: The kinds of AI work a feature can be given its own provider for: text, image, speech
#: recognition (``stt``), sound (``tts``, text-to-speech) and sentence embedding
#: (``embeddings``, offered by endpoints only: no shipped provider has it), and translation
#: (``translate``: a language model or a translation service, ADR-176). A kind an older
#: build does not know is kept in the stored section and read by nothing there (ADR-010).
AI_KINDS = ("text", "image", "stt", "tts", "embeddings", "translate")

#: The sound (``tts``) VOICE that speaks each text in the voice ``[tts.auto_voices]`` maps its
#: language to (Auto-detect), rather than in one voice of the chosen model. Stored as a
#: choice's ``voice`` (and a Smart Notes field's); it names no voice of any provider.
AUTO_VOICES = "auto_voices"

#: The ``features.toml`` section the choices are stored in (synced with the collection).
AI_PRESETS_SECTION = "ai_presets"

#: Where a server of the learner's own may run a model (omnia-infer's per-model modes,
#: ADR-067): a choice names one of these, or none.
MODEL_MODES = ("cpu", "gpu")


@dataclass(frozen=True)
class AINeed:
    """One kind of AI work a feature does, declared on its class.

    Where its model is chosen on the feature's settings form is declared here too, by the keys
    of the form's own fields, so the choice sits beside what uses it rather than in a section
    of its own (a page the feature draws itself places its choices on its own and ignores
    both):

    * ``requires``: the ``bool`` switch the need is only used under (Voice Answer's AI
      feedback). The model is that switch's dependent row, shown only while it is on.
    * ``after``: the field the model's row follows, in that field's group (Phrase Check's text
      model). Defaults to ``requires``.
    * ``before``: the field the model's row comes right before, in that field's group, when it
      leads its group (Voice Answer's speech recognition, first in Recognition). Wins over
      ``after``.

    Attributes:
        kind: One of :data:`AI_KINDS`.
        purpose: What the feature does with it, shown with its model choice — a
            :class:`~omnia.core.language.i18n.Text` pair.
        after: The key of the form field its model row follows; ``""``: ``requires``, or the
            end of the form when that is ``""`` too.
        before: The key of the form field its model row precedes; ``""``: placed by ``after``.
        requires: The key of the ``bool`` field it is only used under; ``""``: always used.

    Raises:
        ValueError: For a kind that is not one of :data:`AI_KINDS` — a typo here would give the
            feature a model choice nothing reads.
    """

    kind: str
    purpose: str = ""
    after: str = ""
    requires: str = ""
    before: str = ""

    def __post_init__(self) -> None:
        if self.kind not in AI_KINDS:
            raise ValueError(f"unknown AI kind: {self.kind!r}")


@dataclass(frozen=True)
class AIConsumer:
    """Something in Omnia that does AI work without being a feature plugin (ADR-048).

    It gets its own model choices exactly like a plugin: stored under its ``id`` in
    :data:`AI_PRESETS_SECTION`, offered in its own pane, and resolved by a
    provider view scoped to that id. It declares no default of its own; whoever uses it decides what an empty choice
    falls back to. Its ``id`` is in the registry's ``RESERVED_IDS``, so no plugin can take it
    and the two can never share one stored entry.

    Attributes:
        id: The stored key and the provider view's scope; persisted, never renamed (ADR-010).
        name: Its name (a :class:`~omnia.core.language.i18n.Text` pair).
        needs: The kinds of AI work it does, like ``FeaturePlugin.ai_needs``.
        guide: Its guide folder under the guidance root, ``""`` for none.
    """

    id: str
    name: str
    needs: tuple[AINeed, ...]
    guide: str = ""

    @classmethod
    def find(cls, consumer_id: str) -> Optional[AIConsumer]:
        """The consumer in :data:`OMNIA_AI_CONSUMERS` with ``consumer_id``, or None."""
        return next(
            (consumer for consumer in OMNIA_AI_CONSUMERS if consumer.id == consumer_id),
            None,
        )


#: Omnia's own AI consumers. Static: what is in Omnia does not depend on which plugins are
#: loaded.
OMNIA_AI_CONSUMERS: tuple[AIConsumer, ...] = (
    AIConsumer(
        "assistant",
        Text("Omnia Assistant", "Trợ lý Omnia"),
        (
            AINeed(
                "text",
                Text(
                    "Answers your questions about Omnia, Anki and your own decks, from "
                    "Omnia's guides and your collection, and about the language you are "
                    "studying.",
                    "Trả lời câu hỏi của bạn về Omnia, Anki và các deck của bạn, dựa trên "
                    "hướng dẫn của Omnia và bộ sưu tập của bạn, và câu hỏi về ngôn ngữ bạn "
                    "đang học.",
                ),
            ),
            AINeed(
                "stt",
                Text(
                    "Turns a question you say into text in the Assistant's box.",
                    "Chuyển câu hỏi bạn nói thành chữ trong ô nhập của Trợ lý.",
                ),
            ),
        ),
        "assistant",
    ),
)


@dataclass(frozen=True)
class AIChoice:
    """One feature's choice for one kind: a provider and its model, or Omnia's default.

    An empty ``provider`` is Omnia's default provider; an empty ``model`` is that provider's
    configured model. The two travel as a PAIR: a model id only means something on the provider
    it was picked for, so nothing ever combines one choice's provider with another's model.
    ``mode`` is where an endpoint with per-model modes (omnia-infer) runs the model, one of
    :data:`MODEL_MODES`, ``""`` when not said (any other provider): the server then takes the
    mode the model runs in now, else the GPU, else the CPU. ``voice`` is a sound (``tts``)
    choice's voice of that model (Provider → Model → Voice), ``""`` for the model's own. Each
    is stored only when set (ADR-010, ADR-067). A ``voice`` of :data:`AUTO_VOICES` is
    Auto-detect: each text in the voice its language is mapped to.
    """

    provider: str = ""
    model: str = ""
    mode: str = ""
    voice: str = ""

    @property
    def inherits(self) -> bool:
        """True for Omnia's default: neither a provider nor a model."""
        return not self.provider and not self.model

    @property
    def auto_voice(self) -> bool:
        """True when its voice is Auto-detect (:data:`AUTO_VOICES`)."""
        return self.voice == AUTO_VOICES

    @classmethod
    def from_raw(cls, raw: object) -> Optional[AIChoice]:
        """Parse one stored ``{provider, model}`` table, or None when it is not one.

        A missing key reads as empty. A value that is not text makes the whole entry
        unreadable: half of a pair is not a choice anyone made.
        """
        if not isinstance(raw, Mapping):
            return None
        provider, model = raw.get("provider", ""), raw.get("model", "")
        if not isinstance(provider, str) or not isinstance(model, str):
            return None
        mode = raw.get("mode", "")
        # A mode this build does not know (a newer one's) reads as not said: the server decides.
        mode = mode.strip() if isinstance(mode, str) else ""
        voice = raw.get("voice", "")
        voice = voice.strip() if isinstance(voice, str) else ""
        if provider.strip() == AUTO_VOICES:
            # An older build stored Auto-detect as the provider: read as Omnia's default with the
            # Auto-detect voice, never written back (ADR-010, ADR-024).
            return cls(voice=AUTO_VOICES)
        return cls(
            provider.strip(),
            model.strip(),
            mode if mode in MODEL_MODES else "",
            voice,
        )

    def to_raw(self) -> dict[str, str]:
        """The table this choice is stored as (``mode`` and ``voice`` only when said)."""
        raw = {"provider": self.provider, "model": self.model}
        if self.mode:
            raw["mode"] = self.mode
        if self.voice:
            raw["voice"] = self.voice
        return raw


@dataclass(frozen=True)
class ModelPlace:
    """One place in Omnia's settings that uses a model, and what it becomes without it.

    What removing a model from an endpoint (🔑 Keys → 🗑) lists in its confirm, and then
    applies (:class:`~omnia.core.intelligence.providers.endpoints.model_usages.ModelUsages`).

    Attributes:
        source: Where the place is kept: ``card`` (an endpoint card's model row), ``default``
            (Omnia's default for a kind), ``preset`` (a feature's own choice in
            :data:`AI_PRESETS_SECTION`) or ``component`` (a component's own setting, which its
            component falls back itself).
        owner: The endpoint id (``card``), the provider section (``default``: ``llm``,
            ``stt``, ``tts``, ``embeddings``), or the feature / consumer / component id.
        key: What identifies the place inside its owner: the card field, the kind, the
            setting's key, or whatever a component chose for its own places.
        kind: The kind of AI work it does (``text``, ``image``, ``stt``, ``tts``,
            ``embeddings``).
        choice: The choice kept there now.
        label: Where it is, as the confirm names it.
        after: What it falls back to: :attr:`TO_DEFAULT` or :attr:`TO_NOT_SET`.
    """

    #: A place whose blank choice is Omnia's default.
    TO_DEFAULT: ClassVar[Text] = Text("Omnia’s default", "Mặc định của Omnia")
    #: A place left with no model at all.
    TO_NOT_SET: ClassVar[Text] = Text("(not set)", "(chưa đặt)")

    source: str
    owner: str
    key: str
    kind: str
    choice: AIChoice
    label: Text
    after: Text


@dataclass(frozen=True)
class AIPreset:
    """One feature's choices, by kind.

    A kind with no entry has no say, and follows whatever is under it. A kind whose entry is
    blank DOES have one: Omnia's default, chosen on purpose — which is what lets the learner
    undo an older per-feature setting (:meth:`over`). ``choices`` is a read-only copy of what
    it was built from, so a preset stays the value it was made as.
    """

    choices: Mapping[str, AIChoice] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # Frozen, so the field is replaced through object.__setattr__ (the dataclass way).
        object.__setattr__(self, "choices", MappingProxyType(dict(self.choices)))

    @classmethod
    def from_raw(cls, raw: object) -> AIPreset:
        """Parse one feature's stored ``{kind: {provider, model}}``, skipping what is not one."""
        if not isinstance(raw, Mapping):
            return cls()
        choices: dict[str, AIChoice] = {}
        for kind, entry in raw.items():
            choice = AIChoice.from_raw(entry)
            if isinstance(kind, str) and choice is not None:
                choices[kind] = choice
        return cls(choices)

    def choice(self, kind: str) -> AIChoice:
        """The choice for ``kind``; Omnia's default when there is none."""
        return self.choices.get(kind, AIChoice())

    def over(self, fallback: AIPreset) -> AIPreset:
        """This preset, with ``fallback`` filling only the kinds it has no entry for.

        Presence decides, not content: a stored blank choice beats a fallback that names a
        model. The fallback is a feature's older setting translated on read (ADR-024), and a
        learner who picked Omnia's default over it must get Omnia's default.
        """
        return AIPreset({**fallback.choices, **self.choices})

    def request(
        self, kind: str, provider: str = "", model: str = "", mode: str = ""
    ) -> AIChoice:
        """What a call for ``kind`` builds: the caller's pin, else this preset's choice.

        A caller that pins either half pins the pair — a Smart Notes field pinned to a provider
        keeps that provider's configured model rather than borrowing the preset's, which was
        picked for another provider. A pin's ``mode`` goes with it (``""``: the server's).
        """
        if provider or model:
            return AIChoice(provider, model, mode if mode in MODEL_MODES else "")
        return self.choice(kind)


class AIPresetBook:
    """The :data:`AI_PRESETS_SECTION` as stored: every feature's choices.

    Holds a read-only VIEW of the raw section, not a copy: a provider hub reads a preset per
    generation, and nothing on that path writes. Reading goes through :class:`AIPreset`
    (tolerant); writing copies, and returns the WHOLE section with one choice merged in, never
    rebuilt from what this build understands, so another device's plugins, kinds and keys
    survive the write.
    """

    def __init__(self, raw: object = None) -> None:
        self._raw: Mapping[str, Any] = MappingProxyType(
            raw
            if isinstance(raw, dict)
            else dict(raw) if isinstance(raw, Mapping) else {}
        )

    def preset(self, plugin_id: str) -> AIPreset:
        """``plugin_id``'s stored choices (none when it has no readable entry)."""
        return AIPreset.from_raw(self._raw.get(plugin_id))

    def with_choice(
        self, plugin_id: str, kind: str, choice: AIChoice
    ) -> dict[str, Any]:
        """The whole section with ``choice`` stored for ``plugin_id``'s ``kind``.

        A blank choice is stored too, not removed: its presence is what overrides an older
        per-feature setting. Keys this build does not know are kept — other features, other
        kinds, and inside this kind's table too as long as the provider stays the same; a key
        written for one provider means nothing to another, so a new provider starts clean. An
        entry that is not a table is replaced: there is nothing in it to keep.
        """
        merged = deepcopy(dict(self._raw))
        entry = merged.get(plugin_id)
        entry = dict(entry) if isinstance(entry, Mapping) else {}
        stored = entry.get(kind)
        same_provider = (
            isinstance(stored, Mapping)
            and str(stored.get("provider", "")).strip() == choice.provider
        )
        entry[kind] = (
            {**stored, **choice.to_raw()} if same_provider else choice.to_raw()
        )
        if not choice.mode:
            # A choice that says no mode is not the stored one's mode: it goes with its model.
            entry[kind].pop("mode", None)
        if not choice.voice:
            # Nor is a voice: it goes with its model too.
            entry[kind].pop("voice", None)
        merged[plugin_id] = entry
        return merged
