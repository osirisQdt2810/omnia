"""The three tiers of the spoken-answer check, and the grade read off them (pure)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.matching.checker import (
    AnswerChecker,
    short_answer,
)
from omnia.plugins.reviewing.voice_answer.matching.coverage import (
    CoverageReport,
    KeyPhraseCoverage,
    PhraseResult,
    Stemmer,
    TextNormaliser,
)
from omnia.plugins.reviewing.voice_answer.matching.grading import CoverageGrader
from omnia.plugins.reviewing.voice_answer.matching.llm_feedback import (
    Feedback,
    FeedbackError,
    LLMFeedback,
)
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
from omnia.plugins.reviewing.voice_answer.matching.semantic import (
    SemanticSimilarity,
    cosine,
    transcript_chunks,
)

_ANSWER = ModelAnswer(
    "Investing in training pays off in the long run because skilled staff stay longer.",
    ("pay off", "in the long run", "skilled staff"),
)


class TestStemmer:
    @pytest.mark.parametrize(
        ("left", "right"),
        [
            ("invested", "investing"),
            ("invests", "invest"),
            ("companies", "company"),
            ("running", "runs"),
            ("stopped", "stop"),
            ("hoping", "hope"),
            ("times", "time"),
            ("boxes", "box"),
        ],
    )
    def test_word_forms_meet(self, left, right):
        stemmer = Stemmer()
        assert stemmer.stem(left) == stemmer.stem(right)

    def test_short_words_and_is_endings_are_left_alone(self):
        stemmer = Stemmer()
        assert stemmer.stem("is") == "is"
        assert stemmer.stem("analysis") == "analysis"


class TestTextNormaliser:
    def test_lowercases_drops_punctuation_and_joins_contractions(self):
        assert TextNormaliser().words("Don’t STOP, it's fine!") == [
            "dont",
            "stop",
            "its",
            "fine",
        ]

    def test_content_stems_drop_stopwords_unless_that_leaves_nothing(self):
        normaliser = TextNormaliser()
        assert normaliser.stems("in the long run") == ["long", "run"]
        assert normaliser.stems("on the other hand") == ["hand"]
        assert normaliser.stems("of the") == ["of", "the"]


class TestOtherLanguages:
    def test_vietnamese_words_with_diacritics_match_after_nfc(self):
        # The phrase is typed precomposed, the transcript arrives decomposed (NFD).
        import unicodedata

        answer = ModelAnswer("", ("tiết kiệm tiền", "đầu tư dài hạn"))
        said = unicodedata.normalize("NFD", "Tôi muốn TIẾT KIỆM tiền để đầu tư.")
        report = KeyPhraseCoverage(0.6, "vi").check(said, answer)
        assert [(p.phrase, p.covered) for p in report.phrases] == [
            ("tiết kiệm tiền", True),
            ("đầu tư dài hạn", False),  # 2 of 4 words < 0.6
        ]
        assert report.grade_score == 0.5

    def test_french_elision_splits_at_the_apostrophe(self):
        answer = ModelAnswer("", ("l'économie", "à long terme"))
        report = KeyPhraseCoverage(0.6, "fr").check(
            "C'est bon pour l’économie, à long terme.", answer
        )
        assert all(p.covered for p in report.phrases)

    def test_english_rules_stay_off_for_other_languages(self):
        normaliser = TextNormaliser("fr")
        # No English stemming ("investis" kept whole) and no English stopwords dropped.
        assert normaliser.stems("on investit") == ["on", "investit"]

    def test_english_with_a_region_still_uses_english_rules(self):
        assert TextNormaliser("en-GB").english
        assert TextNormaliser("").english

    @pytest.mark.parametrize("language", ["ja", "zh-CN", "th"])
    def test_languages_without_spaces_get_no_score_at_all(self, language):
        report = KeyPhraseCoverage(0.6, language).check(
            "投資は長期的に報われる", ModelAnswer("長期的に報われる", ("長期的",))
        )
        assert report.score is None and report.grade_score is None
        assert report.phrases == () and report.answer_overlap is None
        assert "cannot split" in report.summary()
        assert report.payload()["unsupported"] == language.split("-")[0]


class TestKeyPhraseCoverage:
    def test_marks_each_phrase_and_scores_the_share_covered(self):
        report = KeyPhraseCoverage().check(
            "Well, training really pays off over time, and staff who are skilled stay.",
            _ANSWER,
        )
        assert [(p.phrase, p.covered) for p in report.phrases] == [
            ("pay off", True),
            ("in the long run", False),
            ("skilled staff", True),
        ]
        assert report.phrase_coverage == pytest.approx(2 / 3)
        assert report.score == report.phrase_coverage
        assert report.summary() == "2/3 key phrases (67%)"

    def test_the_threshold_decides_a_partial_phrase(self):
        answer = ModelAnswer("", ("long term growth plan",))
        said = "we need a long term plan"
        assert KeyPhraseCoverage(0.6).check(said, answer).phrases[0].covered
        assert not KeyPhraseCoverage(0.9).check(said, answer).phrases[0].covered

    def test_without_phrases_the_score_is_word_overlap(self):
        report = KeyPhraseCoverage().check(
            "training pays off", ModelAnswer("Training pays off quickly.")
        )
        assert report.phrase_coverage is None
        assert report.score == pytest.approx(3 / 4)
        assert report.grade_score is None  # word overlap is shown, never graded
        assert report.summary() == "75% of the model answer's words"

    def test_payload_is_json_ready(self):
        payload = KeyPhraseCoverage().check("pay off", _ANSWER).payload()
        assert payload["phrases"][0] == {
            "phrase": "pay off",
            "covered": True,
            "score": 1.0,
            "how": "words",
        }
        assert payload["score"] == pytest.approx(0.333)
        assert payload["feedback"] is None


class _FakeEmbedder:
    """Maps known texts to fixed vectors; anything else is orthogonal to all of them."""

    def __init__(self, table: dict[str, list[float]]) -> None:
        self.table = table
        self.calls: list[list[str]] = []

    def embed(self, texts):
        self.calls.append(list(texts))
        return [self.table.get(text, [0.0, 0.0, 1.0]) for text in texts]


class TestSemanticSimilarity:
    def test_cosine(self):
        assert cosine([1, 0], [1, 0]) == 1.0
        assert cosine([1, 0], [0, 1]) == 0.0
        assert cosine([0, 0], [1, 1]) == 0.0

    def test_chunks_are_sentences_then_windows(self):
        chunks = transcript_chunks(
            "First one. Then a much longer second sentence here."
        )
        assert chunks[:2] == ["First one.", "Then a much longer second sentence here."]
        assert len(chunks) > 2

    def test_a_close_paraphrase_counts_and_similarity_is_reported(self):
        transcript = "It is worth it over time."
        tier1 = CoverageReport(
            phrases=(
                PhraseResult("pay off", True, 1.0, "words"),
                PhraseResult("in the long run", False, 0.0),
            ),
            answer_overlap=0.2,
        )
        embedder = _FakeEmbedder(
            {
                transcript: [1.0, 0.0, 0.0],
                "in the long run": [1.0, 0.1, 0.0],
                "the model answer": [0.8, 0.6, 0.0],
            }
        )
        report = SemanticSimilarity(embedder, 0.6).extend(
            tier1, transcript, ModelAnswer("the model answer", ())
        )
        assert [(p.covered, p.how) for p in report.phrases] == [
            (True, "words"),
            (True, "meaning"),
        ]
        assert report.similarity == pytest.approx(0.8)
        # One embedding call for everything: the transcript, its chunks, every phrase (a
        # covered one may still earn full credit by meaning) and the model answer.
        assert len(embedder.calls) == 1
        assert "pay off" in embedder.calls[0]

    def test_a_covered_phrase_found_by_meaning_is_marked_meant(self):
        transcript = "We delivered in time."
        tier1 = CoverageReport(
            phrases=(PhraseResult("delivered on time", True, 1.0, "words"),)
        )
        embedder = _FakeEmbedder(
            {transcript: [1.0, 0.0, 0.0], "delivered on time": [1.0, 0.1, 0.0]}
        )
        report = SemanticSimilarity(embedder, 0.6).extend(
            tier1, transcript, ModelAnswer("", ())
        )

        (phrase,) = report.phrases
        assert (phrase.covered, phrase.how, phrase.meant) == (True, "words", True)

    def test_the_matching_verdict_survives_the_meaning_check(self):
        from omnia.plugins.reviewing.voice_answer.matching.strategies.strategy import (
            FLUENT,
            MatchResult,
        )

        attempt = MatchResult(FLUENT, score=1.0, coverage=1.0)
        tier1 = CoverageReport(
            phrases=(PhraseResult("pay off", True, 1.0, "words"),), attempt=attempt
        )
        embedder = _FakeEmbedder({"pay off": [1.0, 0.0, 0.0]})
        report = SemanticSimilarity(embedder, 0.6).extend(
            tier1, "pay off", ModelAnswer("", ())
        )

        assert report.attempt == attempt

    def test_a_distant_phrase_stays_missed(self):
        tier1 = CoverageReport(phrases=(PhraseResult("trade-off", False, 0.0),))
        embedder = _FakeEmbedder({"trade-off": [0.0, 1.0, 0.0]})
        report = SemanticSimilarity(embedder, 0.6).extend(
            tier1, "something else", ModelAnswer("", ("trade-off",))
        )
        assert not report.phrases[0].covered
        assert report.similarity is None

    def test_a_single_word_phrase_never_earns_paraphrase_credit(self):
        """ "hacksaw" said as "hackstar": a close-looking wrong word must not score as a
        paraphrase just because a one-word embedding has no shorter stretch to compare
        against (ADR regression: card 1497443513325)."""
        tier1 = CoverageReport(phrases=(PhraseResult("hacksaw", False, 0.0),))
        # Even a (faked) perfect cosine match must not be reached: the phrase is skipped.
        embedder = _FakeEmbedder(
            {"hacksaw": [1.0, 0.0, 0.0], "hackstar": [1.0, 0.0, 0.0]}
        )
        report = SemanticSimilarity(embedder, 0.6).extend(
            tier1, "Hackstar. Hackstar. Hackstar.", ModelAnswer("", ("hacksaw",))
        )
        assert not report.phrases[0].covered
        assert "hacksaw" not in embedder.calls[0]


class _FakeLLM:
    def __init__(self, reply: str) -> None:
        self.reply = reply
        self.prompts: list[tuple[str, dict]] = []

    def generate_text(self, prompt, *, system=None, temperature=None, max_tokens=None):
        self.prompts.append((prompt, {"system": system, "temperature": temperature}))
        return self.reply


class TestLLMFeedback:
    def test_prompt_carries_question_answer_phrases_and_transcript(self):
        prompt = LLMFeedback.prompt("I said this", _ANSWER, question="Why train?")
        assert "QUESTION:\nWhy train?" in prompt
        assert "MODEL ANSWER:\nInvesting in training" in prompt
        assert "- in the long run" in prompt
        assert "LEARNER SAID (transcript):\nI said this" in prompt
        assert '"suggestion"' in prompt

    def test_parses_a_fenced_reply(self):
        llm = _FakeLLM(
            'Sure:\n```json\n{"covered": ["cost"], "missed": ["example", " "], '
            '"suggestion": "Give an example."}\n```'
        )
        feedback = LLMFeedback(llm).check("x", _ANSWER)
        assert feedback == Feedback(("cost",), ("example",), "Give an example.")
        assert llm.prompts[0][1]["temperature"] == 0.2

    def test_a_reply_without_json_is_an_error(self):
        with pytest.raises(FeedbackError):
            LLMFeedback.parse("I cannot help with that.")

    def test_wrong_types_degrade_to_empty(self):
        feedback = LLMFeedback.parse('{"covered": "all", "suggestion": 3}')
        assert feedback == Feedback((), (), "3")


class TestCoverageGrader:
    @pytest.mark.parametrize(
        ("score", "ease"),
        [
            (1.0, 4),
            (0.95, 4),
            (0.94, 3),
            (0.8, 3),
            (0.79, 2),
            (0.5, 2),
            (0.49, 1),
            (0, 1),
        ],
    )
    def test_the_default_marks_make_four_bands(self, score, ease):
        assert CoverageGrader().ease_for(score) == ease

    @pytest.mark.parametrize(
        ("score", "ease"), [(0.3, 1), (0.4, 2), (0.6, 3), (0.9, 4)]
    )
    def test_each_mark_starts_its_band(self, score, ease):
        assert CoverageGrader(0.4, 0.6, 0.9).ease_for(score) == ease

    def test_a_hard_mark_above_good_means_no_hard_band(self):
        grader = CoverageGrader(hard_from=0.9, good_from=0.6)
        assert grader.ease_for(0.7) == 3
        assert grader.ease_for(0.5) == 1

    def test_an_easy_mark_below_good_means_no_good_band(self):
        grader = CoverageGrader(good_from=0.8, easy_from=0.6)
        assert grader.ease_for(0.8) == 4
        assert grader.ease_for(0.7) == 2

    def test_an_easy_mark_at_the_top_keeps_easy_for_full_coverage(self):
        grader = CoverageGrader(easy_from=1.0)
        assert grader.ease_for(1.0) == 4
        assert grader.ease_for(0.99) == 3

    def test_status_waits_then_reports_the_measured_grade(self):
        grader = CoverageGrader()
        waiting = grader.status("voice_answer", "Voice Answer", None)
        assert waiting.state == "waiting for a spoken answer"
        report = CoverageReport(
            phrases=(
                PhraseResult("a", True, 1.0, "words"),
                PhraseResult("b", False, 0.0),
            )
        )
        status = grader.status("voice_answer", "Voice Answer", report)
        assert status.state == "measured: Hard"
        assert status.reason.startswith("1/2 key phrases (50%)")


class TestAnswerChecker:
    def test_tier_one_needs_something_to_compare_with(self):
        checker = AnswerChecker(VoiceAnswerSettings(), embedder=_unused, llm=_unused)
        assert checker.first("hello", ModelAnswer()) is None
        assert checker.first("pay off", _ANSWER).phrases[0].covered

    def test_slow_tiers_build_their_collaborators_only_when_run(self):
        built: list[str] = []

        def embedder():
            built.append("embedder")
            return _FakeEmbedder({})

        settings = VoiceAnswerSettings(semantic_check=True, llm_feedback=True)
        checker = AnswerChecker(settings, embedder=embedder, llm=_unused)
        assert (checker.wants_meaning("en"), checker.wants_feedback) == (True, True)
        assert not checker.wants_meaning("vi")  # the model is English
        assert built == []
        report = checker.first("pay off", _ANSWER)
        checker.meaning(report, "pay off", _ANSWER)
        assert built == ["embedder"]

    def test_a_multilingual_model_reads_every_language(self):
        settings = VoiceAnswerSettings(semantic_check=True)
        multilingual = AnswerChecker(
            settings,
            embedder=_unused,
            llm=_unused,
            embedding_model=lambda: "paraphrase-multilingual-MiniLM-L12-v2",
        )
        english = AnswerChecker(
            settings,
            embedder=_unused,
            llm=_unused,
            embedding_model=lambda: "all-minilm-l6-v2",
        )

        assert multilingual.wants_meaning("vi") and multilingual.wants_meaning("en")
        assert english.wants_meaning("en") and not english.wants_meaning("vi")

    def test_tier_one_follows_the_cards_stemming(self):
        checker = AnswerChecker(VoiceAnswerSettings(), embedder=_unused, llm=_unused)
        stemmed = ModelAnswer("resilience", ("resilience",))
        exact = ModelAnswer("resilience", ("resilience",), stem=False)

        assert checker.first("resilient", stemmed).grade_score == 1.0
        assert checker.first("resilient", exact).grade_score == 0.0
        assert checker.first("Resilience!", exact).grade_score == 1.0

    def test_the_grade_is_covered_phrases_out_of_phrases(self):
        checker = AnswerChecker(VoiceAnswerSettings(), embedder=_unused, llm=_unused)
        said = "It pays off, and skilled staff stay."

        assert checker.first(said, _ANSWER).grade_score == pytest.approx(2 / 3)
        assert KeyPhraseCoverage(0.6, "ja").check(said, _ANSWER).grade_score is None

    def test_without_key_phrases_a_short_answer_is_graded_by_its_answer_match(self):
        checker = AnswerChecker(VoiceAnswerSettings(), embedder=_unused, llm=_unused)
        short = ModelAnswer(_ANSWER.text)  # 14 words: one target

        not_said = checker.first("It pays off, and skilled staff stay.", short)
        said = checker.first(_ANSWER.text, short)

        assert not_said.grade_score == 0.0  # not accepted: nothing
        assert said.grade_score == 1.0
        assert said.summary() == "answer match 100%"

    def test_without_key_phrases_a_long_answer_is_never_graded(self):
        checker = AnswerChecker(VoiceAnswerSettings(), embedder=_unused, llm=_unused)
        long = ModelAnswer(_ANSWER.text + " They also train the next ones well.")

        assert checker.first(_ANSWER.text, long).grade_score is None

    def test_feedback_is_attached_to_the_report(self):
        llm = _FakeLLM('{"covered": [], "missed": ["x"], "suggestion": "y"}')
        checker = AnswerChecker(
            VoiceAnswerSettings(llm_feedback=True), embedder=_unused, llm=lambda: llm
        )
        report = checker.feedback(CoverageReport(), "t", _ANSWER, "Q?")
        assert report.feedback == Feedback((), ("x",), "y")
        assert "QUESTION:\nQ?" in llm.prompts[0][0]

    def test_a_provider_failure_propagates_to_the_caller(self):
        def broken():
            raise ProviderError("runtime not installed")

        checker = AnswerChecker(VoiceAnswerSettings(), embedder=broken, llm=_unused)
        with pytest.raises(ProviderError):
            checker.meaning(CoverageReport(), "t", _ANSWER)


#: The items of a word's Synonyms and Antonyms that move its card on.
_ITEMS = ("brave", "nail brush", "courageous", "cowardly")


class TestSaidAny:
    """Which item a take on the back said, as a short answer is matched."""

    @staticmethod
    def _said(transcript: str, items=_ITEMS, *, stem: bool = True):
        checker = AnswerChecker(VoiceAnswerSettings(), embedder=_unused, llm=_unused)
        return checker.said_any(transcript, items, "en", stem=stem)

    @pytest.mark.parametrize(
        ("transcript", "item"),
        [
            ("brave", "brave"),
            ("Cowardly.", "cowardly"),
            # A compound joined or split, either way round.
            ("nailbrush", "nail brush"),
            ("nail brush", "nail brush"),
            # A small misspelling, and a filler before the item.
            ("corageous", "courageous"),
            ("um brave", "brave"),
        ],
    )
    def test_an_item_said_is_found(self, transcript, item):
        assert self._said(transcript) == item

    def test_a_joined_item_is_found_said_split(self):
        assert self._said("nail brush", ("nailbrush",)) == "nailbrush"

    def test_another_word_or_nothing_is_none(self):
        assert self._said("timid") is None
        assert self._said("") is None
        assert self._said("brave", ()) is None

    def test_another_form_counts_only_while_words_are_stemmed(self):
        assert self._said("braves") == "brave"
        assert self._said("braves", stem=False) is None

    def test_an_item_too_long_for_one_target_is_never_said(self):
        long = " ".join(["word"] * 16)

        assert self._said(long, (long,)) is None


def _unused():
    raise AssertionError("this tier must not be built")


class TestShortAnswer:
    def test_a_word_a_phrase_or_a_short_sentence_is_one(self):
        assert short_answer(ModelAnswer("pounce"), "en")
        assert short_answer(ModelAnswer("nail brush"), "en")

    def test_key_phrases_an_explanation_or_several_lines_are_not(self):
        assert not short_answer(ModelAnswer("It pays off.", ("pay off",)), "en")
        assert not short_answer(ModelAnswer(" ".join(["word"] * 16)), "en")
        assert not short_answer(ModelAnswer("pounce\nspring"), "en")
        assert not short_answer(ModelAnswer(""), "en")
