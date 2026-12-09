"""What the Clippers page draws, as one JSON-ready payload (:class:`ClippersPayload`).

Built from what is stored and what runs — the clippers Smart Notes' registry names, each
clipper's lookup profile, Smart Notes' clipper settings, which features are on, and the
connection service — so the page draws itself from one object, at first paint and whenever it
is shown again. Words are resolved here, in Omnia's current language.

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


class ClippersPayload:
    """The page's payload: the service, each clipper, and what each can use.

    Args:
        integrations: The clippers, in the order the page lists them.
        lookup: Word Lookup's settings: each clipper's lookup profile.
        smart_notes: Smart Notes' settings (its clipper toggles), whether it runs or not.
        running: Whether each feature a clipper reaches runs, by component id.
        counts: How many notes each clipper has added, by clipper key.
        service: The connection service (``ConnectionService.state``).
    """

    def __init__(
        self,
        *,
        integrations: Sequence[Integration],
        lookup: WordLookupSettings,
        smart_notes: Any,
        running: Mapping[str, bool],
        counts: Mapping[str, int],
        service: Mapping[str, Any],
    ) -> None:
        self._integrations = tuple(integrations)
        self._lookup = lookup
        self._smart_notes = smart_notes
        self._running = running
        self._counts = counts
        self._service = service

    def build(self) -> dict[str, Any]:
        """``{"service", "clippers", "features", "discard"}`` for the page."""
        return {
            "service": dict(self._service),
            "clippers": [
                self._clipper(integration) for integration in self._integrations
            ],
            "features": {
                SMART_NOTES: bool(self._running.get(SMART_NOTES)),
                PHRASE_CHECK: bool(self._running.get(PHRASE_CHECK)),
                # Smart Notes' own switch for the lookup panel's regenerate buttons.
                "regenerate": bool(self._smart_notes.regenerate_from_clippers),
            },
            "discard": bool(self._smart_notes.discard_unfilled_clips),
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
