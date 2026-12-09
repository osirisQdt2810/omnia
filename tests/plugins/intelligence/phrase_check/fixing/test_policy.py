"""What a rule writes: decided before the model is asked, and after it answers."""

from __future__ import annotations

from omnia.plugins.intelligence.phrase_check.fixing import (
    MARK_CLASS,
    WHEN_OVERWRITE,
    WRITE_MARKED,
    FieldFix,
    FixPolicy,
    FixRule,
    marked_html,
)
from omnia.plugins.intelligence.phrase_check.wording.correction import parse

_RULE = FixRule("Basic", "Sentence", "Fixed")


def _correction(original: str, rewritten: str, fixes=()):
    return parse({"rewritten": rewritten, "fixes": list(fixes)}, original=original)


class TestBeforeTheModelIsAsked:
    def test_a_filled_dest_is_skipped_by_default(self):
        fix = FixPolicy(_RULE).before_check({"Sentence": "I am agree.", "Fixed": "x"})

        assert fix.status == FieldFix.SKIPPED

    def test_overwrite_asks_anyway(self):
        rule = FixRule("Basic", "Sentence", "Fixed", when_filled=WHEN_OVERWRITE)

        assert FixPolicy(rule).before_check({"Sentence": "a", "Fixed": "x"}) is None

    def test_a_picture_alone_is_content_skip_protects(self):
        fields = {"Sentence": "a", "Fixed": '<img src="x.png">'}

        assert FixPolicy(_RULE).before_check(fields).status == FieldFix.SKIPPED

    def test_markup_with_no_words_is_empty(self):
        assert FixPolicy(_RULE).before_check({"Sentence": "a", "Fixed": "<br>"}) is None

    def test_an_empty_source_is_skipped(self):
        fix = FixPolicy(_RULE).before_check({"Sentence": "&nbsp;", "Fixed": ""})

        assert fix.status == FieldFix.SKIPPED

    def test_a_missing_field_fails(self):
        fix = FixPolicy(_RULE).before_check({"Sentence": "a"})

        assert fix.status == FieldFix.FAILED
        assert "Fixed" in fix.reason

    def test_field_names_match_whatever_their_case(self):
        fields = {"sentence": "<b>I am agree.</b>", "FIXED": ""}

        assert FixPolicy(_RULE).before_check(fields) is None
        assert FixPolicy(_RULE).sentence(fields) == "I am agree."


class TestWhatIsWritten:
    def test_the_corrected_text_is_escaped_field_text(self):
        correction = _correction("I am agree <you>", "I agree <you>")

        assert FixPolicy.written(correction, "x", marked=False) == "I agree &lt;you&gt;"

    def test_no_mistakes_copies_the_source_as_it_is(self):
        correction = _correction("I agree.", "I agree.")

        assert FixPolicy.written(correction, "<b>I agree.</b>", marked=True) == (
            "<b>I agree.</b>"
        )

    def test_marked_wraps_only_the_new_words(self):
        correction = _correction("I has a cat.", "I have a cat.")

        written = FixPolicy.written(correction, "", marked=True)

        assert written.startswith("I <span")
        assert written.endswith(">have</span> a cat.")
        assert written.count(MARK_CLASS) == 1

    def test_a_marked_run_keeps_its_trailing_space_outside(self):
        html = marked_html([("I ", False), ("agree ", True), ("now.", False)])

        assert html.endswith("agree</span> now.")
        assert 'style="' in html

    def test_after_the_check_a_change_carries_its_value(self):
        rule = FixRule("Basic", "Sentence", "Fixed", write=WRITE_MARKED)
        fields = {"Sentence": "I has a cat.", "Fixed": ""}

        fix = FixPolicy(rule).after_check(
            fields, _correction("I has a cat.", "I have a cat.")
        )

        assert fix.status == FieldFix.CHANGED
        assert f'class="{MARK_CLASS}"' in fix.value

    def test_a_dest_already_holding_the_fix_is_a_skip(self):
        fields = {"Sentence": "I agree.", "Fixed": "I agree."}
        rule = FixRule("Basic", "Sentence", "Fixed", when_filled=WHEN_OVERWRITE)

        fix = FixPolicy(rule).after_check(fields, _correction("I agree.", "I agree."))

        assert fix.status == FieldFix.SKIPPED
