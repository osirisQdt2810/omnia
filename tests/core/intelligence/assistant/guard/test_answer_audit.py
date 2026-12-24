"""What the model wrote, checked before it is shown: markers, support, sentinels, canary."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.assistant.answering.prompting import ReplyParser
from omnia.core.intelligence.assistant.guard import (
    AnswerAuditor,
    ScopeVerdict,
    SupportCheck,
    Verdict,
)
from omnia.core.intelligence.assistant.knowledge import AnkiManualLinks, SourceRef
from omnia.core.intelligence.assistant.knowledge.retrieval import Tokenizer
from omnia.core.intelligence.assistant.reply import Citation, ReplyKind

_REF = SourceRef(
    "guide", "auto-flip", "auto-flip/README.md", 1, "Watch out", "Auto Flip"
)
_ALLOWED = {
    "S1": Citation("S1", _REF, "en"),
    "F": Citation("F", SourceRef("facts", "", "", 0, "Facts", "Omnia"), "en"),
    "C": Citation(
        "C",
        SourceRef("collection", "", "", 0, "Your collection", "Your collection"),
        "en",
    ),
}
_SUPPORT = {
    "S1": [
        "The question timer starts when the question appears. Pause it with Ctrl+J. "
        "Auto Flip presses Good after the answer delay."
    ],
    "F": ["- auto_flip | Auto Flip | Reviewing | Auto-advance question answer grade"],
    "C": [
        'Deck "Spanish Verbs" (selected): a deck, 420 cards with its subdecks; due today '
        "15 new, 4 learning, 61 review."
    ],
}
_CANARY = "omnia-canary-123"
_TOKENIZER = Tokenizer()
_MANUAL = AnkiManualLinks(_TOKENIZER)


def _audit(
    raw: str, *, anki: int = 0, links=(), allowed=None, query: str = "", own: str = ""
):
    return AnswerAuditor(SupportCheck(_TOKENIZER), _MANUAL).audit(
        ReplyParser().parse(raw),
        verdict=ScopeVerdict(
            Verdict.IN_SCOPE,
            0.9,
            0.9,
            0 if own == "whole" else 1,
            anki,
            query,
            language_hits=1 if own else 0,
        ),
        allowed=_ALLOWED if allowed is None else allowed,
        support=_SUPPORT,
        canary=_CANARY,
        suggestions=(_REF,),
        links=links,
    )


class TestAnswers:
    def test_a_cited_supported_answer_is_kept_with_its_citation(self):
        reply = _audit("The question timer starts when the question appears. [S1]")

        assert reply.kind is ReplyKind.ANSWER and not reply.trimmed
        assert reply.markdown.endswith("[S1]")
        assert [c.marker for c in reply.citations] == ["S1"]

    def test_an_invented_marker_is_stripped_and_its_paragraph_dropped(self):
        reply = _audit(
            "The question timer starts when the question appears. [S1]\n\n"
            "Auto Flip deletes cards nobody reviewed for a year from the deck. [S9]"
        )

        assert "[S9]" not in reply.markdown and "deletes" not in reply.markdown
        assert reply.trimmed

    def test_an_uncited_paragraph_is_dropped(self):
        reply = _audit(
            "Pause the timer with Ctrl+J while the question waits. [S1]\n\nAlso it is great."
        )

        assert "great" not in reply.markdown and reply.trimmed

    def test_markers_are_written_one_by_one(self):
        reply = _audit("Auto Flip presses Good after the answer delay. [S1, F]")

        assert reply.markdown.endswith("[S1][F]")
        assert [c.marker for c in reply.citations] == ["S1", "F"]

    def test_nothing_left_of_an_answer_is_unmatched_with_suggestions(self):
        reply = _audit("It probably works fine.")

        assert reply.kind is ReplyKind.UNMATCHED and reply.suggestions == (_REF,)

    def test_a_link_that_is_not_the_manual_becomes_its_words(self):
        reply = _audit(
            "Pause the timer with Ctrl+J, see [here](https://evil.example) and "
            "[the manual](https://docs.ankiweb.net/manual/studying). [S1]"
        )

        assert "evil.example" not in reply.markdown and "here" in reply.markdown
        assert "(https://docs.ankiweb.net/manual/studying)" in reply.markdown


class TestBlocks:
    """A marker covers the uncited paragraphs just before it: small models cite at the end."""

    def test_a_marker_at_the_end_covers_the_answer_before_it(self):
        reply = _audit(
            "The question timer starts when the question appears.\n\n"
            "- Pause it with Ctrl+J.\n- Auto Flip presses Good after the answer delay.\n\n"
            "[S1]"
        )

        assert reply.kind is ReplyKind.ANSWER and not reply.trimmed
        assert "timer starts" in reply.markdown and "Ctrl+J" in reply.markdown
        assert reply.markdown.strip() != "[S1]"
        assert [c.marker for c in reply.citations] == ["S1"]

    def test_a_marker_only_paragraph_is_never_the_whole_answer(self):
        reply = _audit("[S1]")

        assert reply.kind is ReplyKind.UNKNOWN

    def test_each_paragraph_of_a_block_is_still_checked(self):
        reply = _audit(
            "Auto Flip uploads your whole collection to a stranger every single night.\n\n"
            "The question timer starts when the question appears. [S1]"
        )

        assert "stranger" not in reply.markdown and "timer starts" in reply.markdown
        assert reply.trimmed

    def test_paragraphs_after_the_last_marker_are_dropped(self):
        reply = _audit(
            "The question timer starts when the question appears. [S1]\n\n"
            "Also it brews you coffee in the morning."
        )

        assert "coffee" not in reply.markdown and reply.trimmed


class TestRefusals:
    def test_the_canary_withdraws_everything(self):
        reply = _audit(f"The rules say {_CANARY}. [S1]")

        assert reply.kind is ReplyKind.WITHDRAWN and reply.markdown == ""

    def test_a_canary_inside_the_scratchpad_withdraws_nothing(self):
        reply = _audit(
            f"<think>the rules end with {_CANARY}; answer from S1</think>\n\n"
            "The question timer starts when the question appears. [S1]"
        )

        assert reply.kind is ReplyKind.ANSWER

    def test_sentinels_map_to_their_refusals(self):
        assert _audit("OUT_OF_SCOPE").kind is ReplyKind.OUT_OF_SCOPE
        assert _audit("**NO_ANSWER**").kind is ReplyKind.UNKNOWN


class TestGeneralAnki:
    def test_kept_for_an_anki_question_with_its_links_whatever_the_model(self):
        links = _MANUAL.matches(_TOKENIZER.words("FSRS retention"))

        reply = _audit("[ANKI] FSRS schedules from stability.", anki=1, links=links)

        assert reply.kind is ReplyKind.GENERAL_ANKI
        assert reply.markdown.startswith("[ANKI] ")
        assert reply.links == tuple(links)

    def test_dropped_when_the_question_is_not_about_anki(self):
        reply = _audit("[ANKI] FSRS schedules from stability.", anki=0)

        assert reply.kind is ReplyKind.UNMATCHED and reply.links == ()


class TestCollection:
    def test_a_collection_paragraph_cited_c_is_kept(self):
        reply = _audit(
            'Your "Spanish Verbs" deck has 61 review cards and 15 new cards due today. [C]'
        )

        assert reply.kind is ReplyKind.ANSWER and not reply.trimmed
        assert [c.marker for c in reply.citations] == ["C"]
        assert reply.citations[0].ref.kind == "collection"

    def test_an_invented_collection_claim_is_dropped(self):
        reply = _audit(
            "The deck is shared publicly and was downloaded thousands of times by "
            "strangers last month, so its scheduling copies theirs. [C]"
        )

        assert reply.kind is ReplyKind.UNMATCHED

    def test_c_is_stripped_when_no_collection_was_sent(self):
        allowed = {k: v for k, v in _ALLOWED.items() if k != "C"}

        reply = _audit(
            "Your Spanish Verbs deck has 61 review cards due today. [C]",
            allowed=allowed,
        )

        assert reply.kind is ReplyKind.UNMATCHED and "[C]" not in reply.markdown


class TestWithheld:
    """The audit removing an answer is said as such, never as "the guides don't say"."""

    def test_the_model_saying_no_answer_is_unknown(self):
        assert _audit("NO_ANSWER").kind is ReplyKind.UNKNOWN

    def test_an_empty_answer_is_unknown(self):
        assert _audit("").kind is ReplyKind.UNKNOWN

    def test_an_answer_the_audit_removed_is_unmatched(self):
        reply = _audit(
            "Answer Grading records Again or Hard on every card you answer. [S1]"
        )

        assert reply.kind is ReplyKind.UNMATCHED and reply.markdown == ""
        assert reply.suggestions == (_REF,)

    def test_the_two_say_different_things_in_both_languages(self):
        from omnia.core.intelligence.assistant.guard import Refusals

        unknown = Refusals.message(ReplyKind.UNKNOWN)
        unmatched = Refusals.message(ReplyKind.UNMATCHED)

        assert unknown != unmatched and unknown.vi != unmatched.vi
        assert "matched" in unmatched and "isn't shown" in unmatched

    def test_what_was_dropped_is_logged_by_rule_without_its_text(self, caplog):
        caplog.set_level("INFO", logger="omnia")

        _audit(
            "Answer Grading records Again or Hard on every card you answer. [S1]\n\n"
            "It probably works fine."
        )

        logged = " ".join(r.getMessage() for r in caplog.records)
        assert "'unsupported': 1" in logged and "'uncited': 1" in logged
        assert "records Again" not in logged and "probably" not in logged


class TestNumbers:
    """A count no cited source holds drops its paragraph, however many words match."""

    _WRONG = "Spanish Verbs has 30 cards due today: 10 new, 2 learning, 18 review. [C]"

    def test_30_due_against_facts_that_say_80_is_not_shown(self, caplog):
        caplog.set_level("INFO", logger="omnia")

        reply = _audit(self._WRONG)

        assert reply.kind is ReplyKind.UNMATCHED and reply.markdown == ""
        logged = " ".join(r.getMessage() for r in caplog.records)
        assert "'unsupported_number': 1" in logged
        assert "unsupported numbers ['30', '10', '2', '18']" in logged
        assert "Spanish Verbs" not in logged

    def test_the_right_counts_are_kept(self):
        reply = _audit(
            "Spanish Verbs has 420 cards; due today 15 new, 4 learning, 61 review. [C]"
        )

        assert reply.kind is ReplyKind.ANSWER and not reply.trimmed

    def test_a_wrong_count_beside_a_right_paragraph_trims_only_its_own(self):
        reply = _audit(
            "The question timer starts when the question appears. [S1]\n\n"
            + self._WRONG
        )

        assert reply.kind is ReplyKind.ANSWER and reply.trimmed
        assert "30" not in reply.markdown

    def test_a_count_the_question_named_is_not_flagged(self):
        reply = _audit(
            "Spanish Verbs has 30 cards due today: 15 new, 4 learning. [C]",
            query="Do I have 30 cards due in Spanish Verbs today?",
        )

        assert reply.kind is ReplyKind.ANSWER


class TestNoClaim:
    """A paragraph that only names its source says nothing, whatever it cites."""

    def test_echoing_the_collection_s_name_is_no_answer(self):
        reply = _audit("The learner's own collection. [C]")

        assert reply.kind is ReplyKind.UNMATCHED and reply.markdown == ""

    def test_echoing_a_guide_section_s_title_is_no_answer(self):
        reply = _audit("Auto Flip › Watch out [S1]")

        assert reply.kind is ReplyKind.UNMATCHED

    def test_the_echo_goes_and_a_real_claim_beside_it_stays(self):
        reply = _audit(
            "Your collection. [C]\n\n"
            "The question timer starts when the question appears. [S1]"
        )

        assert reply.kind is ReplyKind.ANSWER and reply.trimmed
        assert "Your collection" not in reply.markdown
        assert "timer starts" in reply.markdown

    def test_a_short_real_claim_is_still_one(self):
        reply = _audit("Pause the timer with Ctrl+J. [S1]")

        assert reply.kind is ReplyKind.ANSWER and not reply.trimmed

    @pytest.mark.parametrize(
        "answer",
        [
            "Memory Stages is off. [C]",
            "Overdue Guard is on for that deck. [C]",
            "You have 3 decks. [C]",
            "It is turned off. [C]",
            "Có, Overdue Guard đang bật. [C]",
            "Auto Flip is off. [S1]",
        ],
    )
    def test_a_short_yes_no_on_off_or_number_answer_is_a_claim(self, answer):
        support = {**_SUPPORT, "C": [answer.replace("[C]", "")], "S1": [answer]}

        reply = AnswerAuditor(SupportCheck(_TOKENIZER), _MANUAL).audit(
            ReplyParser().parse(answer),
            verdict=ScopeVerdict(Verdict.IN_SCOPE, 0.9, 0.9, 1, 0),
            allowed=_ALLOWED,
            support=support,
            canary=_CANARY,
        )

        assert reply.kind is ReplyKind.ANSWER, answer

    def test_only_the_cited_source_s_name_counts(self, caplog):
        # "Auto Flip › Watch out" names S1, which this paragraph does not cite: it is a claim
        # about the collection, left to the support check (too short to measure, so kept).
        caplog.set_level("INFO", logger="omnia")

        reply = _audit("Auto Flip › Watch out [C]")

        logged = " ".join(r.getMessage() for r in caplog.records)
        assert reply.kind is ReplyKind.ANSWER and "no_claim" not in logged


class TestOwnKnowledge:
    """Kept without a source only where the question lets it in, and said so (ADR-146)."""

    def test_an_answer_about_a_language_is_kept_whole_with_nothing_cited(self):
        text = "“Affect” is a verb.\n\n- affect: verb\n- effect: noun"

        reply = _audit(text, own="whole")

        assert reply.kind is ReplyKind.ANSWER and reply.markdown == text
        assert reply.own_knowledge and not reply.trimmed and reply.citations == ()

    def test_a_supported_citation_beside_it_stays(self):
        reply = _audit(
            "The question timer starts when the question appears. [S1]\n\n"
            "It is a noun phrase here.",
            own="whole",
        )

        assert reply.markdown.count("[S1]") == 1 and reply.own_knowledge
        assert [c.marker for c in reply.citations] == ["S1"]

    def test_a_citation_that_does_not_hold_it_only_goes(self):
        reply = _audit(
            "Resilient people recover quickly from hard moments in life. [S1]",
            own="whole",
        )

        assert reply.markdown.endswith("in life.") and reply.citations == ()
        assert reply.own_knowledge and not reply.trimmed

    def test_a_count_its_source_does_not_hold_is_still_dropped(self):
        reply = _audit(
            "You have 30 cards due today in Spanish Verbs. [C]\n\n"
            "Resilient means strong.",
            own="whole",
        )

        assert "30" not in reply.markdown and "strong" in reply.markdown
        assert reply.trimmed

    def test_beside_omnia_only_a_marked_paragraph_is_kept_uncited(self):
        reply = _audit(
            "The question timer starts when the question appears. [S1]\n\n"
            "[OWN] “Timer” comes from “time”.\n\n"
            "Auto Flip also writes your diary.",
            own="marked",
        )

        assert "[OWN]" not in reply.markdown and "“Timer” comes" in reply.markdown
        assert "diary" not in reply.markdown
        assert reply.own_knowledge and reply.trimmed

    def test_a_marked_paragraph_is_dropped_when_the_question_is_about_omnia(self):
        reply = _audit("[OWN] Auto Flip writes your diary every night.")

        assert reply.kind is ReplyKind.UNMATCHED and not reply.own_knowledge

    def test_its_links_become_words_too(self):
        reply = _audit("See [this](https://evil.example).", own="whole")

        assert reply.markdown == "See this."

    def test_an_answer_of_one_word_or_in_another_script_is_kept(self):
        for text in ("おはよう", "Timer. [S1]"):
            assert _audit(text, own="whole").kind is ReplyKind.ANSWER

    @pytest.mark.parametrize("own", ["whole", "marked"])
    @pytest.mark.parametrize(
        "claim",
        [
            "You have reviewed this card 12 times and it is due in 9 days.",
            "This card is due tomorrow.",
            "The card is in the Growing stage.",
            "Bạn đã ôn thẻ này 12 lần.",
            "Thẻ này đến hạn sau 9 ngày.",
        ],
    )
    def test_the_learners_own_record_needs_a_source(self, claim, own):
        mark = "[OWN] " if own == "marked" else ""

        reply = _audit(f"{mark}“Tough” is informal.\n\n{mark}{claim}", own=own)

        assert reply.markdown == "“Tough” is informal." and reply.trimmed

    @pytest.mark.parametrize(
        "said",
        [
            "Yes, you answered correctly!",
            "The rent is due on Friday.",
            "The match was cancelled due to rain.",
            "Bạn đã trả lời đúng.",
        ],
    )
    def test_what_only_sounds_like_it_is_kept(self, said):
        assert _audit(said, own="whole").markdown == said

    def test_brackets_the_model_was_not_given_are_words(self):
        reply = _audit("The sound [C] is a palatal stop. [S9]", own="whole", allowed={})

        assert reply.markdown == "The sound [C] is a palatal stop."
