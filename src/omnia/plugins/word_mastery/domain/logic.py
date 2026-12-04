"""Pure word-mastery logic: how well a card is remembered NOW, and what that unlocks.

No ``aqt``/``anki`` imports — the glue (:mod:`~omnia.plugins.word_mastery.integration.sweeper`) reads the
collection into the value objects here, so every rule unit-tests headless.

**Why "now", and not the interval.** A template that switches emphasis on ``ivl >= 4`` treats a
word studied a year ago and then abandoned exactly like a word reviewed yesterday: the interval
was set by the last review and nothing lowers it while the learner is away. The forgetting
curve does. Retrievability ``R`` is the probability of recalling the card right now, and it
falls with every day since the last review, so it is the measure that notices a break.

**The curve** is FSRS-6's:

    R(t, S) = (1 + factor * t / S) ** (-decay),   factor = 0.9 ** (-1 / decay) - 1

``t`` is days since the last review and ``S`` the stability in days (the ``t`` at which
``R = 0.9``, for any decay). Anki stores the per-preset ``decay`` on each card (e.g. ``0.154``);
when it is unknown — a collection on an Anki before FSRS-6, or a card with no memory state —
:data:`DEFAULT_DECAY` ``0.5`` is used, which is exactly the FSRS-4.5 curve
(``factor = 19/81``). A collection without FSRS has no stability at all; the scheduled interval
stands in for it (an SM-2 interval is the scheduler's own estimate of "still remembered after
this long"), so the same rules apply to it, a little less precisely.

**Which card speaks for the word.** Cards studied hands-free with auto-flip are graded Good by a
timer, so their FSRS numbers say how often the card was SHOWN, not whether it was recalled. A
note type therefore names its *truth* templates — the card where recall is actually measured,
typically the typed "meaning → word" card — and the word's strength comes from those. Until a
truth card has been reviewed, the weakest core card stands in.
"""

from __future__ import annotations

import enum
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from typing import Any, Optional

#: The decay used when the card carries none: the FSRS-4.5 forgetting curve.
DEFAULT_DECAY = 0.5

_DAYS_ROUND = 2
_R_ROUND = 4


class CardState(enum.IntEnum):
    """Anki's ``card.type``."""

    NEW = 0
    LEARNING = 1
    REVIEW = 2
    RELEARNING = 3


class MasteryStage(enum.IntEnum):
    """What a card template should emphasise, from weakest to strongest memory.

    * ``MEANING`` — the word is new, shaky or forgotten: show the definition.
    * ``USAGE`` — the meaning holds: show the word in use (an example sentence).
    * ``TRANSFER`` — well known: harder prompts (relations, production in a new context).
    """

    MEANING = 0
    USAGE = 1
    TRANSFER = 2

    @property
    def label(self) -> str:
        """The name templates compare against: ``"meaning"`` / ``"usage"`` / ``"transfer"``."""
        return self.name.lower()


class RecallFormat(enum.Enum):
    """How a template should ASK, given how likely the learner is to recall right now.

    Asking for free recall of a word the learner has mostly lost produces a blank stare and a
    failed card; offering four choices for a word they know cold teaches nothing. The format
    follows retrievability so the question is hard enough to be worth answering, and no harder.
    """

    #: One-click multiple choice with immediate feedback.
    CHOICE = "choice"
    #: A hint (first letter, a cloze) — or, hands-free, prompt / pause / answer.
    CUED = "cued"
    #: Typed or free recall.
    PRODUCE = "produce"


@dataclass(frozen=True)
class Recall:
    """A card's memory, reduced to what the forgetting curve needs.

    Attributes:
        stability_days: FSRS stability ``S`` — or the scheduled interval when there is none.
            ``0`` for a card that has never been studied.
        elapsed_days: Days since the last review (``t``); never negative.
        decay: The curve's decay, positive as Anki stores it.
    """

    stability_days: float
    elapsed_days: float
    decay: float = DEFAULT_DECAY

    @classmethod
    def of(
        cls,
        *,
        stability_days: Optional[float],
        ivl_days: float,
        elapsed_days: Optional[float],
        decay: Optional[float],
    ) -> Recall:
        """Build a recall from what a card carries, filling the gaps the module docstring names.

        Args:
            stability_days: FSRS stability, or None when the card has no memory state (FSRS off,
                or never reviewed under it) — the interval then stands in.
            ivl_days: The scheduled interval (``card.ivl``).
            elapsed_days: Days since the last review, or None when unknown — read as ``0``, so a
                card the glue could not date counts as just reviewed rather than forgotten.
            decay: The card's decay, or None/zero for :data:`DEFAULT_DECAY`. A negative value
                (how the FSRS papers write it) is taken by magnitude.
        """
        stability = stability_days if stability_days is not None else ivl_days
        return cls(
            stability_days=max(0.0, float(stability or 0.0)),
            elapsed_days=max(0.0, float(elapsed_days or 0.0)),
            decay=abs(float(decay)) if decay else DEFAULT_DECAY,
        )

    @property
    def retrievability(self) -> float:
        """The probability of recalling the card now (0-1); ``0`` when nothing was learned."""
        if self.stability_days <= 0:
            return 0.0
        decay = self.decay if self.decay > 0 else DEFAULT_DECAY
        factor = 0.9 ** (-1.0 / decay) - 1.0
        return float((1.0 + factor * self.elapsed_days / self.stability_days) ** -decay)


@dataclass(frozen=True)
class CardMemory:
    """One card's memory plus the scheduling facts that override it.

    Attributes:
        state: The card's :class:`CardState` (``card.type``).
        recall: Its stability / elapsed time / decay.
        lapsed_this_session: The card was answered Again since Omnia started this session. Its
            memory state may already have recovered on paper (a long-stability card keeps a
            fair stability after one lapse), but the learner just failed it.
        last_stage: The stage the card showed the last time it was answered, when known — the
            anchor :class:`MasteryPolicy`'s hysteresis is measured from.
    """

    state: CardState
    recall: Recall
    lapsed_this_session: bool = False
    last_stage: Optional[MasteryStage] = None

    @property
    def is_new(self) -> bool:
        """Never studied."""
        return self.state is CardState.NEW

    @property
    def unsettled(self) -> bool:
        """In (re)learning, or failed this session — whatever its numbers say, it is shaky."""
        return self.lapsed_this_session or self.state in (
            CardState.LEARNING,
            CardState.RELEARNING,
        )


@dataclass(frozen=True)
class CardMastery:
    """A card's assessed stage, with the numbers it was assessed from."""

    stage: MasteryStage
    retrievability: float
    stability_days: float


@dataclass(frozen=True)
class MasteryPolicy:
    """Turns a :class:`CardMemory` into a :class:`MasteryStage`.

    A stage is EARNED by stability and current retrievability together — stability alone is
    exactly the static-interval rule this feature replaces:

    * ``TRANSFER`` when ``S >= transfer_stability_days`` and ``R >= transfer_retrievability``;
    * else ``USAGE`` when ``S >= usage_stability_days`` and ``R >= usage_retrievability``;
    * else ``MEANING``.

    **Hysteresis.** ``R`` drifts down every day between reviews and jumps back up at each one,
    so a card sitting near a gate would switch its template back and forth on alternate days.
    The gate is therefore moved by ``margin`` relative to the stage the card showed LAST time:
    climbing above it needs ``R >= gate + margin``, staying at or below it needs only
    ``R >= gate - margin``. A card with no recorded stage meets the plain gate.

    Then the earned stage is DEMOTED by how far ``R`` has fallen: below ``demote_below`` it
    drops one stage, below ``reset_below`` it is ``MEANING``. With the shipped numbers the
    gates (0.80 / 0.85) sit above ``demote_below`` (0.70), so a card that low has already
    failed every gate and the demotion adds nothing; it bites when a gate is set below it.

    New, (re)learning and failed-this-session cards are ``MEANING`` whatever their numbers.

    Example (decay 0.5): a card with ``S = 30`` reviewed on its due day (``t = 30``) reads
    ``R = 0.90`` → TRANSFER; the same card 60 days after its last review reads ``R ≈ 0.83`` →
    USAGE, and its template is back to the example sentence.
    """

    usage_stability_days: float = 4.0
    usage_retrievability: float = 0.80
    transfer_stability_days: float = 21.0
    transfer_retrievability: float = 0.85
    demote_below: float = 0.70
    reset_below: float = 0.50
    margin: float = 0.03

    @classmethod
    def from_settings(cls, settings: Any) -> MasteryPolicy:
        """Read the thresholds off the plugin's settings model."""
        return cls(
            usage_stability_days=settings.usage_stability_days,
            usage_retrievability=settings.usage_retrievability,
            transfer_stability_days=settings.transfer_stability_days,
            transfer_retrievability=settings.transfer_retrievability,
            demote_below=settings.demote_below,
            reset_below=settings.reset_below,
            margin=settings.hysteresis_margin,
        )

    def assess(self, memory: CardMemory) -> CardMastery:
        """The card's stage, with the R and S it was read from."""
        recall = memory.recall
        return CardMastery(
            stage=self.stage(memory),
            retrievability=recall.retrievability,
            stability_days=recall.stability_days,
        )

    def stage(self, memory: CardMemory) -> MasteryStage:
        """See the class docstring for the rule."""
        if memory.is_new or memory.unsettled:
            return MasteryStage.MEANING
        retrievability = memory.recall.retrievability
        if retrievability < self.reset_below:
            return MasteryStage.MEANING
        earned = self._earned(
            memory.recall.stability_days, retrievability, memory.last_stage
        )
        if retrievability < self.demote_below:
            return MasteryStage(max(MasteryStage.MEANING, earned - 1))
        return earned

    def _earned(
        self,
        stability: float,
        retrievability: float,
        last: Optional[MasteryStage],
    ) -> MasteryStage:
        gates = (
            (
                MasteryStage.TRANSFER,
                self.transfer_stability_days,
                self.transfer_retrievability,
            ),
            (MasteryStage.USAGE, self.usage_stability_days, self.usage_retrievability),
        )
        for stage, min_stability, min_retrievability in gates:
            bar = min_retrievability + self._shift(stage, last)
            if stability >= min_stability and retrievability >= bar:
                return stage
        return MasteryStage.MEANING

    def _shift(self, stage: MasteryStage, last: Optional[MasteryStage]) -> float:
        """How far the R gate of ``stage`` moves, seen from the ``last`` stage shown."""
        if last is None:
            return 0.0
        return self.margin if stage > last else -self.margin


@dataclass(frozen=True)
class FormatPolicy:
    """Picks the :class:`RecallFormat` from the shown card's current retrievability.

    ``R < cued_from`` → choice; ``cued_from <= R < produce_from`` → cued; above → produce. New,
    (re)learning and failed-this-session cards always get choice: there is nothing reliable to
    recall yet.
    """

    cued_from: float = 0.75
    produce_from: float = 0.90

    @classmethod
    def from_settings(cls, settings: Any) -> FormatPolicy:
        """Read the thresholds off the plugin's settings model."""
        return cls(cued_from=settings.cued_from, produce_from=settings.produce_from)

    def format_for(self, memory: CardMemory) -> RecallFormat:
        """The format for a card with ``memory``."""
        if memory.is_new or memory.unsettled:
            return RecallFormat.CHOICE
        retrievability = memory.recall.retrievability
        if retrievability >= self.produce_from:
            return RecallFormat.PRODUCE
        if retrievability >= self.cued_from:
            return RecallFormat.CUED
        return RecallFormat.CHOICE


#: The formats from easiest to hardest: the scale :class:`SupportedFormats` measures distance on.
_FORMAT_ORDER = (RecallFormat.CHOICE, RecallFormat.CUED, RecallFormat.PRODUCE)


@dataclass(frozen=True)
class SupportedFormats:
    """The question formats one note type's templates can actually draw.

    :class:`FormatPolicy` says what memory strength alone suggests; a template with no options
    list cannot ask in ``choice``, one with no hint cannot ask ``cued``. :meth:`fit` maps the
    wanted format to the nearest one the templates support — up the scale from ``choice``, down
    it from ``produce`` — so the template is never told a format it cannot show. On a tie (a
    ``cued`` card whose templates have only ``choice`` and ``produce``) the EASIER one wins: a
    question too easy costs one easy answer, one too hard costs a failed card and a lapse.

    Attributes:
        formats: The supported formats; never empty.
    """

    formats: frozenset[RecallFormat] = frozenset(_FORMAT_ORDER)

    @classmethod
    def of(cls, stored: Any) -> SupportedFormats:
        """Read the stored list leniently (ADR-010).

        Absent, not a list, or naming no format this version knows: every format. A value this
        version does not know (a newer Omnia's format) is ignored here and kept in storage.
        """
        if not isinstance(stored, list):
            return cls()
        known = {f for f in _FORMAT_ORDER if f.value in stored}
        return cls(frozenset(known)) if known else cls()

    def fit(self, wanted: RecallFormat) -> RecallFormat:
        """The supported format nearest to ``wanted``; the easier one on a tie."""
        rank = _FORMAT_ORDER.index
        return min(self.formats, key=lambda f: (abs(rank(f) - rank(wanted)), rank(f)))

    def values(self) -> list[str]:
        """The supported formats' names, easiest first."""
        return [f.value for f in _FORMAT_ORDER if f in self.formats]


@dataclass(frozen=True)
class WordMastery:
    """How well a WORD (a note) is known.

    Read from its truth cards when at least one has been reviewed, otherwise from its core
    cards (see the module docstring). Either way each dimension is the minimum over the cards
    read — stage, retrievability and stability — so "the word is at USAGE with R 0.9" means
    every one of them is at least there.

    New cards are left out while at least one card of the group has been studied, so a template
    added to a note type later does not drag every existing word back to zero until the new card
    is introduced. A word with nothing studied is ``MEANING`` with ``R = 0``.

    Attributes:
        stage: The lowest stage read.
        retrievability: The lowest R read.
        stability_days: The lowest S read.
        unsettled: A card read is in (re)learning or failed this session.
        truth: The weakest reviewed truth card, or None when no truth card has been reviewed
            (the word was then read from its core cards).
    """

    stage: MasteryStage
    retrievability: float
    stability_days: float
    unsettled: bool
    truth: Optional[CardMastery] = None

    @classmethod
    def unknown(cls) -> WordMastery:
        """A word nothing has been learned about."""
        return cls(MasteryStage.MEANING, 0.0, 0.0, unsettled=False)

    @classmethod
    def of(
        cls,
        policy: MasteryPolicy,
        cores: Iterable[CardMemory],
        truths: Iterable[CardMemory] = (),
    ) -> WordMastery:
        """Combine a note's card memories (see the class docstring)."""
        studied_truths = [memory for memory in truths if not memory.is_new]
        if studied_truths:
            word = cls._weakest(policy, studied_truths)
            truth = CardMastery(word.stage, word.retrievability, word.stability_days)
            return replace(word, truth=truth)
        studied = [memory for memory in cores if not memory.is_new]
        if not studied:
            return cls.unknown()
        return cls._weakest(policy, studied)

    @classmethod
    def _weakest(
        cls, policy: MasteryPolicy, memories: Sequence[CardMemory]
    ) -> WordMastery:
        assessed = [policy.assess(memory) for memory in memories]
        return cls(
            stage=min(item.stage for item in assessed),
            retrievability=min(item.retrievability for item in assessed),
            stability_days=min(item.stability_days for item in assessed),
            unsettled=any(memory.unsettled for memory in memories),
        )


@dataclass(frozen=True)
class MasteryReport:
    """What a card template is told about the card on screen and its word."""

    card: CardMastery
    word: WordMastery
    format: RecallFormat
    auto_flip_active: bool = False
    card_id: int = 0
    reps: int = 0
    lapses: int = 0
    #: What memory strength alone suggests, before :meth:`SupportedFormats.fit`; None: the
    #: same as ``format``.
    format_wanted: Optional[RecallFormat] = None

    def payload(self) -> dict[str, Any]:
        """The ``window.omniaMastery`` object, JSON-ready.

        Keys are APPEND-ONLY (ADR-026): card templates read them, and a template cannot be
        upgraded with the add-on.

        Keys:
            card_id: the card on screen — a template sends it back with its score, so a score
                can never land on a different card.
            stage / stage_index / retrievability / stability_days: the card on screen.
            format: ``"choice" | "cued" | "produce"`` — how to ask it: always one the note
                type's templates can show (:class:`SupportedFormats`).
            word_stage / word_retrievability: the note as a whole (:class:`WordMastery`).
            truth_stage / truth_retrievability: its weakest reviewed truth card, or ``null``
                when none has been reviewed yet.
            auto_flip_active: Auto Flip will grade this card by timer, so a template should
                not wait for a click.
            reps / lapses: how many times the card on screen was answered, and forgotten,
                before this showing (Anki's own counts). A template can rotate what it asks by
                ``reps`` — the n-th showing asks the n-th item — where the calendar day would
                repeat the same item when a card comes back on the same day.
            format_wanted: the format memory strength alone suggests (:class:`FormatPolicy`),
                which differs from ``format`` only when the templates cannot show it.
        """
        truth = self.word.truth
        return {
            "card_id": self.card_id,
            "stage": self.card.stage.label,
            "stage_index": int(self.card.stage),
            "retrievability": round(self.card.retrievability, _R_ROUND),
            "stability_days": round(self.card.stability_days, _DAYS_ROUND),
            "format": self.format.value,
            "word_stage": self.word.stage.label,
            "word_retrievability": round(self.word.retrievability, _R_ROUND),
            "truth_stage": truth.stage.label if truth else None,
            "truth_retrievability": (
                round(truth.retrievability, _R_ROUND) if truth else None
            ),
            "auto_flip_active": self.auto_flip_active,
            "reps": self.reps,
            "lapses": self.lapses,
            "format_wanted": (self.format_wanted or self.format).value,
        }


@dataclass(frozen=True)
class NoteTypeRoles:
    """What each of a note type's card templates is for.

    ``None`` and an empty set mean different things for the two optional roles: ``None`` is
    "not configured, use the default", an empty set is "configured: none". The settings dialog
    always writes explicit lists, so a user who sets every template to "Not used" gets exactly
    that, not the default back.

    Attributes:
        core_templates: Templates whose cards measure the word itself (definition, example
            cloze). None: every template that is not a relation template.
        relation_templates: Synonym / antonym / family / phrasal cards, gated by
            :class:`RelationGate`. A template named here is never core or truth.
        truth_templates: The templates where recall is actually measured (the typed card);
            the word's strength is read from them once one is reviewed. None: filled in by
            :meth:`with_default_truth` (the typed templates). Empty: the weakest core card
            speaks for the word.
    """

    core_templates: Optional[frozenset[str]] = None
    relation_templates: frozenset[str] = frozenset()
    truth_templates: Optional[frozenset[str]] = None

    @classmethod
    def of(
        cls,
        core: Optional[Sequence[str]] = None,
        relation: Sequence[str] = (),
        truth: Optional[Sequence[str]] = None,
    ) -> NoteTypeRoles:
        """Build from name lists (None for "not configured")."""
        return cls(
            None if core is None else frozenset(core),
            frozenset(relation),
            None if truth is None else frozenset(truth),
        )

    def with_default_truth(self, templates: Iterable[str]) -> NoteTypeRoles:
        """These roles, with ``templates`` as the truth templates if none were configured."""
        if self.truth_templates is not None:
            return self
        return replace(
            self,
            truth_templates=frozenset(t for t in templates if not self.is_relation(t)),
        )

    def named(self) -> frozenset[str]:
        """Every template name any role lists."""
        return (
            (self.core_templates or frozenset())
            | self.relation_templates
            | (self.truth_templates or frozenset())
        )

    def is_relation(self, template: str) -> bool:
        """``template`` is gated."""
        return template in self.relation_templates

    def is_truth(self, template: str) -> bool:
        """``template`` measures recall for real."""
        return (
            self.truth_templates is not None
            and template in self.truth_templates
            and not self.is_relation(template)
        )

    def is_core(self, template: str) -> bool:
        """``template`` measures the word."""
        if self.is_relation(template):
            return False
        return self.core_templates is None or template in self.core_templates


class RelationAction(enum.Enum):
    """What a sweep does with one note's relation cards."""

    #: Not ready, and never released: keep locked cards locked, lock never-seen new ones.
    LOCK = "lock"
    #: Ready: release them (subject to the daily unlock cap).
    UNLOCK = "unlock"
    #: Released before and still holding: leave everything as it is.
    KEEP = "keep"
    #: Released before but shaky today: bury the relation cards due today (back tomorrow).
    HOLD = "hold"


@dataclass(frozen=True)
class RelationGate:
    """Decides when a word's relation cards may be studied.

    A relation card (synonym, antonym, word family) asks about the word's neighbours, and only
    makes sense once the word itself is secure; studied too early it is noise that competes with
    the meaning for the same memory.

    * **Unlock** needs the word (its truth card, see :class:`WordMastery`) to be settled with
      ``S >= unlock_stability_days`` and ``R >= unlock_retrievability``.
    * A note whose relation cards have never been released stays **locked** until then.
    * A released note is never locked again — its cards may hold review history the learner
      would lose sight of — but it is **held back** for the day when the word is shaky: a
      card read in (re)learning or failed this session, or ``R < hold_below`` (typically after
      a break). Otherwise it is **kept** as it is.

    The unlock bar (0.85) sitting above the hold bar (0.80) is deliberate: a word hovering
    around one number would otherwise flip between states on alternate days.
    """

    unlock_stability_days: float = 21.0
    unlock_retrievability: float = 0.85
    hold_below: float = 0.80

    @classmethod
    def from_settings(cls, settings: Any) -> RelationGate:
        """Read the thresholds off the plugin's settings model."""
        return cls(
            unlock_stability_days=settings.unlock_stability_days,
            unlock_retrievability=settings.unlock_retrievability,
            hold_below=settings.hold_below,
        )

    def is_ready(self, word: WordMastery) -> bool:
        """The word is secure enough to study its relations."""
        return (
            not word.unsettled
            and word.stability_days >= self.unlock_stability_days
            and word.retrievability >= self.unlock_retrievability
        )

    def decide(self, word: WordMastery, *, released: bool) -> RelationAction:
        """The action for one note.

        Args:
            word: The note's word strength.
            released: The note's relation cards were released before (one has been studied,
                or Omnia marked one released).
        """
        if self.is_ready(word):
            return RelationAction.UNLOCK
        if not released:
            return RelationAction.LOCK
        if word.unsettled or word.retrievability < self.hold_below:
            return RelationAction.HOLD
        return RelationAction.KEEP
