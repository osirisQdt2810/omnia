"""Each clipper's feature switches and where it saves a fixed phrase (:class:`ClipperSwitches`).

The switches are Word Lookup's (its ``features``, one entry per clipper: the clippers read them
through ``GET /features``), and so is each clipper's save target. The save target falls back
to Phrase Check's own two settings, which is what they were before each clipper had its own:
an empty value on the clipper means "where Phrase Check saves", so the values saved there
became both clippers' first ones without anything being copied. Only the GUI layer may read
both components' settings together; neither imports the other.

Pure: nothing here imports ``aqt``/``anki``.
"""

from __future__ import annotations

from typing import Any

from omnia.plugins.general.word_lookup.config import (
    WordLookupSettings,
    store_features,
)
from omnia.plugins.intelligence.phrase_check.saving import DEFAULT_DECK, NOTE_TYPE_NAME

#: Word Lookup's config section (its component id), where the switches live.
_SECTION = "word_lookup"
#: Phrase Check's (its component id): its save settings are the fallback.
_PHRASE_CHECK = "phrase_check"

#: The switches the page shows, in its order: Look words up, New notes, Regenerate, Fix a phrase,
#: Translate a selection.
SWITCHES = ("lookup", "add_note", "regenerate", "fix_phrase", "translate")
#: What a clipper's save target is called on the page, and the setting each one is.
_SAVE_FIELDS = {"deck": "save_deck", "note_type": "save_note_type"}
#: The longest deck or note type name taken from the page (Anki's own names are far shorter).
_MAX_NAME = 200


class ClipperSwitches:
    """Reads and writes one clipper's switches and save target in Word Lookup's section.

    Args:
        repo: The config repository (``feature_settings``, ``raw_section``,
            ``update_section``).
    """

    def __init__(self, repo: Any) -> None:
        self._repo = repo

    def of(self, client: str) -> dict[str, Any]:
        """``{"switches", "save"}`` for ``client``, as the page draws them.

        ``switches`` is what the clipper is served (Regenerate reads off while one of its two
        needs is off); ``save`` is where a phrase it fixes goes now: its own deck and note type,
        else Phrase Check's, else Phrase Check's defaults.
        """
        features = self._settings().features_for(client)
        return {
            "switches": features.served(),
            "save": {
                "deck": features.save_deck.strip()
                or self._phrase_check("save_deck", DEFAULT_DECK),
                "note_type": features.save_note_type.strip()
                or self._phrase_check("save_note_type", NOTE_TYPE_NAME),
            },
        }

    def set_switch(self, client: str, name: str, on: bool) -> bool:
        """Switch ``name`` on or off for ``client``; whether it was stored.

        Refused: a switch the page does not show, and Regenerate switched on while Look words
        up or New notes is off (the page draws it disabled then; this is the same rule for a
        caller that is not the page). Switching either of those off switches Regenerate off
        with it (:func:`store_features`).
        """
        if name not in SWITCHES:
            return False
        if name == "regenerate" and on:
            features = self._settings().features_for(client)
            if not (features.lookup and features.add_note):
                return False
        self._write(client, {name: bool(on)})
        return True

    def set_save(self, client: str, field: str, value: Any) -> bool:
        """Set where ``client`` saves a fixed phrase: its ``"deck"`` or its ``"note_type"``.

        An empty value hands the choice back to Phrase Check's own setting. A name is created
        on the first save if it does not exist, as Phrase Check's always was.
        """
        key = _SAVE_FIELDS.get(field)
        if key is None or not isinstance(value, str) or len(value) > _MAX_NAME:
            return False
        self._write(client, {key: value.strip()})
        return True

    def _write(self, client: str, changes: dict[str, Any]) -> None:
        raw = self._repo.raw_section(_SECTION)
        self._repo.update_section(_SECTION, store_features(raw, client, changes))

    def _settings(self) -> WordLookupSettings:
        settings = self._repo.feature_settings(_SECTION)
        return (
            settings
            if isinstance(settings, WordLookupSettings)
            else WordLookupSettings()
        )

    def _phrase_check(self, key: str, default: str) -> str:
        """Phrase Check's own save setting ``key`` (its default when it has none)."""
        settings = self._repo.feature_settings(_PHRASE_CHECK)
        return str(getattr(settings, key, "") or "").strip() or default
