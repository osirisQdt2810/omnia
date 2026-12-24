"""The blocks a learner picks from: which are offered, what each is called, and that its key
finds it again."""

from __future__ import annotations

from omnia.core.language.notes.template_marks import TemplateBlock, TemplateMarks


def _offered(back: str, name: str = "Syn") -> list[tuple[str, str]]:
    return [(b.key, b.label) for b in TemplateMarks(back).blocks(name)]


class TestTheBlocksOffered:
    def test_each_block_by_what_it_says(self):
        back = (
            "<p>{{Syn}}</p><div class='hint small'><b>≈</b> <span class=w></span></div>"
            "<i id=note>Note {{Note}}</i> {{Audio}}"
        )

        assert _offered(back) == [
            ("div.hint.small", "≈"),
            ("span.w", "span.w"),
            ("#note", "Note Note"),
            ("{{Audio}}", "Audio"),
        ]

    def test_the_block_around_the_field_is_offered_but_not_its_own(self):
        back = "<div id=box><b>Synonyms</b><p>{{Syn}}</p></div>"

        assert [key for key, _ in _offered(back)] == ["#box", "b"]

    def test_one_around_the_field_that_says_nothing_else_is_not_offered(self):
        assert _offered("<div class=cell><p class=box>{{Syn}}</p></div>") == []

    def test_what_the_card_does_not_show_is_not_offered(self):
        back = (
            "{{FrontSide}}<p>{{Syn}}</p><b hidden>x</b><i></i><!-- <u>x</u> -->"
            "<script>'<b>x</b>'</script><audio class=a>x</audio><hr class=x>"
        )

        assert _offered(back) == []

    def test_blocks_alike_are_told_apart(self):
        back = "<p>{{Syn}}</p><b class=x>one</b><b class=x>two</b><b class=x>two</b>"

        assert [key for key, _ in _offered(back)] == [
            "b.x[one]",
            "b.x[two]",
            "b.x[two]~2",
        ]

    def test_empty_blocks_alike_are_spacers(self):
        back = "<p>{{Syn}}</p><b class=gap></b><b class=gap></b><b class=list></b>"

        assert [key for key, _ in _offered(back)] == ["b.list"]

    def test_a_long_block_is_cut_short(self):
        ((_, label),) = _offered("<p>{{Syn}}</p><b>" + "word " * 40 + "</b>")

        assert len(label) == 48 and label.endswith("…")

    def test_nothing_hides_with_a_field_that_cannot_be_hidden(self):
        assert _offered("<b>x</b><script>'{{Syn}}'</script>") == []

    def test_what_a_field_fills_in_is_no_name(self):
        back = '<p>{{Syn}}</p><b id="x{{Id}}" class="{{Kind}} y">a</b>'

        assert _offered(back) == [("b.y", "a")]


class TestAKey:
    def test_it_finds_its_block_in_a_marked_template_too(self):
        back = "<p>{{Syn}}</p><b class=x>one</b><b class=x>two</b>"
        chosen = {"Syn": ["b.x[two]"]}
        marked = TemplateMarks(back).marked(["Syn"], chosen)

        assert '<b class=x>one</b><b data-omnia-field-also="Syn" class=x>two' in marked
        assert TemplateMarks(marked).blocks("Syn") == TemplateMarks(back).blocks("Syn")
        assert TemplateMarks(marked).marked(["Syn"], chosen) == marked

    def test_a_bare_name_is_every_block_alike(self):
        back = "<p>{{Syn}}</p><b class=x>one</b><b class=x>two</b>"
        marked = TemplateMarks(back).marked(["Syn"], {"Syn": ["b.x"]})

        assert marked.count("data-omnia-field-also") == 2

    def test_a_block_is_a_key_and_a_label(self):
        assert TemplateMarks("{{Syn}}<b>x</b>").blocks("Syn") == [
            TemplateBlock("b", "x")
        ]
