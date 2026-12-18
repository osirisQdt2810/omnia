"""Step-through on the reviewer: :class:`StepReviewer`, the walk through a long answer's parts.

On the question of a card it is on for (its note type's entry on, its template carrying the
step container, ``data-omnia-step``, and its answer stepped), it:

* claims the card (``ctx.answers.askers``): Memory Stages draws no panel or box on it and Voice
  Answer does not grade it; Memory Stages' form for the showing is read by name instead
  (its form decision) and every part is asked in it, the weakest one easier;
* hands the page its parts and how each is asked, once the card is drawn (:mod:`.page`), and
  holds Auto Flip's question timer while parts are still to be answered;
* scores each part the page reports (``omnia:step_through:part``) and answers with its score;
  ``finish`` (Show all) closes the walk;
* takes Enter while parts are still to be answered: the page's next part, never the flip;
* grades the card once the walk is finished (:mod:`.grader`), and on the answer side hands the
  page what each part scored.

Everything is per showing: a card shown again (Again, Undo) starts a new walk. Imports Anki only
through ``anki_compat``; another feature is only ever looked up by name (ADR-019).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.reviewer.ease_pipeline import EASE_NAMES, Showing
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.interview_speaking.step_through.answer import (
    AnswerParts,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.asking import (
    CHOICE,
    SAY,
    AskPlan,
    PartChoices,
    PartForms,
    WeakParts,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.config import (
    DEFAULT_FORMAT_FIELD,
    DEFAULT_GROUP_FIELD,
    StepThroughSettings,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.flow import (
    PartReport,
    PartScorer,
    StepState,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.reviewer.grader import (
    MEASURES,
    PRIORITY,
    StepGrader,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.reviewer.page import (
    ENTER_JS,
    StepPage,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.reviewer.pool import (
    PartPool,
)

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope

logger = get_logger("sample_library")

#: The attribute a card template's step container carries: only such a template is stepped.
MARKER = "data-omnia-step"
#: Published by other features while they run, asked for by NAME, never imported.
FORMS = "word_mastery.forms"
VOICE = "voice_answer.practice"
AUTO_FLIP = "auto_flip.runtime"
#: Where the running walk is kept while it runs, so the stop finds the one that started.
RUNNING = "step_through.walk"
#: Always closes a part said aloud, whatever the trigger word.
DONE = "done"


class StepReviewer:
    """Walks the parts of the long answers of the note types the feature is on for.

    Args:
        feature_id: The feature's id: its ``pycmd`` namespace, grader and claim.
        scope: Where the feature is on, and its settings.
        pool: The other notes' parts (choices draw from them).
        scorer: Scores a part's answer (Voice Answer's spoken score found by name).
    """

    def __init__(
        self,
        feature_id: str,
        scope: FeatureScope,
        pool: Optional[PartPool] = None,
        scorer: Optional[PartScorer] = None,
    ) -> None:
        self._id = feature_id
        self._scope = scope
        settings = scope.settings
        self._settings = (
            settings
            if isinstance(settings, StepThroughSettings)
            else StepThroughSettings()
        )
        self._pool = pool or PartPool()
        self._scorer = scorer or PartScorer(lambda: services.lookup(VOICE))
        self._ctx: Optional[PluginContext] = None
        self._grader: Optional[StepGrader] = None
        # The walk of the card on screen (one at a time), by card id.
        self._states: dict[int, StepState] = {}
        # Whether a showing is stepped, decided once per showing: every asker asks.
        self._asks: dict[tuple[int, int], bool] = {}

    # --- lifecycle ------------------------------------------------------------------------
    def attach(self, ctx: PluginContext) -> None:
        """Claim, draw, route, grade and take Enter through ``ctx``'s seams."""
        self._ctx = ctx
        self._grader = StepGrader(
            self._id, self.state_of, ctx.ease, self._settings.remember_weak_parts
        )
        ctx.answers.askers.claim(self._id, self.asks)
        ctx.web.add_dynamic(
            self._id, on_question=self.question_js, on_answer=self.answer_js
        )
        ctx.web.add_handler(self._id, "part", self.on_part)
        ctx.web.add_handler(self._id, "finish", self.on_finish)
        ctx.ease.add_transformer(
            self._id,
            self._grader.grade,
            PRIORITY,
            measures=MEASURES,
            describer=self._grader.describe,
        )
        anki_compat.wrap_reviewer_enter_key(self.on_enter, self._id)
        anki_compat.subscribe_hook(
            "reviewer_will_answer_card", self._grader.stage_weak_parts
        )
        anki_compat.subscribe_hook("reviewer_will_end", self.forget)
        services.provide(RUNNING, self)
        for note_type, entry in self._scope.entries.items():
            self._pool.warm(note_type, entry)

    def stop(self) -> None:
        """Undo :meth:`attach`."""
        ctx = self._ctx
        if ctx is None:
            return
        StepReviewer.release(ctx, self._id)
        if self._grader is not None:
            anki_compat.unsubscribe_hook(
                "reviewer_will_answer_card", self._grader.stage_weak_parts
            )
        anki_compat.unsubscribe_hook("reviewer_will_end", self.forget)
        if services.lookup(RUNNING) is self:
            services.revoke(RUNNING)
        self.forget()
        self._ctx = None

    @staticmethod
    def detach(ctx: PluginContext, feature_id: str) -> None:
        """Stop the walk running now; harmless when none runs."""
        running = services.lookup(RUNNING)
        if isinstance(running, StepReviewer):
            running.stop()
        StepReviewer.release(ctx, feature_id)

    @staticmethod
    def release(ctx: PluginContext, feature_id: str) -> None:
        """Take every seam ``feature_id`` holds back (each is safe when it holds none)."""
        ctx.answers.askers.release(feature_id)
        ctx.web.remove(feature_id)
        ctx.ease.remove_transformer(feature_id)
        anki_compat.restore_reviewer_enter_key(feature_id)

    def forget(self, *_args: Any) -> None:
        """Leaving the reviewer: no walk is kept, and notes are read again next session."""
        self._states.clear()
        self._asks.clear()
        self._pool.forget()

    # --- which cards ----------------------------------------------------------------------
    def asks(self, card: Any) -> bool:
        """Whether ``card``'s question is stepped (the claim every other asker reads)."""
        if card is None:
            return False
        showing = Showing.of(card)
        key = (showing.card_id, showing.reps)
        if key not in self._asks:
            self._asks = {key: self._stepped(card) is not None}
        return self._asks[key]

    def _stepped(self, card: Any) -> Optional[tuple[Any, AnswerParts, dict[str, str]]]:
        """``card``'s entry, parts and fields when its question is stepped; else None."""
        try:
            note_type = anki_compat.card_note_type_name(card)
            if not self._scope.applies_to(note_type):
                return None
            front, _back = anki_compat.card_template_sources(card)
            if MARKER not in front:
                return None
            entry = self._scope.entry_for(note_type)
            if entry is None:
                return None
            fields = anki_compat.card_note_fields(card)
        # Broad at this boundary: a card that cannot be read is a card left as it is.
        except Exception:
            logger.exception("step_through: could not read the card")
            return None
        parts = AnswerParts.of(
            fields.get(entry.parts_field, ""),
            fields.get(entry.answer_field, ""),
            fields.get(entry.key_phrases_field, ""),
            fields.get(DEFAULT_FORMAT_FIELD, ""),
        )
        return (entry, parts, fields) if parts.stepped else None

    def state_of(self, card: Any) -> Optional[StepState]:
        """The walk of ``card``'s showing on screen, or None."""
        if card is None:
            return None
        state = self._states.get(int(card.id))
        showing = Showing.of(card)
        if state is None or state.showing != (showing.card_id, showing.reps):
            return None
        return state

    # --- the question ---------------------------------------------------------------------
    def question_js(self, card: Any) -> Optional[str]:
        """Start the walk of ``card``'s showing and hand its page the parts; None elsewhere."""
        self._states = {}
        if card is None or not self.asks(card):
            return None
        stepped = self._stepped(card)
        if stepped is None:
            return None
        state = self._walk(card, *stepped)
        self._states = {state.card_id: state}
        self._hold_auto_flip(state.card_id)
        if self._ctx is not None:
            # Grading Status may have described the card before this walk existed.
            self._ctx.ease.announce_status_change()
        voice = callable(getattr(services.lookup(VOICE), "score", None))
        trigger = self._settings.trigger_word.strip().lower() or DONE
        payload = {
            "card_id": state.card_id,
            "side": "question",
            "graded": state.measures,
            "voice": voice,
            "until": list(dict.fromkeys([trigger, DONE])),
            "parts": state.parts_payload(),
            "labels": StepPage.labels(word=trigger),
        }
        return StepPage.deliver_js(payload)

    def _walk(
        self, card: Any, entry: Any, parts: AnswerParts, fields: dict[str, str]
    ) -> StepState:
        """The walk of ``card``'s showing: each part's form, choice or cue."""
        showing = Showing.of(card)
        decided = self._decided(card)
        weakest = None
        if self._settings.remember_weak_parts:
            weakest = WeakParts.weakest(anki_compat.card_custom_data(card), len(parts))
        forms = PartForms.of(decided, len(parts), weakest)
        note_type = anki_compat.card_note_type_name(card)
        choices = PartChoices(
            self._pool.notes(note_type, entry) if CHOICE in forms else ()
        )
        asked = AskPlan(choices).ask(
            parts,
            forms,
            note_id=int(getattr(card, "nid", 0) or 0),
            group=fields.get(DEFAULT_GROUP_FIELD, "").strip(),
            seed=f"{showing.card_id}:{showing.reps}",
        )
        voice = callable(getattr(services.lookup(VOICE), "score", None))
        measures = voice or any(a.form != SAY for a in asked)
        return StepState(showing.card_id, showing.reps, parts, asked, measures=measures)

    @staticmethod
    def _decided(card: Any) -> str:
        """Memory Stages' form for the showing (``""`` when it is off or does not ask)."""
        form_for = getattr(services.lookup(FORMS), "form_for", None)
        if not callable(form_for):
            return ""
        try:
            return str(form_for(card) or "")
        # Another feature's failure must cost the form, never the card.
        except Exception:
            logger.exception("step_through: could not read Memory Stages' form")
            return ""

    @staticmethod
    def _hold_auto_flip(card_id: int) -> None:
        """Keep Auto Flip from turning the card over while parts are still to be answered."""
        hold = getattr(services.lookup(AUTO_FLIP), "hold_question", None)
        if not callable(hold):
            return
        try:
            hold(card_id)
        # Another plugin's failure must not cost the walk; the timer then simply runs.
        except Exception:
            logger.exception("step_through: could not hold Auto Flip's question timer")

    # --- what the page reports ------------------------------------------------------------
    def on_part(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        """A part answered on the page: score it, and say how it scored."""
        state, error = self._live_state(context)
        if state is None:
            return {"ok": False, "error": error}
        report = PartReport.parse(data)
        if report is None or report.card_id != state.card_id:
            return {"ok": False, "error": "invalid part"}  # i18n: keep
        if report.index >= len(state.parts):
            return {"ok": False, "error": "no such part"}  # i18n: keep
        part = state.parts.parts[report.index]
        score = self._scorer.score(part, state.asked[report.index], report)
        if not state.record(score):
            return {"ok": False, "error": "part already in"}  # i18n: keep
        return {
            "ok": True,
            "part": score.payload(),
            **self._progress(state, context.card),
        }

    def on_finish(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        """The page ends the walk (Show all): every part not reached is skipped."""
        state, error = self._live_state(context)
        if state is None:
            return {"ok": False, "error": error}
        state.close()
        return {"ok": True, **self._progress(state, context.card)}

    def _live_state(self, context: Any) -> tuple[Optional[StepState], str]:
        """The walk of the card the reviewer shows, when ``context`` is that reviewer on its
        question (Card Layout and the Previewer draw the same template)."""
        reviewer = getattr(anki_compat.main_window(), "reviewer", None)
        card = getattr(reviewer, "card", None)
        if reviewer is None or context is not reviewer or card is None:
            return None, "not from the reviewer"  # i18n: keep
        if anki_compat.reviewer_side() != "question":
            return None, "not on the question"  # i18n: keep
        state = self.state_of(card)
        if state is None:
            return None, "no walk on this card"  # i18n: keep
        return state, ""

    def _progress(self, state: StepState, card: Any) -> dict[str, Any]:
        """The parts so far, and the final grade once the walk is finished; Grading Status is
        told (its label follows the walk)."""
        card_score = state.card_score()
        out: dict[str, Any] = {"line": card_score.line(), "finished": state.finished}
        final = self._final(state, card)
        if final is not None:
            out["final"] = final
        if self._ctx is not None:
            self._ctx.ease.announce_status_change()
        return out

    def _final(self, state: StepState, card: Any) -> Optional[dict[str, Any]]:
        """The walk's final score and grade (None while open, or when no part counts)."""
        if not state.finished or self._grader is None:
            return None
        measured = self._grader.measured(card, state)
        if measured is None:
            return None
        card_score = state.card_score()
        return {
            "score": measured.score,
            "percent": f"{round(measured.score * 100)}%",
            "ease": int(measured),
            "grade": EASE_NAMES.get(int(measured), ""),
            "words": card_score.words(measured.score, int(measured)),
        }

    # --- Enter ----------------------------------------------------------------------------
    def on_enter(self, reviewer: Any, original: Callable[[], None]) -> None:
        """Enter on a question whose parts are still to be answered asks the next part."""
        card = getattr(reviewer, "card", None)
        state = self.state_of(card)
        on_question = getattr(reviewer, "state", "") == "question"
        if on_question and state is not None and state.open:
            anki_compat.reviewer_eval(ENTER_JS)
            return
        original()

    # --- the answer -----------------------------------------------------------------------
    def answer_js(self, card: Any) -> Optional[str]:
        """The back: what each part scored (the walk is closed if the card was turned early)."""
        state = self.state_of(card)
        if state is None:
            return None
        if state.open:
            state.close()
            if self._ctx is not None:
                self._ctx.ease.announce_status_change()
        final = self._final(state, card)
        payload = {
            "card_id": state.card_id,
            "side": "answer",
            "graded": state.measures,
            "parts": [
                {"text": part.text, **score.payload()}
                for part, score in zip(state.parts.parts, state.scores(), strict=True)
            ],
            "line": state.card_score().line(),
            "final": final,
            "labels": StepPage.labels(),
        }
        return StepPage.deliver_js(payload)
