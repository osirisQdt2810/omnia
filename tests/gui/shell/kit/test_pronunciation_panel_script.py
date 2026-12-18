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
    "score": "2 of 3 sounds heard right",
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
        " diffs: texts('.omnia-pron-sound-diff'), score: texts('.omnia-pron-score'),"
        " errors: texts('.omnia-pron-error'), notes: texts('.omnia-pron-note')});",
    )
    return drawn


def test_a_card_per_word_with_its_ipa_and_each_difference(run_in_page):
    drawn = _panel(run_in_page, _SOUNDS)
    assert (drawn["cards"], drawn["diffCards"]) == (2, 1)
    assert drawn["words"] == ["serve", "Anki"]
    assert drawn["ipa"] == ["should sound /s ɜː v/", "heard /s t oʊ v/"]
    assert drawn["diffs"] == ["extra /t/", "/ɜː/ heard as /oʊ/"]
    assert drawn["score"] == ["2 of 3 sounds heard right"]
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
