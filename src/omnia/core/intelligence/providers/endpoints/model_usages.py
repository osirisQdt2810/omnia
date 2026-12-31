"""Every place in Omnia's settings that uses one endpoint model, and what each falls back to.

Removing a model from an endpoint (🔑 Keys → its card → 🗑 on the model's row) frees the disk it
took, and leaves every choice that named it pointing at nothing. :class:`ModelUsages` finds
those choices before the removal, so the confirm can list them, and falls each one back after
it, so nothing keeps calling a model that is gone. The places are read in this order:

1. the endpoint's own card: a kind's model row (``text_model``, ``stt_model``…) → (not set);
2. Omnia's default per kind (``[llm]``, ``[stt]``, ``[tts]``, ``[embeddings]``) → (not set);
3. every feature's and Omnia's own AI choices (``[ai_presets]``, the Assistant included) →
   Omnia's default (a blank choice, ADR-034);
4. what each component says its own settings name (``Component.model_places``: a feature's
   ``model_source`` fields by default, Smart Notes' per-field pins), which the component
   falls back itself (``Component.without_model``).

A place matches when it names the same endpoint (its current label or one it had before a
rename: ``LLMSettings.canonical_provider``) and the same model id, in any mode: a removal
takes the model's weights for every mode. Only the open profile is read.

Pure: no ``aqt``/``anki``; it reads and writes through the repository it is handed. Run it on
the main thread (a write reloads what every provider reads; a component may read the
collection).
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.presets import (
    AI_PRESETS_SECTION,
    AIChoice,
    AIConsumer,
    AIPresetBook,
    ModelPlace,
)
from omnia.core.language.i18n import Text

_logger = get_logger("providers")

#: Each kind as a place names it.
_KIND_WORDS: dict[str, Text] = {
    "text": Text("Text", "Văn bản"),
    "image": Text("Image", "Hình ảnh"),
    "stt": Text("Speech recognition", "Nhận dạng giọng nói"),
    "tts": Text("Sound", "Âm thanh"),
    "embeddings": Text("Sentence embedding", "Nhúng câu (sentence embedding)"),
    "ocr": Text("Text in pictures", "Chữ trong ảnh"),
    "vad": Text("Voice activity", "Nhận biết giọng nói"),
    "translate": Text("Translation", "Dịch"),
}
#: The card field each kind's model (and its mode) is kept in.
_CARD_FIELDS = {
    "text": ("text_model", "text_mode"),
    "image": ("image_model", "image_mode"),
    "stt": ("stt_model", "stt_mode"),
    "tts": ("tts_model", "tts_mode"),
    "embeddings": ("embedding_model", "embedding_mode"),
    "ocr": ("ocr_model", "ocr_mode"),
    "vad": ("vad_model", "vad_mode"),
}
_CARD = Text("🔑 Keys · {endpoint} · {kind}", "🔑 Key · {endpoint} · {kind}")
_DEFAULT = Text("Omnia’s default · {kind}", "Mặc định của Omnia · {kind}")
_PRESET = Text("{owner} · {kind}", "{owner} · {kind}")


class ModelUsages:
    """The places that use one endpoint model (see the module docstring).

    Args:
        repo: The :class:`~omnia.core.components.config.repository.ConfigRepository`. Typed
            ``Any`` to avoid a hard import cycle with ``omnia.core.components.config``.
        components: Every component instance (``PluginManager.components()``), each asked for
            its own places; none in a test that reads the settings alone.
    """

    def __init__(self, repo: Any, components: Iterable[Any] = ()) -> None:
        self._repo = repo
        self._components = list(components)

    def places(self, provider: str, model: str) -> list[ModelPlace]:
        """Every place that uses ``model`` of endpoint ``provider``, in the order above."""
        if not provider or not model:
            return []
        found = [
            *self._card(provider, model),
            *self._defaults(provider, model),
            *self._presets(provider, model),
            *self._component_places(provider, model),
        ]
        return found

    def fall_back(self, places: Sequence[ModelPlace]) -> None:
        """Fall each of ``places`` back (the model is gone): one place that cannot be written
        is logged, never a reason to leave the others pointing at the removed model."""
        by_id = {getattr(c, "id", ""): c for c in self._components}
        for place in places:
            try:
                self._fall_back(place, by_id)
            except Exception:  # boundary: the other places must still fall back
                _logger.exception(
                    "providers: could not fall %s/%s back", place.owner, place.key
                )

    # --- reading ------------------------------------------------------------------------------
    def _same(self, provider: str, wanted: str) -> bool:
        """Whether ``provider`` names endpoint ``wanted`` (a former label counts)."""
        if not provider:
            return False
        llm = self._repo.llm_settings()
        return bool(llm.canonical_provider(provider) == llm.canonical_provider(wanted))

    def _card(self, provider: str, model: str) -> list[ModelPlace]:
        llm = self._repo.llm_settings()
        card = llm.subsection(provider)
        if card is None:
            return []
        endpoint = provider.partition(":")[2] or provider
        places = []
        for kind, (field, mode_field) in _CARD_FIELDS.items():
            if str(getattr(card, field, "") or "") != model:
                continue
            mode = str(getattr(card, mode_field, "") or "")
            places.append(
                ModelPlace(
                    source="card",
                    owner=llm.canonical_provider(provider),
                    key=field,
                    kind=kind,
                    choice=AIChoice(provider, model, mode),
                    label=_CARD.format(endpoint=endpoint, kind=_KIND_WORDS[kind]),
                    after=ModelPlace.TO_NOT_SET,
                )
            )
        return places

    def _defaults(self, provider: str, model: str) -> list[ModelPlace]:
        """Omnia's default per kind, where it is this endpoint and this model."""
        llm = self._repo.llm_settings()
        card = llm.subsection(provider)
        own = {
            kind: str(getattr(card, fields[0], "") or "") if card is not None else ""
            for kind, fields in _CARD_FIELDS.items()
        }
        stt, tts = self._repo.stt_settings(), self._repo.tts_settings()
        embeddings = self._repo.embeddings_settings()
        named = {
            # (section, kind): (its provider, the model it runs: its own, else the card's).
            ("llm", "text"): (llm.provider, own["text"]),
            ("llm", "image"): (llm.provider, own["image"]),
            ("stt", "stt"): (stt.provider, stt.endpoint_model or own["stt"]),
            ("tts", "tts"): (tts.provider, tts.endpoint_model or own["tts"]),
            ("embeddings", "embeddings"): (
                embeddings.provider,
                embeddings.model or own["embeddings"],
            ),
        }
        return [
            ModelPlace(
                source="default",
                owner=section,
                key=kind,
                kind=kind,
                choice=AIChoice(chosen, model),
                label=_DEFAULT.format(kind=_KIND_WORDS[kind]),
                after=ModelPlace.TO_NOT_SET,
            )
            for (section, kind), (chosen, runs) in named.items()
            if runs == model and self._same(chosen, provider)
        ]

    def _presets(self, provider: str, model: str) -> list[ModelPlace]:
        """Every feature's (and Omnia's own consumers') choice naming the model."""
        raw = self._repo.raw_section(AI_PRESETS_SECTION)
        book = AIPresetBook(raw)
        places = []
        for owner in sorted(raw):
            preset = book.preset(owner)
            for kind, choice in preset.choices.items():
                if choice.model != model or not self._same(choice.provider, provider):
                    continue
                places.append(
                    ModelPlace(
                        source="preset",
                        owner=owner,
                        key=kind,
                        kind=kind,
                        choice=choice,
                        label=_PRESET.format(
                            owner=self._name_of(owner),
                            kind=_KIND_WORDS.get(kind)
                            or Text(kind, kind),  # i18n: keep
                        ),
                        after=ModelPlace.TO_DEFAULT,
                    )
                )
        return places

    def _component_places(self, provider: str, model: str) -> list[ModelPlace]:
        places = []
        for component in self._components:
            try:
                own = component.model_places(self._repo)
            except (
                Exception
            ):  # boundary: one component must not hide the others' places
                _logger.exception(
                    "providers: %s could not list its models", component.id
                )
                continue
            places.extend(
                place
                for place in own
                if place.choice.model == model
                and self._same(place.choice.provider, provider)
            )
        return places

    def _name_of(self, owner: str) -> Any:
        """A preset owner's name: its component's, an Omnia consumer's, else its id."""
        for component in self._components:
            if getattr(component, "id", "") == owner and getattr(component, "name", ""):
                return component.name
        consumer = AIConsumer.find(owner)
        return consumer.name if consumer is not None else owner

    # --- falling back -------------------------------------------------------------------------
    def _fall_back(self, place: ModelPlace, components: dict[str, Any]) -> None:
        repo = self._repo
        if place.source == "card":
            field, mode_field = _CARD_FIELDS[place.kind]
            repo.set_provider_fields(
                "llm", place.owner, [(field, "text", ""), (mode_field, "text", "")]
            )
        elif place.source == "default":
            self._default_back(place)
        elif place.source == "preset":
            book = AIPresetBook(repo.raw_section(AI_PRESETS_SECTION))
            repo.update_section(
                AI_PRESETS_SECTION,
                book.with_choice(place.owner, place.kind, AIChoice()),
            )
        elif place.source == "component" and place.owner in components:
            components[place.owner].without_model(repo, place)

    def _default_back(self, place: ModelPlace) -> None:
        """Omnia's default for the place's kind names no model of this endpoint any more.

        Text and image run the card's own model, which the card's place clears; speech
        recognition, sound and sentence embedding keep a model of their own beside the choice.
        """
        repo = self._repo
        provider = place.choice.provider
        if place.kind == "stt":
            repo.set_active_stt(provider, model="", mode="")
        elif place.kind == "tts":
            # The voice is not said (None): the endpoint's voice still goes with its model,
            # while an Auto-detect voice, which no model owns, stays.
            repo.set_active_tts(provider, model="", mode="", voice=None)
        elif place.kind == "embeddings":
            repo.update_section("embeddings", {"model": "", "mode": ""})
