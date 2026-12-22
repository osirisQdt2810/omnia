"""An item's own sound: ``omnia_tts_<item>.mp3``, one name for all of Omnia (TODO 58)."""

from __future__ import annotations

import unicodedata

import pytest

from omnia.plugins.reviewing.voice_answer.listening.items_aloud import ItemSound
from omnia.plugins.reviewing.voice_answer.listening.items_aloud.item_sound import (
    MAX_NAME_BYTES,
)


class TestTheFileName:
    @pytest.mark.parametrize(
        ("item", "name"),
        [
            ("courageous", "omnia_tts_courageous.mp3"),
            ("Courageous", "omnia_tts_courageous.mp3"),
            ("ice cream", "omnia_tts_ice_cream.mp3"),
            ("  well   known ", "omnia_tts_well_known.mp3"),
            ("well-known", "omnia_tts_well-known.mp3"),
            ("don't", "omnia_tts_don't.mp3"),
            ("Dũng cảm", "omnia_tts_dũng_cảm.mp3"),
            ("café", "omnia_tts_café.mp3"),
            ('a/b\\c:d*e?f"g<h>i|j[k]l^m', "omnia_tts_abcdefghijklm.mp3"),
            ("tab\there", "omnia_tts_tab_here.mp3"),
        ],
    )
    def test_the_item_lowercased_spaces_as_underscores_unsafe_dropped(self, item, name):
        assert ItemSound(item).file_name == name

    def test_decomposed_accents_are_stored_composed_as_anki_stores_them(self):
        decomposed = unicodedata.normalize("NFD", "Dũng cảm")

        assert ItemSound(decomposed).file_name == "omnia_tts_dũng_cảm.mp3"

    def test_nothing_left_has_no_sound(self):
        assert ItemSound("").file_name == ""
        assert ItemSound("[?]").file_name == ""

    def test_a_long_item_is_cut_to_the_length_anki_keeps(self):
        name = ItemSound("ả" * 200).file_name

        assert len(name.encode()) <= MAX_NAME_BYTES
        assert name.startswith("omnia_tts_ả") and name.endswith(".mp3")
