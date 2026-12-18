"""A custom rule checked before it is saved: compile, signature, a timed dry run, types."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.extraction.answer_part import AnswerPicker
from omnia.plugins.reviewing.word_mastery.extraction.items import ItemSplitter
from omnia.plugins.reviewing.word_mastery.extraction.user_code import CodeValidator

_HEAD = "from omnia.plugins.reviewing.word_mastery.extraction.items.splitter import ItemSplitter\n"
_PICK = (
    "from omnia.plugins.reviewing.word_mastery.extraction.answer_part.picker "
    "import AnswerPicker\n"
)


def _splitter(body: str, signature: str = "def split(self, field: str) -> list[str]:"):
    return f"{_HEAD}\n\nclass Mine(ItemSplitter):\n    {signature}\n        {body}\n"


class TestTheChecks:
    def test_a_good_rule_passes_with_its_results(self):
        report = CodeValidator().check(
            _splitter("return field.split(',')"), ItemSplitter, ["a,b", "c"]
        )
        assert report.ok and report.results == (["a", "b"], ["c"])

    def test_a_syntax_error_names_its_line(self):
        report = CodeValidator().check(_HEAD + "def (:\n", ItemSplitter, [])
        assert not report.ok and "line 2" in report.problems[0]

    def test_the_exact_signature(self):
        wrong = _splitter("return []", "def split(self, text: str) -> list[str]:")
        report = CodeValidator().check(wrong, ItemSplitter, [])
        assert "def split(self, field: str) -> list[str]" in report.problems[0]
        untyped = _splitter("return []", "def split(self, field):")
        assert not CodeValidator().check(untyped, ItemSplitter, []).ok

    def test_a_sample_that_raises_is_named(self):
        report = CodeValidator().check(
            _splitter("return [field[5]]"), ItemSplitter, ["long enough", "ab"]
        )
        assert "sample 2" in report.problems[0] and "IndexError" in report.problems[0]

    def test_the_return_type_is_checked(self):
        report = CodeValidator().check(_splitter("return field"), ItemSplitter, ["a"])
        assert "sample 1" in report.problems[0]

    def test_a_slow_rule_is_refused(self):
        slow = _splitter("while True: pass")
        report = CodeValidator(time_limit_s=0.2).check(slow, ItemSplitter, ["a"])
        assert "longer than 0.2 s" in report.problems[0]

    def test_a_picker_may_return_none(self):
        code = (
            f"{_PICK}\n\nclass Mine(AnswerPicker):\n"
            "    def pick(self, item: str) -> str | None:\n"
            "        return item or None\n"
        )
        report = CodeValidator().check(code, AnswerPicker, ["a", ""])
        assert report.ok and report.results == ("a", None)
