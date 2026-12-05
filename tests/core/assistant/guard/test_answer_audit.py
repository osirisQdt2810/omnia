"""What the model wrote, checked before it is shown: markers, support, sentinels, canary."""

from __future__ import annotations

from omnia.core.assistant.guard import (
    AnswerAuditor,
    ScopeVerdict,
    SupportCheck,
    Verdict,
)
from omnia.core.assistant.knowledge import AnkiManualLinks, SourceRef
from omnia.core.assistant.prompting import ReplyParser
from omnia.core.assistant.reply import Citation, ReplyKind
from omnia.core.assistant.retrieval import Tokenizer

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


def _audit(raw: str, *, anki: int = 0, links=(), allowed=None):
    return AnswerAuditor(SupportCheck(_TOKENIZER), _MANUAL).audit(
        ReplyParser().parse(raw),
        verdict=ScopeVerdict(Verdict.IN_SCOPE, 0.9, 0.9, 1, anki),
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

    def test_nothing_left_is_unknown_with_suggestions(self):
        reply = _audit("It probably works fine.")

        assert reply.kind is ReplyKind.UNKNOWN and reply.suggestions == (_REF,)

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

        assert reply.kind is ReplyKind.UNKNOWN and reply.links == ()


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

        assert reply.kind is ReplyKind.UNKNOWN

    def test_c_is_stripped_when_no_collection_was_sent(self):
        allowed = {k: v for k, v in _ALLOWED.items() if k != "C"}

        reply = _audit(
            "Your Spanish Verbs deck has 61 review cards due today. [C]",
            allowed=allowed,
        )

        assert reply.kind is ReplyKind.UNKNOWN and "[C]" not in reply.markdown
