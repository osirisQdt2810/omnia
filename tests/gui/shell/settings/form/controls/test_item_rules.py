"""A Level-2 target's custom rule, checked on real notes before it is used (RuleCheck)."""

from __future__ import annotations

from omnia.core.language.notes.items import ExtractionRule
from omnia.core.language.notes.items.custom_rules import CodeStore
from omnia.gui.shell.settings.form.controls.item_rules import (
    NOTES,
    SKELETONS,
    RuleCheck,
)

_FIELDS = ["tough; hardy", "bounce back (informal): recover; rally"]


def _check(tmp_path):
    return RuleCheck(CodeStore(tmp_path))


class TestARegexRule:
    def test_it_shows_each_note_it_checked_whole_and_its_items(self, tmp_path):
        fields = ["<b>tough</b>; hardy", *_FIELDS[1:]]

        out = _check(tmp_path).check(
            "items", {"mode": "regex", "pattern": "[^;]+"}, fields, ExtractionRule()
        )

        assert out["ok"] is True
        assert out["rule"] == {"mode": "regex", "pattern": "[^;]+"}
        # The field's whole text, its markup kept: the editor shows it as text.
        assert out["samples"] == [
            {"input": "<b>tough</b>; hardy", "output": ["tough", "hardy"]},
            {
                "input": "bounce back (informal): recover; rally",
                "output": ["bounce back (informal): recover", "rally"],
            },
        ]

    def test_an_answer_part_shows_each_item_and_its_answer(self, tmp_path):
        out = _check(tmp_path).check(
            "answer_part",
            {"mode": "regex", "pattern": r"^(\w+)"},
            _FIELDS,
            ExtractionRule(),
        )

        assert out["samples"][:2] == [
            {"input": "tough", "output": ["tough"]},
            {"input": "hardy", "output": ["hardy"]},
        ]

    def test_an_answer_part_that_finds_nothing_has_no_output(self, tmp_path):
        out = _check(tmp_path).check(
            "answer_part",
            {"mode": "regex", "pattern": r"^(\d+)"},
            _FIELDS,
            ExtractionRule(),
        )

        assert out["samples"][0] == {"input": "tough", "output": []}

    def test_every_sample_checked_is_answered_up_to_its_limit(self, tmp_path):
        fields = [f"word{i}; other{i}" for i in range(NOTES + 5)]

        out = _check(tmp_path).check(
            "items", {"mode": "regex", "pattern": "[^;]+"}, fields, ExtractionRule()
        )

        assert len(out["samples"]) == NOTES

    def test_an_answer_part_on_a_broken_items_pattern_reads_auto_items(self, tmp_path):
        out = _check(tmp_path).check(
            "answer_part",
            {"mode": "regex", "pattern": r"^(\w+)"},
            _FIELDS,
            ExtractionRule("regex", pattern="("),
        )

        assert out["ok"] is True
        assert [s["input"] for s in out["samples"][:2]] == ["tough", "hardy"]

    def test_a_broken_pattern_is_refused(self, tmp_path):
        out = _check(tmp_path).check(
            "items", {"mode": "regex", "pattern": "("}, _FIELDS, ExtractionRule()
        )

        assert out["ok"] is False and out["rule"] is None
        assert out["problems"][0].startswith("Not a valid regular expression")


class TestAPythonRule:
    def test_its_skeleton_passes_and_is_stored_on_this_computer(self, tmp_path):
        check = _check(tmp_path)

        out = check.check(
            "items",
            {"mode": "python", "source": SKELETONS["items"]},
            _FIELDS,
            ExtractionRule(),
        )

        assert out["ok"] is True
        slug = out["rule"]["code"]
        assert out["rule"]["mode"] == "python"
        assert check.source(ExtractionRule.of(out["rule"])) == (
            SKELETONS["items"],
            True,
        )
        assert (tmp_path / f"{slug}.py").exists()
        assert out["samples"][0] == {
            "input": "tough; hardy",
            "output": ["tough; hardy"],
        }

    def test_the_answer_skeleton_passes_too(self, tmp_path):
        out = _check(tmp_path).check(
            "answer_part",
            {"mode": "python", "source": SKELETONS["answer_part"]},
            _FIELDS,
            ExtractionRule(),
        )

        assert out["ok"] is True

    def test_code_that_fails_is_refused_with_its_problem_and_not_stored(self, tmp_path):
        out = _check(tmp_path).check(
            "items",
            {"mode": "python", "source": "def broken(:\n"},
            _FIELDS,
            ExtractionRule(),
        )

        assert out["ok"] is False and out["rule"] is None
        assert "line 1" in out["problems"][0]
        assert not list(tmp_path.glob("*.py"))

    def test_a_rule_importing_the_old_path_is_told_the_new_one(self, tmp_path):
        old = SKELETONS["items"].replace(
            "omnia.core.language.notes.items.splitting",
            "omnia.plugins.reviewing.word_mastery.extraction.items",
        )

        out = _check(tmp_path).check(
            "items", {"mode": "python", "source": old}, _FIELDS, ExtractionRule()
        )

        assert out["ok"] is False
        assert (
            "imports a module that moved: use omnia.core.language.notes.items.splitting"
            in out["problems"][0]
        )

    def test_a_rule_this_computer_lacks_says_so(self, tmp_path):
        rule = ExtractionRule.of({"mode": "python", "code": "items-0123456789abcdef"})

        assert _check(tmp_path).source(rule) == ("", False)


class TestAnythingElse:
    def test_auto_needs_no_check(self, tmp_path):
        out = _check(tmp_path).check(
            "items", {"mode": "auto"}, _FIELDS, ExtractionRule()
        )

        assert out == {
            "ok": True,
            "problems": [],
            "rule": {"mode": "auto"},
            "samples": [],
        }

    def test_an_unknown_kind_is_refused(self, tmp_path):
        assert (
            _check(tmp_path).check("nope", {}, _FIELDS, ExtractionRule())["ok"] is False
        )
