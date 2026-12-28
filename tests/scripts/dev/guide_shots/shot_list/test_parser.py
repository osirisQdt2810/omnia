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
    TOOLBAR,
    Fakes,
    MemorySpec,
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

    def test_the_samples_may_be_an_earlier_commits(self):
        commit = "0123456789abcdef0123456789abcdef01234567"

        assert _parse().samples_at == ""
        assert _parse(samples_at=commit).samples_at == commit
        for short_or_moving in ("0123456", "main"):
            _refused("full hash", samples_at=short_or_moving)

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
        _refused_shot("settings", id="01-a", surface="window", pane="x")

    @pytest.mark.parametrize(
        ("surface", "missing"),
        [
            ("settings", "pane"),
            ("guide", "pane"),
            ("reviewer", "cards"),
            ("dialog", "dialog"),
            ("add", "note"),
            ("browser", "cards"),
        ],
    )
    def test_each_surface_names_what_it_shows(self, surface, missing):
        _refused_shot(f"names its {missing}", id="01-a", surface=surface)

    def test_a_surface_takes_nothing_another_one_needs(self):
        _refused_shot("has no", id="01-a", surface="settings", pane="x", dialog="y")

    def test_an_unknown_dialog_is_refused(self):
        _refused_shot("is not one of", id="01-a", surface="dialog", dialog="browser")

    def test_only_a_guide_shot_has_tabs(self):
        _refused_shot("only a guide", id="01-a", surface="settings", pane="x", tab=1)

    def test_an_unknown_step_is_refused(self):
        steps = [{"do": "flip"}]
        _refused_shot(
            "unknown step", id="01-a", surface="settings", pane="x", steps=steps
        )

    @pytest.mark.parametrize(
        ("step", "match"),
        [
            ({"do": "journey", "press": "nxt"}, "is not one of"),
            ({"do": "journey", "press": "next", "times": 0}, "a number of presses"),
        ],
    )
    def test_a_journey_press_is_one_of_its_buttons(self, step, match):
        _refused_shot(match, id="01-a", surface="settings", pane="x", steps=[step])

    def test_shots_may_share_a_seed_and_by_default_have_none(self):
        steps = [{"do": "journey", "press": "next", "times": 2}]
        seeded = _shot(
            id="01-a", surface="settings", pane="x", seed="journey", steps=steps
        )

        assert seeded.seed == "journey"
        assert _shot(id="01-a", surface="settings", pane="x").seed == ""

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

    def test_a_maker_shot_finds_a_film_and_says_how_it_is_drawn(self):
        steps = [{"do": "film", "name": "film"}, {"do": "click", "selector": ".mk-go"}]
        shot = _shot(
            id="01-a",
            surface="maker",
            dialog="add_film",
            steps=steps,
            width=700,
            colours=96,
        )

        assert (shot.width, shot.colours, len(shot.steps)) == (700, 96, 2)
        assert shot.crop.region is Region.WINDOW

    def test_a_maker_shot_names_a_window_and_a_film_there_is(self):
        _refused_shot(
            "is not one of", id="01-a", surface="maker", dialog="auto_flip_deck"
        )
        for step, said in (
            ({"do": "film", "name": "other"}, "not one of"),
            ({"do": "show_answer"}, "not a maker step"),
        ):
            _refused_shot(
                said, id="01-a", surface="maker", dialog="add_film", steps=[step]
            )
        _refused_shot(
            "whole number", id="01-a", surface="maker", dialog="add_film", colours=-1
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


class TestTheAnkiWindows:
    def test_the_main_window_shows_the_deck_list_unless_told_otherwise(self):
        decks = _shot(id="01-a", surface="main")
        study = _shot(id="01-b", surface="main", screen="overview", cards=["a"])

        assert (decks.screen, decks.crop.region) == ("decks", Region.AREA)
        assert (study.screen, study.cards) == ("overview", ("a",))

    def test_an_unknown_screen_is_refused(self):
        _refused_shot("is not one of", id="01-a", surface="main", screen="stats")

    def test_the_toolbar_is_a_page_of_the_main_window_only(self):
        steps = [{"do": "click", "in": TOOLBAR, "selector": "#sync"}]

        assert _shot(id="01-a", surface="main", steps=steps).steps[0].arg("in") == (
            TOOLBAR
        )
        _refused_shot(
            "not a page", id="01-b", surface="reviewer", cards=["a"], steps=steps
        )

    def test_the_add_window_types_in_one_note_of_the_list(self):
        assert _shot(id="01-a", surface="add", note="a").note == "a"
        _refused_shot("no note called", id="01-b", surface="add", note="zz")

    def test_the_browser_selects_and_opens_its_menu(self):
        shot = _shot(
            id="01-a",
            surface="browser",
            cards=["a"],
            steps=[
                {"do": "select", "cards": ["a"]},
                {"do": "context_menu", "action": "Omnia"},
            ],
            crop="opened",
        )

        assert [step.action for step in shot.steps] == ["select", "context_menu"]
        assert shot.crop.region is Region.OPENED

    def test_a_script_runs_in_the_page_of_the_window_a_step_opened(self):
        shot = _shot(
            id="01-a",
            surface="main",
            screen="overview",
            steps=[
                {"do": "js", "code": "pycmd('opts')"},
                {
                    "do": "opened_js",
                    "wait_for": "document.body",
                    "code": "window.scrollTo(0, 400)",
                },
            ],
            crop="opened",
        )

        assert shot.steps[1].arg("code") == "window.scrollTo(0, 400)"
        _refused_shot(
            r"missing \['code'\]",
            id="01-b",
            surface="main",
            steps=[{"do": "opened_js"}],
        )

    def test_the_browser_table_can_be_widened(self):
        shot = _shot(
            id="01-a",
            surface="browser",
            cards=["a"],
            steps=[{"do": "table_width", "px": 560}],
        )

        assert shot.steps[0].arg("px") == 560
        _refused_shot(
            "table_width",
            id="01-b",
            surface="reviewer",
            cards=["a"],
            steps=[{"do": "table_width", "px": 560}],
        )
        for percent in ("small", 0, 120, True):
            _refused_shot(
                "from 50 to 100",
                id="01-d",
                surface="reviewer",
                cards=["a"],
                steps=[{"do": "zoom", "percent": percent}],
            )
        for px in ("wide", 0, True):
            _refused_shot(
                "a width in pixels",
                id="01-c",
                surface="browser",
                cards=["a"],
                steps=[{"do": "table_width", "px": px}],
            )

    def test_a_selection_names_notes_of_the_list(self):
        steps = [{"do": "select", "cards": ["zz"]}]
        _refused_shot(
            "no note called", id="01-a", surface="browser", cards=["a"], steps=steps
        )

    def test_a_selection_s_current_is_true_or_false(self):
        steps = [{"do": "select", "cards": ["a"], "current": "no"}]
        _refused_shot(
            "current: true or false",
            id="01-a",
            surface="browser",
            cards=["a"],
            steps=steps,
        )

    def test_a_window_a_step_opens_is_framed_where_steps_run(self):
        assert _shot(id="01-a", surface="settings", pane="x", crop="opened")
        _refused_shot(
            "has no opened",
            id="01-b",
            surface="dialog",
            dialog="auto_flip_deck",
            crop="opened",
        )

    def test_a_settings_pane_may_be_shown_over_dealt_cards(self):
        shot = _shot(id="01-a", surface="settings", pane="omnia:assistant", cards=["a"])

        assert shot.cards == ("a",)


class TestTheCannedFlows:
    def test_a_question_sent_to_the_assistant_needs_its_reply(self):
        typed = _shot(
            id="01-a",
            surface="settings",
            pane="omnia:assistant",
            steps=[{"do": "ask", "question": "Why?", "send": False}],
        )

        assert typed.steps[0].arg("send") is False
        _refused_shot(
            "needs its reply",
            id="01-b",
            surface="settings",
            pane="omnia:assistant",
            steps=[{"do": "ask", "question": "Why?"}],
        )

    def test_a_held_answer_stops_after_a_number_of_characters(self):
        _refused_shot(
            "pause_after",
            id="01-a",
            surface="settings",
            pane="omnia:assistant",
            steps=[{"do": "ask", "question": "Why?", "reply": "x", "pause_after": "x"}],
        )

    def test_speech_is_a_transcript_with_word_probabilities(self):
        recheck = {"transcript": "a b", "words": [["a", 0.9], ["b", 0.8]]}
        shot = _shot(
            id="01-a",
            surface="reviewer",
            cards=["a"],
            steps=[{"do": "speak", "transcript": "a b", "recheck": recheck}],
        )

        assert shot.steps[0].arg("recheck") == recheck
        _refused_shot(
            "word, probability",
            id="01-b",
            surface="reviewer",
            cards=["a"],
            steps=[{"do": "speak", "transcript": "a", "words": [["a"]]}],
        )
        _refused_shot(
            "missing",
            id="01-c",
            surface="reviewer",
            cards=["a"],
            steps=[{"do": "speak", "transcript": "a", "voice": {"words": []}}],
        )

    def test_what_is_heard_and_written_may_be_set_on_any_surface(self):
        shot = _shot(
            id="01-a",
            surface="settings",
            pane="settings:AI",
            steps=[
                {"do": "heard", "transcript": "I take the bus"},
                {"do": "llm_reply", "text": "fine", "match": "meaning"},
            ],
        )

        assert [step.action for step in shot.steps] == ["heard", "llm_reply"]

    def test_the_pronunciation_checks_steps_belong_to_the_reviewer(self):
        for action in ("recheck", "probe", "say"):
            _refused_shot(
                "not a settings step",
                id="01-a",
                surface="settings",
                pane="x",
                steps=[{"do": action}],
            )


class TestTheSyntheticWorld:
    def test_a_note_may_carry_a_forged_memory(self):
        notes = [
            {
                "key": "a",
                "note_type": "Basic",
                "fields": {},
                "memory": {"stability": 12, "recall": 0.8},
            }
        ]

        assert _parse(notes=notes).note("a").memory == MemorySpec(12.0, 0.8, 5.0)

    @pytest.mark.parametrize(
        ("memory", "match"),
        [
            ({"stability": 0, "recall": 0.8}, "above 0"),
            ({"stability": 5, "recall": 1}, "between 0 and 1"),
            ({"stability": 5, "recall": 0.5, "difficulty": 11}, "from 1 to 10"),
            ({"stability": 5}, "missing"),
            ({"stability": "5", "recall": 0.5}, "a number"),
        ],
    )
    def test_a_memory_is_checked(self, memory, match):
        notes = [{"key": "a", "note_type": "Basic", "fields": {}, "memory": memory}]
        _refused(match, notes=notes)

    def test_a_note_is_overdue_or_remembered_not_both(self):
        note = {
            "key": "a",
            "note_type": "Basic",
            "fields": {},
            "overdue": [10, 8],
            "memory": {"stability": 5, "recall": 0.5},
        }
        _refused("not both", notes=[note])

    def test_a_note_may_be_suspended(self):
        notes = [{"key": "a", "note_type": "Basic", "fields": {}, "suspended": True}]

        assert _parse(notes=notes).note("a").suspended is True
        notes[0]["suspended"] = "yes"
        _refused("true or false", notes=notes)

    def test_a_note_may_name_the_card_templates_studied(self):
        notes = [{"key": "a", "note_type": "Basic", "fields": {}}]

        assert _parse(notes=notes).note("a").templates == ()
        notes[0]["templates"] = ["mean2word"]
        assert _parse(notes=notes).note("a").templates == ("mean2word",)
        notes[0]["templates"] = "mean2word"
        _refused("templates", notes=notes)

    def test_the_deck_and_the_collection_config_are_read(self):
        shots = _parse(
            deck={"name": "Python::01 Lists", "description": "<b>Goal</b>"},
            collection_config={"omnia:smart_notes": {"note_types": []}},
        )

        assert (shots.deck.name, shots.deck.description) == (
            "Python::01 Lists",
            "<b>Goal</b>",
        )
        assert shots.collection_config == {"omnia:smart_notes": {"note_types": []}}
        _refused(r"unknown \['title'\]", deck={"title": "x"})


class TestTheFakes:
    def test_the_list_and_the_shot_pretend_together(self):
        shots = _parse(
            fakes={"runtimes": ["speech"], "tailscale": "connected"},
            shots=[
                {
                    "id": "01-a",
                    "surface": "settings",
                    "pane": "omnia:sync",
                    "fakes": {"sharing": True, "tailscale": "not_connected"},
                }
            ],
        )

        merged = shots.fakes.merged(shots.shots[0].fakes)

        assert merged == Fakes(
            runtimes=("speech",), tailscale="not_connected", sharing=True
        )

    def test_nothing_set_leaves_the_defaults(self):
        assert _parse().fakes == Fakes()

    @pytest.mark.parametrize(
        ("fakes", "match"),
        [
            ({"tailscale": "on"}, "tailscale"),
            ({"omnia_infer": "busy"}, "omnia_infer"),
            ({"sharing": "yes"}, "true or false"),
            ({"runtimes": "speech"}, "expected a list"),
            ({"server_job": "busy"}, "server_job"),
            ({"network": True}, "unknown"),
        ],
    )
    def test_a_fake_is_checked(self, fakes, match):
        _refused(match, fakes=fakes)


class TestAMenuEntryInEachLanguage:
    def test_a_browser_menu_entry_may_be_named_in_each_language(self):
        names = ["🧹 Omnia · Maintain Notes…", "🧹 Omnia · Dọn dẹp note…"]
        shot = _shot(
            id="01-a",
            surface="browser",
            cards=["a"],
            steps=[{"do": "context_menu", "action": names}],
        )

        assert shot.steps[0].arg("action") == names
        _refused_shot(
            "a name, or a list",
            id="01-b",
            surface="browser",
            cards=["a"],
            steps=[{"do": "context_menu", "action": []}],
        )


class TestAStepInEachLanguage:
    def test_an_argument_may_be_written_in_each_language(self):
        question = {"en": "Why?", "vi": "Tại sao?"}
        reply = {"en": "Because [S1].", "vi": "Vì [S1]."}
        step = _shot(
            id="01-a",
            surface="settings",
            pane="omnia:assistant",
            steps=[{"do": "ask", "question": question, "reply": reply}],
        ).steps[0]

        assert step.in_language("vi").arg("question") == "Tại sao?"
        assert step.in_language("en").arg("reply") == "Because [S1]."

    def test_a_pair_without_the_language_reads_in_english(self):
        step = _shot(
            id="01-a",
            surface="settings",
            pane="x",
            steps=[{"do": "llm_reply", "text": {"en": "fine"}}],
        ).steps[0]

        assert step.in_language("vi").arg("text") == "fine"

    def test_each_language_is_checked(self):
        _refused_shot(
            "expected text",
            id="01-a",
            surface="settings",
            pane="omnia:assistant",
            steps=[{"do": "ask", "question": {"en": "Why?", "vi": 3}, "reply": "x"}],
        )

    def test_an_object_that_is_not_a_language_pair_is_left_alone(self):
        inventory = {"machine": "Desktop", "decks": []}
        step = _shot(
            id="01-a",
            surface="settings",
            pane="omnia:sync",
            steps=[{"do": "sync_connect", "inventory": inventory}],
        ).steps[0]

        assert step.in_language("vi").arg("inventory") == inventory


class TestACropsHeight:
    def test_a_region_may_keep_only_its_first_pixels(self):
        crop = _shot(
            id="01-a", surface="guide", pane="x", crop={"region": "pane", "height": 560}
        ).crop

        assert (crop.region, crop.height) == (Region.PANE, 560)

    def test_a_height_alone_keeps_the_surfaces_own_region(self):
        crop = _shot(id="01-a", surface="settings", pane="x", crop={"height": 300}).crop

        assert (crop.region, crop.height) == (Region.PANE, 300)

    def test_a_height_is_a_number_of_pixels(self):
        _refused_shot(
            "height", id="01-a", surface="settings", pane="x", crop={"height": -1}
        )
