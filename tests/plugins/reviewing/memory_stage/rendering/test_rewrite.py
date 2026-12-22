"""The in-memory template copy: fields swapped, a typing box added (pure)."""

from __future__ import annotations

from omnia.core.language.notes.field_kind import KIND_AUDIO, KIND_TEXT
from omnia.plugins.reviewing.memory_stage.asking.template_spec import (
    IMPLIED_ANY,
    SwapLink,
    SwapPair,
)
from omnia.plugins.reviewing.memory_stage.rendering import (
    MASK_FILTER,
    FieldSwap,
    TemplateRewriter,
)

_REWRITER = TemplateRewriter()

#: AnkiVocabulary's fields around the definition and the first example.
_FIELDS = [
    "Word",
    "Definition",
    "Definition (audio)",
    "Definition (audio filename)",
    "Definition (cloze)",
    "Definition (cloze audio)",
    "Definition (cloze audio filename)",
    "Meaning (vi)",
    "Example 1",
    "Example 1 (audio)",
    "Example 1 (audio filename)",
    "Example 1 (cloze)",
    "Example 1 (cloze audio)",
    "Example 1 (cloze audio filename)",
]
_KINDS = {
    "Definition": KIND_TEXT,
    "Definition (audio)": KIND_AUDIO,
    "Definition (audio filename)": KIND_AUDIO,
    "Definition (cloze)": KIND_TEXT,
    "Definition (cloze audio)": KIND_AUDIO,
    "Definition (cloze audio filename)": KIND_AUDIO,
    "Example 1": KIND_TEXT,
    "Example 1 (audio)": KIND_AUDIO,
    "Example 1 (audio filename)": KIND_AUDIO,
    "Example 1 (cloze)": KIND_TEXT,
    "Example 1 (cloze audio)": KIND_AUDIO,
    "Example 1 (cloze audio filename)": KIND_AUDIO,
}
#: The mean2word front's lines that use the definition (sample.md, AnkiVocabulary 1.1).
_MEAN2WORD_FRONT = """<div class="nghia">{{edit:hint:Meaning (vi)}}</div>
<div class="definition">{{#Definition (cloze)}}{{edit:Definition (cloze)}}{{/Definition (cloze)}}{{^Definition (cloze)}}{{edit:Definition}}{{/Definition (cloze)}}</div>
{{type:Word}}
{{#Definition (cloze audio filename)}}
<button id="fDef" data-file="{{text:Definition (cloze audio filename)}}">Definition</button>
{{/Definition (cloze audio filename)}}
{{^Definition (cloze audio filename)}}{{#Definition (audio filename)}}
<button id="fDef" data-file="{{text:Definition (audio filename)}}">Definition</button>
{{/Definition (audio filename)}}{{/Definition (cloze audio filename)}}"""


def _swap(**kwargs) -> FieldSwap:
    return FieldSwap.companions(
        _FIELDS, "Definition", "Example 1", kinds=_KINDS, **kwargs
    )


class TestCompanions:
    def test_the_field_and_each_companion_the_other_has(self):
        pairs = dict(_swap().pairs)
        assert pairs == {
            "Definition": "Example 1",
            "Definition (audio)": "Example 1 (audio)",
            "Definition (audio filename)": "Example 1 (audio filename)",
            "Definition (cloze)": "Example 1 (cloze)",
            "Definition (cloze audio)": "Example 1 (cloze audio)",
            "Definition (cloze audio filename)": "Example 1 (cloze audio filename)",
        }

    def test_the_mask_is_only_on_text_targets(self):
        assert _swap(mask=True).masked == {"Example 1", "Example 1 (cloze)"}
        assert _swap().masked == frozenset()

    def test_audio_only_keeps_the_audio_pairs(self):
        pairs = dict(_swap(audio_only=True).pairs)
        assert "Definition" not in pairs and "Definition (cloze)" not in pairs
        assert pairs["Definition (audio filename)"] == "Example 1 (audio filename)"

    def test_audio_only_keeps_a_pair_of_html5_audio_fields(self):
        # ADR-102: one "(audio)" field holding <audio src> is audio, so the back's swap stays.
        from omnia.core.language.notes import AudioTag, FieldKind

        fields = ["Definition", "Definition (audio)", "Example 1", "Example 1 (audio)"]
        values = {
            "Definition": "able to recover",
            "Definition (audio)": AudioTag.html5("d.mp3"),
            "Example 1": "She was resilient.",
            "Example 1 (audio)": AudioTag.html5("e.mp3"),
        }
        kinds = {name: FieldKind.of(value) for name, value in values.items()}
        swap = FieldSwap.companions(
            fields, "Definition", "Example 1", kinds=kinds, audio_only=True
        )

        assert swap.pairs == (("Definition (audio)", "Example 1 (audio)"),)

    def test_held_by_drops_what_the_note_leaves_empty(self):
        note = {"Example 1": "She was resilient.", "Example 1 (cloze)": "", "Word": "x"}
        held = _swap(mask=True).held_by(note)
        assert held.pairs == (("Definition", "Example 1"),)
        assert held.masked == {"Example 1"}

    def test_a_two_way_exchange_with_one_side_empty_swaps_neither_way(self):
        swap = FieldSwap(
            (("Front", "Back"), ("Back", "Front"), ("A", "B")), frozenset()
        )

        held = swap.held_by({"Front": "", "Back": "word", "B": "x"})

        assert held.pairs == (("A", "B"),)
        assert swap.held_by({"Front": "q", "Back": "a"}).pairs == (
            ("Front", "Back"),
            ("Back", "Front"),
        )

    def test_a_missing_field_swaps_nothing(self):
        swap = FieldSwap.companions(["A"], "A", "B", kinds={})
        assert swap.is_empty


class TestAGroup:
    """A swap group: its pair and its linked pairs, each one way or both ways."""

    def test_only_what_it_names_one_way(self):
        group = SwapPair(
            "Definition",
            "Example 1",
            links=(SwapLink("Definition (audio)", "Example 1 (audio)"),),
        )
        swap = FieldSwap.of_group(group, _FIELDS, kinds={})

        assert swap.pairs == (
            ("Definition", "Example 1"),
            ("Definition (audio)", "Example 1 (audio)"),
        )
        # No companion it does not name (Definition (cloze) stays).
        out = _REWRITER.swap("{{Definition}}{{Definition (cloze)}}{{Example 1}}", swap)
        assert out == "{{Example 1}}{{Definition (cloze)}}{{Example 1}}"

    def test_both_ways_each_takes_the_others_place(self):
        group = SwapPair("Example 1 (audio)", "Example 2 (audio)", both=True)
        swap = FieldSwap.of_group(group, [*_FIELDS, "Example 2 (audio)"], kinds={})

        out = _REWRITER.swap("{{Example 1 (audio)}}|{{Example 2 (audio)}}", swap)

        assert out == "{{Example 2 (audio)}}|{{Example 1 (audio)}}"

    def test_a_group_stored_before_links_swaps_its_companions(self):
        group = SwapPair("Definition", "Example 1", implied=IMPLIED_ANY)
        implied = FieldSwap.of_group(group, _FIELDS, kinds={})
        assert ("Definition (audio)", "Example 1 (audio)") in implied.pairs

    def test_the_mask_is_on_text_targets_both_ways(self):
        group = SwapPair("Definition", "Example 1", both=True)
        kinds = {"Definition": KIND_TEXT, "Example 1": KIND_TEXT}
        swap = FieldSwap.of_group(group, _FIELDS, kinds=kinds, mask=True)
        assert swap.masked == {"Definition", "Example 1"}


class TestMarkupFields:
    def test_a_field_in_an_attribute_or_a_script_is_markup(self):
        source = (
            '<audio src="{{Clip}}"></audio><span>{{Text}}</span>'
            "<script>var w = '{{Word}}';</script>{{#Note}}x{{/Note}}"
            "<style>.w::after { content: '{{Mark}}'; }</style>"
        )
        assert TemplateRewriter.markup_fields(source) == {"Clip", "Word", "Mark"}

    def test_a_type_or_cloze_use_in_markup_is_left_out(self):
        """A swap leaves ``type:`` and ``cloze:`` uses as they are, so they block nothing."""
        source = (
            "<script>var t = '{{type:Word}}', c = '{{cloze:Text}}';</script>"
            '<div title="{{text:Clip}}"></div>'
        )
        assert TemplateRewriter.markup_fields(source) == {"Clip"}


class TestSwap:
    def test_fields_sections_filters_and_attributes(self):
        out = _REWRITER.swap(
            _MEAN2WORD_FRONT, _swap(mask=True).held_by(dict.fromkeys(_FIELDS, "x"))
        )
        assert "{{#Example 1 (cloze)}}" in out and "{{/Example 1 (cloze)}}" in out
        assert "{{^Example 1 (cloze)}}" in out
        assert f"{{{{{MASK_FILTER}:edit:Example 1 (cloze)}}}}" in out
        assert f"{{{{{MASK_FILTER}:edit:Example 1}}}}" in out
        assert 'data-file="{{text:Example 1 (cloze audio filename)}}"' in out
        assert 'data-file="{{text:Example 1 (audio filename)}}"' in out
        assert "{{edit:hint:Meaning (vi)}}" in out and "{{type:Word}}" in out
        assert "Definition}}" not in out.replace("Meaning", "")

    def test_type_and_cloze_uses_are_left_alone(self):
        source = "{{type:Definition}} {{cloze:Definition}} {{Definition}}"
        out = _REWRITER.swap(source, FieldSwap((("Definition", "Example 1"),)))
        assert out == "{{type:Definition}} {{cloze:Definition}} {{Example 1}}"

    def test_nothing_to_swap_is_the_source(self):
        assert _REWRITER.swap("{{Definition}}", FieldSwap()) == "{{Definition}}"


class TestTypeBox:
    def test_added_once(self):
        once = _REWRITER.add_type_box("{{Definition}}", "Word")
        assert once == "{{Definition}}\n{{type:Word}}"
        assert _REWRITER.add_type_box(once, "Word") == once

    def test_an_existing_box_counts_with_its_modifiers(self):
        assert TemplateRewriter.has_type_box("{{type:nc:Word}}", "Word")
        assert not TemplateRewriter.has_type_box("{{type:Other}}", "Word")


class TestShownFields:
    def test_type_cloze_and_sections_are_not_shown(self):
        assert TemplateRewriter.shown_fields("{{type:Definition}}") == []
        assert TemplateRewriter.shown_fields("{{#Definition}}x{{/Definition}}") == []
        assert TemplateRewriter.shown_fields("{{type:Definition}}{{Definition}}") == [
            "Definition"
        ]

    def test_filters_are_read_through_and_each_field_listed_once(self):
        source = (
            "{{text:A (audio filename)}} {{edit:hint:B}} {{A (audio filename)}} {{B}}"
        )
        assert TemplateRewriter.shown_fields(source) == ["A (audio filename)", "B"]
