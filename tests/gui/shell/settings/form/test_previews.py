"""Each feature's live preview: the table, its files, and the ``preview`` op's answer."""

from __future__ import annotations

import re

import pytest

import omnia.plugins  # noqa: F401  (runs every @register so the registry is populated)
from omnia.core.plugin import FeaturePlugin
from omnia.core.registry import COMPONENT_REGISTRY
from omnia.gui.shell.settings.form.previews import Previews


class TestTheTable:
    def test_every_listed_feature_is_a_registered_plugin(self):
        assert set(Previews.PACKAGES) <= set(COMPONENT_REGISTRY)

    @pytest.mark.parametrize("name", ["preview.css", "preview.js"])
    def test_every_listed_preview_ships_its_files(self, name):
        for path in Previews.files(name):
            assert path.is_file(), path

    def test_each_script_registers_the_feature_it_is_listed_for(self):
        listed = zip(Previews.PACKAGES, Previews.files("preview.js"), strict=True)
        for plugin_id, path in listed:
            script = path.read_text(encoding="utf-8")

            assert re.findall(r'registerPreview\("([a-z_]+)"', script) == [plugin_id]

    def test_the_four_features_of_the_design_have_one(self):
        assert {
            "auto_flip",
            "grading_status",
            "display_interval",
            "overdue_guard",
        } <= set(Previews.PACKAGES)

    def test_the_assets_are_every_listed_file_in_order(self):
        css = Previews.css()

        for path in Previews.files("preview.css"):
            assert path.read_text(encoding="utf-8") in css


class _Answering(FeaturePlugin):
    id = "answering"

    def settings_preview(self, values, example) -> dict:
        return {"values": dict(values), "example": dict(example)}


class _Refusing(FeaturePlugin):
    id = "refusing"

    def settings_preview(self, values, example) -> dict:
        raise ValueError("not a ratio")


class _Odd(FeaturePlugin):
    id = "odd"

    def settings_preview(self, values, example):
        return ["not", "a", "dict"]


class TestTheOp:
    def test_it_hands_the_values_and_the_example_to_the_plugin(self):
        answer = Previews.answer(
            _Answering(), {"values": {"ratio": 1.0}, "example": {"late": 9}}
        )

        assert answer == {"values": {"ratio": 1.0}, "example": {"late": 9}}

    def test_a_payload_of_the_wrong_shape_is_read_as_nothing(self):
        answer = Previews.answer(_Answering(), {"values": "x", "example": [1]})

        assert answer == {"values": {}, "example": {}}

    def test_values_the_plugin_refuses_are_answered_with_nothing(self):
        assert Previews.answer(_Refusing(), {"values": {}}) == {}

    def test_an_answer_that_is_not_a_dict_is_nothing(self):
        assert Previews.answer(_Odd(), {}) == {}

    def test_a_plugin_without_a_preview_answers_nothing(self):
        assert Previews.answer(FeaturePlugin(), {"values": {}}) == {}


class TestThePageCarriesThem:
    def test_the_settings_page_inlines_every_preview_inside_its_script(self):
        from omnia.gui.shell.settings.document import build_settings_html

        page = build_settings_html([], dark=False)
        script = page.split("<script>", 1)[1]

        for plugin_id in Previews.PACKAGES:
            assert f'registerPreview("{plugin_id}"' in script
        # Before the pieces that open a pane and attach its preview, after the form's helpers.
        assert (
            script.index("function registerPreview(")
            < script.index('registerPreview("auto_flip"')
            < script.index("function goTo(")
        )
        assert ".omnia-af {" in page.split("<style>", 1)[1].split("</style>", 1)[0]
