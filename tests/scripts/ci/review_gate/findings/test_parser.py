"""Tests for a model's answer validated into findings (:class:`FindingParser`)."""

from __future__ import annotations

import pytest
from review_gate.findings.finding import RawFinding
from review_gate.findings.parser import FindingParser, MalformedOutputError
from review_gate.sources.models.diff.chunks import ChunkPlanner
from review_gate.sources.models.diff.patch import FilePatch

from tests.scripts.ci.review_gate.fakes import (
    PATCH,
    PATH,
    answer,
    finding,
    head_line,
)

CHUNK = ChunkPlanner(10_000).plan([FilePatch(PATH, "modified", PATCH)])[0]


def parse(content):
    return FindingParser().parse(answer(content), CHUNK)


class TestStrictJson:
    def test_a_findings_object_is_read(self):
        parsed = parse({"findings": [finding(5, "Critical")]})
        assert parsed.findings == (
            RawFinding(PATH, 5, "Critical", "Problem on line 5", "Why.", head_line(5)),
        )

    def test_a_code_fence_and_a_bare_list_are_accepted(self):
        fenced = (
            '```json\n{"findings": ['
            + '{"path": "app/users.py", "line": 8, "severity": "Minor", "title": "t"}'
            + "]}\n```"
        )
        assert parse(fenced).findings[0].line == 8
        assert parse([finding(11)]).findings[0].line == 11

    @pytest.mark.parametrize(
        "content",
        ["I found no problems.", '{"result": []}', '{"findings": "none"}', ""],
    )
    def test_anything_else_is_malformed(self, content):
        with pytest.raises(MalformedOutputError):
            parse(content)

    def test_no_message_is_malformed(self):
        with pytest.raises(MalformedOutputError):
            FindingParser().parse({"choices": []}, CHUNK)


class TestEachFinding:
    def test_a_line_off_the_diff_is_dropped_and_counted(self):
        # Line 99 is not in the hunk; another file is not in the chunk.
        parsed = parse(
            {"findings": [finding(5), finding(99), finding(6, path="other.py")]}
        )
        assert [f.line for f in parsed.findings] == [5]
        assert parsed.off_diff == 2

    def test_an_incomplete_finding_is_dropped_and_counted(self):
        parsed = parse(
            {
                "findings": [
                    finding(5, severity="catastrophic"),
                    finding(5, title=""),
                    finding("five"),
                    finding(True),
                    "not an object",
                    finding("8"),
                ]
            }
        )
        assert [f.line for f in parsed.findings] == [8]
        assert parsed.invalid == 5

    def test_a_git_diff_prefix_or_backticks_on_the_path_still_match(self):
        parsed = parse(
            {"findings": [finding(5, path=f"b/{PATH}"), finding(8, path=f"`./{PATH}`")]}
        )
        assert [f.path for f in parsed.findings] == [PATH, PATH]

    def test_the_base_knows_only_the_four_severity_words(self):
        parser = FindingParser()
        assert [
            parser.severity(w) for w in ("CRITICAL", " major ", "**Minor**", "trivial")
        ] == [
            "Critical",
            "Major",
            "Minor",
            "Trivial",
        ]
        assert parser.severity("high") == "" and parser.severity(3) == ""

    def test_the_same_finding_twice_has_one_key(self):
        a = RawFinding(PATH, 5, "Major", "Use  a Parameterised query.", "")
        b = RawFinding(PATH, 9, "Minor", "use a parameterised query", "")
        assert a.key == b.key

    def test_an_escaped_title_folds_like_the_raw_one(self):
        assert RawFinding.fold("Strip &lt;think&gt; tags") == RawFinding.fold(
            "Strip <think> tags"
        )


class TestModelText:
    def test_html_outside_code_is_escaped(self):
        from review_gate.findings.text import ModelText

        assert ModelText.escape("THINK regex (<think>.*?</think>)") == (
            "THINK regex (&lt;think&gt;.*?&lt;/think&gt;)"
        )

    def test_code_spans_and_fences_stay_literal(self):
        from review_gate.findings.text import ModelText

        text = "Use `<think>` here.\n```py\nx = '<b>'\n```\nnot <b>"
        assert ModelText.escape(text) == (
            "Use `<think>` here.\n```py\nx = '<b>'\n```\nnot &lt;b&gt;"
        )

    def test_a_span_closes_only_on_a_run_of_its_own_length(self):
        from review_gate.findings.text import ModelText

        assert ModelText.escape("``<b>` x") == "``&lt;b&gt;` x"
        assert ModelText.escape("``a`<b>``") == "``a`<b>``"

    def test_no_html_comment_survives_even_in_code(self):
        from review_gate.findings.text import ModelText

        assert "<!--" not in ModelText.escape("`<!-- omnia-llm-finding -->` <!-- x -->")

    def test_parsed_findings_are_escaped(self):
        parser = FindingParser()
        item = finding(
            5, title="Strip <think> tags", body="The <think>.*?</think> regex."
        )
        parsed = parser.finding(item)
        assert parsed is not None
        assert parsed.title == "Strip &lt;think&gt; tags"
        assert parsed.body == "The &lt;think&gt;.*?&lt;/think&gt; regex."
