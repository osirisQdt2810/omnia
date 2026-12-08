"""``ModelPins``: the Smart Notes fields that pin a provider's model (pure).

A field's rule may pin its own provider and model (and, for a sound field, its voice) over
Smart Notes' Model choice. When a model is removed from an endpoint (🔑 Keys → 🗑), those pins
are among the places that used it: :meth:`ModelPins.places` lists them for the confirm, and
:meth:`ModelPins.without` gives the settings back with one pin cleared, so the field follows
Smart Notes' own choice (Omnia's default when it has none) instead of a model that is gone.

Pure: no ``aqt``/``anki``; the caller loads and saves the settings (the collection).
"""

from __future__ import annotations

from omnia.core.intelligence.providers.presets import AIChoice, ModelPlace
from omnia.core.language.i18n import Text
from omnia.plugins.intelligence.smart_notes.config import SmartNotesSettings

_LABEL = Text(
    "Smart Notes · {note_type} · {field}", "Smart Notes · {note_type} · {field}"
)
#: Separates a place's note type from its field in its key (neither can hold a newline).
_SEP = "\n"


class ModelPins:
    """The fields of every note type that pin a provider and a model.

    Args:
        settings: Smart Notes' settings, as the collection holds them.
        owner: The id of the component the pins belong to (Smart Notes' registered id): the
            owner of every place listed, which is how its removal is routed back to it.
    """

    def __init__(self, settings: SmartNotesSettings, owner: str) -> None:
        self._settings = settings
        self._owner = owner

    def places(self) -> list[ModelPlace]:
        """One place per field that pins a provider and a model, in the settings' order."""
        found = []
        for note_type in self._settings.note_types:
            for row in note_type.fields:
                if not row.provider or not row.model:
                    continue
                found.append(
                    ModelPlace(
                        source="component",
                        owner=self._owner,
                        key=f"{note_type.note_type}{_SEP}{row.field}",
                        kind=row.type,
                        choice=AIChoice(row.provider, row.model, voice=row.voice),
                        label=_LABEL.format(
                            note_type=note_type.note_type, field=row.field
                        ),
                        after=ModelPlace.TO_DEFAULT,
                    )
                )
        return found

    def without(self, place: ModelPlace) -> SmartNotesSettings:
        """A copy of the settings with ``place``'s pin cleared (provider, model, voice)."""
        note_type_name, _, field_name = place.key.partition(_SEP)
        settings = self._settings.copy(deep=True)
        for note_type in settings.note_types:
            if note_type.note_type != note_type_name:
                continue
            for row in note_type.fields:
                if row.field == field_name:
                    row.provider, row.model, row.voice = "", "", ""
        return settings
