"""A model's answer as a field holds it: gaps stay gaps, data stays data."""

from __future__ import annotations

import json

import pytest

from omnia.plugins.intelligence.smart_notes.engine.batching.chunked.chunk_task import (
    produced,
)
from omnia.plugins.intelligence.smart_notes.engine.markdown import (
    answer_to_html,
    convert_markdown_to_html,
)


class TestAGapToFillIn:
    @pytest.mark.parametrize(
        "text", ["act ___ when", "_____", "He ___, she ____.", "(___)"]
    )
    def test_is_not_emphasis(self, text):
        assert convert_markdown_to_html(text) == text

    def test_emphasis_around_it_still_works(self):
        assert (
            convert_markdown_to_html("**b** ___ _c_")
            == "<strong>b</strong> ___ <em>c</em>"
        )


class TestAnAnswerThatIsData:
    _DATA = {"family": {"sentence": "act ___ when *you* do", "options": ["a", "b"]}}

    @pytest.mark.parametrize("fence", ["", "json", "JSON"])
    @pytest.mark.parametrize("indent", [None, 2])
    def test_is_kept_as_json_on_one_line_without_its_fence(self, fence, indent):
        body = json.dumps(self._DATA, indent=indent)
        answer = f"```{fence}\n{body}\n```"

        for made in (answer_to_html(answer), answer_to_html(body)):
            assert json.loads(made) == self._DATA
            assert "\n" not in made and "<" not in made and "&nbsp;" not in made

    def test_a_batched_answer_reads_the_same(self):
        made = produced(f"```json\n{json.dumps(self._DATA, indent=2)}\n```").produced

        assert made is not None and json.loads(str(made.text)) == self._DATA

    def test_vietnamese_stays_readable(self):
        assert answer_to_html('{"vi": "động mạch"}') == '{"vi": "động mạch"}'


class TestAnyOtherAnswer:
    @pytest.mark.parametrize(
        ("answer", "html"),
        [
            ("a\nb", "a<br>b"),
            ("5", "5"),
            ("```python\nx = 1\n```", "```python<br>x = 1<br>```"),
            ('{"broken": ', '{"broken": '),
        ],
    )
    def test_is_text(self, answer, html):
        assert answer_to_html(answer) == html
