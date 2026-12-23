"""Tests for the word-lookup pure logic (query building, HTML cleaning, field triage, ranking)."""

from __future__ import annotations

import re

import pytest

from omnia.plugins.general.word_lookup.search import (
    KIND_AUDIO,
    KIND_IMAGE,
    KIND_TEXT,
    CardRanking,
    FieldText,
    FieldTriage,
    LookupCard,
    LookupField,
    LookupQuery,
    LookupScope,
)


class TestBuildQuery:
    def test_a_word_alone_is_searched_everywhere(self):
        assert LookupQuery.build(" plunge ") == LookupQuery("plunge")

    def test_scopes_to_note_types(self):
        query = LookupQuery.build("plunge", ["AnkiVocabulary"])

        assert query is not None
        assert query.scopes == (LookupScope("AnkiVocabulary"),)
        assert query.pattern == ""  # no field to match a pattern in

    def test_one_scope_per_note_type(self):
        # One scope per note type, so each can carry its own fields.
        query = LookupQuery.build("plunge", ["A", "B"])

        assert query is not None
        assert query.scopes == (LookupScope("A"), LookupScope("B"))

    def test_ignores_blank_note_type_entries(self):
        query = LookupQuery.build("x", ["", "  ", "A"])

        assert query is not None
        assert query.scopes == (LookupScope("A"),)

    def test_restricts_to_the_configured_search_fields(self):
        query = LookupQuery.build("level", ["V"], {"V": ["Word", "Meaning"]})

        assert query is not None
        assert query.scopes == (LookupScope("V", ("Word", "Meaning")),)
        assert query.field_clause("Word") == '"Word:re:(?i)\\blevel\\b"'

    def test_configured_fields_match_whole_words_not_substrings(self):
        # Measured on a real collection for "port": exact 5 (misses "port of call"),
        # substring 146 (Deport, Portion, Reporter, important…), word boundary 7 — correct.
        query = LookupQuery.build("port", ["V"], {"V": ["Word"]})

        assert query is not None
        assert "*" not in query.pattern  # not a substring search
        assert r"\bport\b" in query.pattern

    def test_field_names_with_spaces_and_parens_stay_quoted(self):
        query = LookupQuery.build("verb", ["V"], {"V": ["Word (part of speech)"]})

        assert query is not None
        assert query.field_clause("Word (part of speech)").startswith(
            '"Word (part of speech):re:'
        )

    def test_unlisted_note_type_still_searches_all_its_fields(self):
        query = LookupQuery.build("x", ["A", "B"], {"A": ["W"]})

        assert query is not None
        assert query.scopes == (LookupScope("A", ("W",)), LookupScope("B"))

    def test_blank_field_entries_are_ignored(self):
        query = LookupQuery.build("x", ["A"], {"A": ["", "  "]})

        assert query is not None
        assert query.scopes == (LookupScope("A"),)

    def test_blank_word_yields_no_query(self):
        assert LookupQuery.build("   ") is None
        assert LookupQuery.build("", ["A"]) is None


# Every character Anki's search reads as syntax: a selection holding one broke the lookup
# (``"``: ``SearchError``) or quietly searched for something else (``a:b``: a field ``a``).
_SYNTAX = ['"', "*", "_", ":", "(", ")", "-", "\\"]


def _regex_anki_reads(clause: str) -> tuple[str, str]:
    """``(field, regex)`` as Anki reads ``"Field:re:regex"``: a ``\\"`` inside is a ``"``."""
    assert clause.startswith('"') and clause.endswith('"')
    field, regex = clause[1:-1].split(":re:", 1)
    return field, regex.replace('\\"', '"')


def _quotes_balance(clause: str) -> bool:
    """Whether the only quotes Anki's reader sees unescaped are the clause's own two."""
    bare, index = [], 0
    while index < len(clause):
        if clause[index] == "\\":
            index += 2
            continue
        if clause[index] == '"':
            bare.append(index)
        index += 1
    return bare == [0, len(clause) - 1]


class TestTheSelectionIsNeverSearchSyntax:
    """The word is kept as selected: Anki escapes it when it writes the search."""

    @pytest.mark.parametrize("char", _SYNTAX)
    def test_the_word_is_kept_unescaped(self, char):
        word = f"a{char}b"

        query = LookupQuery.build(word, ["V"])

        assert query is not None
        assert query.word == word

    @pytest.mark.parametrize("char", _SYNTAX)
    def test_a_field_clause_stays_one_quoted_term(self, char):
        query = LookupQuery.build(f"say {char}hi{char}", ["V"], {"V": ["Word"]})

        assert query is not None
        assert _quotes_balance(query.field_clause("Word"))

    @pytest.mark.parametrize("char", _SYNTAX)
    def test_a_field_clause_finds_the_word_as_written(self, char):
        word = f"a{char}b"
        query = LookupQuery.build(word, ["V"], {"V": ["Word"]}, match_word_forms=False)
        assert query is not None

        _field, regex = _regex_anki_reads(query.field_clause("Word"))

        assert re.search(regex, f"see {word} here")
        assert not re.search(regex, "see axb here")  # no character is a wildcard

    def test_a_field_name_is_escaped_as_anki_writes_one(self):
        query = LookupQuery.build("x", ["V"], {"V": ["Word_1*"]})
        assert query is not None

        field, _regex = _regex_anki_reads(query.field_clause("Word_1*"))

        assert field == "Word\\_1\\*"


class TestStripHtml:
    def test_removes_tags_and_collapses_whitespace(self):
        assert FieldText.strip_html("<div>hello   <b>world</b></div>") == "hello world"

    def test_removes_sound_and_image_refs(self):
        assert (
            FieldText.strip_html('[sound:a.mp3] hi <img src="b.jpg"> there')
            == "hi there"
        )

    def test_unwraps_cloze_to_the_answer(self):
        assert FieldText.strip_html("The {{c1::boy}} ran") == "The boy ran"
        assert FieldText.strip_html("The {{c1::boy::person}} ran") == "The boy ran"

    def test_decodes_common_entities(self):
        assert FieldText.strip_html("a&nbsp;b &amp; c &lt;d&gt;") == "a b & c <d>"

    def test_breaks_become_newlines_not_glued_words(self):
        # They used to become spaces; a list field then read as one blob (see
        # TestLineStructureIsKept). Either way the words must never be glued together.
        assert FieldText.strip_html("one<br>two<br/>three") == "one\ntwo\nthree"
        assert FieldText.strip_html("<p>one</p><p>two</p>") == "one\ntwo"

    def test_empty_input(self):
        assert FieldText.strip_html("") == ""


class TestFieldMedia:
    def test_extracts_audio_and_images(self):
        audio, images = FieldText.media('[sound:w.mp3] x <img src="p.jpg">')
        assert audio == ("w.mp3",) and images == ("p.jpg",)

    def test_handles_none_present(self):
        assert FieldText.media("plain text") == ((), ())

    def test_multiple_refs(self):
        audio, _ = FieldText.media("[sound:a.mp3][sound:b.mp3]")
        assert audio == ("a.mp3", "b.mp3")


class TestTriageFields:
    """The heart: make a 35-field note type readable without hardcoding field names."""

    def test_first_readable_field_becomes_the_title_and_is_not_repeated(self):
        title, fields = FieldTriage.triage(
            [("Word", "plunge"), ("Definition", "to dive")]
        )
        assert title == "plunge"
        assert [f.name for f in fields] == ["Definition"]

    def test_fields_that_are_empty_after_cleaning_sink_to_the_end(self):
        title, fields = FieldTriage.triage(
            [
                ("Word", "plunge"),
                ("Note ID", ""),
                ("Empty markup", "<div></div>"),
                ("Meaning", "lao xuống"),
            ]
        )
        assert title == "plunge"
        # Kept, but last: a client cannot offer to generate a field it was never shown.
        assert [f.name for f in fields] == ["Meaning", "Note ID", "Empty markup"]
        assert [f.is_empty for f in fields] == [False, True, True]

    def test_keeps_note_type_field_order(self):
        _title, fields = FieldTriage.triage(
            [("W", "w"), ("B", "b"), ("A", "a"), ("C", "c")]
        )
        assert [f.name for f in fields] == [
            "B",
            "A",
            "C",
        ]  # authored order, not alphabetical

    def test_caps_the_number_of_fields(self):
        pairs = [("W", "w")] + [(f"F{i}", f"v{i}") for i in range(20)]
        _, fields = FieldTriage.triage(pairs, max_fields=3)
        assert len(fields) == 3

    def test_truncates_long_prose(self):
        _, fields = FieldTriage.triage([("W", "w"), ("Long", "x" * 500)], max_chars=50)
        assert len(fields[0].text) == 50

    def test_media_only_fields_become_badges(self):
        _, fields = FieldTriage.triage(
            [("W", "w"), ("Audio", "[sound:a.mp3]"), ("Image", '<img src="p.jpg">')]
        )
        by_name = {f.name: f for f in fields}
        assert by_name["Audio"].kind == KIND_AUDIO and by_name["Audio"].audio == (
            "a.mp3",
        )
        assert by_name["Image"].kind == KIND_IMAGE and by_name["Image"].images == (
            "p.jpg",
        )

    def test_text_with_media_is_still_text(self):
        _, fields = FieldTriage.triage([("W", "w"), ("Ex", "he dove in [sound:e.mp3]")])
        assert fields[0].kind == KIND_TEXT
        assert fields[0].text == "he dove in"
        assert fields[0].audio == ("e.mp3",)

    def test_hidden_fields_are_never_shown(self):
        title, fields = FieldTriage.triage(
            [("Note ID", "12345"), ("Word", "plunge"), ("Definition", "d")],
            hidden=("note id",),
        )
        assert title == "plunge"  # the hidden bookkeeping field did not steal the title
        assert [f.name for f in fields] == ["Definition"]

    def test_no_readable_field_yields_empty_title(self):
        title, fields = FieldTriage.triage([("Audio", "[sound:a.mp3]")])
        assert title == ""
        assert [f.name for f in fields] == ["Audio"]

    def test_empty_note(self):
        assert FieldTriage.triage([]) == ("", [])


class TestCardState:
    def test_maps_anki_types(self):
        assert CardRanking.card_state(0) == "new"
        assert CardRanking.card_state(1) == "learning"
        assert CardRanking.card_state(2) == "review"
        assert CardRanking.card_state(3) == "relearning"

    def test_unknown_defaults_to_review(self):
        assert CardRanking.card_state(99) == "review"


def _card(title: str, note_id: int = 1) -> LookupCard:
    return LookupCard(note_id=note_id, note_type="T", deck="D", title=title)


class TestRankCards:
    def test_exact_title_match_wins(self):
        ranked = CardRanking.rank([_card("plunger"), _card("plunge")], "plunge")
        assert [c.title for c in ranked] == ["plunge", "plunger"]

    def test_prefix_beats_substring(self):
        ranked = CardRanking.rank([_card("he plunged in"), _card("plunged")], "plunge")
        assert [c.title for c in ranked] == ["plunged", "he plunged in"]

    def test_is_case_insensitive(self):
        ranked = CardRanking.rank([_card("zzz"), _card("Plunge")], "plunge")
        assert ranked[0].title == "Plunge"

    def test_ties_keep_original_order(self):
        cards = [_card("a", 1), _card("b", 2)]
        assert [c.note_id for c in CardRanking.rank(cards, "nomatch")] == [1, 2]

    def test_empty_list(self):
        assert CardRanking.rank([], "x") == []


class TestTitleWithRealWorldNoteTypes:
    """Regressions found by running the real collection through the pipeline."""

    def test_bookkeeping_first_field_does_not_become_the_title(self):
        # AnkiVocabulary's FIRST field is "Note ID" holding a UUID; naively titling on the first
        # readable field made every result read as a UUID.
        title, fields = FieldTriage.triage(
            [
                ("Note ID", "528b8776-d90d-11f0-9d54-838c99ec2e0d"),
                ("Word", "plunge"),
                ("Definition", "to dive"),
            ]
        )
        assert title == "plunge"
        # Note ID stays visible but sinks below real content (ordering, never hiding).
        assert [f.name for f in fields] == ["Definition", "Note ID"]

    def test_numeric_identifier_is_not_a_title_either(self):
        title, _ = FieldTriage.triage([("Note ID", "459"), ("Word", "swim")])
        assert title == "swim"

    def test_the_field_matching_the_word_wins_the_title(self):
        # Even mid-note: the card is titled by the field that IS the word being looked up.
        title, fields = FieldTriage.triage(
            [("Topic", "water sports"), ("Word", "plunge"), ("Def", "d")], word="plunge"
        )
        assert title == "plunge"
        assert "Topic" in [f.name for f in fields]

    def test_match_is_case_insensitive(self):
        title, _ = FieldTriage.triage(
            [("A", "note"), ("Word", "Plunge")], word="plunge"
        )
        assert title == "Plunge"

    def test_falls_back_when_no_field_matches(self):
        title, _ = FieldTriage.triage([("Word", "surf"), ("Def", "d")], word="plunge")
        assert title == "surf"

    def test_all_identifier_note_has_no_title(self):
        title, fields = FieldTriage.triage([("Note ID", "12345"), ("Other", "67890")])
        assert title == ""
        assert len(fields) == 2  # nothing is hidden — ordering only, never visibility


class TestRankingUsesEveryField:
    def test_exact_field_match_outranks_a_mere_mention(self):
        # "surf" merely mentions plunge in a synonyms field; the real "plunge" note must win
        # even though both titles are bookkeeping ids.
        surf = LookupCard(
            note_id=1,
            note_type="T",
            deck="D",
            title="459",
            fields=(LookupField(name="Synonyms", text="dive, plunge, drop"),),
        )
        plunge = LookupCard(
            note_id=2,
            note_type="T",
            deck="D",
            title="460",
            fields=(LookupField(name="Word", text="plunge"),),
        )
        ranked = CardRanking.rank([surf, plunge], "plunge")
        assert [c.note_id for c in ranked] == [2, 1]

    def test_exact_title_still_beats_a_field_match(self):
        titled = LookupCard(note_id=1, note_type="T", deck="D", title="plunge")
        fielded = LookupCard(
            note_id=2,
            note_type="T",
            deck="D",
            title="x",
            fields=(LookupField(name="Word", text="plunge"),),
        )
        assert [c.note_id for c in CardRanking.rank([fielded, titled], "plunge")] == [
            1,
            2,
        ]


class TestLooksLikeIdentifier:
    def test_detects_identifier_shapes(self):
        assert FieldText.looks_like_identifier("12345")
        assert FieldText.looks_like_identifier("528b8776-d90d-11f0-9d54-838c99ec2e0d")
        assert FieldText.looks_like_identifier("a3f9c2d10b4e6f88")

    def test_real_content_is_not_an_identifier(self):
        assert not FieldText.looks_like_identifier("plunge")
        assert not FieldText.looks_like_identifier("to dive in")
        assert not FieldText.looks_like_identifier("")


class TestIdentifierFieldsSinkButStayVisible:
    def test_identifier_fields_move_to_the_end(self):
        _title, fields = FieldTriage.triage(
            [("Word", "plunge"), ("Note ID", "3113"), ("Definition", "to dive")]
        )
        # ordering changed, nothing removed
        assert [f.name for f in fields] == ["Definition", "Note ID"]

    def test_ordering_is_otherwise_preserved(self):
        _title, fields = FieldTriage.triage(
            [("W", "w"), ("B", "b"), ("A", "a"), ("Id", "42")]
        )
        assert [f.name for f in fields] == ["B", "A", "Id"]


class TestExplicitDisplayFields:
    """A per-note-type field list overrides the automatic pick, order included."""

    PAIRS = [
        ("Note ID", "1"),
        ("Word", "plunge"),
        ("Definition", "to dive"),
        ("Meaning (vi)", "lao xuống"),
        ("Example 1", "he plunged in"),
    ]

    def test_shows_only_the_listed_fields_in_the_listed_order(self):
        title, fields = FieldTriage.triage(
            self.PAIRS, word="plunge", only=("Meaning (vi)", "Definition")
        )
        assert title == "plunge"
        assert [f.name for f in fields] == ["Meaning (vi)", "Definition"]

    def test_is_case_insensitive_about_field_names(self):
        _title, fields = FieldTriage.triage(
            self.PAIRS, word="plunge", only=("definition",)
        )
        assert [f.name for f in fields] == ["Definition"]

    def test_unknown_field_names_are_skipped(self):
        _title, fields = FieldTriage.triage(
            self.PAIRS, word="plunge", only=("Definition", "Nope")
        )
        assert [f.name for f in fields] == ["Definition"]

    def test_max_fields_does_not_truncate_an_explicit_list(self):
        # The list IS the user's choice; capping it would silently drop what they asked for.
        _title, fields = FieldTriage.triage(
            self.PAIRS,
            word="plunge",
            only=("Definition", "Meaning (vi)", "Example 1"),
            max_fields=1,
        )
        assert len(fields) == 3

    def test_empty_list_falls_back_to_the_automatic_pick(self):
        _title, auto = FieldTriage.triage(self.PAIRS, word="plunge")
        _title2, explicit_empty = FieldTriage.triage(self.PAIRS, word="plunge", only=())
        assert [f.name for f in auto] == [f.name for f in explicit_empty]


class TestVariantsInTheQuery:
    def test_forms_are_one_alternation(self):
        query = LookupQuery.build("loved", ["V"], {"V": ["Word"]})

        assert query is not None
        assert "(?:" in query.pattern and "love" in query.pattern
        clause = query.field_clause("Word")
        assert clause.count("Word:re:") == 1  # one clause, not one per form

    def test_can_be_switched_off(self):
        query = LookupQuery.build(
            "loved", ["V"], {"V": ["Word"]}, match_word_forms=False
        )

        assert query is not None
        assert "(?:" not in query.pattern
        assert r"\bloved\b" in query.pattern


class TestLineStructureIsKept:
    """A field that lists one entry per <br> must not collapse into one blob."""

    RAW = (
        "crawl along + N: bò dọc theo  <br>crawl out of + Sth: thoát ra khỏi  "
        "<br>crawl up + N: bò lên  "
    )

    def test_br_becomes_a_newline(self):
        assert FieldText.strip_html(self.RAW).split("\n") == [
            "crawl along + N: bò dọc theo",
            "crawl out of + Sth: thoát ra khỏi",
            "crawl up + N: bò lên",
        ]

    def test_closing_block_tags_also_break_the_line(self):
        assert FieldText.strip_html("<div>one</div><div>two</div>") == "one\ntwo"
        assert FieldText.strip_html("<li>a</li><li>b</li>") == "a\nb"

    def test_a_plain_sentence_stays_on_one_line(self):
        assert FieldText.strip_html("<div>hello   <b>world</b></div>") == "hello world"

    def test_blank_lines_are_collapsed(self):
        assert FieldText.strip_html("a<br><br><br>b") == "a\nb"

    def test_each_line_is_trimmed(self):
        assert FieldText.strip_html("  a  <br>   b   ") == "a\nb"


class TestEmptyFieldsAreVisibleButLast:
    """A never-filled field is the one most worth generating, so it may not be invisible.

    It used to be dropped, which made "regenerate this field" impossible to offer for exactly
    the field that needed it. It is kept now — but always behind everything that has content,
    because ``max_fields`` caps the list and a blank must never take a real field's slot.
    """

    def test_an_empty_field_never_pushes_out_a_field_with_content(self):
        pairs = [("Word", "plunge"), ("Blank", ""), ("Meaning", "m"), ("Example", "e")]

        _title, fields = FieldTriage.triage(pairs, max_fields=2)

        assert [f.name for f in fields] == ["Meaning", "Example"]

    def test_the_blank_is_shown_once_there_is_room(self):
        pairs = [("Word", "plunge"), ("Blank", ""), ("Meaning", "m")]

        _title, fields = FieldTriage.triage(pairs, max_fields=2)

        assert [f.name for f in fields] == ["Meaning", "Blank"]

    def test_an_empty_field_carries_no_text_or_media(self):
        _title, fields = FieldTriage.triage([("Word", "w"), ("Blank", "<div></div>")])

        blank = fields[-1]
        assert (blank.text, blank.audio, blank.images) == ("", (), ())
        assert blank.is_empty is True

    def test_an_explicitly_listed_field_is_shown_even_when_empty(self):
        """The whole point: the user lists Definition, the note has none, they want it filled."""
        pairs = [("Word", "plunge"), ("Definition", "")]

        _title, fields = FieldTriage.triage(pairs, word="plunge", only=("Definition",))

        assert [f.name for f in fields] == ["Definition"]
        assert fields[0].is_empty is True

    def test_a_hidden_field_is_still_removed_entirely(self):
        """Hiding is the user's explicit choice; sinking empties is only a ranking rule."""
        pairs = [("Word", "plunge"), ("Secret", ""), ("Meaning", "m")]

        _title, fields = FieldTriage.triage(pairs, hidden=("secret",))

        assert [f.name for f in fields] == ["Meaning"]

    def test_a_media_only_field_is_not_empty(self):
        _title, fields = FieldTriage.triage([("W", "w"), ("Audio", "[sound:a.mp3]")])

        assert fields[0].is_empty is False

    def test_empties_sort_after_identifier_fields(self):
        pairs = [("Word", "plunge"), ("Blank", ""), ("Note ID", "3113"), ("Def", "d")]

        _title, fields = FieldTriage.triage(pairs)

        assert [f.name for f in fields] == ["Def", "Note ID", "Blank"]


class TestFieldFromRaw:
    """One cleaning path, shared by the lookup's triage and the post-generation read-back."""

    def test_it_cleans_markup_and_collects_media(self):
        field = LookupField.from_raw("Ex", 'he dove in [sound:e.mp3] <img src="p.jpg">')

        assert field.text == "he dove in"
        assert (field.audio, field.images) == (("e.mp3",), ("p.jpg",))
        assert field.kind == KIND_TEXT

    def test_it_truncates_to_the_same_budget_triage_uses(self):
        long_field = LookupField.from_raw("Long", "x" * 500, max_chars=50)

        assert len(long_field.text) == 50

    def test_a_blank_value_is_an_empty_field(self):
        assert LookupField.from_raw("Blank", "").is_empty is True


class TestAWideNoteTypeStillShowsSomethingToGenerate:
    """The blank is the reason the panel has a generate button at all.

    Sinking blanks and then truncating is right until the note type is wide: the deck this was
    built for has 35 fields, and with ten of them filled and the default budget of eight the
    panel came back with eight filled fields and no blanks — so the field somebody opened it to
    generate was invisible on exactly the note types the feature was pitched for.
    """

    def _wide(self, filled: int, blanks: int):
        pairs = [("Word", "plunge")]
        pairs += [(f"Filled {i}", f"value {i}") for i in range(filled)]
        pairs += [(f"Blank {i}", "") for i in range(blanks)]
        return pairs

    def test_a_quarter_of_the_budget_is_kept_for_blanks(self):
        _title, fields = FieldTriage.triage(
            self._wide(filled=10, blanks=25), max_fields=8
        )

        names = [f.name for f in fields]
        assert len(names) == 8
        assert sum(1 for f in fields if f.is_empty) == 2
        assert sum(1 for f in fields if not f.is_empty) == 6

    def test_the_blanks_come_after_the_fields_with_content(self):
        _title, fields = FieldTriage.triage(
            self._wide(filled=10, blanks=25), max_fields=8
        )

        assert [f.is_empty for f in fields] == [False] * 6 + [True] * 2

    def test_a_budget_too_small_to_spare_a_seat_reserves_none(self):
        # Below four there is no room to spend without losing something showable.
        _title, fields = FieldTriage.triage(
            self._wide(filled=10, blanks=25), max_fields=3
        )

        assert [f.is_empty for f in fields] == [False, False, False]

    def test_a_note_type_with_no_blanks_is_unaffected(self):
        _title, fields = FieldTriage.triage(
            self._wide(filled=10, blanks=0), max_fields=8
        )

        assert len(fields) == 8
        assert not any(f.is_empty for f in fields)
