"""The marks of a card template's fields: which it has, which can be written, and that writing
them changes nothing else."""

from __future__ import annotations

import pytest

from omnia.core.language.notes.template_marks import MarkState, TemplateMarks

_M = 'data-omnia-field="Back"'


def _state(back: str, front: str = "", name: str = "Back") -> MarkState:
    return TemplateMarks(back, front).state(name)


def _marked(back: str, name: str = "Back") -> str:
    return TemplateMarks(back).marking(name)


class TestTheState:
    @pytest.mark.parametrize(
        "back",
        [
            f"<div {_M}>{{{{Back}}}}</div>",
            "<div class=x data-omnia-field=Back>{{edit:Back}}</div>",
            "<DIV DATA-OMNIA-FIELD='Back'>{{Back}}</DIV>",
            # One mark is enough, whatever else shows it.
            f"<p>{{{{Back}}}}</p><div {_M}></div>",
            # A script draws the block, mark and all.
            "<script>box.innerHTML = '<div data-omnia-field=\"Back\">';</script>",
            # All it shows is hidden with the field.
            '<b data-omnia-field-also="Back">{{Back}}</b>',
        ],
    )
    def test_marked(self, back):
        assert _state(back) is MarkState.MARKED

    @pytest.mark.parametrize(
        "back",
        [
            "{{Back}}",
            "{{edit:Back}}",
            "{{furigana:edit:Back}}",
            "{{ Back }}",
            "{{#Back}}{{Back}}{{/Back}}",
            '<div data-omnia-field="Front">{{Front}}</div>{{Back}}',
            f"<!-- <div {_M}> -->{{{{Back}}}}",
            '<b data-omnia-field-also="Back">x</b>{{Back}}',
        ],
    )
    def test_markable(self, back):
        assert _state(back) is MarkState.MARKABLE

    @pytest.mark.parametrize(
        "back",
        [
            '<script>show("{{Back}}")</script>',
            '<img alt="{{Back}}">',
            "<div hidden><p>{{Back}}</p></div>",
            '<div style="color: red; display:none">{{Back}}</div>',
            "<table><tr>{{Back}}</tr></table>",
            "<select>{{Back}}</select>",
        ],
    )
    def test_by_hand(self, back):
        assert _state(back) is MarkState.BY_HAND
        assert _marked(back) == back

    @pytest.mark.parametrize(
        "back",
        [
            "",
            "{{Front}}",
            "{{back}} {{Back 2}}",
            "{{#Back}}yes{{/Back}}{{^Back}}no{{/Back}}",
            "{{type:Back}} {{type:nc:Back}}",
            "{{tts en_US voices=x:Back}}",
            "<audio src='{{Back}}'></audio>",
            "<audio>{{Back}}</audio>",
            "<!-- {{Back}} -->",
            "<style>.a::after { content: '{{Back}}' }</style>",
        ],
    )
    def test_absent(self, back):
        assert _state(back) is MarkState.ABSENT
        assert _marked(back) == back

    def test_the_front_side_counts_only_when_the_back_shows_it(self):
        assert _state("{{FrontSide}}", "<p>{{Back}}</p>") is MarkState.BY_HAND
        assert _state("{{Front}}", "<p>{{Back}}</p>") is MarkState.ABSENT
        assert _state("{{FrontSide}}", f"<p {_M}>{{{{Back}}}}</p>") is MarkState.MARKED

    def test_a_field_the_back_shows_itself_too_can_be_marked(self):
        assert _state("{{FrontSide}}{{Back}}", "{{Back}}") is MarkState.MARKABLE


class TestTheMarkWritten:
    @pytest.mark.parametrize("tag", ["div", "span", "td", "p", "section"])
    def test_an_element_that_holds_only_the_field_carries_it(self, tag):
        back = f'<{tag} class="a">\n  {{{{edit:Back}}}}\n</{tag}>'

        assert _marked(back) == f'<{tag} {_M} class="a">\n  {{{{edit:Back}}}}\n</{tag}>'

    @pytest.mark.parametrize(
        ("back", "marked"),
        [
            ("{{Back}}", f"<div {_M}>{{{{Back}}}}</div>"),
            ("<div>a {{Back}}</div>", f"<div>a <div {_M}>{{{{Back}}}}</div></div>"),
            ("<p>a {{Back}}</p>", f"<p>a <span {_M}>{{{{Back}}}}</span></p>"),
            ("<span>a {{Back}}</span>", f"<span>a <span {_M}>{{{{Back}}}}</span></span>"),
            ("<div><b>{{Back}}</b></div>", f"<div><b><span {_M}>{{{{Back}}}}</span></b></div>"),
            ("<h2>{{Back}}</h2>", f"<h2><span {_M}>{{{{Back}}}}</span></h2>"),
            # The paragraph ended where the list began: a div fits in its item.
            ("<p>a<ul><li>{{Back}}</li></ul>", f"<p>a<ul><li><div {_M}>{{{{Back}}}}</div></li></ul>"),
            # Void and self-closed elements hold nothing.
            ("<img hidden><br/>{{Back}}", f"<img hidden><br/><div {_M}>{{{{Back}}}}</div>"),
            # A comment beside it is kept, so the element holds more than the field.
            ("<div><!--c-->{{Back}}</div>", f"<div><!--c--><div {_M}>{{{{Back}}}}</div></div>"),
            # Another field's block keeps its own mark.
            (
                '<div data-omnia-field="Front">{{Back}}</div>',
                f'<div data-omnia-field="Front"><div {_M}>{{{{Back}}}}</div></div>',
            ),
        ],
    )  # fmt: skip
    def test_anything_else_is_wrapped(self, back, marked):
        assert _marked(back) == marked

    def test_a_conditional_stays_around_the_mark(self):
        assert (
            _marked("<div>{{#Back}}{{Back}}{{/Back}}</div>")
            == f"<div>{{{{#Back}}}}<div {_M}>{{{{Back}}}}</div>{{{{/Back}}}}</div>"
        )

    def test_only_what_is_seen_is_marked_and_the_rest_keeps_every_byte(self):
        back = (
            "{{FrontSide}}\r\n<hr id=answer>\t<!-- {{Back}} -->\r\n"
            '<div title="a > {{Back}}" id=x>{{Back}}</div>\n'
            "<script>if (1 < 2 && a</b) { say('{{Back}}') }</script>\n"
            "<div hidden>{{Back}}<div>{{Back}}</div></div>\n"
            "<audio>{{Back}}</audio>{{type:Back}} {{^Back}}–{{/Back}} & é {{Back}} 1 < 2"
        )
        marked = _marked(back)

        assert marked.count(_M) == 2
        assert f'<div {_M} title="a > {{{{Back}}}}" id=x>' in marked
        assert f"& é <div {_M}>{{{{Back}}}}</div> 1 < 2" in marked
        assert (
            marked.replace(f" {_M} title", " title")
            .replace(f"<div {_M}>{{{{Back}}}}</div>", "{{Back}}")
            .encode()
            == back.encode()
        )

    def test_what_a_follower_shows_is_left_to_it(self):
        back = '<b data-omnia-field-also="Back">{{Back}}</b><p>{{Back}}</p>'

        assert _marked(back) == (
            f'<b data-omnia-field-also="Back">{{{{Back}}}}</b><p {_M}>{{{{Back}}}}</p>'
        )

    def test_the_name_is_escaped_and_read_back(self):
        name = 'Q&A <"it\'s">'
        marked = _marked(f"<p>{{{{{name}}}}}</p>", name)

        assert 'data-omnia-field="Q&amp;A &lt;&quot;it&#x27;s&quot;&gt;"' in marked
        assert _state(marked, name=name) is MarkState.MARKED

    @pytest.mark.parametrize(
        "back", ["{{Back}}", "<p>{{Back}}</p>", "<b>{{Back}} {{Back}}</b>"]
    )
    def test_marked_twice_changes_nothing_more(self, back):
        once = _marked(back)

        assert _state(once) is MarkState.MARKED and _marked(once) == once

    def test_broken_html_is_read_in_good_time(self):
        for back in (
            "<a " * 3000,
            "<!--" * 3000,
            '<a "' * 3000,
            "{{" * 3000,
            "</p>" * 99,
        ):
            assert _state(back) is MarkState.ABSENT  # fmt: skip
