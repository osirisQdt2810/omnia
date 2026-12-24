"""Band Estimate on the reviewer: :class:`ExamReviewer`, the two sides of an Exam card.

The front of a Speaking Exam starts a sitting; the page reports each answer's start and end
(``start`` / ``stop``) and :mod:`.spoken` hears it. On the back of either Exam the page asks
what to draw (``state``, with the written answer) and, at the learner's press, for the estimate
(``estimate``); a result is pushed to it only while that card's back is still on screen.

It draws and it asks a model. It never grades: no quiz is reported, no rubric tapped, no ease
touched (ADR-023, ADR-145). Imports Anki only through ``anki_compat``.
"""

from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING, Any, NamedTuple, Optional

import omnia.gui.samples.sample.ielts.band_estimate as _gui
from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import tr
from omnia.core.language.notes.text import strip_markup
from omnia.core.reviewer.side import ANSWER, QUESTION
from omnia.core.reviewer.web_injector import WebAsset
from omnia.core.system import anki_compat
from omnia.gui.shell.kit.assets import read_asset
from omnia.plugins.samples.sample.ielts.band_estimate.config import (
    SPEAKING,
    BandEstimateNoteType,
    BandEstimateSettings,
)
from omnia.plugins.samples.sample.ielts.band_estimate.estimating.answer import (
    ExamAnswer,
)
from omnia.plugins.samples.sample.ielts.band_estimate.estimating.criteria import (
    CriteriaSet,
)
from omnia.plugins.samples.sample.ielts.band_estimate.reviewer.labels import (
    HEARD,
    LISTEN_ERROR,
    LISTENING,
    NEEDS_VOICE,
    BlockLabels,
)
from omnia.plugins.samples.sample.ielts.band_estimate.reviewer.requests import (
    EstimateRequests,
    TextGenerator,
)
from omnia.plugins.samples.sample.ielts.band_estimate.reviewer.spoken import SpokenTest

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope

logger = get_logger("sample_library")

#: The card template it works on, in both samples.
EXAM = "Exam"
#: Where the running reviewer is kept while it runs, so the stop finds the one that started.
RUNNING = "band_estimate.exam"
#: What a test on screen heard, left by a reviewer that stops for the one that starts next: every
#: settings save restarts the feature, and a test cannot be taken again to try another model.
HEARD_BEFORE = "band_estimate.heard"

#: Runs once Anki has drawn the card: Anki swaps ``#qa`` in a queued action, so the answer on
#: the back is not there yet at the show hook. The ``try`` keeps a throw from rejecting Anki's
#: queue (every later card would stop drawing).
_AFTER_RENDER = (
    "(function (run) {"
    ' if (typeof _queueAction === "function") {'
    "  _queueAction(function () {"
    '   try { run(); } catch (e) { console.error("omnia band_estimate:", e); }'
    "  });"
    " } else { run(); }"
    "})(function () { window.omniaBandEstimate.back(%s); });"
)


class _Sitting(NamedTuple):
    """The answer on the back now, and what it is judged on."""

    card_id: int
    spoken: bool
    criteria: CriteriaSet
    answer: ExamAnswer


class ExamReviewer:
    """Estimates the Exam cards of the note types the feature is on for.

    Args:
        feature_id: The feature's id: its ``pycmd`` namespace.
        scope: Where the feature is on, and its settings.
    """

    def __init__(self, feature_id: str, scope: FeatureScope) -> None:
        self._id = feature_id
        self._scope = scope
        settings = scope.settings
        self._settings = (
            settings
            if isinstance(settings, BandEstimateSettings)
            else BandEstimateSettings()
        )
        self._ctx: Optional[PluginContext] = None
        self._spoken = SpokenTest(self._heard)
        self._requests = EstimateRequests(self._llm, self._show)
        self._card_id: Optional[int] = None
        # What the page last asked about: a result is drawn from it.
        self._sitting: Optional[_Sitting] = None

    # --- lifecycle ------------------------------------------------------------------------
    def attach(self, ctx: PluginContext) -> None:
        """Draw and route through ``ctx.web``; nothing else is taken."""
        self._ctx = ctx
        script = read_asset(_gui.__file__, "web", "band.js")
        ctx.web.add_asset(
            self._id,
            WebAsset(
                css=read_asset(_gui.__file__, "web", "band.css"),
                question_js=script,
                answer_js=script,
            ),
        )
        ctx.web.add_dynamic(
            self._id, on_question=self.question_js, on_answer=self.answer_js
        )
        ctx.web.add_handler(self._id, "start", self.on_start)
        ctx.web.add_handler(self._id, "stop", self.on_stop)
        ctx.web.add_handler(self._id, "state", self.on_state)
        ctx.web.add_handler(self._id, "estimate", self.on_estimate)
        anki_compat.subscribe_hook("reviewer_will_end", self.forget)
        services.provide(RUNNING, self)
        self._take_over()

    def stop(self) -> None:
        """Undo :meth:`attach`."""
        ctx = self._ctx
        if ctx is None:
            return
        ctx.web.remove(self._id)
        anki_compat.unsubscribe_hook("reviewer_will_end", self.forget)
        if services.lookup(RUNNING) is self:
            services.revoke(RUNNING)
        self._hand_over()
        self.forget()
        self._ctx = None

    @staticmethod
    def detach(ctx: PluginContext, feature_id: str) -> None:
        """Stop the reviewer running now; harmless when none runs."""
        running = services.lookup(RUNNING)
        if isinstance(running, ExamReviewer):
            running.stop()
        ctx.web.remove(feature_id)

    def _hand_over(self) -> None:
        """Leave the finished test on screen to the next reviewer."""
        card, turns = anki_compat.current_card(), self._spoken.turns()
        if card is None or not turns or self._spoken.pending:
            return
        if self._spoken.is_for(int(card.id)) and anki_compat.reviewer_side() == ANSWER:
            services.provide(HEARD_BEFORE, (card, turns))

    def _take_over(self) -> None:
        """Go on with the test the last reviewer left, while its back is still on screen."""
        left = services.lookup(HEARD_BEFORE)
        if left is None:
            return
        services.revoke(HEARD_BEFORE)
        card, turns = left
        # The same object: Anki reads a card anew each time it shows one.
        if card is anki_compat.current_card():
            self._card_id = int(card.id)
            self._spoken.restore(self._card_id, turns)

    def forget(self, *_args: Any) -> None:
        """Leaving the reviewer: the microphone is let go and nothing is kept."""
        self._spoken.cancel()
        self._requests.forget()
        self._sitting = None
        self._card_id = None

    # --- the two sides --------------------------------------------------------------------
    def question_js(self, card: Any) -> Optional[str]:
        """A new sitting; a Speaking Exam that can be heard has its page listen."""
        self._spoken.cancel()
        self._sitting = None
        card_id = int(card.id) if card is not None else None
        if card_id != self._card_id:
            self._requests.forget()
            self._card_id = card_id
        entry = self._entry(card)
        if card_id is None or entry is None or entry.skill != SPEAKING:
            return None
        self._spoken.begin(card_id)
        if not self._spoken.available():
            return None
        start = json.dumps({"card_id": card_id, "chip": tr(LISTENING)})
        return f"window.omniaBandEstimate.front({start});"

    def answer_js(self, card: Any) -> Optional[str]:
        """The block, once the back is drawn; an answer still being said ends here."""
        self._spoken.stop()
        if self._entry(card) is None:
            return None
        return _AFTER_RENDER % json.dumps({"card_id": int(card.id)})

    # --- the page's messages --------------------------------------------------------------
    def on_start(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        """An answer of the test begins: hear it."""
        card = self._live(data, context, QUESTION)
        if card is None or not self._spoken.is_for(int(card.id)):
            return {"ok": False, "error": "no test on this card"}  # i18n: keep
        try:
            index, part = int(data["index"]), int(data["part"])
        except (KeyError, TypeError, ValueError):
            return {"ok": False, "error": "no question"}  # i18n: keep
        question = " ".join(str(data.get("question") or "").split())
        return {"ok": self._spoken.start(index, part, question)}

    def on_stop(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        """The answer has ended: write it down."""
        if self._live(data, context, QUESTION) is None:
            return {"ok": False, "error": "no test on this card"}  # i18n: keep
        self._spoken.stop()
        return {"ok": True}

    def on_state(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        """What the block shows for the answer on the back."""
        return self._answered(data, context, ask=False)

    def on_estimate(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        """The learner asks for the estimate."""
        return self._answered(data, context, ask=True)

    def _answered(
        self, data: dict[str, Any], context: Any, *, ask: bool
    ) -> dict[str, Any]:
        card = self._live(data, context, ANSWER)
        entry = self._entry(card)
        if card is None or entry is None:
            return {"ok": False, "error": "no exam on this side"}  # i18n: keep
        self._sitting = self._read(card, entry, str(data.get("text") or ""))
        return {"ok": True, "view": self._view(self._sitting, ask)}

    # --- what is judged -------------------------------------------------------------------
    def _read(self, card: Any, entry: BandEstimateNoteType, written: str) -> _Sitting:
        """The answer on the back, with its task from the note."""
        fields = {
            name: strip_markup(value).strip()
            for name, value in anki_compat.card_note_fields(card).items()
        }
        card_id, rubric = int(card.id), _listed(fields.get("Rubric", ""))
        if entry.skill == SPEAKING:
            turns = self._spoken.turns() if self._spoken.is_for(card_id) else ()
            return _Sitting(
                card_id, True, CriteriaSet.speaking(), ExamAnswer.spoken(turns, rubric)
            )
        task = 1 if fields.get("Task") == "1" else 2
        # The card's own rule (``W.least``): the note's number, else the task's.
        words = re.match(r"\d+", fields.get("Words", ""))
        least = int(words.group()) if words else 0
        reference = _listed(fields.get("Parts", ""))
        return _Sitting(
            card_id,
            False,
            CriteriaSet.writing(task, bool(reference)),
            ExamAnswer(
                text=written.replace("\xa0", " ").strip(),
                prompt=fields.get("Prompt", ""),
                reference=reference,
                rubric=rubric,
                least=least or (150 if task == 1 else 250),
            ),
        )

    def _view(self, sitting: _Sitting, ask: bool) -> dict[str, Any]:
        """What the block shows now; asks the model when told to, or by the setting."""
        card_id, spoken, criteria, answer = sitting
        notes = []
        if answer.turns:
            heard = sum(1 for turn in answer.turns if turn.text)
            notes.append(HEARD.format(heard=heard, asked=len(answer.turns)))
            if self._spoken.error:
                notes.append(LISTEN_ERROR.format(error=self._spoken.error))
        labels = BlockLabels(card_id, spoken, tuple(notes))
        if spoken and self._spoken.pending:
            # How much was heard is not known yet.
            return BlockLabels(card_id, spoken).pending()
        if spoken and not answer.turns and not self._spoken.available():
            return labels.refused(NEEDS_VOICE)
        refusal = answer.refusal()
        if refusal is not None:
            return labels.refused(refusal)
        requests = self._requests
        failed = requests.error(card_id, answer)
        # An error is never retried by itself: each try costs a request.
        if ask or (self._settings.automatic and not failed):
            requests.start(card_id, criteria, answer)
            failed = requests.error(card_id, answer)
        estimate = requests.finished(card_id, answer)
        if estimate is not None:
            short = answer.shortfall()
            return labels.done(estimate, criteria, *([short] if short else []))
        if requests.running(card_id, answer):
            return labels.running()
        return labels.error(failed) if failed else labels.ready()

    def _llm(self) -> TextGenerator:
        """The text model the settings name (blank: Omnia's default)."""
        if self._ctx is None:
            raise RuntimeError("band_estimate is not attached")
        settings = self._settings
        return self._ctx.providers.llm(
            provider=settings.provider, model=settings.model, mode=settings.mode
        )

    # --- pushing --------------------------------------------------------------------------
    def _heard(self) -> None:
        """A transcript arrived: once none is awaited, the back offers the estimate."""
        sitting = self._sitting
        if sitting is None or self._spoken.pending:
            return
        self._sitting = sitting._replace(
            answer=ExamAnswer.spoken(self._spoken.turns(), sitting.answer.rubric)
        )
        self._show(sitting.card_id)

    def _show(self, card_id: int) -> None:
        """Redraw the block of ``card_id``, if its back is still on screen."""
        sitting = self._sitting
        card = anki_compat.current_card()
        if (
            sitting is None
            or card is None
            or not card_id == sitting.card_id == int(card.id)
            or anki_compat.reviewer_side() != ANSWER
        ):
            return
        view = json.dumps(self._view(sitting, ask=False))
        anki_compat.reviewer_eval(
            f"if (window.omniaBandEstimate) {{ window.omniaBandEstimate.show({view}); }}"
        )

    # --- which cards ----------------------------------------------------------------------
    def _entry(self, card: Any) -> Optional[BandEstimateNoteType]:
        """``card``'s entry when it is an Exam card the feature is on for."""
        if card is None:
            return None
        try:
            note_type = anki_compat.card_note_type_name(card)
            if (
                not self._scope.applies_to(note_type)
                or anki_compat.card_template_name(card) != EXAM
            ):
                return None
        # Broad at this boundary: a card that cannot be read is a card left as it is.
        except Exception:
            logger.exception("band_estimate: could not read the card")
            return None
        entry = self._scope.entry_for(note_type)
        return entry if isinstance(entry, BandEstimateNoteType) else None

    @staticmethod
    def _live(data: dict[str, Any], context: Any, side: str) -> Optional[Any]:
        """The reviewer's card, when the message is from it, about it, and on ``side``."""
        reviewer = getattr(anki_compat.main_window(), "reviewer", None)
        card = getattr(reviewer, "card", None)
        if reviewer is None or context is not reviewer or card is None:
            return None
        if anki_compat.reviewer_side() != side:
            return None
        return card if str(data.get("card_id", "")) == str(card.id) else None


def _listed(field: str) -> str:
    """A ``||`` list field's parts as lines."""
    return "\n".join(part.strip() for part in field.split("||") if part.strip())
