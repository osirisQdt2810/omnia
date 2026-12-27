"""Idea by Idea on the reviewer: :class:`LessonReviewer`, the page's messages and the walk.

On the question of a lesson card it is on for (its note type's entry on, its template carrying
:data:`MARKER`), it claims the card, so Memory Stages draws no panel on it and nobody grades it as
one answer, and asks it in steps (:class:`~.steps.IdeaSteps`). The page runs the lesson and reports
it, ``omnia:{"plugin": "lesson_walk", "op": …, "data": {…}}`` (a template contract, append-only):

* ``begin {card_id, ideas, exercise, grade}``: its ideas, once drawn; also on the back, for the
  marks. A page with several exercises names each and begins again at it, and with no ideas while it
  only shows something to read or hear. ``grade: "learner"``: the ideas are judged and never grade the card;
* ``ask {card_id, index, typed}``: an idea's audio has ended (``typed``: its box has words in it
  already, so nobody listens over them); with no ``index`` where nothing is asked: what
  the card shows has ended, and only a timer turns it over; ``shown {card_id, index}``: its answer is on
  screen; ``away {card_id, index}``: neither, for now (a replay, a done idea, the whole lesson);
  ``index``, when given: the idea whose audio plays meanwhile;
* ``answer {card_id, index, text, option, right, elapsed_ms, expired, aloud, short, unmet, got}``:
  answered by hand; ``aloud``: said with nobody listening, so the learner ticks how it went;
  ``short`` and ``unmet``: what the page counted in it (Hard at most; the checks it does not do);
  ``got``: how many of the words it asked were right, by its own rules (a hint, a try too many);
* ``count {card_id, index, short, unmet, got}``: the same, of an answer that was said aloud;
* ``tick {card_id, index, ticks}``: the learner set the ticks of a free answer, on either side;
* ``hold {card_id, index, on}``: a long answer begins, heard until it is said to be over;
* ``reading {card_id, on}``: something is read over the card: nothing is timed or heard meanwhile;
* ``switch {card_id, what, on}``: the card's Voice or Auto switch was pressed;
* ``focus {held}``: whether the keyboard is the page's: a question is asked, a box has the keyboard,
  or something is open over the card, on either side; and ``typing {card_id}``: the first key in a box;
* ``finish {card_id}``: the last idea is done, and the page turns the card over next.

An idea of ``begin`` has a key (``answer``, ``accepts``, ``options``), or is said again word for word
(``words``, ``of`` of its words asked and the others shown), or is ``free``: the learner's own words, with the ``question`` asked, the ``role`` of the
idea and the ``checks`` a good answer meets (:mod:`.answers`), which are ``facts`` it must state, all of
them in its ``full`` answer. Its
``kind`` may be ``number`` (one value, ``near`` how far from it still counts) or ``order`` (its
``options`` are lines, its ``answer`` their right places: "3 1 2").

Everything is per showing: a card shown again (Again, Undo) starts at its first idea. One left half
way (the deck list, another card) goes on when the same showing comes back. Turned over early, the
walk closes. Imports Anki only through ``anki_compat``, and no other feature (ADR-019).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components import services
from omnia.core.components.config.note_types import CardSwitch
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, tr
from omnia.core.reviewer.ease_pipeline import Showing
from omnia.core.reviewer.side import ANSWER, QUESTION, SpokenStep
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.shared_features.lesson_walk.config import (
    LessonWalkNoteType,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.marking import (
    Idea,
    IdeaMark,
    LessonWalk,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.reviewer.answers import (
    IdeaAnswers,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.reviewer.grader import (
    MEASURES,
    PRIORITY,
    LessonGrader,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.reviewer.held import (
    HeldAnswer,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.reviewer.judge import (
    IdeaJudge,
    whole,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.reviewer.page import (
    LessonPage,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.reviewer.steps import (
    IdeaSteps,
)

if TYPE_CHECKING:
    from omnia.core.plugin import PluginContext
    from omnia.plugins.samples.sample.scope import FeatureScope

logger = get_logger("sample_library")

#: The attribute a lesson card's root carries: only such a template is asked idea by idea.
MARKER = "data-omnia-walk"
#: The switches a lesson card shows, by what they turn on: each a feature found by its id.
SWITCHES = {"voice": "voice_answer", "auto": "auto_flip"}
#: Auto Flip's runtime, asked for by name (ADR-019).
AUTO_FLIP = "auto_flip.runtime"
#: How many lessons left half way are kept, for when they are gone back to.
MOST_LEFT = 6
#: Where the running reviewer is kept while it runs, so the stop finds the one that started.
RUNNING = "lesson_walk.reviewer"

#: Said when a switch turns on a feature that is off altogether.
FEATURE_OFF = {
    "voice": Text(
        "Voice Answer is off: turn it on in Tools → Omnia → Reviewing.",
        "Voice Answer đang tắt: hãy bật nó trong Tools → Omnia → Ôn tập.",
    ),
    "auto": Text(
        "Auto Flip is off: turn it on in Tools → Omnia → Reviewing.",
        "Auto Flip đang tắt: hãy bật nó trong Tools → Omnia → Ôn tập.",
    ),
}

Reply = dict[str, Any]


class LessonReviewer:
    """Asks the lesson cards of the note types the feature is on for.

    Args:
        feature_id: The feature's id: its ``pycmd`` namespace, grader and claim.
        scope: Where the feature is on.
    """

    def __init__(self, feature_id: str, scope: FeatureScope) -> None:
        self._id = feature_id
        self._scope = scope
        self._ctx: Optional[PluginContext] = None
        self._steps: Optional[IdeaSteps] = None
        self._grader = LessonGrader(feature_id, self.walk_of)
        self._answers = IdeaAnswers(IdeaJudge(), self._on_note)
        self._walk: Optional[LessonWalk] = None
        # The walks left half way, by showing, the last one last.
        self._left: dict[tuple[int, int], LessonWalk] = {}
        # The long answer being said now.
        self._held: Optional[HeldAnswer] = None
        # Whether the last one was over far too soon.
        self._short = False
        # Whether the back waits for a teacher's note still on its way.
        self._holds = False
        # Whether a showing is a lesson's, decided once per showing: every asker asks.
        self._asks: dict[tuple[int, int], bool] = {}
        self._unfollow: Callable[[], None] = lambda: None

    # --- lifecycle ------------------------------------------------------------------------
    def attach(self, ctx: PluginContext) -> None:
        """Claim, route, step, grade and take Enter through ``ctx``'s seams."""
        self._ctx = ctx
        self._steps = IdeaSteps(
            self._id,
            ctx,
            asked=self.asks,
            walk_of=self.walk_of,
            answers=self._answers,
            on_mark=self._announce,
        )
        ctx.answers.askers.claim(self._id, self.asks)
        ctx.web.add_dynamic(
            self._id, on_question=self.on_question, on_answer=self.on_back
        )
        for op, handler in self._handlers().items():
            ctx.web.add_handler(self._id, op, handler)
        ctx.ease.add_transformer(
            self._id,
            self._grader.grade,
            PRIORITY,
            measures=MEASURES,
            describer=self._grader.describe,
        )
        anki_compat.wrap_reviewer_enter_key(self.on_enter, self._id)
        anki_compat.subscribe_hook("reviewer_did_answer_card", self.forget)
        anki_compat.subscribe_hook("reviewer_will_end", self.leave)
        self._unfollow = ctx.reading.subscribe(self._on_reading)
        self._steps.publish()
        services.provide(RUNNING, self)

    def stop(self) -> None:
        """Undo :meth:`attach`."""
        ctx = self._ctx
        if ctx is None:
            return
        self.forget()
        self._left.clear()
        if self._steps is not None:
            self._steps.withdraw()
        self._unfollow()
        anki_compat.unsubscribe_hook("reviewer_did_answer_card", self.forget)
        anki_compat.unsubscribe_hook("reviewer_will_end", self.leave)
        LessonReviewer.release(ctx, self._id)
        if services.lookup(RUNNING) is self:
            services.revoke(RUNNING)
        self._ctx = None

    @staticmethod
    def detach(ctx: PluginContext, feature_id: str) -> None:
        """Stop the reviewer running now; harmless when none runs."""
        running = services.lookup(RUNNING)
        if isinstance(running, LessonReviewer):
            running.stop()
        LessonReviewer.release(ctx, feature_id)

    @staticmethod
    def release(ctx: PluginContext, feature_id: str) -> None:
        """Take every seam ``feature_id`` holds back (each is safe when it holds none)."""
        ctx.answers.askers.release(feature_id)
        ctx.web.remove(feature_id)
        ctx.ease.remove_transformer(feature_id)
        anki_compat.restore_reviewer_enter_key(feature_id)
        anki_compat.hold_reviewer_typing_keys(False, feature_id)

    def forget(self, *_args: Any) -> None:
        """The card was answered: its walk is over (an Undo starts one over)."""
        if self._walk is not None:
            self._left.pop(self._walk.showing, None)
        self._rest()

    def leave(self) -> None:
        """The reviewer is left, or another card takes the screen: a lesson under way is kept,
        with a note still on its way to it."""
        walk = self._walk
        if walk is not None and walk.under_way:
            self._left.pop(walk.showing, None)
            self._left[walk.showing] = walk
            while len(self._left) > MOST_LEFT:
                self._left.pop(next(iter(self._left)))
        self._rest()

    def _rest(self) -> None:
        """No card is on screen: nothing is timed, heard or typed."""
        self._walk = None
        self._holds = False
        self._asks.clear()
        anki_compat.hold_reviewer_typing_keys(False, self._id)
        self._let_go()
        if self._steps is not None:
            self._steps.forget()

    # --- which cards ----------------------------------------------------------------------
    def asks(self, card: Any) -> bool:
        """Whether ``card`` is a lesson asked idea by idea (the claim other askers read)."""
        if card is None:
            return False
        showing = Showing.of(card)
        key = (showing.card_id, showing.reps)
        if key not in self._asks:
            self._asks = {key: self._is_lesson(card)}
        return self._asks[key]

    def _is_lesson(self, card: Any) -> bool:
        try:
            if not self._scope.applies_to(anki_compat.card_note_type_name(card)):
                return False
            front, _back = anki_compat.card_template_sources(card)
        # Broad at this boundary: a card that cannot be read is a card left as it is.
        except Exception:
            logger.exception("lesson_walk: could not read the card")
            return False
        return MARKER in front

    def walk_of(self, card: Any) -> Optional[LessonWalk]:
        """The walk of ``card``'s showing on screen, or None."""
        walk = self._walk
        if card is None or walk is None:
            return None
        showing = Showing.of(card)
        return walk if walk.showing == (showing.card_id, showing.reps) else None

    # --- the card's sides -------------------------------------------------------------------
    def on_question(self, card: Any) -> None:
        """A question shows: a new walk, unless the same showing was only drawn again. The page
        begins by itself, so nothing is injected."""
        anki_compat.hold_reviewer_typing_keys(False, self._id)
        self._let_go()
        walk = self.walk_of(card)
        if walk is None or walk.closed:
            self.leave()
            showing = Showing.of(card)
            kept = self._left.pop((showing.card_id, showing.reps), None)
            if not self.asks(card):
                kept = None
            elif kept is None:
                kept = LessonWalk(showing.card_id, showing.reps)
            if kept is not None:
                kept.grade_by = self._entry(card).grades_by
            self._walk = kept
        elif self._steps is not None:
            self._steps.rest()

    def on_back(self, card: Any) -> None:
        """The card is turned over: nothing more is answered, and nothing listens on."""
        anki_compat.hold_reviewer_typing_keys(False, self._id)
        self._let_go()
        walk = self.walk_of(card)
        if walk is None:
            return
        walk.close()
        if self._steps is not None:
            self._steps.rest()
        if walk.self_graded:
            self._leave_to_learner(walk.card_id)
        self._wait_for_ticks(card, walk)
        self._announce()

    def _wait_for_ticks(self, card: Any, walk: LessonWalk) -> None:
        """An answer turned over with no ticks may yet change the grade: Auto Flip presses
        nothing meanwhile. It waits for a teacher's note on its way, then goes on; ticks only the
        learner can set leave the card to them."""
        waits = IdeaJudge.of_card(card, walk).waits
        if waits and any(mark.unticked and not mark.pending for mark in walk.marks):
            self._leave_to_learner(walk.card_id)
        elif waits:
            self._holds = True
            self._auto_flip("hold_answer", walk.card_id)
        elif self._holds:
            self._holds = False
            self._auto_flip("release_answer", walk.card_id)

    @classmethod
    def _leave_to_learner(cls, card_id: int) -> None:
        """The learner grades this card: Auto Flip, while it runs, presses no button on its back,
        and does not say that it will."""
        cls._auto_flip("leave_grade", card_id)

    @staticmethod
    def _auto_flip(call: str, card_id: int) -> None:
        """One of the calls Auto Flip publishes while it runs; nothing when it does not."""
        run = getattr(services.lookup(AUTO_FLIP), call, None)
        if callable(run):
            run(card_id)

    def on_enter(self, reviewer: Any, original: Callable[[], None]) -> None:
        """Enter on a lesson under way is the page's Check or Next."""
        walk = self.walk_of(getattr(reviewer, "card", None))
        under_way = walk is not None and bool(walk.ideas) and not walk.closed
        if under_way and getattr(reviewer, "state", "") == QUESTION:
            anki_compat.reviewer_eval(LessonPage.enter())
            return
        original()

    def _on_reading(self, _held: bool) -> None:
        """Something is read over the card, or no more: its audio stops, or goes on, and so does
        a long answer. The timer and Voice Answer's own takes rest by themselves."""
        card = anki_compat.current_card()
        walk = self.walk_of(card)
        asks = walk is not None and (walk.ideas or walk.self_graded)
        if self._ctx is not None and walk is not None and asks:
            held = self._ctx.reading.held(walk.card_id)
            if self._held is not None and held:
                self._held.pause()
            elif self._held is not None:
                self._held.start()
            anki_compat.reviewer_eval(LessonPage.pause(held))

    # --- the page's messages ----------------------------------------------------------------
    def _handlers(self) -> dict[str, Callable[[dict[str, Any], Any], Reply]]:
        return {
            "begin": self.on_begin,
            "ask": self.on_ask,
            "shown": self.on_shown,
            "away": self.on_away,
            "answer": self.on_given,
            "count": self.on_count,
            "tick": self.on_tick,
            "hold": self.on_hold,
            "reading": self.on_reading_over,
            "switch": self.on_switch,
            "focus": self.on_focus,
            "typing": self.on_typing,
            "finish": self.on_finish,
        }

    def on_begin(self, data: dict[str, Any], context: Any) -> Reply:
        """The page is drawn: take its ideas, or on the back only say what they came to."""
        card, walk, error = self._live(data, context)
        if walk is None:
            return _refused(error)
        if anki_compat.reviewer_side() == ANSWER:
            return {**self._state(card, walk), **self._result(card, walk)}
        self._let_go()
        asked = data.get("ideas")
        ideas = () if asked == [] else Idea.parse_all(asked)
        if ideas is None or (
            ideas and not walk.begin(ideas, str(data.get("exercise") or ""))
        ):
            return _refused("no ideas to ask")  # i18n: keep
        if not ideas:
            walk.pause()
        walk.self_graded = data.get("grade") == "learner"
        if walk.self_graded:
            self._leave_to_learner(walk.card_id)
        if self._steps is not None:
            self._steps.rest(0)
        self._announce()
        return self._state(card, walk)

    def on_ask(self, data: dict[str, Any], context: Any) -> Reply:
        """An idea's audio has ended (or it has none): it is timed and heard from now."""
        card, walk, error = self._live(data, context, side=QUESTION)
        index = whole(data.get("index"))
        if walk is None or self._steps is None:
            return _refused(error)
        if index is None and not walk.ideas and not walk.closed:
            self._steps.linger()
            return {"ok": True, "by": "timer" if self._on("auto", card) else ""}
        if index is None or not walk.waits(index):
            return _refused("no such idea waits")  # i18n: keep
        written = data.get("typed") is True
        self._steps.ask(index, written=written)
        by = "voice" if self._on("voice", card) and not written else ""
        return {"ok": True, "by": by or ("timer" if self._on("auto", card) else "")}

    def on_shown(self, data: dict[str, Any], context: Any) -> Reply:
        """An idea's answer is on screen: it is timed and moved on from as a card's back is."""
        _card, walk, error = self._live(data, context, side=QUESTION)
        index = whole(data.get("index"))
        if walk is None or self._steps is None:
            return _refused(error)
        if index is None or walk.mark_of(index) is None:
            return _refused("no such idea was answered")  # i18n: keep
        self._steps.show(index)
        return {"ok": True}

    def on_away(self, data: dict[str, Any], context: Any) -> Reply:
        """Something else is looked at or played: nothing is timed or heard meanwhile."""
        _card, walk, error = self._live(data, context, side=QUESTION)
        if walk is None or self._steps is None:
            return _refused(error)
        self._steps.rest(whole(data.get("index")))
        return {"ok": True}

    def on_given(self, data: dict[str, Any], context: Any) -> Reply:
        """An idea was answered by hand, or its time ran out: judge and grade it, once."""
        card, walk, error = self._live(data, context, side=QUESTION)
        index = whole(data.get("index"))
        if walk is None or self._steps is None:
            return _refused(error)
        if index is None or not walk.waits(index):
            return _refused("no such idea waits")  # i18n: keep
        self._drop_held()
        judge = self._answers.judge
        judged = judge.counted(
            card, judge.by_hand(card, walk.ideas[index], index, data), data
        )
        mark = self._answers.take(card, walk, judged) or judged
        self._steps.rest()
        self._announce()
        return {"ok": True, "mark": mark.payload()}

    def on_count(self, data: dict[str, Any], context: Any) -> Reply:
        """What the page counted in an answer that was said aloud: it knows the words only now."""
        card, walk, error = self._live(data, context)
        index = whole(data.get("index"))
        if walk is None:
            return _refused(error)
        counted = (
            self._answers.count(card, walk, index, data) if index is not None else None
        )
        if counted is None:
            return _refused("nothing to count there")  # i18n: keep
        self._announce()
        return {"ok": True, "mark": counted.payload()}

    def on_tick(self, data: dict[str, Any], context: Any) -> Reply:
        """The learner says what their free answer does: theirs is the last word."""
        card, walk, error = self._live(data, context)
        index = whole(data.get("index"))
        if walk is None:
            return _refused(error)
        mark = (
            self._answers.correct(card, walk, index, data.get("ticks"))
            if index is not None
            else None
        )
        if mark is None:
            return _refused("nothing to tick there")  # i18n: keep
        self._announce()
        return {"ok": True, "mark": mark.payload(), **self._result(card, walk)}

    def _on_note(self, walk: LessonWalk, exercise: str, mark: IdeaMark) -> None:
        """A teacher's note arrived: the page of its showing draws it, on either side."""
        card = anki_compat.current_card()
        if walk is not self.walk_of(card):
            return
        result = self._result(card, walk) if walk.closed else {}
        if walk.closed and anki_compat.reviewer_side() == ANSWER:
            self._wait_for_ticks(card, walk)
        anki_compat.reviewer_eval(LessonPage.note(mark, exercise, **result))
        self._announce()

    def on_hold(self, data: dict[str, Any], context: Any) -> Reply:
        """A long answer begins, or is over. ``ok`` False as it begins: nobody hears it."""
        card, walk, error = self._live(data, context, side=QUESTION)
        index = whole(data.get("index"))
        if walk is None:
            return _refused(error)
        if index is None or not walk.waits(index):
            return _refused("no such idea waits")  # i18n: keep
        if data.get("on") is not True:
            if self._held is None:
                return _refused("nobody listened")  # i18n: keep
            self._short = data.get("short") is True
            self._held.finish()
            return {"ok": True}
        self._drop_held()
        if not self._on("voice", card):
            return _refused("Voice is off")  # i18n: keep
        held = HeldAnswer(lambda text: self._heard_out(card, walk, index, text))
        if not held.start():
            return _refused("nobody can listen")  # i18n: keep
        self._held = held
        return {"ok": True}

    def _heard_out(self, card: Any, walk: LessonWalk, index: int, text: str) -> None:
        """A long answer is written down. With no words, the learner says how it went: they
        talked, whatever the microphone did."""
        self._held = None
        if walk is not self.walk_of(anki_compat.current_card()):
            return
        idea, judge = walk.ideas[index], self._answers.judge
        judged = (
            judge.aloud(card, idea, index, SpokenStep(text), 0)
            if text
            else judge.by_hand(card, idea, index, {"aloud": True})
        )
        mark = self._answers.take(card, walk, replace(judged, short=self._short))
        if mark is None:
            return
        anki_compat.reviewer_eval(LessonPage.mark(mark, walk.exercise))
        self._announce()

    def on_reading_over(self, data: dict[str, Any], context: Any) -> Reply:
        """The page opened something to read over the card (how to study it), or closed it."""
        card, walk, error = self._live(data, context)
        if walk is None or self._ctx is None:
            return _refused(error)
        if data.get("on") is True:
            self._ctx.reading.hold(self._id, int(card.id))
        else:
            self._ctx.reading.release(self._id)
        return {"ok": True}

    def on_switch(self, data: dict[str, Any], context: Any) -> Reply:
        """The card's Voice or Auto switch: the feature's own setting for this card template."""
        card, walk, error = self._live(data, context)
        what = str(data.get("what") or "")
        if walk is None or what not in SWITCHES:
            return _refused(error or "no such switch")  # i18n: keep
        switch = CardSwitch.of(SWITCHES[what])
        if switch is None:
            anki_compat.show_tooltip(tr(FEATURE_OFF[what]), 5000)
        else:
            switch.set_on(card, data.get("on") is True)
        return {
            "ok": switch is not None,
            **{each: self._on(each, card) for each in SWITCHES},
        }

    def on_focus(self, data: dict[str, Any], context: Any) -> Reply:
        """The page has the keyboard, or gave it up: Anki's own typing keys are off meanwhile, or
        they would take a number, Space or a letter before the page."""
        reviewer = getattr(anki_compat.main_window(), "reviewer", None)
        if reviewer is None or context is not reviewer:
            return _refused("not from the reviewer")  # i18n: keep
        held = data.get("held") is True and self.walk_of(reviewer.card) is not None
        anki_compat.hold_reviewer_typing_keys(held, self._id)
        return {"ok": True}

    def on_typing(self, data: dict[str, Any], context: Any) -> Reply:
        """The first key in the box. Voice Answer hears of it by itself, as on any card with a
        box, and stands down; the timer goes on."""
        _card, walk, error = self._live(data, context, side=QUESTION)
        return {"ok": True} if walk is not None else _refused(error)

    def on_finish(self, data: dict[str, Any], context: Any) -> Reply:
        """The lesson is over: the score line, before the page turns the card over."""
        card, walk, error = self._live(data, context)
        if walk is None or self._steps is None:
            return _refused(error)
        walk.close()
        self._steps.rest()
        self._announce()
        return {"ok": True, **self._result(card, walk)}

    # --- helpers --------------------------------------------------------------------------
    def _drop_held(self) -> None:
        """A long answer still being said is no answer any more."""
        held, self._held = self._held, None
        if held is not None:
            held.drop()

    def _let_go(self) -> None:
        """Another side, or another card: nothing is heard out or read over this one."""
        self._drop_held()
        if self._ctx is not None:
            self._ctx.reading.release(self._id)

    def _live(
        self, data: dict[str, Any], context: Any, side: str = ""
    ) -> tuple[Any, Optional[LessonWalk], str]:
        """The card the live reviewer shows and its walk, when ``data`` is about that card (and
        it is on ``side``): Card Layout and the Previewer draw the same template. Else why not.
        """
        reviewer = getattr(anki_compat.main_window(), "reviewer", None)
        card = getattr(reviewer, "card", None)
        if reviewer is None or context is not reviewer or card is None:
            return None, None, "not from the reviewer"  # i18n: keep
        if str(data.get("card_id", "")) != str(int(card.id)):
            return None, None, "not the card on screen"  # i18n: keep
        if side and anki_compat.reviewer_side() != side:
            return None, None, "not on that side"  # i18n: keep
        if self.walk_of(card) is None and self.asks(card):
            # Switched on while the card was on screen already.
            self.on_question(card)
        return card, self.walk_of(card), "not a lesson of this feature"  # i18n: keep

    def _state(self, card: Any, walk: LessonWalk) -> Reply:
        """What a page drawn now starts from: the switches, the note type's settings, and the
        ideas already answered."""
        entry = self._entry(card)
        return {
            "ok": True,
            **{what: self._on(what, card) for what in SWITCHES},
            "teacher": self._answers.teaches(card),
            "opening": entry.opens(walk.reps),
            "tuning": entry.tuning(),
            "marks": [mark.payload() for mark in walk.marks],
        }

    @staticmethod
    def _result(card: Any, walk: LessonWalk) -> Reply:
        """How the lesson went, for its page: a line for each idea, and the card's grade."""
        mark = IdeaJudge.of_card(card, walk)
        return {"line": mark.line(), "card": mark.told()}

    def _entry(self, card: Any) -> LessonWalkNoteType:
        """The settings of ``card``'s note type."""
        entry = self._scope.entry_for(anki_compat.card_note_type_name(card))
        return entry if isinstance(entry, LessonWalkNoteType) else LessonWalkNoteType()

    @staticmethod
    def _on(what: str, card: Any) -> bool:
        """Whether the feature behind switch ``what`` acts on ``card`` now."""
        switch = CardSwitch.of(SWITCHES[what])
        return switch is not None and switch.is_on(card)

    def _announce(self) -> None:
        """Grading Status follows the walk."""
        if self._ctx is not None:
            self._ctx.ease.announce_status_change()


def _refused(error: str) -> Reply:
    """A refusal's words are for the calling script; no window shows them."""
    return {"ok": False, "error": error}
