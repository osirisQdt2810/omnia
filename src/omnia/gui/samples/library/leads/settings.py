"""The settings of other features a sample feature leans on: :class:`SettingLeads`.

Read as those features read them on each card (card > note type > feature), so the row and the
review cannot disagree. A value several cards share is one line; cards that differ have a line
each. No ``aqt`` import: the collection is read through ``CardFronts``.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from typing import TYPE_CHECKING, Any, NamedTuple, Optional

from omnia.core.components.config.note_types import NoteTypeSettings
from omnia.core.components.config.schema import schema_from_model
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, tr
from omnia.gui.samples.library.leads.row import Lead, LeadTarget, LeadValue
from omnia.gui.samples.library.leads.values import ValueWords
from omnia.gui.shell.settings.categories import FeatureStyle, feature_style
from omnia.gui.shell.settings.page.entries import AI_SETTINGS, SettingsPane
from omnia.plugins.samples.sample.elsewhere import DEFAULT_MODELS, SettingElsewhere

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.core.components.config.repository import ConfigRepository
    from omnia.core.plugin import Component
    from omnia.gui.shell.settings.form.choices.model import ModelChoices
    from omnia.plugins.samples.sample import SampleFeature

logger = get_logger("sample_library")

OFF = Text("off", "tắt")
OFF_HERE = Text("off on this note type", "tắt trên note type này")
AI_NAME = Text("AI settings", "Cài đặt AI")
NOT_SET_UP = Text("Not set up", "Chưa thiết lập")
#: The AI settings, where Omnia's default models are picked.
AI_PANE = SettingsPane("AI", AI_SETTINGS, embedded=True)


class CardFronts(NamedTuple):
    """One note type as the rows need it: its id, and each card's front by its name."""

    note_type_id: Optional[int] = None
    fronts: Mapping[str, str] = {}


class SettingLeads:
    """Builds the rows of one sample feature on one note type.

    Args:
        repo: The config repository.
        registry: The hosted components, by id.
        fronts: Reads a note type's cards.
        models: Omnia's default models.
    """

    def __init__(
        self,
        repo: ConfigRepository,
        registry: Mapping[str, type[Component]],
        fronts: Callable[[str], CardFronts],
        models: Optional[ModelChoices] = None,
    ) -> None:
        self._repo = repo
        self._registry = registry
        self._fronts = fronts
        self._models = models
        self._words: dict[str, ValueWords] = {}

    def rows(
        self,
        feature: type[SampleFeature],
        note_type: str,
        unused: Iterable[str] = (),
    ) -> list[Mapping[str, Any]]:
        """The rows of ``feature`` on ``note_type``, in the order it declares them.

        Args:
            feature: The sample feature.
            note_type: The note type's name, as installed.
            unused: The settings (an owner's id, a dot, its key) that do not matter on its cards.
        """
        hidden = set(unused)
        wanted = [each for each in feature.elsewhere if each.id not in hidden]
        if not wanted:
            return []
        cards = self._fronts(note_type)
        names = [n for n, front in cards.fronts.items() if feature.card_mark in front]
        leads = (self._lead(each, cards.note_type_id, names) for each in wanted)
        return [lead.payload() for lead in leads if lead is not None]

    def _lead(
        self, each: SettingElsewhere, note_type_id: Optional[int], cards: list[str]
    ) -> Optional[Lead]:
        if each.owner == DEFAULT_MODELS:
            return self._model(each)
        owner = self._registry.get(each.owner)
        words = self._words_of(each.owner)
        field = words.field(each.key) if words is not None else None
        model = owner.config_model if owner is not None else None
        if owner is None or model is None or words is None or field is None:
            logger.warning("sample_library: no setting %s to lead to", each.id)
            return None
        settings: NoteTypeSettings[Any] = NoteTypeSettings(
            model,
            self._repo.raw_section(each.owner),
            plugin_id=each.owner,
        )
        where = cards if each.by_card and cards else [""]
        found: dict[str, list[str]] = {}
        for card in where:
            now = settings.for_note_type(note_type_id, card)
            if words.acts(each.key, now.dict()):
                said = words.text(each.key, getattr(now, each.key))
                found.setdefault(said, []).append(card)
        if not found:
            return None  # its own switch is off: there is nothing it does here
        first = next(iter(found.values()))[0]
        return Lead(
            name=field.label,
            line=each.here,
            owner=owner.name,
            look=feature_style(each.owner, getattr(owner, "group", "")),
            values=tuple(
                LeadValue(said, _named(held, where)) for said, held in found.items()
            ),
            note=self._state(each.owner, settings, note_type_id, where),
            target=LeadTarget(
                pane=each.owner,
                key=words.row_of(each.key),
                note_type=str(note_type_id) if note_type_id is not None else "",
                card=first,
            ),
        )

    def _state(
        self,
        owner: str,
        settings: NoteTypeSettings[Any],
        note_type_id: Optional[int],
        cards: list[str],
    ) -> str:
        """What keeps the owner from acting here now, or ``""``."""
        if not self._repo.is_enabled(owner):
            return OFF
        if not any(settings.enabled_for(note_type_id, card) for card in cards):
            return OFF_HERE
        return ""

    def _model(self, each: SettingElsewhere) -> Lead:
        default = self._models.defaults.get(each.key, {}) if self._models else {}
        model = str(default.get("model") or "")
        return Lead(
            name=each.name,
            line=each.here,
            owner=AI_NAME,
            look=FeatureStyle(icon=AI_SETTINGS.icon, hue=AI_SETTINGS.hue),
            values=(LeadValue(model or tr(NOT_SET_UP)),),
            target=LeadTarget(pane=AI_PANE.id),
        )

    def _words_of(self, owner: str) -> Optional[ValueWords]:
        cls = self._registry.get(owner)
        if cls is None or cls.config_model is None:
            return None
        if owner not in self._words:
            self._words[owner] = ValueWords(schema_from_model(cls.config_model))
        return self._words[owner]


def _named(held: list[str], every: list[str]) -> str:
    """The cards a value holds for, in few words; ``""``: all of them."""
    if len(held) == len(every):
        return ""
    return held[0] if len(held) == 1 else f"{held[0]} +{len(held) - 1}"
