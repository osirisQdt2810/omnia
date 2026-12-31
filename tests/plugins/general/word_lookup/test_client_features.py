"""Tests for each clipper's feature switches and save target (``ClipperFeatures``).

What a clipper is served (``GET /features``), how a change is stored, and where a phrase it fixes
is saved: its own deck and note type, handed to Phrase Check by name.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from omnia.core.components import services
from omnia.plugins.general.word_lookup import WordLookupFacility
from omnia.plugins.general.word_lookup.config import (
    DESKTOP_CLIPPER,
    WEB_CLIPPER,
    ClipperFeatures,
    WordLookupSettings,
    store_features,
)

_ALL_ON = {
    "lookup": True,
    "add_note": True,
    "regenerate": True,
    "fix_phrase": True,
    "translate": True,
}


class TestWhatAClipperIsServed:
    def test_every_button_for_a_clipper_never_set(self):
        settings = WordLookupSettings()

        assert settings.features_for(WEB_CLIPPER).served() == _ALL_ON
        assert settings.features_for("").served() == _ALL_ON
        assert settings.features_for("phone_clipper").served() == _ALL_ON

    def test_each_clipper_its_own(self):
        settings = WordLookupSettings.parse_obj(
            {"features": {WEB_CLIPPER: {"fix_phrase": False}}}
        )

        assert settings.features_for(WEB_CLIPPER).served()["fix_phrase"] is False
        assert settings.features_for(DESKTOP_CLIPPER).served() == _ALL_ON

    @pytest.mark.parametrize("off", ["lookup", "add_note"])
    def test_regenerate_is_never_served_without_both_needs(self, off):
        """A stored Regenerate left on beside one of them off (a hand edit) shows nothing."""
        served = ClipperFeatures.parse_obj({off: False, "regenerate": True}).served()

        assert served["regenerate"] is False

    def test_a_key_from_a_newer_build_is_kept(self):
        raw = {"features": {WEB_CLIPPER: {"lookup": True, "later": "x"}}}

        assert (
            "later" in WordLookupSettings.parse_obj(raw).dict()["features"][WEB_CLIPPER]
        )


class TestStoringAChange:
    def test_it_merges_onto_what_is_stored(self):
        raw = {
            "port": 9000,
            "features": {
                DESKTOP_CLIPPER: {"lookup": False},
                WEB_CLIPPER: {"save_deck": "Web", "later": 1},
            },
        }

        update = store_features(raw, WEB_CLIPPER, {"fix_phrase": False})

        assert update == {
            "features": {
                DESKTOP_CLIPPER: {"lookup": False},
                WEB_CLIPPER: {"save_deck": "Web", "later": 1, "fix_phrase": False},
            }
        }

    @pytest.mark.parametrize("off", ["lookup", "add_note"])
    def test_switching_a_need_off_switches_regenerate_off(self, off):
        update = store_features({}, WEB_CLIPPER, {off: False})

        assert update["features"][WEB_CLIPPER] == {off: False, "regenerate": False}

    def test_switching_one_on_leaves_regenerate_alone(self):
        raw = {"features": {WEB_CLIPPER: {"lookup": False, "regenerate": False}}}

        update = store_features(raw, WEB_CLIPPER, {"lookup": True})

        assert update["features"][WEB_CLIPPER] == {"lookup": True, "regenerate": False}


def _facility(section: dict[str, Any]) -> WordLookupFacility:
    facility = WordLookupFacility()
    config = SimpleNamespace(
        feature_settings=lambda _id: WordLookupSettings.parse_obj(section)
    )
    facility._ctx = SimpleNamespace(config=config, settings=None)  # type: ignore[assignment]
    return facility


class TestTheFacility:
    @pytest.fixture
    def translate_on(self):
        services.provide("translate.translate", lambda text, target, refresh: {})
        yield
        services.revoke("translate.translate")

    def test_the_translate_button_needs_the_feature_on(self, translate_on):
        facility = _facility({"features": {DESKTOP_CLIPPER: {"translate": False}}})

        assert facility.features(WEB_CLIPPER)["translate"] is True
        assert facility.features(DESKTOP_CLIPPER)["translate"] is False
        services.revoke("translate.translate")
        assert facility.features(WEB_CLIPPER) == {**_ALL_ON, "translate": False}

    def test_it_serves_a_clippers_switches(self, translate_on):
        facility = _facility({"features": {DESKTOP_CLIPPER: {"lookup": False}}})

        assert facility.features(DESKTOP_CLIPPER) == {
            **_ALL_ON,
            "lookup": False,
            "regenerate": False,
        }
        assert facility.features(WEB_CLIPPER) == _ALL_ON

    def test_a_save_goes_where_that_clipper_saves(self, monkeypatch):
        seen: list[dict[str, Any]] = []

        def save(text, mode, col, on_main, *, deck="", note_type=""):
            seen.append({"deck": deck, "note_type": note_type})
            return {"summary": "ok"}

        monkeypatch.setattr(
            services,
            "lookup",
            lambda name: save if name == "phrase_check.save" else None,
        )
        facility = _facility(
            {
                "features": {
                    DESKTOP_CLIPPER: {
                        "save_deck": " Reading::Fixes ",
                        "save_note_type": "Fx",
                    }
                }
            }
        )

        facility.save_phrase("I have went.", "written", DESKTOP_CLIPPER)
        facility.save_phrase("I have went.", "written", WEB_CLIPPER)
        facility.save_phrase("I have went.", "written")

        assert seen == [
            {"deck": "Reading::Fixes", "note_type": "Fx"},
            # Empty: Phrase Check's own settings decide, as they did before.
            {"deck": "", "note_type": ""},
            {"deck": "", "note_type": ""},
        ]
