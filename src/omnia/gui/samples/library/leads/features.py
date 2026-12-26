"""The features a sample uses, one row each: :class:`FeatureLeads` (pure).

Worked out from what the samples declare, never written by hand: the sample features of its
manifest, those its bundle runs on it, and those the learner added to its note type; then Omnia's
own features its manifest sets up. A row shows whether the feature acts on the note type now, and
leads to the one place its settings are drawn.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.config.note_types import NoteTypeSettings
from omnia.core.language.i18n import Text
from omnia.gui.samples.library.leads.row import Lead, LeadTarget
from omnia.gui.samples.library.leads.settings import OFF, CardFronts
from omnia.gui.shell.settings.categories import feature_style
from omnia.gui.shell.settings.faces import Faces
from omnia.gui.shell.settings.page.entries import (
    SAMPLE_FEATURES_PANE,
    SAMPLE_PANE_PREFIX,
)

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.core.components.config.repository import ConfigRepository
    from omnia.core.plugin import Component
    from omnia.gui.samples.library.places import FeaturePlaces
    from omnia.plugins.samples.library.catalog import Sample
    from omnia.plugins.samples.sample import FeatureDeclarations, SampleFeature

#: The features a manifest sets up under a key of its own rather than in ``settings``.
MEMORY_STAGES = "memory_stage"
SMART_NOTES = "smart_notes"

#: What each of Omnia's own features does for a sample's cards, in the few words a row has room
#: for (its own description is a paragraph on its page).
BRIEFS: Mapping[str, Text] = {
    "voice_answer": Text("You say your answers.", "Bạn nói câu trả lời."),
    "auto_flip": Text("The cards go on by themselves.", "Thẻ tự chuyển tiếp."),
    "answer_grading": Text(
        "Your answers choose the button.", "Câu trả lời quyết định nút chấm."
    ),
    "audio_speed": Text("How fast the audio plays.", "Âm thanh phát nhanh hay chậm."),
    MEMORY_STAGES: Text(
        "How a card asks as you remember it better.",
        "Cách thẻ hỏi khi bạn nhớ tốt dần.",
    ),
    SMART_NOTES: Text(
        "Fills the notes' text, pictures and audio.",
        "Tạo chữ, hình và âm thanh cho note.",
    ),
}


class FeatureLeads:
    """Builds the rows of one sample's page.

    Args:
        repo: The config repository.
        registry: The hosted components, by id.
        fronts: Reads a note type's cards.
        places: Whose page each sample feature is drawn on.
    """

    def __init__(
        self,
        repo: ConfigRepository,
        registry: Mapping[str, type[Component]],
        fronts: Callable[[str], CardFronts],
        places: FeaturePlaces,
    ) -> None:
        self._repo = repo
        self._registry = registry
        self._fronts = fronts
        self._places = places

    def used(
        self,
        page: Sample,
        features: Sequence[type[SampleFeature]],
        note_types: Sequence[str],
        declarations: FeatureDeclarations,
    ) -> list[Mapping[str, Any]]:
        """The rows of the sample features ``page`` uses.

        Args:
            page: The sample whose page it is.
            features: What it uses, in the order it declares them.
            note_types: The installed note types it is about (a bundle's: its members');
                none: it is not installed, and nothing is on or off yet.
            declarations: What is declared and stored now.
        """
        return [
            self._feature(page, feature, note_types, declarations).payload()
            for feature in features
        ]

    def _feature(
        self,
        page: Sample,
        feature: type[SampleFeature],
        note_types: Sequence[str],
        declarations: FeatureDeclarations,
    ) -> Lead:
        rows = declarations.resolver(feature).rows() if note_types else {}
        on = [bool(getattr(rows.get(name), "enabled", False)) for name in note_types]
        home = self._places.home(feature, page)
        return Lead(
            name=feature.name,
            line=feature.brief or feature.description,
            look=Faces.look(feature.id),
            on=any(on) if on else None,
            target=LeadTarget(
                pane=(
                    SAMPLE_FEATURES_PANE.id
                    if home is None
                    else SAMPLE_PANE_PREFIX + home.id
                ),
                tab=feature.id,
                note_type=(
                    note_types[0] if home is not page and len(note_types) == 1 else ""
                ),
            ),
        )

    def set_up(self, page: Sample, note_type: str) -> list[Mapping[str, Any]]:
        """The rows of Omnia's own features ``page``'s manifest sets up on its note type,
        ``note_type`` as installed (``""``: not installed)."""
        manifest = page.manifest
        ids = list(manifest.settings.by_section)
        if not manifest.memory_stage.is_empty:
            ids.append(MEMORY_STAGES)
        if manifest.smart_notes_file:
            ids.append(SMART_NOTES)
        cards = self._fronts(note_type) if note_type else CardFronts()
        rows = []
        for owner in dict.fromkeys(ids):
            component = self._registry.get(owner)
            if component is not None:
                rows.append(self._component(owner, component, cards).payload())
        return rows

    def _component(
        self, owner: str, component: type[Component], cards: CardFronts
    ) -> Lead:
        kept_apart = bool(getattr(component, "own_note_type_page", False))
        scoped = component.config_model is not None and bool(
            NoteTypeSettings.overridable_keys(component.config_model)
        )
        opens = scoped and not kept_apart and cards.note_type_id is not None
        running = self._repo.is_enabled(owner)
        on: Optional[bool] = None
        if cards.note_type_id is not None:
            on = running and (not scoped or self._acts(owner, component, cards))
        return Lead(
            name=component.name,
            line=BRIEFS.get(owner, component.description),
            look=feature_style(owner, getattr(component, "group", "")),
            on=on,
            note="" if running or on is None else OFF,
            target=LeadTarget(
                pane=owner, note_type=str(cards.note_type_id) if opens else ""
            ),
        )

    def _acts(self, owner: str, component: type[Component], cards: CardFronts) -> bool:
        """Whether it runs on any card of the note type."""
        assert component.config_model is not None
        settings: NoteTypeSettings[Any] = NoteTypeSettings(
            component.config_model, self._repo.raw_section(owner), plugin_id=owner
        )
        names = list(cards.fronts) or [""]
        return any(settings.enabled_for(cards.note_type_id, name) for name in names)
