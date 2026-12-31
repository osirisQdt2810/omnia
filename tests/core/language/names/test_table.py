"""Tests for the languages Omnia offers by name."""

from __future__ import annotations

import pytest

from omnia.core.language.names import LANGUAGE_NAMES


class TestTheTable:
    def test_the_languages_a_clipper_may_name(self):
        assert LANGUAGE_NAMES.choices == (
            "English",
            "Vietnamese",
            "Chinese",
            "Japanese",
            "Korean",
            "French",
            "German",
            "Spanish",
            "Portuguese",
            "Italian",
            "Russian",
            "Thai",
            "Indonesian",
        )

    def test_each_has_a_label_in_both_languages_and_a_code(self):
        for name in LANGUAGE_NAMES.choices:
            assert LANGUAGE_NAMES.labels[name] == name
            assert LANGUAGE_NAMES.labels[name].vi.startswith("Tiếng ")
            assert len(LANGUAGE_NAMES.code_of(name)) == 2


class TestAValueAsAName:
    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            ("vi", "Vietnamese"),
            ("en", "English"),
            ("VI", "Vietnamese"),
            ("vi-VN", "Vietnamese"),
            ("Vietnamese", "Vietnamese"),
        ],
    )
    def test_a_code_becomes_a_name_a_model_understands(self, value, expected):
        assert LANGUAGE_NAMES.name_of(value) == expected

    def test_nothing_chosen_means_the_fallback(self):
        # English is the one answer always readable by someone who chose to study in it.
        assert LANGUAGE_NAMES.name_of(None) == "English"
        assert LANGUAGE_NAMES.name_of("") == "English"
        assert LANGUAGE_NAMES.name_of(" ", "Vietnamese") == "Vietnamese"

    def test_an_unrecognised_name_is_passed_through(self):
        # A model understands "Bahasa Indonesia" perfectly well; a table of every code is one
        # nobody maintains.
        assert LANGUAGE_NAMES.name_of("Bahasa Indonesia") == "Bahasa Indonesia"
        assert LANGUAGE_NAMES.code_of("Bahasa Indonesia") == ""
