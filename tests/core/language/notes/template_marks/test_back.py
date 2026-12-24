"""The marks of a card template's fields: what can be marked, and that the marks written are
exactly the ones asked for, with nothing else changed."""

from __future__ import annotations

import pytest

from omnia.core.language.notes.template_marks import MarkState, TemplateMarks

_M = 'data-omnia-field="Back"'
_F = 'data-omnia-field-also="Back"'


def _wrap(name: str = "Back", mark: str = _M) -> str:
    return (
        f'<span data-omnia-wrap {mark} style="display:contents">{{{{{name}}}}}</span>'
    )


def _state(back: str, front: str = "", name: str = "Back") -> MarkState:
    return TemplateMarks(back, front).state(name)


def _marked(back: str, *names: str, **hide_with: list[str]) -> str:
    return TemplateMarks(back).marked(names or ("Back",), hide_with)


class TestTheState:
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
            # Marked already, by whoever: it is Omnia's to mark.
            f"<div {_M}>{{{{Back}}}}</div>",
            f"<b {_F}>{{{{Back}}}}</b>",
        ],
    )
    def test_markable(self, back):
        assert _state(back) is MarkState.MARKABLE

    @pytest.mark.parametrize(
        "back",
        [
            f"<div {_M}></div><script>fill('{{{{Back}}}}')</script>",
            "<DIV DATA-OMNIA-FIELD='Back'></DIV>",
            # A script draws the block, mark and all.
            '<script>box.innerHTML = \'<div class="a" data-omnia-field="Back">\';</script>',
            "<script>box.setAttribute('data-omnia-field', 'Back')</script>",
            '<script>box.dataset.omniaField = "Back"</script>',
        ],
    )
    def test_marked_by_its_author_where_omnia_cannot(self, back):
        assert _state(back) is MarkState.MARKED
        assert _marked(back) == back

    @pytest.mark.parametrize(
        "back",
        [
            '<script>show("{{Back}}")</script>',
            # A script that only looks for the mark puts none on the page.
            "<script>find('[data-omnia-field=\"Back\"]').text = '{{Back}}'</script>",
            '<img alt="{{Back}}">',
            "<div hidden><p>{{Back}}</p></div>",
            '<div style="color: red; display:none">{{Back}}</div>',
            "<table><tr>{{Back}}</tr></table>",
            "<select>{{Back}}</select>",
            # Inside the tag, as a browser reads it: not in the card's text.
            "<img alt=it's {{Back}}>",
            '<img alt="{{Back}}',
            "<b {{Back}}",
        ],
    )
    def test_out_of_reach(self, back):
        assert _state(back) is MarkState.OUT_OF_REACH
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
        front = "<p>{{Back}}</p>"

        assert _state("{{FrontSide}}", front) is MarkState.OUT_OF_REACH
        assert _state("{{Front}}", front) is MarkState.ABSENT
        assert _state("{{FrontSide}}{{Back}}", front) is MarkState.MARKABLE
        assert _state("{{FrontSide}}", f"<p {_M}>x</p>") is MarkState.MARKED


class TestTheMarkWritten:
    @pytest.mark.parametrize("tag", ["div", "span", "td", "p", "li", "h2", "ul"])
    def test_an_element_that_holds_only_the_field_carries_it(self, tag):
        back = f'<{tag} class="a">\n  {{{{edit:Back}}}}\n</{tag}>'

        assert _marked(back) == f'<{tag} {_M} class="a">\n  {{{{edit:Back}}}}\n</{tag}>'

    @pytest.mark.parametrize(
        "around",
        ["<!--c-->{}", "{{{{#Back}}}}{}{{{{/Back}}}}", "{{{{#Hint}}}} {}{{{{/Hint}}}}"],
    )
    def test_what_shows_nothing_beside_it_changes_nothing(self, around):
        back = f"<div>{around.format('{{Back}}')}</div>"

        assert _marked(back) == back.replace("<div>", f"<div {_M}>")

    @pytest.mark.parametrize(
        "around",
        [
            "{}",
            "<div>a {}</div>",
            "<p>a {}</p>",
            "<h2>a {}</h2>",
            "<ul>{}<li>a</li></ul>",
            "<img hidden><br/>{}",
            "<div>{}{{{{type:Back}}}}</div>",
        ],
    )
    def test_anything_else_is_wrapped_in_a_box_that_takes_no_room(self, around):
        assert _marked(around.format("{{Back}}")) == around.format(_wrap())

    def test_a_field_in_several_places_has_one_block_and_followers(self):
        back = "<p>{{Back}}</p>a {{Back}}<b>{{edit:Back}}</b>"

        assert _marked(back) == (
            f"<p {_M}>{{{{Back}}}}</p>a {_wrap(mark=_F)}<b {_F}>{{{{edit:Back}}}}</b>"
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

        assert f'<div {_M} title="a > {{{{Back}}}}" id=x>' in marked
        assert f"& é {_wrap(mark=_F)} 1 < 2" in marked
        assert (
            marked.replace(f" {_M} title", " title")
            .replace(_wrap(mark=_F), "{{Back}}")
            .encode()
            == back.encode()
        )

    def test_the_name_is_escaped_and_read_back(self):
        name = 'Q&A <"it\'s">'
        back = f"<p>{{{{{name}}}}}</p>"
        marked = _marked(back, name)

        assert 'data-omnia-field="Q&amp;A &lt;&quot;it&#x27;s&quot;&gt;"' in marked
        assert TemplateMarks(marked).marked(()) == back

    @pytest.mark.parametrize(
        "back", ["{{Back}}", "<p>{{Back}}</p>", "<b>{{Back}} {{Back}}</b>"]
    )
    def test_marked_twice_changes_nothing_more(self, back):
        once = _marked(back)

        assert _marked(once) == once
        # A field no longer asked for leaves no trace.
        assert TemplateMarks(once).marked(()) == back

    def test_marks_written_by_hand_give_way_to_omnias(self):
        back = f"<div class=x data-omnia-field=Back><b>B</b> {{{{Back}}}}</div><i {_F}>a</i>"

        assert _marked(back) == f"<div class=x><b>B</b> {_wrap()}</div><i>a</i>"

    def test_broken_html_is_read_in_good_time(self):
        for back in (
            "<a " * 3000,
            "<!--" * 3000,
            '<a "' * 3000,
            '<a b="' * 3000,
            "<a = " * 3000,
            "<b>" * 1500,
            "{{" * 3000,
            "</p>" * 99,
        ):
            assert _state(back) is MarkState.ABSENT


class TestWhatHidesWithIt:
    def test_the_blocks_chosen_follow_the_field(self):
        back = '<p>{{Back}}</p><b class="hint">≈</b><i id=n>{{Note}}</i>{{Hint}}'

        assert _marked(back, Back=["b.hint", "#n", "{{Hint}}", "#gone"]) == (
            f'<p {_M}>{{{{Back}}}}</p><b {_F} class="hint">≈</b>'
            f"<i {_F} id=n>{{{{Note}}}}</i>{_wrap('Hint', _F)}"
        )

    def test_a_block_shared_by_two_fields_follows_both(self):
        back = "<p>{{A}}</p><p>{{B}}</p><i id=n>x</i>"

        marked = _marked(back, "A", "B", A=["#n"], B=["#n"])

        assert '<i data-omnia-field-also="A:B" id=n>' in marked

    def test_the_block_around_the_field_becomes_its_block(self):
        back = "<div id=box><b>Back</b>: {{Back}}, {{Back}}</div>"

        assert _marked(back, Back=["#box"]) == back.replace("<div", f"<div {_M}")

    def test_a_box_two_fields_choose_is_the_first_ones(self):
        back = "<div id=box><p>{{A}}</p><p>{{B}}</p></div>"

        assert _marked(back, "A", "B", A=["#box"], B=["#box"]) == (
            '<div data-omnia-field="A" id=box><p>{{A}}</p>'
            '<p data-omnia-field="B">{{B}}</p></div>'
        )

    def test_a_fields_own_block_never_follows_another(self):
        back = "<p id=a>{{A}}</p><p id=b>{{B}}</p>"

        assert "also" not in _marked(back, "A", "B", A=["#b"])

    def test_a_dropped_choice_leaves_no_trace(self):
        back = "<p>{{Back}}</p><b id=n>≈</b>"
        chosen = _marked(back, Back=["#n"])

        assert _marked(chosen) == _marked(back)

    def test_it_works_for_a_field_its_author_marked(self):
        back = f"<div {_M}></div><b id=n>≈</b>"

        assert _marked(back, Back=["#n"]) == f"<div {_M}></div><b {_F} id=n>≈</b>"
