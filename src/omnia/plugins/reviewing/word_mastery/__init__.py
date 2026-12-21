"""Memory Stages: each card is asked as its memory calls for, and cards open in a chain.

Shown to learners as "Memory Stages"; the id ``word_mastery`` (config section, pycmd prefix
``omnia:word_mastery:``, custom-data keys) is persisted (ADR-010), so it keeps its original name.
Works for any note type, set up per card template (ADR-091):

1. **Levels and forms.** Every time a card of a set-up template is shown, its plan is worked out
   again (:mod:`.stages.plan`): at **Level 1** it asks its own answer field in the form its
   stability and recall call for (*choice* while new, shaky or forgotten; *type* once it has
   lasted and holds; *cue* in between); once strong, at **Level 2** it asks one of the note's
   other answers (a synonym, a collocation), each on a ladder of its own kept in the card's
   custom data (:mod:`.stages.levels`, ADR-110). The card template ticks the forms it allows, and
   an unticked form falls to the next harder ticked one, else the nearest easier
   (:mod:`.stages.forms`). Level 2's items are read from a field by Auto, Regex or the learner's
   own Python rules (:mod:`omnia.core.language.notes.items`), each item with its clip from a Sound
   field, else a spoken copy (:mod:`.sound`).

2. **Rendering.** The card the reviewer shows is drawn from an in-memory copy of its template
   (:mod:`.rendering`): at Level 1's type level the front may ask from another field, with the
   answer hidden in it, and the back may play other audio (ADR-093); a typing box is added where
   the template has none; a Level-2 back names the item asked and plays only its clip. The stored
   template is never written, so every other screen shows it as written.

3. **The answer panel** (:mod:`.overlay`) asks on the question side: the options of a choice,
   the hint of a cue with the card's box on its line, a Level-2 round's label. Memory Stages
   GRADES NOTHING (ADR-094): a click is published as a core answer event (``ctx.answers``) with
   the time it took, and a Level-2 round declares the answers its box accepts; whoever grades
   answers reads them. What the question gives or asks is declared on the ease pipeline as
   adjustments (ADR-112): a hint drawn as a help penalty on typed and spoken answers, an answer
   said at a choice as one on spoken answers, and a Level-2 round as a reward on every answer
   (so a Level-2 miss grades no lower than its reward allows).

4. **The unlock chain** (:mod:`.relations`): a template that ``unlocks_after`` another stays
   locked (suspended + marked) in each note until that note's card of the other template is
   secure, released within a daily cap per note type, and held back for the day when it gets
   shaky. Swept in the background on profile open, after a sync, and after a prerequisite card
   is answered.

5. **Template quizzes** are core's now: a template reports
   ``pycmd("omnia:answer:quiz:…")`` (``core/reviewer/answer_events``), and the panel is not
   drawn on such a card, so two quizzes never ask twice. A card another feature asks itself
   (``ctx.answers.askers``: Interview Speaking's step-through) is left alone the same way: no
   panel, no box, no adjustment. Its form is still decided, and offered by name to whoever
   asks it (:class:`~.stages.forms.FormDecision`, ADR-019).

By what the code does: :mod:`.stages` (pure: memory, levels, forms, each template's setup, the
setup checks), :mod:`.sound` (a Level-2 item's sound when no clip is its), :mod:`.quiz` (the
question text: answers, cues, hints, options), :mod:`.rendering` (the template copy),
:mod:`.overlay` (the answer panel and what a round does at review), :mod:`.relations` (the
unlock chain and its sweeps), :mod:`.config` (the settings model), ``gui/reviewing/word_mastery``
(the settings page and the panel's web assets). This module is the plugin and its reviewer
hooks.
"""

from __future__ import annotations

from typing import Any, Optional, cast

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.components.services import CardHolds
from omnia.core.language.i18n import Text, t
from omnia.core.language.notes.items import ItemReader
from omnia.core.language.notes.items.custom_rules import (
    CodeLoader,
    CodeStore,
)
from omnia.core.plugin import FeaturePlugin, FeatureTarget, PluginContext
from omnia.core.registry import register
from omnia.core.reviewer.answer_events import CHOICE
from omnia.core.reviewer.ease_pipeline import (
    Adjustment,
    DifficultyReward,
    GradeSource,
    HelpPenalty,
)
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.word_mastery.config import NoteTypeMap, WordMasterySettings
from omnia.plugins.reviewing.word_mastery.overlay.answer import AnswerOverlay
from omnia.plugins.reviewing.word_mastery.overlay.ops import OverlayOps
from omnia.plugins.reviewing.word_mastery.overlay.pick import ChoicePick
from omnia.plugins.reviewing.word_mastery.overlay.rounds import ReviewRound
from omnia.plugins.reviewing.word_mastery.quiz import HintMaker
from omnia.plugins.reviewing.word_mastery.relations.chain import UnlockChain
from omnia.plugins.reviewing.word_mastery.relations.schedule import (
    SweepSchedule,
)
from omnia.plugins.reviewing.word_mastery.relations.sweeper import HOLD, CardReader
from omnia.plugins.reviewing.word_mastery.rendering import CardRenderer
from omnia.plugins.reviewing.word_mastery.sound.speech import ItemSpeech
from omnia.plugins.reviewing.word_mastery.stages.forms import (
    FORMS_CAPABILITY,
    AnswerForm,
    FormDecision,
)
from omnia.plugins.reviewing.word_mastery.stages.memory import CardState
from omnia.plugins.reviewing.word_mastery.stages.plan import ShowPlan, ShowPlanner
from omnia.plugins.reviewing.word_mastery.stages.template_spec import NoteTypeSetup

logger = get_logger()

_EASE_AGAIN = 1
_EASE_GOOD = 3
#: What Grading Status calls each adjustment Memory Stages declares (ADR-112).
HINT = Text("cue hint", "gợi ý cue")
SPOKEN_AT_CHOICE = Text("spoken at a choice", "nói ở choice")
LEVEL_TWO = Text("Memory Stages Level 2", "Memory Stages Level 2")
#: The learner's own Python rules on this computer, under ``user_files``.
CODE_FOLDER = "memory_stages"


@register("word_mastery")
class WordMasteryPlugin(FeaturePlugin):
    """Asks each card as its memory calls for, and opens cards in a chain."""

    name = "Memory Stages"
    description = Text(
        "Ask each card as your memory of it calls for — pick, hint, or type — and open a "
        "note's next card once the one before it is secure.",
        "Hỏi mỗi thẻ theo mức bạn nhớ nó — chọn, gợi ý, hay gõ — và mở thẻ tiếp theo của "
        "note khi thẻ trước đã vững.",
    )
    group = "Reviewing"
    tooltip = Text(
        "**What it is**\n"
        "- Each card is asked the way your memory of it calls for right now: its "
        "stability and its chance of recall, read each time it is shown. Works with any note "
        "type: set it up per card template.\n"
        "\n"
        "**What it does on your cards**\n"
        "- **choice** while a card is new or shaky: four options to click.\n"
        "- **cue** in between: a hint, and your answer loses a little for it.\n"
        "- **type** once it has lasted: no hint; now and then asked from another field.\n"
        "- A card can wait until another card of its note is secure (at most 10 notes a "
        "day).\n"
        "\n"
        "**Example**\n"
        "- A new word: choice. Three days later (stability 2.3 days): a cue. Two weeks on "
        "(stability 11 days): type it.",
        "**Đây là gì**\n"
        "- Mỗi thẻ được hỏi theo mức bạn nhớ nó lúc này: stability và khả năng nhớ, đọc "
        "lại mỗi lần thẻ hiện ra. Dùng được với mọi note type: thiết lập theo từng card "
        "template.\n"
        "\n"
        "**Tác dụng trên thẻ của bạn**\n"
        "- **choice** khi thẻ còn mới hoặc chưa chắc: bốn lựa chọn để bấm.\n"
        "- **cue** ở giữa: có gợi ý, và câu trả lời bị trừ một chút.\n"
        "- **type** khi đã nhớ lâu: không gợi ý; thỉnh thoảng hỏi từ một field khác.\n"
        "- Một thẻ có thể chờ tới khi một thẻ khác cùng note đã vững (tối đa 10 note mỗi "
        "ngày).\n"
        "\n"
        "**Ví dụ**\n"
        "- Từ mới: choice. Ba ngày sau (stability 2,3 ngày): cue. Hai tuần sau (stability "
        "11 ngày): gõ ra.",
    )
    usage = Text(
        "In its window, add a note type, then set each card template: its answer field, "
        "its hint, what it opens after.",
        "Trong cửa sổ của nó, thêm note type, rồi thiết lập từng card template: field câu "
        "trả lời, gợi ý, thẻ nó mở sau.",
    )
    guide = "memory-stages"
    order = 35
    config_model = WordMasterySettings
    # Its note types are set up on its own page (ADR-090): the header's Note types button opens
    # that page's list.
    own_note_type_page = True

    def __init__(self) -> None:
        self._ctx: Optional[PluginContext] = None
        self._settings = WordMasterySettings()
        self._hints = HintMaker()
        self._setups: dict[str, NoteTypeSetup] = {}
        self._chains: dict[str, UnlockChain] = {}
        self._lapsed: set[int] = set()
        # The plan of the showing on screen, by (card id, reps): one plan per showing.
        self._plans: dict[tuple[int, int], Optional[ShowPlan]] = {}
        # (card id, card.type) of the question on screen — the state BEFORE it is answered.
        self._asked: Optional[tuple[int, int]] = None
        self._sweeps = SweepSchedule(self.id)
        self._renderer: Optional[CardRenderer] = None
        # The answer panel of this enable; None while disabled or when nothing asks.
        self._overlay: Optional[OverlayOps] = None
        # Level 2's items, read by each target's rules (the learner's Python ones included).
        self._reader = ItemReader()
        # What a showing's round does beyond its panel; None while disabled.
        self._rounds: Optional[ReviewRound] = None
        # The form of a showing, published for a feature that asks the card itself.
        self._decision: Optional[FormDecision] = None

    def describe_target(self, repo: Any, target: FeatureTarget) -> str:
        """For the Assistant: whether this note type is set up, and how."""
        if not target.note_type:
            return ""
        stored = repo.raw_section(self.id).get("note_types")
        return NoteTypeMap(stored).summary(target.note_type)

    def on_enable(self, ctx: PluginContext) -> None:
        settings = cast(WordMasterySettings, ctx.settings)
        self._ctx = ctx
        self._settings = settings
        self._setups = settings.note_type_map().setups(
            anki_compat.note_type_template_names,
            anki_compat.note_type_typed_template_names,
        )
        self._chains = {
            name: UnlockChain.of(setup.templates)
            for name, setup in self._setups.items()
        }
        self._plans.clear()
        store = CodeStore(ctx.paths.user_files_dir / CODE_FOLDER)
        self._reader = ItemReader(CodeLoader(store))
        overlay = AnswerOverlay(self._setups, self._plan_for, reader=self._reader)
        self._overlay = OverlayOps(overlay, self._on_pick) if overlay.active else None
        self._rounds = ReviewRound(
            self._plan_for,
            overlay.drawn_on,
            ctx.answers,
            ItemSpeech(lambda: ctx.providers),
        )
        self._renderer = CardRenderer(self._plan_for, clip_for=self._rounds.clip_for)
        self._renderer.install()
        # The form of a card another feature asks itself, offered by name (ADR-019).
        self._decision = FormDecision(self._decide)
        services.provide(FORMS_CAPABILITY, self._decision)
        self._sweeps.open(ctx, settings, self._setups, self._lapsed)
        # Its lock mark is a card hold: another locking component never unsuspends what it
        # holds (ADR-107).
        CardHolds.declare(HOLD)
        anki_compat.subscribe_hook("reviewer_did_show_question", self._on_question)
        anki_compat.subscribe_hook(
            "reviewer_did_show_answer", self._rounds.on_answer_shown
        )
        anki_compat.subscribe_hook(
            "reviewer_will_answer_card", self._rounds.stage_ladder
        )
        anki_compat.subscribe_hook("reviewer_will_end", self._on_review_end)
        anki_compat.subscribe_hook("reviewer_did_answer_card", self._on_answer)
        anki_compat.subscribe_hook("sync_did_finish", self._sweeps.on_sync)
        anki_compat.subscribe_hook("day_did_change", self._on_new_day)
        if self._overlay is not None:
            self._overlay.install(ctx, self.id)
        self._sweeps.arm_first_sweep()

    def on_disable(self, ctx: PluginContext) -> None:
        ctx.ease.withdraw(self.id)
        ctx.web.remove(self.id)
        anki_compat.unsubscribe_hook("reviewer_did_show_question", self._on_question)
        if self._rounds is not None:
            anki_compat.unsubscribe_hook(
                "reviewer_did_show_answer", self._rounds.on_answer_shown
            )
            anki_compat.unsubscribe_hook(
                "reviewer_will_answer_card", self._rounds.stage_ladder
            )
        anki_compat.unsubscribe_hook("reviewer_will_end", self._on_review_end)
        anki_compat.unsubscribe_hook("reviewer_did_answer_card", self._on_answer)
        anki_compat.unsubscribe_hook("sync_did_finish", self._sweeps.on_sync)
        anki_compat.unsubscribe_hook("day_did_change", self._on_new_day)
        if self._renderer is not None:
            self._renderer.remove()
        if self._overlay is not None:
            self._overlay.remove()
        if services.lookup(FORMS_CAPABILITY) is self._decision:
            services.revoke(FORMS_CAPABILITY)
        self._decision = None
        # Switched off by the user (not a profile close, not a settings reload — both leave the
        # flag on): leave no trace.
        self._sweeps.close(switched_off=not ctx.config.is_enabled(self.id))
        CardHolds.withdraw(self.id)
        self._ctx = None
        self._setups = {}
        self._chains = {}
        self._renderer = None
        self._overlay = None
        self._rounds = None
        self._lapsed.clear()
        self._plans.clear()
        self._asked = None

    def custom_config_dialog(self, repo: Any, parent: Any) -> Optional[Any]:
        """Note types and their card templates need a map editor the flat form cannot draw."""
        from omnia.gui.reviewing.word_mastery.dialog import WordMasteryDialog

        ctx = self._ctx
        return WordMasteryDialog(
            repo,
            parent,
            answers_graded=self._answers_graded(),
            providers=(lambda: ctx.providers) if ctx is not None else None,
        )

    def _answers_graded(self) -> bool:
        """Something grades typed and chosen answers now (switched off: nothing to warn of).

        Read from the pipeline's graders by what they measure, never by a feature's name.
        """
        if self._ctx is None:
            return True
        return any(
            GradeSource.TYPED in slot.measures for slot in self._ctx.ease.grader_order()
        )

    def _on_new_day(self) -> None:
        """A failure yesterday says nothing about today's session."""
        self._lapsed.clear()
        self._plans.clear()

    # --- the plan of a showing ----------------------------------------------------------
    def _plan_for(self, card: Any) -> Optional[ShowPlan]:
        """The plan of ``card``'s showing; None for a card Memory Stages leaves alone.

        A card another feature asks itself (``ctx.answers.askers``) is left alone: the
        renderer, the panel, the rounds and the adjustments all read this, so none of them
        touches it.
        """
        ctx = self._ctx
        if card is None or (ctx is not None and ctx.answers.askers.asker_of(card)):
            return None
        return self._decide(card)

    def _decide(self, card: Any) -> Optional[ShowPlan]:
        """The plan of ``card``'s showing, whoever asks it; None when it is not set up.

        Decided once per showing (card id and review count) and kept: the renderer, the panel,
        the adjustments and the published form all read the same plan, though R moves while
        the learner thinks.
        """
        if card is None:
            return None
        key = (int(card.id), int(getattr(card, "reps", 0) or 0))
        if key not in self._plans:
            self._plans = {key: self._make_plan(card)}
        return self._plans[key]

    def _make_plan(self, card: Any) -> Optional[ShowPlan]:
        setup = self._setups.get(anki_compat.card_note_type_name(card))
        if setup is None:
            return None
        spec = setup.spec(anki_compat.card_template_name(card))
        if spec is None or not spec.plans:
            return None
        reader = CardReader.for_collection(
            anki_compat.main_window().col, frozenset(self._lapsed)
        )
        return ShowPlanner(setup.policy, self._hints, self._reader).plan(
            card_id=int(card.id),
            reps=int(getattr(card, "reps", 0) or 0),
            spec=spec,
            memory=reader.memory(card),
            fields=anki_compat.card_note_fields(card),
            custom_data=anki_compat.card_custom_data(card),
        )

    # --- reviewer hooks ---------------------------------------------------------------
    def _on_question(self, card: Any) -> None:
        # A new card is on screen: a grade staged for the previous one must not grade this one.
        self._asked = (int(card.id), int(getattr(card, "type", 0))) if card else None
        self._declare_adjustments(card)
        if self._rounds is not None and card is not None:
            self._rounds.on_question(card)

    def _on_review_end(self) -> None:
        """Leaving the reviewer: a plan belongs to no card of the next session."""
        self._plans.clear()
        if self._overlay is not None:
            self._overlay.review_ended()

    def _on_answer(self, reviewer: Any, card: Any, ease: int) -> None:
        """Remember a lapse, and re-sweep the note when the card opens another.

        Never raises: this runs right after every answer, and a bug here must cost at most the
        follow-up, never the review.
        """
        try:
            self._after_answer(reviewer, card, int(ease))
        except Exception:
            logger.exception("word_mastery: could not process an answer")

    def _after_answer(self, reviewer: Any, card: Any, ease: int) -> None:
        cid = int(card.id)
        asked, self._asked = self._asked, None
        if ease == _EASE_AGAIN:
            self._lapsed.add(cid)
        elif ease >= _EASE_GOOD and asked == (cid, int(CardState.REVIEW)):
            # Recalled from review after failing earlier today: the lapse has been made good.
            self._lapsed.discard(cid)
        chain = self._chains.get(anki_compat.card_note_type_name(card))
        if chain is None or not self._sweeps.running:
            return
        if chain.dependents(anki_compat.card_template_name(card)):
            self._sweeps.request(
                [int(card.nid)],
                initiator=reviewer,
                # Read NOW, while the answer is the step on top: the sweep runs later.
                join_step=anki_compat.undo_last_step(),
            )

    # --- answers and adjustments: published, never graded (ADR-094, ADR-112) ---------
    def _on_pick(self, card: Any, pick: ChoicePick) -> dict[str, Any]:
        """An option was clicked on ``card``: publish it as a core answer event."""
        if self._ctx is not None:
            self._ctx.answers.publish(
                card, CHOICE, int(pick.correct), 1, pick.elapsed_ms
            )
        return {"ok": True, "correct": pick.correct}

    def _declare_adjustments(self, card: Any) -> None:
        """Declare what the question on screen gives or asks of its answer (ADR-112).

        Read from the question the panel DREW (a choice short of options was drawn as a cue):
        at a choice, the spoken-answer penalty on a spoken answer only (a click is never
        charged it); at a cue with a hint, its style's penalty on a typed or spoken answer; at
        a Level-2 round, the Level 2 reward on every answer.
        """
        ctx = self._ctx
        if ctx is None or card is None:
            return
        ctx.ease.withdraw(self.id)
        declared = self._adjustments(card)
        for adjustment in declared:
            ctx.ease.declare(self.id, card, adjustment)
        if declared:
            # The question may already have been described without them (the web injector
            # draws before this hook runs).
            ctx.ease.announce_status_change()

    def _adjustments(self, card: Any) -> list[Adjustment]:
        """The penalties and the reward the question on ``card`` calls for."""
        question = self._overlay.overlay.drawn_on(card) if self._overlay else None
        setup = self._setups.get(anki_compat.card_note_type_name(card))
        found: list[Adjustment] = []
        spoken, typed = GradeSource.SPOKEN, GradeSource.TYPED
        if question is not None and question.kind is AnswerForm.CHOICE:
            penalty = self._settings.choice_spoken_penalty
            found.append(HelpPenalty(penalty, frozenset({spoken}), SPOKEN_AT_CHOICE))
        elif question is not None and question.hint is not None and setup is not None:
            penalty = setup.penalties.for_style(question.hint)
            found.append(HelpPenalty(penalty, frozenset({spoken, typed}), HINT))
        plan = self._plan_for(card)
        if plan is not None and plan.round is not None and plan.round.level == 2:
            reward = self._settings.level_two_reward
            every = frozenset({spoken, typed, GradeSource.CHOICE})
            found.append(DifficultyReward(reward, every, LEVEL_TWO))
        return [adjustment for adjustment in found if adjustment.value > 0]
