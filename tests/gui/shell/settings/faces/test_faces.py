"""The drawings at the head of a sample's and a sample feature's page."""

from __future__ import annotations

import re
from pathlib import Path
from xml.etree import ElementTree

import pytest

import omnia.plugins  # noqa: F401  (runs every @register)
from omnia.core.components.config.schema import schema_from_model
from omnia.core.registry import get_registered
from omnia.gui.shell.settings import faces
from omnia.gui.shell.settings.faces import Faces
from omnia.plugins.samples.library.catalog import SampleCatalog
from omnia.plugins.samples.sample import registered_sample_features
from tests.conftest import REPO_ROOT

_TOKENS = (REPO_ROOT / "src/omnia/gui/shell/kit/web/tokens.css").read_text("utf-8")
_SAMPLES = SampleCatalog(REPO_ROOT / "docs" / "samples").samples(include_hidden=True)
#: The features with a face, by id: each file beside the module.
_FEATURES = sorted(path.stem for path in Path(faces.__file__).parent.glob("*.svg"))
_DRAWN = {
    **{sample.id: Faces.sample(sample) for sample in _SAMPLES},
    **{name: Faces.feature(name) for name in _FEATURES},
}


def _settings(feature: str) -> dict:
    """Every setting on ``feature``'s page, by key: its own and a note type's entry."""
    known = {**get_registered(), **registered_sample_features()}[feature]
    models = [known.config_model, getattr(known, "note_type_model", None)]
    return {
        field.key: field
        for model in models
        if model is not None
        for field in schema_from_model(model)
    }


class TestTheFaces:
    @pytest.mark.parametrize("name", list(_DRAWN))
    def test_each_is_a_small_safe_drawing_in_the_pages_tokens(self, name):
        drawing = _DRAWN[name]
        root = ElementTree.fromstring(drawing)

        assert root.get("viewBox") == "0 0 200 76"
        assert len(drawing) < 2_300
        assert not re.search(r"<script|<style|\son\w+=|href=|<animate", drawing)
        for token in set(re.findall(r"var\((--[a-z-]+)\)", drawing)):
            assert f"{token}:" in _TOKENS, token

    def test_no_two_pages_have_the_same_drawing_or_samples_the_same_hue(self):
        hues = [Faces.sample_hue(sample) for sample in _SAMPLES]

        assert len(set(_DRAWN.values())) == len(_DRAWN)
        assert len(set(hues)) == len(hues)
        assert all(f'[data-hue="{hue}"]' in _TOKENS for hue in hues)

    @pytest.mark.parametrize("feature", _FEATURES)
    def test_what_follows_a_setting_names_one_of_its_page(self, feature):
        settings, drawing = _settings(feature), _DRAWN[feature]

        for asked in re.findall(r'data-when="([^"]+)"', drawing):
            key, value = asked.split("=")
            assert value in settings[key].choices, asked
        for key in re.findall(r'data-text="([^"]+)"', drawing):
            assert key in settings, key
        for said in re.findall(r'data-bind="([^"]+)"', drawing):
            _attribute, keys, low, high = said.split(":")
            assert set(keys.split("/")) <= set(settings), said
            assert float(low) < float(high)

    @pytest.mark.parametrize("feature", _FEATURES)
    def test_the_file_shows_the_defaults(self, feature):
        """Read by itself, or before its form is drawn, a face says nothing wrong."""
        settings = _settings(feature)
        said = re.findall(
            r"<text[^>]*data-text=\"([^\"]+)\"([^>]*)>([^<]+)<", _DRAWN[feature]
        )
        for key, more, text in said:
            default = settings[key].default
            unit = re.search(r'data-unit="([^"]*)"', more)
            shown = (
                f"{round(default * 100)}%"
                if 'data-as="percent"' in more
                else f"{default:g}" if isinstance(default, float) else str(default)
            )
            assert text == shown + (unit[1] if unit else ""), key

    def test_each_feature_asked_for_has_one(self):
        assert {
            "answer_grading",
            "auto_flip",
            "band_estimate",
            "lesson_walk",
            "memory_stage",
            "step_through",
            "study_path",
            "target_band",
            "teacher_note",
            "thread_view",
            "voice_answer",
        } == set(_FEATURES)

    def test_every_sample_feature_has_an_icon_and_hue_of_its_own(self):
        looks = [Faces.LOOKS[name] for name in registered_sample_features()]

        assert len({look.icon for look in looks}) == len(looks)
        assert len({look.hue for look in looks}) == len(looks)

    def test_a_file_that_is_not_there_is_no_drawing(self):
        assert Faces.feature("no_such_feature") == ""
        assert Path(REPO_ROOT / "docs/samples/ielts/face.svg").exists()
