"""Tests for ``ShotListParser``: a shot list either follows the schema or says where it does not.

The point of a strict parser is that a typo in a list fails on the host in a second, not inside
a launched Anki a minute later; each test below is one typo a list author plausibly makes.
"""

from __future__ import annotations

import copy
from typing import Any

import pytest

from scripts.dev.guide_shots.shot_list import (
    BAR,
    FRAME,
    LANGS,
    PAGE,
    THEMES,
    Region,
    ShotListError,
    ShotListParser,
    Surface,
)

_BASE: dict[str, Any] = {
    "guide": "voice-answer",
    "note_types": [
        {
            "name": "Speaking (demo)",
            "fields": ["Front", "Back"],
            "templates": [{"name": "Speak", "front": "{{Front}}", "back": "{{Back}}"}],
        }
    ],
    "notes": [
        {
            "key": "a",
            "note_type": "Speaking (demo)",
            "fields": {"Front": "Q", "Back": "A"},
        }
    ],
    "enable": ["voice_answer"],
    "config": {"voice_answer": {"language": "en"}},
    "shots": [
        {"id": "01-pane", "surface": "settings", "pane": "voice_answer"},
        {
            "id": "02-result",
            "surface": "reviewer",
            "cards": ["a"],
            "steps": [{"do": "speak", "transcript": "hello"}],
        },
    ],
}


def _parse(**changes: Any) -> Any:
    data = copy.deepcopy(_BASE)
    data.update(changes)
    return ShotListParser().parse(data)


def _shot(**fields: Any) -> Any:
    return _parse(shots=[fields]).shots[0]


def _refused(match: str, **changes: Any) -> None:
    with pytest.raises(ShotListError, match=match):
        _parse(**changes)


def _refused_shot(match: str, **fields: Any) -> None:
    with pytest.raises(ShotListError, match=match):
        _shot(**fields)


class TestAValidList:
    def test_every_part_is_read(self):
        shots = _parse()

        assert shots.guide == "voice-answer"
        assert shots.note_types[0].templates[0].back == "{{Back}}"
        assert shots.note("a").fields == {"Front": "Q", "Back": "A"}
        assert shots.enable == ("voice_answer",)
        assert shots.config == {"voice_answer": {"language": "en"}}
        assert [shot.id for shot in shots.shots] == ["01-pane", "02-result"]

    def test_a_shot_defaults_to_every_variant_and_its_surfaces_first_region(self):
        pane, result = _parse().shots

        assert pane.langs == LANGS and pane.themes == THEMES
        assert pane.crop.region is Region.PANE
        assert result.crop.region is Region.REVIEWER
        assert result.steps[0].action == "speak"
        assert result.steps[0].arg("transcript") == "hello"
        assert result.steps[0].arg("words", []) == []

    def test_variants_come_back_in_the_canonical_order(self):
        shot = _shot(
            id="01-a", surface="settings", pane="x", langs=["vi", "en"], themes=["dark"]
        )

        assert shot.langs == ("en", "vi")
        assert shot.themes == ("dark",)

    def test_a_crop_may_be_a_region_name_or_a_selector_box(self):
        named = _shot(id="01-a", surface="reviewer", cards=["a"], crop="bar")
        boxed = _shot(
            id="01-b",
            surface="reviewer",
            cards=["a"],
            crop={"selector": "#x", "in": BAR, "pad": 12},
        )

        assert named.crop.region is Region.BAR
        assert (boxed.crop.region, boxed.crop.selector, boxed.crop.within) == (
            Region.SELECTOR,
            "#x",
            BAR,
        )
        assert boxed.crop.pad == 12

    def test_a_guide_shot_names_its_tab_and_a_dialog_shot_its_dialog(self):
        guide = _shot(id="01-a", surface="guide", pane="auto_flip", tab=2)
        dialog = _shot(id="01-b", surface="dialog", dialog="auto_flip_deck")

        assert (guide.surface, guide.tab) == (Surface.GUIDE, 2)
        assert dialog.crop.region is Region.WINDOW

    def test_index_pictures_take_plain_names(self):
        assert _shot(id="settings-home", surface="settings", pane="overview").id == (
            "settings-home"
        )

    def test_a_settings_step_may_run_in_the_panes_frame(self):
        shot = _shot(
            id="01-a",
            surface="settings",
            pane="settings:AI",
            steps=[{"do": "click", "in": FRAME, "selector": "[data-subtab=runtimes]"}],
        )

        assert shot.steps[0].arg("in") == FRAME

    def test_an_overdue_note_keeps_its_two_numbers(self):
        notes = [
            {
                "key": "a",
                "note_type": "Basic",
                "fields": {"Front": "Q"},
                "overdue": [10, 8],
            }
        ]

        assert _parse(notes=notes).note("a").overdue == (10, 8)


class TestTheListIsStrict:
    def test_an_unknown_top_level_key_is_a_typo(self):
        _refused(r"unknown \['enabled'\]", enabled=["voice_answer"])

    def test_a_list_needs_its_guide_and_a_shot(self):
        with pytest.raises(ShotListError, match="missing"):
            ShotListParser().parse({"shots": []})
        _refused("at least one shot", shots=[])

    def test_two_shots_with_one_id_would_write_one_file(self):
        shot = {"id": "01-a", "surface": "settings", "pane": "x"}
        _refused("appears twice", shots=[shot, dict(shot)])

    def test_a_card_must_name_a_note_of_the_list(self):
        _refused_shot("no note called", id="01-a", surface="reviewer", cards=["zz"])

    def test_two_notes_with_one_key_are_refused(self):
        note = {"key": "a", "note_type": "Basic", "fields": {}}
        _refused("appears twice", notes=[note, dict(note)])

    def test_a_note_field_is_text(self):
        notes = [{"key": "a", "note_type": "Basic", "fields": {"Front": 3}}]
        _refused("every field is text", notes=notes)

    def test_overdue_is_two_positive_numbers(self):
        notes = [{"key": "a", "note_type": "Basic", "fields": {}, "overdue": [10]}]
        _refused("overdue", notes=notes)

    def test_a_note_type_needs_fields_and_a_template(self):
        _refused("has fields", note_types=[{"name": "X", "fields": []}])
        _refused("card template", note_types=[{"name": "X", "fields": ["F"]}])

    def test_config_sections_are_objects(self):
        _refused("expected an object", config={"voice_answer": ["en"]})


class TestAShotIsStrict:
    def test_an_id_is_numbered_lowercase(self):
        _refused_shot("not NN-", id="05 Result", surface="settings", pane="x")

    def test_an_unknown_surface_names_the_known_ones(self):
        _refused_shot("settings", id="01-a", surface="browser", pane="x")

    @pytest.mark.parametrize(
        ("surface", "missing"),
        [
            ("settings", "pane"),
            ("guide", "pane"),
            ("reviewer", "cards"),
            ("dialog", "dialog"),
        ],
    )
    def test_each_surface_names_what_it_shows(self, surface, missing):
        _refused_shot(f"names its {missing}", id="01-a", surface=surface)

    def test_a_surface_takes_nothing_another_one_needs(self):
        _refused_shot("has no", id="01-a", surface="settings", pane="x", cards=["a"])

    def test_an_unknown_dialog_is_refused(self):
        _refused_shot("is not one of", id="01-a", surface="dialog", dialog="browser")

    def test_only_a_guide_shot_has_tabs(self):
        _refused_shot("only a guide", id="01-a", surface="settings", pane="x", tab=1)

    def test_an_unknown_step_is_refused(self):
        steps = [{"do": "flip"}]
        _refused_shot(
            "unknown step", id="01-a", surface="settings", pane="x", steps=steps
        )

    def test_a_reviewer_step_is_refused_elsewhere(self):
        steps = [{"do": "show_answer"}]
        _refused_shot(
            "not a settings step", id="01-a", surface="settings", pane="x", steps=steps
        )

    def test_a_step_takes_its_own_arguments_only(self):
        missing = [{"do": "speak"}]
        extra = [{"do": "show_answer", "side": "back"}]
        _refused_shot(
            "missing", id="01-a", surface="reviewer", cards=["a"], steps=missing
        )
        _refused_shot(
            "unknown", id="01-b", surface="reviewer", cards=["a"], steps=extra
        )

    def test_a_step_runs_only_in_a_page_its_surface_has(self):
        steps = [{"do": "js", "code": "1", "in": FRAME}]
        _refused_shot(
            "not a page", id="01-a", surface="reviewer", cards=["a"], steps=steps
        )

    def test_a_dialog_shot_takes_no_steps(self):
        steps = [{"do": "wait", "ms": 10}]
        _refused_shot(
            "takes no steps",
            id="01-a",
            surface="dialog",
            dialog="auto_flip_deck",
            steps=steps,
        )

    def test_a_crop_region_must_belong_to_the_surface(self):
        _refused_shot("has no bar", id="01-a", surface="settings", pane="x", crop="bar")

    def test_a_selector_crop_and_only_that_has_a_selector(self):
        _refused_shot(
            "selector",
            id="01-a",
            surface="settings",
            pane="x",
            crop={"region": "selector"},
        )
        _refused_shot(
            "selector",
            id="01-b",
            surface="settings",
            pane="x",
            crop={"region": "pane", "selector": "#x"},
        )

    def test_a_crop_pads_by_a_small_number_of_pixels(self):
        _refused_shot(
            "pad",
            id="01-a",
            surface="settings",
            pane="x",
            crop={"selector": "#x", "pad": 500},
        )

    def test_a_selector_crop_looks_in_a_page_of_the_surface(self):
        crop = {"selector": "#x", "in": BAR}
        _refused_shot("not a page", id="01-a", surface="settings", pane="x", crop=crop)
        assert _shot(
            id="01-b", surface="settings", pane="x", crop={"selector": "#x"}
        ).crop.within == (PAGE)

    def test_variants_are_known_and_not_repeated(self):
        _refused_shot(
            "one or more", id="01-a", surface="settings", pane="x", langs=["fr"]
        )
        _refused_shot("one or more", id="01-b", surface="settings", pane="x", themes=[])
        _refused_shot(
            "twice", id="01-c", surface="settings", pane="x", langs=["en", "en"]
        )

    def test_a_mask_is_selector_and_replacement_pairs(self):
        shot = _shot(
            id="01-a", surface="settings", pane="x", mask=[["#code", "000 000"]]
        )

        assert shot.mask == (("#code", "000 000"),)
        _refused_shot(
            "replacement", id="01-b", surface="settings", pane="x", mask=[["#x"]]
        )
