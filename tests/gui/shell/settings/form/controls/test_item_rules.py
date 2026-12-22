"""A Level-2 target's custom rule, checked on real notes before it is used (RuleCheck)."""

from __future__ import annotations

from omnia.core.language.notes.items import ExtractionRule
from omnia.core.language.notes.items.custom_rules import CodeStore
from omnia.gui.shell.settings.form.controls.item_rules import SKELETONS, RuleCheck

_FIELDS = ["tough; hardy", "bounce back (informal): recover; rally"]


def _check(tmp_path):
    return RuleCheck(CodeStore(tmp_path))


class TestARegexRule:
    def test_it_shows_what_it_made_of_the_first_notes(self, tmp_path):
        out = _check(tmp_path).check(
            "items", {"mode": "regex", "pattern": "[^;]+"}, _FIELDS, ExtractionRule()
        )

        assert out["ok"] is True
        assert out["rule"] == {"mode": "regex", "pattern": "[^;]+"}
        assert out["results"][0] == "tough; hardy → tough · hardy"

    def test_an_answer_part_runs_on_the_items(self, tmp_path):
        out = _check(tmp_path).check(
            "answer_part",
            {"mode": "regex", "pattern": r"^(\w+)"},
            _FIELDS,
            ExtractionRule(),
        )

        assert out["results"][:2] == ["tough → tough", "hardy → hardy"]

    def test_an_answer_part_on_a_broken_items_pattern_reads_auto_items(self, tmp_path):
        out = _check(tmp_path).check(
            "answer_part",
            {"mode": "regex", "pattern": r"^(\w+)"},
            _FIELDS,
            ExtractionRule("regex", pattern="("),
        )

        assert out["ok"] is True
        assert out["results"][:2] == ["tough → tough", "hardy → hardy"]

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
            "results": [],
        }

    def test_an_unknown_kind_is_refused(self, tmp_path):
        assert (
            _check(tmp_path).check("nope", {}, _FIELDS, ExtractionRule())["ok"] is False
        )
