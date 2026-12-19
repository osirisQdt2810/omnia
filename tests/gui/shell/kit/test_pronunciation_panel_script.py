"""The Pronunciation check's panel (gui/shell/kit/web/pronunciation-panel.js), run in node on the
fake DOM: its Sounds section (ADR-101), drawn from ``CheckReport.payload``'s ``sounds`` block.
"""

from __future__ import annotations

import json

from omnia.gui.shell.kit.assets import read_asset

_SOUNDS = {
    "title": "What w2v heard, sound by sound:",
    "error": "",
    "heard": "s t oʊ v",
    "score": "✗ 2 of 3 sounds heard right",
    "ok": False,
    "rows": [
        {
            "word": "serve",
            "expected": "s ɜː v",
            "heard": "s t oʊ v",
            "known": True,
            "diffs": [
                {"op": "extra", "line": "extra /t/"},
                {"op": "sub", "line": "/ɜː/ heard as /oʊ/"},
            ],
        },
        {"word": "Anki", "expected": "", "heard": "", "known": False, "diffs": []},
    ],
}
_LABELS = {
    "title": "Pronunciation check",
    "sounds_expected": "should sound",
    "sounds_heard": "heard",
    "sounds_unknown": "no reference sounds",
    "sounds_help": "IPA: …",
}


def _panel(run_in_page, sounds) -> dict:
    import omnia.gui.shell.kit.assets as assets

    payload = {"labels": _LABELS, "legend": [], "sounds": sounds}
    (drawn,) = run_in_page(
        read_asset(assets.__file__, "web", "speech-words.js"),
        read_asset(assets.__file__, "web", "pronunciation-panel.js"),
        f"const panel = omniaPronunciationPanel({json.dumps(payload)}, {{}});"
        "document.body.appendChild(panel);"
        "const texts = sel => Array.from(panel.querySelectorAll(sel)).map(n => n.textContent);"
        "out.push({cards: panel.querySelectorAll('.omnia-pron-sound').length,"
        " diffCards: panel.querySelectorAll('.omnia-pron-sound--diff').length,"
        " words: texts('.omnia-pron-sound-word'), ipa: texts('.omnia-pron-ipa'),"
        " diffs: texts('.omnia-pron-sound-diff'), score: texts('.omnia-pron-pill'),"
        " errors: texts('.omnia-pron-error'), notes: texts('.omnia-pron-note')});",
    )
    return drawn


def test_a_card_per_word_with_its_ipa_and_each_difference(run_in_page):
    drawn = _panel(run_in_page, _SOUNDS)
    assert (drawn["cards"], drawn["diffCards"]) == (2, 1)
    assert drawn["words"] == ["serve", "Anki"]
    assert drawn["ipa"] == ["should sound /s ɜː v/", "heard /s t oʊ v/"]
    assert drawn["diffs"] == ["extra /t/", "/ɜː/ heard as /oʊ/"]
    assert drawn["score"] == ["✗ 2 of 3 sounds heard right"]
    assert "no reference sounds" in drawn["notes"]


def test_an_error_is_the_section_s_only_line(run_in_page):
    drawn = _panel(
        run_in_page, {**_SOUNDS, "error": "Choose a sounds model", "rows": []}
    )
    assert drawn["errors"] == ["Choose a sounds model"] and drawn["cards"] == 0


def test_without_an_answer_the_heard_sounds_alone(run_in_page):
    drawn = _panel(run_in_page, {**_SOUNDS, "rows": []})
    assert drawn["ipa"] == ["/s t oʊ v/"] and drawn["cards"] == 0


_OPTIONS = {
    "labels": {
        "hint": "Hint the expected answer",
        "hint_help": "…",
        "listens_to": "Listen to",
        "sounds_model": "Sounds model",
        "sounds_help": "…",
    },
    "hint": True,
    "listens_to": "words",
    "modes": [
        {"id": "words", "label": "Words", "help": "w"},
        {"id": "sounds", "label": "Sounds", "help": "s"},
    ],
    "sounds": None,
}


class TestTheChecksOwnPicks:
    """Hint the expected answer and Listen to live in the panel (a page passes ``options``)."""

    @staticmethod
    def _run(run_in_page, steps: str, *, options=True) -> list:
        import omnia.gui.shell.kit.assets as assets

        payload = {"labels": _LABELS, "legend": [], "options": _OPTIONS}
        act = "{options: function (p) { sent.push(p); }}" if options else "{}"
        return run_in_page(
            read_asset(assets.__file__, "web", "speech-words.js"),
            read_asset(assets.__file__, "web", "pronunciation-panel.js"),
            "const sent = [];"
            f"const panel = omniaPronunciationPanel({json.dumps(payload)}, {act});"
            "document.body.appendChild(panel);"
            "const row = panel.querySelector('.omnia-pron-modes');"
            "const modes = () => (row ? Array.from(row.children) : []);"
            "const hint = () => panel.querySelector('input');",
            steps,
        )

    def test_the_hint_box_and_the_modes_are_drawn_ticked_as_stored(self, run_in_page):
        (drawn,) = self._run(
            run_in_page,
            "out.push({hint: hint().checked, modes: modes().map(b => b.textContent),"
            " picked: modes().map(b => b.getAttribute('aria-checked'))});",
        )

        assert drawn == {
            "hint": True,
            "modes": ["Words", "Sounds"],
            "picked": ["true", "false"],
        }

    def test_unticking_the_hint_sends_it(self, run_in_page):
        (sent,) = self._run(
            run_in_page,
            "hint().checked = false; fire(hint(), 'change'); out.push(sent);",
        )

        assert sent == [{"hint": False}]

    def test_picking_sounds_sends_it_and_the_picked_mode_sends_nothing(
        self, run_in_page
    ):
        (sent,) = self._run(
            run_in_page,
            "fire(modes()[0], 'click'); fire(modes()[1], 'click'); out.push(sent);",
        )

        assert sent == [{"listens_to": "sounds"}]

    def test_a_page_without_picks_of_its_own_draws_none(self, run_in_page):
        (drawn,) = self._run(
            run_in_page,
            "out.push({hint: !!hint(), modes: modes().length});",
            options=False,
        )

        assert drawn == {"hint": False, "modes": 0}


def test_what_gradings_hint_said_is_a_note_line(run_in_page):
    import omnia.gui.shell.kit.assets as assets

    payload = {
        "labels": _LABELS,
        "legend": [],
        "hint_note": "Accepted by acoustic check: heard “Pounds.”",
    }
    (notes,) = run_in_page(
        read_asset(assets.__file__, "web", "speech-words.js"),
        read_asset(assets.__file__, "web", "pronunciation-panel.js"),
        f"const panel = omniaPronunciationPanel({json.dumps(payload)}, {{}});"
        "out.push(Array.from(panel.querySelectorAll('.omnia-pron-note'))"
        ".map(n => n.textContent));",
    )
    assert "Accepted by acoustic check: heard “Pounds.”" in notes


_FIT = {
    "title": "Fit to the answer",
    "meters": [
        {
            "target": "pounce",
            "parts": [{"text": "poun", "mark": False}, {"text": "ce", "mark": True}],
            "percent": 63,
            "band": "close",
            "band_label": "Close — check the highlighted sound",
            "line": "Your audio fits “pounce” 63% as well as “Pounds”.",
            "sound": {"ipa": "/s/", "line": "/s/ heard as /z/"},
        }
    ],
    "status": "",
    "error": "",
    "hint": "",
}
_HEARD = {
    "model": "small",
    "meta": "Model confidence 80% · 1.2 s of audio",
    "words": [
        {
            "text": "Pounds.",
            "band": "doubtful",
            "tip": "Pounds. · 34% sure",
            "diff": False,
        }
    ],
}


def _card(run_in_page, payload: dict, *checks: str) -> list:
    import omnia.gui.shell.kit.assets as assets

    return run_in_page(
        read_asset(assets.__file__, "web", "speech-words.js"),
        read_asset(assets.__file__, "web", "pronunciation-panel.js"),
        "const draw = p => { const n = omniaPronunciationPanel(p, {});"
        " document.body.appendChild(n); return n; };",
        f"const payload = {json.dumps(payload)};",
        *checks,
    )


class TestTheResultCard:
    def test_the_model_its_facts_and_what_was_heard_with_its_doubt_mark(
        self, run_in_page
    ):
        (drawn,) = _card(
            run_in_page,
            {"labels": {**_LABELS, "heard": "Heard"}, "legend": [], "heard": _HEARD},
            "const panel = draw(payload);"
            "out.push({model: panel.querySelector('.omnia-pron-model').textContent,"
            " facts: panel.querySelector('.omnia-pron-facts').textContent,"
            " word: panel.querySelector('.omnia-pron-word').className,"
            " label: panel.querySelector('.omnia-pron-label').children.length});",
        )
        assert drawn == {
            "model": "small",
            "facts": "Model confidence 80% · 1.2 s of audio",
            "word": "omnia-pron-word omnia-sw--doubtful",
            # The ⓘ of the bands sits on the "Heard" label.
            "label": 1,
        }

    def test_a_heard_words_tooltip_shows_above_it_and_goes(self, run_in_page):
        (drawn,) = _card(
            run_in_page,
            {"labels": _LABELS, "legend": [], "heard": _HEARD},
            "const panel = draw(payload);"
            "const word = panel.querySelector('.omnia-pron-word');"
            "word._left = 40; word._width = 50;"
            "fire(word, 'mouseenter');"
            "const tip = panel.querySelector('.omnia-pron-tip');"
            "const shown = [tip.textContent, tip.hidden, tip.style.top];"
            "fire(word, 'mouseleave');"
            "out.push({shown: shown, hidden: tip.hidden, native: word.title || ''});",
        )
        # Above the word (a negative offset from its top), never a native title below it.
        assert drawn == {
            "shown": ["Pounds. · 34% sure", False, "-6px"],
            "hidden": True,
            "native": "",
        }

    def test_the_fit_meter_names_its_competitor_band_and_sound(self, run_in_page):
        (drawn,) = _card(
            run_in_page,
            {"labels": _LABELS, "legend": [], "heard": {**_HEARD, "fit": _FIT}},
            "const panel = draw(payload);"
            "const meter = panel.querySelector('.omnia-pron-meter');"
            "out.push({cls: meter.className,"
            " marked: meter.querySelector('.omnia-pron-mark').textContent,"
            " sound: meter.querySelector('.omnia-pron-meter-sound').title,"
            " pct: meter.querySelector('.omnia-pron-meter-pct').textContent,"
            " width: meter.querySelector('.omnia-pron-meter-fill').style.width,"
            " now: meter.querySelector('.omnia-pron-meter-bar').getAttribute('aria-valuenow'),"
            " line: meter.querySelector('.omnia-pron-meter-line').textContent});",
        )
        assert drawn == {
            "cls": "omnia-pron-meter omnia-pron-meter--close",
            "marked": "ce",
            "sound": "/s/ heard as /z/",
            "pct": "63%",
            "width": "63%",
            "now": "63",
            "line": "Close — check the highlighted sound · "
            "Your audio fits “pounce” 63% as well as “Pounds”.",
        }

    def test_a_meter_grows_only_the_first_time_it_is_drawn(self, run_in_page):
        (drawn,) = _card(
            run_in_page,
            {"labels": _LABELS, "legend": [], "heard": {**_HEARD, "fit": _FIT}},
            "const grows = () => draw(payload).querySelector('.omnia-pron-meter-fill')"
            " .classList.contains('omnia-pron-meter-fill--grow');"
            "out.push([grows(), grows()]);",
        )
        assert drawn == [True, False]

    def test_without_a_scoring_model_one_line_and_no_meter(self, run_in_page):
        fit = {**_FIT, "meters": [], "hint": "Pick a Scoring model."}
        (drawn,) = _card(
            run_in_page,
            {
                "labels": _LABELS,
                "legend": [],
                "heard": {**_HEARD, "fit": fit},
                "expected": {"text": "pounce"},
            },
            "const panel = draw(payload);"
            "out.push({meters: panel.querySelectorAll('.omnia-pron-meter').length,"
            " notes: panel.querySelectorAll('.omnia-pron-note').map(n => n.textContent)});",
        )
        assert drawn == {"meters": 0, "notes": ["Pick a Scoring model."]}

    def test_the_summary_is_a_pill_that_says_ok_or_not(self, run_in_page):
        expected = {
            "text": "pounce",
            "rows": [],
            "score": "✓ All 1 words heard right",
            "ok": True,
        }
        (drawn,) = _card(
            run_in_page,
            {"labels": _LABELS, "legend": [], "heard": _HEARD, "expected": expected},
            "const panel = draw(payload);"
            "const pill = panel.querySelector('.omnia-pron-pill');"
            "out.push([pill.className, pill.textContent]);",
        )
        assert drawn == [
            "omnia-pron-pill omnia-pron-pill--ok",
            "✓ All 1 words heard right",
        ]

    def test_each_recheck_is_the_same_card(self, run_in_page):
        recheck = {**_HEARD, "model": "large-v3", "rows": [], "score": "", "ok": True}
        (drawn,) = _card(
            run_in_page,
            {"labels": _LABELS, "legend": [], "heard": _HEARD, "rechecks": [recheck]},
            "const panel = draw(payload);"
            "out.push(panel.querySelectorAll('.omnia-pron-card').map(c =>"
            " c.querySelector('.omnia-pron-model').textContent));",
        )
        assert drawn == ["small", "large-v3"]


_LEVELS = {
    "label": "Bias recognition",
    "help": "Hear this take again at another level.",
    "levels": [
        {"id": "off", "label": "Off", "missing": ""},
        {"id": "acoustic", "label": "Acoustic check", "missing": ""},
        {"id": "light", "label": "Light", "missing": "Missing: Context fields."},
        {"id": "sound_alikes", "label": "Sound-alikes", "missing": ""},
        {"id": "full", "label": "Full", "missing": ""},
    ],
    "selected": "light",
    "missing": "Missing: Context fields.",
    "warning": "Prompts and scoring work only with some models: Whisper on omnia-infer.",
    "link": "Which models? →",
    "heard": "",
    "note": "",
    "status": "",
    "error": "",
}


def _levels(run_in_page, levels: dict, *checks: str) -> list:
    import omnia.gui.shell.kit.assets as assets

    payload = {
        "labels": _LABELS,
        "legend": [],
        "heard": {**_HEARD, "fit": {**_FIT, "meters": [], "levels": levels}},
        "rerun": {"label": "↺ Re-run on this audio", "title": "Hear it again"},
        "retake": {"label": "↻ Try again", "title": "…", "recording": False},
        "expected": {"text": "pounce"},
    }
    return run_in_page(
        read_asset(assets.__file__, "web", "speech-words.js"),
        read_asset(assets.__file__, "web", "pronunciation-panel.js"),
        "const sent = [];"
        "const act = {fitLevel: id => sent.push(['level', id]),"
        " openGuide: () => sent.push(['guide']), rerun: () => sent.push(['rerun']),"
        " retake: () => sent.push(['retake']), say: () => sent.push(['say'])};"
        f"const panel = omniaPronunciationPanel({json.dumps(payload)}, act);"
        "document.body.appendChild(panel);"
        "const seg = () => Array.from(panel.querySelector('.omnia-pron-levels-seg').children);",
        *checks,
    )


class TestFitLevels:
    """Fit to the answer's Bias recognition picker, its red line and its warning (TODO 24c/d)."""

    def test_the_levels_are_one_segmented_control_on_the_picked_one(self, run_in_page):
        (drawn,) = _levels(
            run_in_page,
            _LEVELS,
            "out.push({labels: seg().map(b => b.textContent),"
            " on: seg().filter(b => b.getAttribute('aria-checked') === 'true')"
            ".map(b => b.textContent),"
            " lacking: seg().filter(b => b.className.indexOf('lacking') >= 0)"
            ".map(b => [b.textContent, b.title])});",
        )
        assert drawn == {
            "labels": ["Off", "Acoustic check", "Light", "Sound-alikes", "Full"],
            "on": ["Light"],
            "lacking": [["Light", "Missing: Context fields."]],
        }

    def test_a_lacking_level_names_what_right_under_the_picker(self, run_in_page):
        (drawn,) = _levels(
            run_in_page,
            _LEVELS,
            "const missing = panel.querySelector('.omnia-pron-missing');"
            "const picker = panel.querySelector('.omnia-pron-levels');"
            "out.push([missing.textContent, missing.getAttribute('role'),"
            " picker.nextSibling === missing]);",
        )
        assert drawn == ["Missing: Context fields.", "alert", True]

    def test_picking_a_level_sends_it_and_the_picked_one_sends_nothing(
        self, run_in_page
    ):
        (sent,) = _levels(
            run_in_page,
            _LEVELS,
            "fire(seg()[2], 'click'); fire(seg()[4], 'click'); out.push(sent);",
        )
        assert sent == [["level", "full"]]

    def test_the_warning_links_to_which_models(self, run_in_page):
        (drawn,) = _levels(
            run_in_page,
            _LEVELS,
            "const warn = panel.querySelector('.omnia-pron-warn');"
            "fire(warn.querySelector('a'), 'click');"
            "out.push([warn.textContent, sent]);",
        )
        assert drawn == [
            "Prompts and scoring work only with some models: Whisper on omnia-infer. "
            "Which models? →",
            [["guide"]],
        ]

    def test_what_the_level_heard_and_said_follow(self, run_in_page):
        levels = {
            **_LEVELS,
            "selected": "acoustic",
            "missing": "",
            "heard": "Heard at Acoustic check: “Pounds.”",
            "note": "Accepted by acoustic check.",
        }
        (drawn,) = _levels(
            run_in_page,
            levels,
            "out.push([panel.querySelector('.omnia-pron-level-heard').textContent,"
            " panel.querySelectorAll('.omnia-pron-missing').length,"
            " panel.querySelector('.omnia-pron-fit').querySelector('.omnia-pron-note')"
            ".textContent]);",
        )
        assert drawn == [
            "Heard at Acoustic check: “Pounds.”",
            0,
            "Accepted by acoustic check.",
        ]


class TestRerun:
    def test_it_sits_between_hear_the_answer_and_try_again(self, run_in_page):
        (drawn,) = _levels(
            run_in_page,
            _LEVELS,
            "const loop = Array.from(panel.querySelector('.omnia-pron-loop').children);"
            "fire(loop[1], 'click');"
            "out.push([loop.map(b => b.textContent), sent]);",
        )
        labels, sent = drawn
        assert labels[1:] == ["↺ Re-run on this audio", "↻ Try again"]
        assert sent == [["rerun"]]


class TestSoundsFirst:
    """A one-word answer (``sounds_first``): the take's card draws its sounds before the
    words heard."""

    _ORDER = (
        "const panel = draw(payload);"
        "const card = panel.querySelector('.omnia-pron-card');"
        "const kids = Array.from(card.children).map(n => n.className);"
        "out.push({sounds: kids.indexOf('omnia-pron-sounds-box'),"
        " heard: kids.findIndex(c => c === 'omnia-pron-label')});"
    )

    def _payload(self, first: bool) -> dict:
        return {
            "labels": {**_LABELS, "heard": "Heard"},
            "legend": [],
            "heard": _HEARD,
            "sounds": _SOUNDS,
            "sounds_first": first,
        }

    def test_the_sounds_come_before_the_words_heard(self, run_in_page):
        (drawn,) = _card(run_in_page, self._payload(True), self._ORDER)

        assert 0 <= drawn["sounds"] < drawn["heard"]

    def test_otherwise_they_follow(self, run_in_page):
        (drawn,) = _card(run_in_page, self._payload(False), self._ORDER)

        assert drawn["sounds"] > drawn["heard"] >= 0


def _levels_panel(run_in_page, levels: dict, meters: list) -> dict:
    """The take's card with a Fit to the answer block on ``levels``."""
    import omnia.gui.shell.kit.assets as assets

    payload = {
        "labels": _LABELS,
        "legend": [],
        "heard": {
            "model": "small.en",
            "meta": "",
            "words": None,
            "fit": {"title": "Fit to the answer", "levels": levels, "meters": meters},
        },
    }
    (drawn,) = run_in_page(
        read_asset(assets.__file__, "web", "speech-words.js"),
        read_asset(assets.__file__, "web", "pronunciation-panel.js"),
        f"const panel = omniaPronunciationPanel({json.dumps(payload)}, {{}});"
        "document.body.appendChild(panel);"
        "const texts = sel => Array.from(panel.querySelectorAll(sel)).map(n => n.textContent);"
        "out.push({meters: panel.querySelectorAll('.omnia-pron-meter').length,"
        " heard: texts('.omnia-pron-level-heard'), chips: texts('.omnia-pron-chip'),"
        " matched: texts('.omnia-pron-chip--match'), missing: texts('.omnia-pron-missing'),"
        " spinners: panel.querySelectorAll('.omnia-pron-spinner').length});",
    )
    return drawn


_ONE_LEVEL = {
    "label": "Bias recognition",
    "levels": [{"id": "off", "label": "Off", "missing": ""}],
    "selected": "full",
    "missing": "",
    "warning": "Only some models",
    "link": "",
    "heard": "Heard at Full: “pounce”",
    "words": [{"text": "pounce", "match": True}, {"text": "now", "match": False}],
    "note": "",
    "status": "",
    "error": "",
}


def test_a_prompting_level_draws_its_words_as_chips(run_in_page):
    drawn = _levels_panel(run_in_page, _ONE_LEVEL, [])
    assert drawn["heard"] == ["Heard at Full: “pounce”"]
    assert drawn["chips"] == ["pounce", "now"] and drawn["matched"] == ["pounce"]
    assert drawn["meters"] == 0


def test_a_level_being_heard_shows_only_a_spinner(run_in_page):
    drawn = _levels_panel(
        run_in_page, {**_ONE_LEVEL, "status": "Hearing your take at Full…"}, []
    )
    assert drawn["spinners"] == 1 and drawn["heard"] == [] and drawn["chips"] == []


def test_a_level_that_lacks_a_setting_shows_only_its_red_line(run_in_page):
    drawn = _levels_panel(
        run_in_page, {**_ONE_LEVEL, "missing": "Missing: Context fields."}, []
    )
    assert drawn["missing"] == ["Missing: Context fields."]
    assert drawn["heard"] == [] and drawn["chips"] == []
