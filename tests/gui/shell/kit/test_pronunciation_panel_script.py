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
