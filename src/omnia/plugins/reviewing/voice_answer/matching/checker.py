"""Runs the three tiers of the spoken-answer check in the order they can answer (pure).

Tier 1 is instant and always runs (:meth:`AnswerChecker.first`), on every card it runs on, a
typing box included: the shortcut (the answer said word for word, :class:`.judging.ExactWords`),
the matching strategy's find on a short answer (:meth:`AnswerChecker.attempt`: fluent,
self-corrected, not said, or a guess; an accepted answer found among repairs carries its
cleaned words, ``MatchResult.said``, which are what is typed and shown), and the units lined up
(:class:`.coverage.KeyPhraseCoverage`: the key phrases, or a long answer without them taken
whole). :class:`.judging.Judgement` reads that report as one verdict and one correctness
(:meth:`AnswerChecker.judge`). Tiers 2 and 3 block
(a local model, a remote LLM) and are switched on separately; the controller runs each one off
the main thread and merges its result into what is already on screen, so the learner sees the
key phrases at once and the slower verdicts as they arrive. The slow tiers' collaborators are
built lazily through injected factories, so a learner who never turns a tier on never builds
its client, and a test passes fakes.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Optional

from omnia.core.intelligence.providers.base import Embedder
from omnia.plugins.reviewing.voice_answer.matching.coverage import (
    UNSPACED_LANGUAGES,
    CoverageReport,
    KeyPhraseCoverage,
    primary_language,
)
from omnia.plugins.reviewing.voice_answer.matching.judging import (
    NO_ANSWER,
    ExactWords,
    Judgement,
    PhraseLineUp,
)
from omnia.plugins.reviewing.voice_answer.matching.llm_feedback import (
    LLMFeedback,
    TextGenerator,
)
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
from omnia.plugins.reviewing.voice_answer.matching.semantic import (
    SemanticSimilarity,
    reads_every_language,
)
from omnia.plugins.reviewing.voice_answer.matching.strategies import (
    PHRASE,
    STRATEGIES,
    WORD,
    MatchLimits,
    MatchRequest,
    MatchResult,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens import (
    DisfluencyCleaner,
    FuzzyPhoneticScorer,
)

if TYPE_CHECKING:
    # Only the annotations: the domain does not load the plugin's settings model.
    from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings

#: The longest answer looked for as one target; past it, only key phrases are checked.
MAX_TARGET_TOKENS = 15


class AnswerChecker:
    """The configured tiers, for one settings snapshot (one card's: :meth:`using`).

    Args:
        settings: Which tiers are on, and their thresholds.
        embedder: Builds Tier 2's vector source (only called when Tier 2 runs).
        llm: Builds Tier 3's text generator (only called when Tier 3 runs).
        embedding_model: The id of the sentence-embedding model Tier 2 would reach now
            (``""``: not known), which decides the languages it reads.
    """

    def __init__(
        self,
        settings: VoiceAnswerSettings,
        *,
        embedder: Callable[[], Embedder],
        llm: Callable[[], TextGenerator],
        embedding_model: Callable[[], str] = lambda: "",
    ) -> None:
        self._settings = settings
        self._embedder = embedder
        self._llm = llm
        self._embedding_model = embedding_model

    def using(self, settings: VoiceAnswerSettings) -> AnswerChecker:
        """The same tiers, with ``settings`` (the ones a card reads); itself when unchanged."""
        if settings is self._settings:
            return self
        return AnswerChecker(
            settings,
            embedder=self._embedder,
            llm=self._llm,
            embedding_model=self._embedding_model,
        )

    @property
    def meaning_on(self) -> bool:
        """Whether Tier 2 is switched on (whatever the answer's language)."""
        return self._settings.semantic_check

    @property
    def wants_feedback(self) -> bool:
        """Whether Tier 3 is switched on."""
        return self._settings.llm_feedback

    def wants_meaning(self, language: str) -> bool:
        """Whether Tier 2 runs for an answer in ``language``: switched on, and its model reads
        that language (English, or any with a multilingual model)."""
        if not self._settings.semantic_check:
            return False
        return meaning_supported(language, self._embedding_model())

    def first(
        self,
        transcript: str,
        answer: ModelAnswer,
        language: str = "",
    ) -> Optional[CoverageReport]:
        """Tier 1's report: the units lined up, the strategy's find and the shortcut; None
        when the note has nothing to compare with."""
        if answer.is_empty():
            return None
        settings = self._settings
        # The key phrases, else a long answer taken whole, at its own share.
        whole = not answer.key_phrases and not target_words(answer.text, language)
        units = (answer.text,) if whole and answer.text.strip() else answer.key_phrases
        line_up = PhraseLineUp(
            language,
            stem=answer.stem,
            word_match=settings.word_match,
            sound_rule=settings.sound_rule,
        )
        coverage = KeyPhraseCoverage(
            settings.match_coverage if whole else settings.phrase_threshold,
            language,
            stem=answer.stem,
            line_up=line_up.score,
        )
        report = coverage.check(transcript, answer, units)
        if report.unsupported:
            return report
        attempt = self.attempt(transcript, answer, language)
        exact = ExactWords(language, stem=answer.stem)
        found = bool(
            attempt is not None
            and attempt.accepted
            and exact.found(attempt.said or transcript, answer.text)
        )
        return replace(
            report,
            attempt=attempt,
            exact=exact.said(transcript, answer.text),
            found_exactly=found,
            whole=bool(units) and whole,
        )

    def judge(
        self, transcript: str, answer: ModelAnswer, language: str = ""
    ) -> Judgement:
        """The verdict and the correctness of ``transcript`` as an answer to ``answer``: the
        one judgement every reader takes (no answer for an empty transcript)."""
        if not transcript.strip():
            return Judgement(NO_ANSWER)
        return Judgement.of(self.first(transcript, answer, language))

    def attempt(
        self,
        transcript: str,
        answer: ModelAnswer,
        language: str = "",
        competitors: Sequence[str] = (),
    ) -> Optional[MatchResult]:
        """The ``match_strategy``'s verdict on ``transcript``, or None when the answer is no
        single target.

        The target is the model answer when it is one line of at most
        :data:`MAX_TARGET_TOKENS` words (a word, a phrase, a sentence); a longer answer is an
        explanation, which the key-phrase coverage judges on its own. The transcript and the
        target go through the same cleaner (:mod:`.tokens`), the target keeping its own words.

        Args:
            transcript: What was said.
            answer: The card's answer; its text is the target, its ``stem`` says whether
                another form of a word counts.
            language: The answer's language (cleaning and the sound rule follow it).
            competitors: Other answers the card offers; one said as well is a guess.
        """
        if not transcript.strip():
            return None
        target = target_words(answer.text, language)
        if not target:
            return None
        cleaner = DisfluencyCleaner(language)
        heard = cleaner.clean(transcript, protect=target)
        rivals = tuple(
            tokens for text in competitors if (tokens := cleaner.clean(text).tokens)
        )
        settings = self._settings
        request = MatchRequest(
            target,
            WORD if len(target) == 1 else PHRASE,
            heard.tokens,
            rivals,
            MatchLimits(
                settings.max_attempts,
                settings.match_coverage,
                settings.extra_token_cap,
                settings.word_match,
            ),
            heard.cues,
        )
        scorer = FuzzyPhoneticScorer(
            language,
            forms=answer.stem,
            accept=settings.word_match,
            sound=settings.sound_rule,
        )
        result = STRATEGIES.create(settings.match_strategy, scorer).match(request)
        kept = result.kept or (
            tuple(range(*result.matched_span)) if result.matched_span else ()
        )
        if result.accepted and kept and kept != tuple(range(len(heard.tokens))):
            # The best attempt of each target word, in order: no wrong tries, no restarts.
            result = replace(result, said=" ".join(heard.tokens[i] for i in kept))
        return result

    def meaning(
        self, report: CoverageReport, transcript: str, answer: ModelAnswer
    ) -> CoverageReport:
        """Tier 2: ``report`` extended with similarity and accepted paraphrases (blocking).

        Raises:
            ProviderError: When the embedding endpoint is unavailable.
        """
        checker = SemanticSimilarity(
            self._embedder(), self._settings.semantic_threshold
        )
        return checker.extend(report, transcript, answer)

    def feedback(
        self,
        report: CoverageReport,
        transcript: str,
        answer: ModelAnswer,
        question: str = "",
    ) -> CoverageReport:
        """Tier 3: ``report`` with the language model's verdict attached (blocking).

        Raises:
            ProviderError: When the provider fails.
            FeedbackError: When its reply cannot be read.
        """
        verdict = LLMFeedback(self._llm()).check(transcript, answer, question=question)
        return replace(report, feedback=verdict)


def target_words(text: str, language: str = "") -> tuple[str, ...]:
    """The words of ``text`` as one target the matching strategy looks for, or ``()``.

    One line of at most :data:`MAX_TARGET_TOKENS` words, in a language written with spaces; the
    answer keeps its own fillers and cue words ("I'm sorry" is an answer). A longer answer is
    an explanation, which only its key phrases can judge.
    """
    target_text = text.strip()
    if (
        not target_text
        or "\n" in target_text
        or primary_language(language) in UNSPACED_LANGUAGES
    ):
        return ()
    cleaner = DisfluencyCleaner(language)
    target = cleaner.clean(target_text, protect=cleaner.words(target_text)).tokens
    return tuple(target) if len(target) <= MAX_TARGET_TOKENS else ()


def short_answer(answer: ModelAnswer, language: str = "") -> bool:
    """Whether ``answer`` is a short answer: no key phrases, and one target the matching
    strategy looks for (:func:`target_words`: one line of at most :data:`MAX_TARGET_TOKENS`
    words). Anything else (an explanation, an answer judged by its key phrases) is not.
    """
    return not answer.key_phrases and bool(target_words(answer.text, language))


def meaning_supported(language: str, model: str = "") -> bool:
    """Whether Tier 2's ``model`` reads ``language``.

    English always; any language once the chosen model is a multilingual one
    (:func:`.semantic.reads_every_language`). Omnia's English MiniLM (all-MiniLM-L6-v2), or a
    model it does not know, reads English only.
    """
    return primary_language(language) in ("", "en") or reads_every_language(model)
