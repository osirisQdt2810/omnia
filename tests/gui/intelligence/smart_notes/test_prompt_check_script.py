"""The prompt editor's guard rail (``promptRefIssues`` in ``web/04-modal.js``), run in node.

Save is blocked on a broken ``{{ }}`` placeholder. Broken is decided from the placeholders, not
by counting braces: a prompt that shows the model literal JSON ends its nested objects in
``}}`` and is perfectly well formed. The function is cut out of the script as it ships and run
with the note type's fields stood in for.
"""

from __future__ import annotations

import json

import pytest

import omnia.gui.intelligence.smart_notes.document as html_module
from omnia.gui.shell.kit.assets import read_asset
from tests.conftest import REPO_ROOT

_START = "  function promptRefIssues("
_SAMPLES = sorted((REPO_ROOT / "docs" / "samples").glob("*/smart_notes.json"))


def _check_function() -> str:
    script = read_asset(html_module.__file__, "web", "04-modal.js")
    start = script.index(_START)
    return script[start : script.index("\n  }\n", start) + len("\n  }\n")]


def _issues(run_in_page, prompts: list[str], fields: list[str]) -> list[dict]:
    known = {name.lower(): True for name in fields}
    (results,) = run_in_page(
        f"function knownFieldsLower() {{ return {json.dumps(known)}; }}",
        _check_function(),
        f"out.push({json.dumps(prompts)}.map(promptRefIssues));",
    )
    return results


def _sample_prompts(path) -> list[tuple[str, str]]:
    document = json.loads(path.read_text(encoding="utf-8"))
    return [(rule["field"], rule.get("prompt") or "") for rule in document["fields"]]


def test_the_word_quiz_prompt_with_its_json_example_is_not_broken(run_in_page):
    (word_quiz,) = [
        prompt
        for field, prompt in _sample_prompts(
            REPO_ROOT / "docs" / "samples" / "ankivocabulary" / "smart_notes.json"
        )
        if field == "Word (quiz)"
    ]
    # The case that was blocked: the JSON example ends "...]}}", one more "}}" than "{{".
    assert word_quiz.count("}}") > word_quiz.count("{{")

    (issues,) = _issues(run_in_page, [word_quiz], [])

    assert issues["syntaxBad"] is False


@pytest.mark.parametrize(
    "prompt", ["Define {{Word", "Define {{Word} now", "{{Wo{{rd}}"]
)
def test_a_placeholder_opened_and_never_closed_is_flagged(run_in_page, prompt):
    (issues,) = _issues(run_in_page, [prompt], ["Word", "rd"])

    assert issues["syntaxBad"] is True


def test_an_empty_placeholder_is_flagged(run_in_page):
    assert [i["syntaxBad"] for i in _issues(run_in_page, ["{{}}", "{{ }}"], [])] == [
        True,
        True,
    ]


@pytest.mark.parametrize(
    "prompt",
    [
        'Return {"a": {"b": "{{Word}}"}}',
        'Return [{"a": {"b": [1, 2]}}]',
        "Stray closers }} and } are fine",
    ],
)
def test_json_closing_braces_are_not_flagged(run_in_page, prompt):
    (issues,) = _issues(run_in_page, [prompt], ["Word"])

    assert issues == {"unknown": [], "syntaxBad": False}


def test_cloze_markers_are_neither_broken_nor_field_refs(run_in_page):
    (issues,) = _issues(
        run_in_page, ["The {{c1::cat}} sat on {{c2::the mat::place}}."], []
    )

    assert issues == {"unknown": [], "syntaxBad": False}


def test_an_unknown_field_is_still_reported(run_in_page):
    (issues,) = _issues(
        run_in_page, ['Use {{Word}} and {{Ghost}} in {"x": {"y": 1}}'], ["Word"]
    )

    assert issues == {"unknown": ["{{Ghost}}"], "syntaxBad": False}


@pytest.mark.parametrize("sample", _SAMPLES, ids=lambda path: path.parent.name)
def test_every_bundled_sample_prompt_passes_the_check(run_in_page, sample):
    rules = _sample_prompts(sample)
    fields = [field for field, _ in rules]
    # A sample's prompts also read the note type's own fields, which no rule generates; the
    # placeholder syntax is what is checked here, unknown names are the note type's business.
    results = _issues(run_in_page, [prompt for _, prompt in rules], fields)

    broken = [
        field
        for (field, _), issues in zip(rules, results, strict=True)
        if issues["syntaxBad"]
    ]
    assert broken == []
