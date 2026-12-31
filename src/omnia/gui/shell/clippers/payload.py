"""What the Clippers page draws, as one JSON-ready payload (:class:`ClippersPayload`).

Built from what is stored and what runs — the clippers Smart Notes' registry names, each
clipper's lookup profile, its feature switches and save target, Smart Notes' clipper settings,
which features are on, and the connection service — so the page draws itself from one object,
at first paint and whenever it is shown again. Words are resolved here, in Omnia's current
language.

Pure: nothing here imports ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from omnia.core.language.i18n import Text, t, tr
from omnia.plugins.general.word_lookup.config import LookupProfile, WordLookupSettings
from omnia.plugins.intelligence.smart_notes.clippers.integrations import Integration

#: What each kind of clipper is, under its name.
_KINDS: Mapping[str, Text] = {
    "web": Text(
        "A Chrome extension, for any web page.", "Tiện ích Chrome, cho mọi trang web."
    ),
    "desktop": Text(
        "An app for macOS, Windows and Linux, over any program.",
        "Ứng dụng cho macOS, Windows và Linux, dùng trên mọi chương trình.",
    ),
}

#: The features a clipper's buttons reach, by component id.
SMART_NOTES = "smart_notes"
PHRASE_CHECK = "phrase_check"
TRANSLATE = "translate"


class ClippersPayload:
    """The page's payload: the service, each clipper with its switches, and what runs.

    Args:
        integrations: The clippers, in the order the page lists them.
        lookup: Word Lookup's settings: each clipper's lookup profile.
        switches: Each clipper's switches and save target, by clipper key
            (``ClipperSwitches.of``).
        smart_notes: Smart Notes' settings (its clipper toggles), whether it runs or not.
        running: Whether each feature a clipper reaches runs, by component id.
        counts: How many notes each clipper has added, by clipper key.
        service: The connection service (``ConnectionService.state``).
        names: The collection's deck names and note type names, offered by the save target's
            boxes (``{"decks", "note_types"}``).
    """

    def __init__(
        self,
        *,
        integrations: Sequence[Integration],
        lookup: WordLookupSettings,
        switches: Mapping[str, Mapping[str, Any]],
        smart_notes: Any,
        running: Mapping[str, bool],
        counts: Mapping[str, int],
        service: Mapping[str, Any],
        names: Mapping[str, Sequence[str]],
    ) -> None:
        self._integrations = tuple(integrations)
        self._lookup = lookup
        self._switches = switches
        self._smart_notes = smart_notes
        self._running = running
        self._counts = counts
        self._service = service
        self._names = names

    def build(self) -> dict[str, Any]:
        """``{"service", "clippers", "running", "discard", "decks", "note_types"}``."""
        return {
            "service": dict(self._service),
            "clippers": [
                self._clipper(integration) for integration in self._integrations
            ],
            "running": {
                SMART_NOTES: bool(self._running.get(SMART_NOTES)),
                PHRASE_CHECK: bool(self._running.get(PHRASE_CHECK)),
                TRANSLATE: bool(self._running.get(TRANSLATE)),
                # Smart Notes' own switch for every clipper's regenerate buttons.
                "smart_notes_regenerate": bool(
                    self._smart_notes.regenerate_from_clippers
                ),
            },
            "discard": bool(self._smart_notes.discard_unfilled_clips),
            "decks": sorted(self._names.get("decks", ()), key=str.casefold),
            "note_types": sorted(self._names.get("note_types", ()), key=str.casefold),
        }

    def _clipper(self, integration: Integration) -> dict[str, Any]:
        kind = _KINDS.get(integration.install_kind)
        return {
            "key": integration.key,
            "name": integration.name,
            "kind": integration.install_kind,
            "about": tr(kind) if kind is not None else "",
            "autogen_label": tr(integration.description),
            "autogen": self._smart_notes.integration_autogen_enabled(integration.key),
            "count": int(self._counts.get(integration.key, 0)),
            "lookup": self.lookup_summary(self._lookup.profile_for(integration.key)),
            **self._switches.get(integration.key, {}),
        }

    @staticmethod
    def lookup_summary(profile: LookupProfile) -> str:
        """What one clipper's lookup searches and shows, in one line."""
        count = len(profile.note_types)
        if count == 0:
            where = t("Searches the whole collection", "Tìm trong cả bộ sưu tập")
        elif count == 1:
            where = t("Searches 1 note type", "Tìm trong 1 note type")
        else:
            where = t(
                "Searches {count} note types",
                "Tìm trong {count} note type",
                count=count,
            )
        return t(
            "{where} · up to {results} notes, {fields} fields each",
            "{where} · tối đa {results} note, mỗi note {fields} field",
            where=where,
            results=profile.max_results,
            fields=profile.max_fields,
        )
