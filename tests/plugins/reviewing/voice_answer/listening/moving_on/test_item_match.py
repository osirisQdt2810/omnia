"""Which item a take on the back said: the candidate by the answer check's judgement, then the
card's Acoustic check on that one item, then the same judgement decides (TODO 88)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.infer.hearing import ScoreSheet
from omnia.core.intelligence.providers.stt.provider import Transcript
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.listening.moving_on.item_match import (
    ItemMatch,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    AcousticCheck,
    HintAids,
    HintCard,
)
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker

#: A word card's items: "ban" and its synonyms.
_BAN = ("ban", "prohibit", "forbid")
#: The items of a word's Synonyms and Antonyms that move its card on.
_ITEMS = ("brave", "nail brush", "courageous", "cowardly")


def _unused():
    raise AssertionError("this tier must not be built")


def _match(items=_BAN, *, acoustic=None, stem=True, **settings):
    values = VoiceAnswerSettings(**settings)
    checker = AnswerChecker(values, embedder=_unused, llm=_unused)
    return ItemMatch(
        items,
        checker,
        "en",
        stem=stem,
        word_match=values.word_match,
        acoustic=acoustic or (lambda _item: None),
    )


class _Acoustic:
    """The card's Acoustic check on one item, scored by a fake Scoring model; records which
    item it was built for and what it was asked to score."""

    def __init__(self, scores=None, *, ratio=0.85, sheet=None, scorer=True):
        self.scores = scores or {}
        self.ratio = ratio
        self.sheet = sheet
        self.scorer = scorer
        self.items: list[str] = []
        self.asked: list[list[str]] = []

    def __call__(self, item: str) -> AcousticCheck:
        self.items.append(item)

        def score(audio, candidates, language):
            self.asked.append(list(candidates))
            return [self.scores.get(c, -9.0) for c in candidates]

        aids = HintAids(
            scorer=score if self.scorer and self.sheet is None else None,
            sheet=self.sheet,
        )
        card = HintCard(
            expected=item,
            language="en",
            accept_ratio=self.ratio,
            by_sounds=self.sheet is not None,
        )
        return AcousticCheck(card, aids)


def _heard(text: str) -> Transcript:
    return Transcript(text, 0.4, "en")


class TestTheCandidate:
    """Step 2: the item the transcript fits best by the judgement, no phoneme model."""

    @pytest.mark.parametrize("strategy", ["tolerant", "exact"])
    def test_bang_picks_ban_whatever_the_strategy(self, strategy):
        best = _match(match_strategy=strategy).candidate("Bang.")

        assert best is not None and best.item == "ban" and not best.right

    def test_the_best_of_several_items_is_picked(self):
        assert _match().candidate("forbit").item == "forbid"
        assert _match().candidate("prohibbit").item == "prohibit"

    def test_an_item_the_answer_match_accepts_comes_first(self):
        best = _match(("cowardly", "coward")).candidate("coward")

        assert best.item == "coward" and best.right

    @pytest.mark.parametrize("strategy", ["exact", "tolerant"])
    def test_another_form_picks_its_item_while_words_are_not_stemmed(self, strategy):
        items = ("upset", "perturb", "disturb", "rattle")
        match = _match(items, stem=False, match_strategy=strategy, word_match=0.9)

        best = match.candidate("disturbed")

        assert best.item == "disturb" and not best.right
        assert match.said("disturbed") is None

    def test_nothing_said_or_no_items_have_none(self):
        assert _match().candidate("") is None
        assert _match(()).candidate("ban") is None


class TestTheVerdict:
    """Step 3 without the acoustic check (off, or typed): the judgement decides, as on the
    card's own answer: the item said word for word (another form while words are stemmed).
    """

    @pytest.mark.parametrize(
        ("transcript", "item"),
        [
            ("brave", "brave"),
            ("Cowardly.", "cowardly"),
            # A compound joined or split, either way round.
            ("nailbrush", "nail brush"),
            ("nail brush", "nail brush"),
            # A filler before the item.
            ("um brave", "brave"),
        ],
    )
    def test_an_item_said_is_found(self, transcript, item):
        assert _match(_ITEMS).said(transcript) == item

    def test_a_joined_item_is_found_said_split(self):
        assert _match(("nailbrush",)).said("nail brush") == "nailbrush"

    def test_another_word_or_nothing_is_none(self):
        assert _match(_ITEMS).said("timid") is None
        assert _match(_ITEMS).said("") is None

    @pytest.mark.parametrize(
        ("transcript", "item"),
        [
            # Five words at once, two of them not on the card.
            ("attire, garment, clothing, costume, ensemble", "attire"),
            ("Garment, clothing, costume, ensemble, suit.", "costume"),
            ("ensemble; costume; getup; attire; suit; get up", "ensemble"),
            # More than half are no items: a string of guesses.
            ("attire, apple, table, chair, orange, lamp", None),
            ("apple, table, chair, orange, lamp", None),
        ],
    )
    @pytest.mark.parametrize("strategy", ["exact", "tolerant"])
    def test_a_list_is_judged_word_by_word(self, transcript, item, strategy):
        match = _match(
            ("ensemble", "costume", "getup", "attire", "suit"), match_strategy=strategy
        )

        assert match.said(transcript) == item

    def test_bang_is_not_ban_by_answer_match_alone(self):
        assert _match().said("Bang.") is None
        assert _match().said("ban") == "ban"

    def test_a_misspelling_the_strategy_finds_is_not_the_item_itself(self):
        assert _match(_ITEMS).candidate("corageous").item == "courageous"
        assert _match(_ITEMS).said("corageous") is None

    def test_another_form_counts_only_while_words_are_stemmed(self):
        assert _match(_ITEMS).said("braves") == "brave"
        assert _match(_ITEMS, stem=False).said("braves") is None

    def test_an_item_too_long_for_one_target_is_judged_whole(self):
        long = " ".join(f"word{i}" for i in range(16))

        assert _match((long,)).said(long) == long
        assert _match((long,)).said("word0 word1") is None


class TestTheAcousticCheck:
    """Step 3 with Bias recognition at Acoustic check: the take weighed against the candidate
    alone, at the card's ratio."""

    def test_ban_said_and_written_bang_is_corrected_and_accepted(self):
        acoustic = _Acoustic({"Bang.": -1.0, "Ban.": -1.05})
        match = _match(acoustic=acoustic)

        heard = match.recheck(_heard("Bang."), b"wav", "en")

        assert heard.text == "Ban." and match.said(heard.text) == "ban"
        assert acoustic.items == ["ban"] and acoustic.asked == [["Bang.", "Ban."]]

    def test_bang_said_is_kept_and_is_no_item(self):
        match = _match(acoustic=_Acoustic({"Bang.": -1.0, "Ban.": -2.5}))

        heard = match.recheck(_heard("Bang."), b"wav", "en")

        assert heard.text == "Bang." and match.said(heard.text) is None

    def test_the_ratio_not_met_keeps_what_was_heard(self):
        # exp(-0.2) = 0.82: enough at 0.8, not at 0.85.
        scores = {"Bang.": -1.0, "Ban.": -1.2}
        kept = _match(acoustic=_Acoustic(scores, ratio=0.85))
        taken = _match(acoustic=_Acoustic(scores, ratio=0.8))

        assert kept.recheck(_heard("Bang."), b"wav", "en").text == "Bang."
        assert taken.recheck(_heard("Bang."), b"wav", "en").text == "Ban."

    def test_by_sounds_n_fits_ban_and_ng_keeps_bang(self):
        def sheet(sounds, scores):
            def weigh(audio, candidates, language):
                return ScoreSheet(
                    tuple(scores[c] for c in candidates),
                    tuple(sounds for _c in candidates),
                    sounds,
                    "espeak-ipa",
                )

            return weigh

        said_ban = _Acoustic(
            sheet=sheet(("b", "æ", "n"), {"Bang.": -1.4, "Ban.": -0.6})
        )
        said_bang = _Acoustic(
            sheet=sheet(("b", "æ", "ŋ"), {"Bang.": -0.6, "Ban.": -1.9})
        )

        assert _match(acoustic=said_ban).recheck(_heard("Bang."), b"w", "en").text == (
            "Ban."
        )
        assert _match(acoustic=said_bang).recheck(_heard("Bang."), b"w", "en").text == (
            "Bang."
        )

    def test_only_the_candidate_is_weighed(self):
        acoustic = _Acoustic({"Forbes.": -1.0, "Forbid.": -1.0})
        match = _match(acoustic=acoustic)

        assert match.recheck(_heard("Forbes."), b"wav", "en").text == "Forbid."
        assert acoustic.items == ["forbid"]
        assert acoustic.asked == [["Forbes.", "Forbid."]]

    def test_another_form_is_weighed_against_its_own_item(self):
        acoustic = _Acoustic({"Disturbed.": -1.0, "Disturb.": -1.05})
        match = _match(("perturb", "disturb"), acoustic=acoustic, stem=False)

        text = match.recheck(_heard("Disturbed."), b"wav", "en").text

        assert acoustic.items == ["disturb"]
        assert match.said(text) == "disturb"

    def test_no_scoring_model_installed_keeps_what_was_heard(self):
        match = _match(acoustic=_Acoustic(scorer=False))

        heard = match.recheck(_heard("Bang."), b"wav", "en")

        assert heard.text == "Bang." and match.said(heard.text) is None

    def test_off_keeps_what_was_heard(self):
        assert _match().recheck(_heard("Bang."), b"wav", "en").text == "Bang."

    def test_an_item_already_said_asks_the_scoring_model_nothing(self):
        acoustic = _Acoustic({"Ban.": -1.0})

        assert _match(acoustic=acoustic).recheck(_heard("Ban."), b"wav", "en").text
        assert acoustic.items == [] and acoustic.asked == []

    def test_a_take_with_no_words_is_left_alone(self):
        acoustic = _Acoustic()

        assert _match(acoustic=acoustic).recheck(_heard(""), b"wav", "en").text == ""
        assert acoustic.items == []
