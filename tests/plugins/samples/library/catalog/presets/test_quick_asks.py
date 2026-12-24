"""The manifest's ``quick_asks``: read whole, and naming only what the note type has."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.library.catalog import ManifestError, SampleCatalog
from omnia.plugins.samples.library.catalog.presets import SampleQuickAsks
from tests.plugins.samples.library.library_fakes import write_sample

_ASK = {"id": "quiz", "name": {"en": "Quiz me", "vi": "Đố tôi"}, "text": "{{Word}}?"}


class TestReading:
    def test_one_has_both_names_and_the_cards_it_is_for(self):
        [ask] = SampleQuickAsks.from_value([{**_ASK, "cards": ["Recall"]}])

        assert (str(ask.name), ask.name.vi) == ("Quiz me", "Đố tôi")
        assert [scope.card for scope in ask.where] == ["Recall"]
        assert ask.remember
        assert not SampleQuickAsks.from_value([{**_ASK, "remember": False}])[0].remember
        assert SampleQuickAsks.from_value(None) == ()

    @pytest.mark.parametrize(
        "value",
        [
            {},
            ["x"],
            [_ASK, _ASK],
            [{**_ASK, "id": "Quiz me"}],
            [{**_ASK, "name": "Quiz me"}],
            [{**_ASK, "name": {"en": "Quiz me", "vi": ""}}],
            [{**_ASK, "text": " "}],
            [{**_ASK, "text": "x" * 5000}],
            [{**_ASK, "cards": "Recall"}],
            [{**_ASK, "remember": "no"}],
        ],
    )
    def test_anything_else_is_refused(self, value):
        with pytest.raises(ManifestError):
            SampleQuickAsks.from_value(value)


class TestTheNamesItUses:
    @pytest.mark.parametrize(
        "change", [{"text": "{{Synonyms}}?"}, {"cards": ["Nowhere"]}]
    )
    def test_a_sample_naming_what_its_note_type_lacks_is_not_offered(
        self, tmp_path, change
    ):
        write_sample(tmp_path, manifest={"quick_asks": [{**_ASK, **change}]})

        assert SampleCatalog(tmp_path).samples() == []

    def test_the_selection_is_no_field(self, tmp_path):
        ask = {**_ASK, "text": "Explain {{Selection}} and {{Word}}."}
        write_sample(tmp_path, manifest={"quick_asks": [ask]})

        assert len(SampleCatalog(tmp_path).samples()) == 1
