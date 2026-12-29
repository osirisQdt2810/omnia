"""What the card on screen expects of a spoken answer (no ``aqt`` import; see the bridge).

:class:`CardReader` reads a card through the reviewer bridge and Voice Answer's settings as they
read on that card (card > note type > global, :class:`NoteTypeSettings`): the model answer and
key phrases it is compared with, the text its typing box expects, whether Voice Answer runs on
it (its note type's or card's switch, Note types / cards) and in which language, whether it listens hands-free, what it does once an answer is written
down (and when nothing is heard), whether Voice Answer grades it, how the speech model is
hinted before it hears an answer (its Bias recognition, :meth:`CardReader.hint`), and which speech
and Scoring models hear it (a note type's or card's own, else the shared ones, ADR-115). The
controller and its hands-free extension ask it; the plugin asks it through the controller
(:attr:`~.controller.VoiceController.card`).

When the question on screen declared the answers its box accepts (core's
:class:`~omnia.core.reviewer.answer_events.AcceptedAnswers`: Memory Stages' Level 2 accepts any
synonym its note lists), the hint lists them all, and a take is typed and checked against the
one it is closest to. A card asked in steps (:class:`~omnia.core.reviewer.side.CardSteps`) declares each
step's answers so; its note's own answer fields and key phrases are the whole card's, never a step's.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import replace
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.config.note_types import OVERRIDES_KEY, NoteTypeSettings
from omnia.core.components.logs import get_logger
from omnia.core.reviewer.answer_events import AcceptedAnswers
from omnia.core.reviewer.side import CardSteps
from omnia.plugins.reviewing.voice_answer.cards.after_transcribing import (
    AfterTranscribing,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    HINTS,
    ContextFields,
    HintAids,
    HintCard,
    HintStrength,
    LeadInFields,
    RecognitionHint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.off import NoHint
from omnia.plugins.reviewing.voice_answer.matching.answer_source import (
    ModelAnswerResolver,
)
from omnia.plugins.reviewing.voice_answer.matching.checker import target_words
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
from omnia.plugins.reviewing.voice_answer.matching.sounds import SoundRule

if TYPE_CHECKING:
    from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
    from omnia.plugins.reviewing.voice_answer.reviewer.bridge import ReviewerBridge

logger = get_logger("voice_answer")


class CardReader:
    """What a card expects of a spoken answer, from the settings that card reads.

    Args:
        settings: Voice Answer's settings (every card's, unless ``scoped`` says otherwise).
        bridge: Reads the card's note, templates and typing box.
        scoped: The settings each note type and card reads; by default ``settings`` on every
            card.
        accepted: The answers the card on screen accepts, when its question declared them.
        aids: What a hint may ask beyond the speech model (sound-alikes, the Scoring model).
    """

    def __init__(
        self,
        settings: VoiceAnswerSettings,
        bridge: ReviewerBridge,
        scoped: Optional[NoteTypeSettings[VoiceAnswerSettings]] = None,
        accepted: Optional[AcceptedAnswers] = None,
        aids: Optional[HintAids] = None,
    ) -> None:
        self._bridge = bridge
        self._scoped = scoped or NoteTypeSettings(type(settings), {}, base=settings)
        self._accepted = accepted
        self._aids = aids or HintAids()
        # The (speech, scoring) endpoint pairs already warned about.
        self._warned: set[tuple[str, str]] = set()

    def settings(self, card: Any) -> VoiceAnswerSettings:
        """The settings ``card`` reads: its card's, else its note type's, else the global."""
        return self._scoped.for_card(card)

    def store(
        self,
        card: Any,
        values: Mapping[str, Any],
        write: Callable[[dict[str, Any]], None],
    ) -> None:
        """Change ``values`` where ``card`` reads them, and read them from now on: ``write`` is
        handed what changes in the section (the scopes' map, or the values themselves for a card
        that reads the feature's own)."""
        overrides = self._scoped.with_values(card, values) if card is not None else None
        if overrides is None:
            write(dict(values))
            self._scoped.rebase(values)
            return
        write({OVERRIDES_KEY: overrides})
        self._scoped.adopt(overrides)

    def model_answer(self, card: Any) -> ModelAnswer:
        """What a spoken answer to ``card`` is compared with (empty when it cannot be read, or
        on a card Voice Answer does not run on)."""
        if not self.runs_on(card):
            return ModelAnswer()
        try:
            answer = self._resolver(card).answer(self._bridge.card_view(card))
            if CardSteps.of(card) is None:
                return answer
            return replace(answer, text=self.expected(card), key_phrases=())
        # Boundary: a note that cannot be read still shows what was said.
        except Exception:
            logger.exception("voice_answer: could not read the note's answer fields")
            return ModelAnswer()

    def expected(self, card: Any) -> str:
        """The answer ``card`` expects as text: every answer its question declared (one per
        line), else its typing box's field, else the model answer."""
        if card is None:
            return ""
        declared = self._declared(card)
        if declared:
            return "\n".join(declared)
        if self._bridge.has_typing_box(card):
            return self._bridge.typed_answer(card)
        return self.model_answer(card).text

    def typed_answer(self, card: Any, heard: str = "") -> str:
        """What ``card``'s box expects of a take that heard ``heard``: the declared answer
        closest to it, else the box's own field."""
        if self._accepted is not None and card is not None:
            closest = self._accepted.closest(int(card.id), heard)
            if closest is not None:
                return closest
        return self._bridge.typed_answer(card)

    def box_answer(self, card: Any, heard: str = "") -> ModelAnswer:
        """What a take typed into the box is checked against: the box's expected text, with
        the card's key phrases and stemming (at a Memory Stages choice the hidden box expects
        the correct option; the key phrases are still the card's own field)."""
        return replace(self.model_answer(card), text=self.typed_answer(card, heard))

    def _declared(self, card: Any) -> tuple[str, ...]:
        if self._accepted is None:
            return ()
        return self._accepted.of(int(getattr(card, "id", 0) or 0))

    def runs_on(self, card: Any) -> bool:
        """Whether Voice Answer answers ``card``: its note type, or the card itself, is not
        switched off (Note types / cards)."""
        return self._scoped.enabled_on(card)

    def moves_on_by_word(self, card: Any) -> bool:
        """Whether ``card``'s back says a word (or an item) to move on: Voice Answer runs on
        it, with "Say a word to move on" on."""
        return self.runs_on(card) and self.settings(card).done_enabled is True

    def language(self, card: Any) -> str:
        """The language answers on ``card`` are given in (``""``: let the provider detect)."""
        return self._resolver(card).language

    def hands_free(self, card: Any) -> bool:
        """Whether ``card`` is answered hands-free: Voice Answer runs on it, in Auto mode."""
        return self.runs_on(card) and self._resolver(card).hands_free

    def after(self, card: Any) -> AfterTranscribing:
        """What ``card`` does once its answer is written down, and when nothing is heard."""
        return AfterTranscribing.of(self.settings(card))

    def grades(self, card: Any, answer: ModelAnswer) -> bool:
        """Whether Voice Answer measures an answer to ``card`` checked against ``answer``:
        "Grade spoken answers" on, as ``card`` reads it, and something to grade by: key
        phrases, else a short answer the matching strategy looks for. A typing box changes
        nothing here."""
        if not self.settings(card).grade_from_coverage:
            return False
        return bool(
            answer.key_phrases or target_words(answer.text, self.language(card))
        )

    def level(self, card: Any) -> str:
        """``card``'s Bias recognition (one this build does not know reads as Full)."""
        return HintStrength.of(self.settings(card).hint_strength)

    def scoring_method(self, card: Any) -> str:
        """``card``'s Scoring method: ``words`` (a speech model that scores) or ``sounds`` (a
        phoneme model)."""
        return str(self.settings(card).scoring_method)

    def sound_rule(self, card: Any) -> SoundRule:
        """How ``card`` compares two words' sounds (under Answer match)."""
        return self.settings(card).sound_rule

    def speech_pin(self, card: Any) -> dict[str, str]:
        """The speech model ``card`` is heard with, as the provider hub's pin: its note type's
        or card's own (``{provider, model, mode}``), else ``{}`` (Voice Answer's own choice).
        """
        if card is None:
            return {}
        choice = self.settings(card).speech_choice()
        if choice.inherits:
            return {}
        return {"provider": choice.provider, "model": choice.model, "mode": choice.mode}

    def aids(self, card: Any) -> HintAids:
        """What a hint on ``card`` may ask beyond the speech model, with its Scoring model (its
        note type's or card's own, else the shared one), built once per scope. With none
        chosen, its speech model scores when its endpoint is known to let it: asked on each
        call (never a request), so a catalog read since, or a refusal, applies to the next
        take."""
        if card is None:
            return self._aids
        settings = self.settings(card)
        aids = self._scoped.derived(card, self._aids_of)
        speech = aids.speech(settings.speech_choice())
        aids = aids.scoring_by_default(speech, settings.by_sounds)
        apart = aids.endpoints_apart(speech)
        if apart is not None and apart not in self._warned:
            # Once per pair: every checked take is uploaded twice, once to each endpoint.
            self._warned.add(apart)
            logger.warning(
                "voice_answer: the Scoring model is on %s, the speech model on %s: each "
                "take the Acoustic check weighs is uploaded to both; a Scoring model on the "
                "speech model's endpoint saves the second upload",
                apart[1],
                apart[0],
            )
        return aids

    def _aids_of(self, settings: VoiceAnswerSettings) -> HintAids:
        """The aids of one scope: with its chosen Scoring model, built once."""
        return self._aids.scoring_with(settings.scoring_choice())

    def hint(
        self,
        card: Any,
        strength: Optional[str] = None,
        expected: Optional[str] = None,
        context: Optional[str] = None,
    ) -> RecognitionHint:
        """How the speech model is hinted before it hears an answer to ``card``: its Hint
        strength (or ``strength``, a level tried on the same take), over its expected answer
        (or ``expected``, one answer another feature asks for, with no key phrases), key
        phrases, context (its Context fields, or ``context``, the text that feature says the
        answer belongs to) and lead-ins (no hint when the note cannot be read)."""
        if card is None:
            return NoHint(HintCard())
        try:
            settings = self.settings(card)
            view = self._bridge.card_view(card)
            steps = CardSteps.of(card)
            read = HintCard(
                expected=self.expected(card) if expected is None else expected,
                language=self.language(card),
                key_phrases=(
                    self.model_answer(card).key_phrases if expected is None else ()
                ),
                # A lender that names no context ("") leaves the card's own Context fields.
                context=(
                    context
                    or (steps.context if steps is not None else "")
                    or ContextFields(settings.context_fields).text(view.fields)
                ),
                neighbours=int(settings.neighbours),
                accept_ratio=float(settings.acoustic_ratio),
                by_sounds=settings.by_sounds,
                sound_rule=settings.sound_rule,
            )
            lead_ins = LeadInFields(settings.lead_in_fields).texts(
                view.fields, sentence=read.sentence
            )
            return HINTS.build(
                settings.hint_strength if strength is None else strength,
                replace(read, lead_ins=lead_ins),
                self.aids(card),
            )
        # Boundary: a note that cannot be read is transcribed without a hint.
        except Exception:
            logger.exception("voice_answer: could not read the note for the hint")
            return NoHint(HintCard())

    def _resolver(self, card: Any) -> ModelAnswerResolver:
        """The resolver of the settings ``card`` reads, built once per scope."""
        return self._scoped.derived(card, ModelAnswerResolver)
