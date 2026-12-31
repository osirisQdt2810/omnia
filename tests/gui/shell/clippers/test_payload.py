"""What the Clippers page draws: each clipper, its switches, its lookup, and what runs."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.gui.shell.clippers.payload import ClippersPayload
from omnia.plugins.general.word_lookup.config import (
    DESKTOP_CLIPPER,
    WEB_CLIPPER,
    LookupProfile,
    WordLookupSettings,
)
from omnia.plugins.intelligence.smart_notes.clippers.integrations import INTEGRATIONS
from omnia.plugins.intelligence.smart_notes.config import SmartNotesSettings

_SWITCHES = {
    WEB_CLIPPER: {
        "switches": {
            "lookup": True,
            "add_note": False,
            "regenerate": False,
            "fix_phrase": True,
            "translate": True,
        },
        "save": {"deck": "Web::Fixes", "note_type": "Omnia Phrase Check"},
    }
}


def _payload(
    *,
    lookup: WordLookupSettings | None = None,
    smart_notes: SmartNotesSettings | None = None,
    running: dict[str, bool] | None = None,
) -> dict:
    return ClippersPayload(
        integrations=INTEGRATIONS,
        lookup=lookup or WordLookupSettings(),
        switches=_SWITCHES,
        smart_notes=smart_notes or SmartNotesSettings(),
        running=running or {},
        counts={WEB_CLIPPER: 3},
        service={"port": 8766, "state": "running"},
        names={"decks": ["words", "Default"], "note_types": ["Basic"]},
    ).build()


class TestTheClippers:
    def test_every_registered_clipper_has_a_card_in_order(self):
        clippers = _payload()["clippers"]

        assert [c["key"] for c in clippers] == [i.key for i in INTEGRATIONS]
        assert {c["kind"] for c in clippers} == {"web", "desktop"}

    def test_a_clippers_toggle_and_count_are_its_own(self):
        settings = SmartNotesSettings(
            auto_generate_integrations={DESKTOP_CLIPPER: True}
        )

        clippers = {c["key"]: c for c in _payload(smart_notes=settings)["clippers"]}

        assert clippers[DESKTOP_CLIPPER]["autogen"] is True
        assert clippers[WEB_CLIPPER]["autogen"] is False
        assert clippers[WEB_CLIPPER]["count"] == 3
        assert clippers[DESKTOP_CLIPPER]["count"] == 0

    def test_the_lookup_line_is_each_clippers_own_profile(self):
        lookup = WordLookupSettings(
            clients={
                WEB_CLIPPER: LookupProfile(note_types=["Basic"], max_results=2),
                DESKTOP_CLIPPER: LookupProfile(note_types=["A", "B"], max_fields=4),
            }
        )

        clippers = {c["key"]: c for c in _payload(lookup=lookup)["clippers"]}

        assert clippers[WEB_CLIPPER]["lookup"].startswith("Searches 1 note type ·")
        assert "up to 2 notes" in clippers[WEB_CLIPPER]["lookup"]
        assert clippers[DESKTOP_CLIPPER]["lookup"].startswith("Searches 2 note types")
        assert "4 fields each" in clippers[DESKTOP_CLIPPER]["lookup"]

    def test_a_clippers_switches_and_save_target_are_its_own(self):
        clippers = {c["key"]: c for c in _payload()["clippers"]}

        assert clippers[WEB_CLIPPER]["switches"]["add_note"] is False
        assert clippers[WEB_CLIPPER]["save"]["deck"] == "Web::Fixes"
        assert "switches" not in clippers[DESKTOP_CLIPPER]

    def test_the_save_boxes_offer_the_names_in_order(self):
        payload = _payload()

        assert payload["decks"] == ["Default", "words"]
        assert payload["note_types"] == ["Basic"]

    def test_no_note_type_searches_the_whole_collection(self):
        line = ClippersPayload.lookup_summary(LookupProfile())

        assert line.startswith("Searches the whole collection")


class TestWhatEachCanUse:
    def test_features_follow_what_runs_and_smart_notes_settings(self):
        settings = SmartNotesSettings(
            regenerate_from_clippers=False, discard_unfilled_clips=False
        )

        payload = _payload(
            smart_notes=settings,
            running={"smart_notes": True, "phrase_check": False, "translate": True},
        )

        assert payload["running"] == {
            "smart_notes": True,
            "phrase_check": False,
            "translate": True,
            "smart_notes_regenerate": False,
        }
        assert payload["discard"] is False
        assert payload["service"] == {"port": 8766, "state": "running"}


class TestItsLanguage:
    def test_its_words_are_vietnamese_in_vietnamese(self):
        i18n.set_language("vi")

        payload = _payload()

        web = next(c for c in payload["clippers"] if c["key"] == WEB_CLIPPER)
        assert web["about"] == "Tiện ích Chrome, cho mọi trang web."
        assert web["lookup"].startswith("Tìm trong cả bộ sưu tập")
        assert web["autogen_label"].startswith("Tự tạo nội dung")
