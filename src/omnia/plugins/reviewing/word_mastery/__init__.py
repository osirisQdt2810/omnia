"""Memory Stages: each card is asked as its own memory calls for, and cards open in a chain.

Shown to learners as "Memory Stages"; the id ``word_mastery`` (config section, pycmd prefix
``omnia:word_mastery:``, custom-data keys) is persisted (ADR-010), so it keeps its original name.
Works for any note type, set up per card template (ADR-091):

1. **Forms.** Every time a card of a template that names an answer field is shown, its form is
   worked out from the card's own stability and recall (:mod:`.stages.forms`): *choice* (four
   options) while new, shaky or forgotten; *type* once it has lasted and holds; *cue* (a hint
   in the template's cue style) in between. Nothing is stored.

2. **Rendering.** The card the reviewer shows is drawn from an in-memory copy of its template
   (:mod:`.rendering`): at the type form the question may come from another field, with the
   answer hidden in it; a typing box is added where the template has none; a self-asking card's
   back plays stronger audio as the card gets stronger. The stored template is never written,
   so every other screen shows it as written.

3. **The answer panel** (:mod:`.overlay`) asks on the question side: the options of a choice
   (a click grades Good or Again, a plain grade), the hint of a cue, a prompt to say a spoken
   answer. Typed answers go to the card's own box, which Typing Accuracy measures; the score of
   one answered with a hint loses the cue style's penalty, through the pipeline's score adjuster
   (ADR-092).

4. **The unlock chain** (:mod:`.relations`): a template that ``unlocks_after`` another stays
   locked (suspended + marked) in each note until that note's card of the other template is
   secure, released within a daily cap per note type, and held back for the day when it gets
   shaky. Swept in the background on profile open, after a sync, and after a prerequisite card
   is answered.

5. **Template score seam.** A template running its own quiz reports
   ``pycmd("omnia:word_mastery:score:<correct>:<total>:<elapsed_ms>[:<card_id>]")``; the card is
   graded from that report (:mod:`.stages.grading`). A report is only taken from the REVIEWER's
   webview, for the card it is showing (ADR-026).

By what the code does: :mod:`.stages` (pure: memory, forms, each template's setup, grading, the
setup checks), :mod:`.quiz` (the question text: answers, cues, hints, options), :mod:`.rendering`
(the template copy), :mod:`.overlay` (the answer panel), :mod:`.relations` (the unlock chain and
its sweeps), :mod:`.bridges` (where messages come from, and Auto Flip), :mod:`.config` (the
settings model), ``gui/reviewing/word_mastery`` (the settings page and the panel's web assets).
This module is the plugin and its reviewer hooks.
"""

from __future__ import annotations

from typing import Any, Optional, cast

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, t
from omnia.core.plugin import FeaturePlugin, FeatureTarget, PluginContext
from omnia.core.registry import register
from omnia.core.reviewer.ease_pipeline import EASE_NAMES, GraderStatus, MeasuredEase
from omnia.core.reviewer.side import ANSWER
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.word_mastery.bridges.auto_flip import (
    AutoFlipBridge,
)
from omnia.plugins.reviewing.word_mastery.bridges.template import (
    mastery_js,
    reviewer_card,
)
from omnia.plugins.reviewing.word_mastery.config import NoteTypeMap, WordMasterySettings
from omnia.plugins.reviewing.word_mastery.overlay.answer import AnswerOverlay
from omnia.plugins.reviewing.word_mastery.overlay.ops import OverlayOps
from omnia.plugins.reviewing.word_mastery.quiz import HintMaker
from omnia.plugins.reviewing.word_mastery.relations.chain import UnlockChain
from omnia.plugins.reviewing.word_mastery.relations.schedule import (
    SweepSchedule,
)
from omnia.plugins.reviewing.word_mastery.relations.sweeper import CardReader
from omnia.plugins.reviewing.word_mastery.rendering import CardRenderer
from omnia.plugins.reviewing.word_mastery.stages.forms import (
    AnswerForm,
    ShowPlan,
    ShowPlanner,
)
from omnia.plugins.reviewing.word_mastery.stages.grading import (
    ChoicePick,
    ScoreGrader,
    TemplateScore,
)
from omnia.plugins.reviewing.word_mastery.stages.memory import CardState
from omnia.plugins.reviewing.word_mastery.stages.template_spec import NoteTypeSetup

logger = get_logger()

# After typed_accuracy (100) and voice_answer (105), which MEASURE the answer: a choice clicked
# replaces their measurement of the pick (it is no recall), a template's quiz score knows more
# than a character diff, and a self-marked cue yields to a spoken answer Voice Answer measured.
# Before overdue_guard (200), a rule of thumb that weighs a measured grade's score.
_PRIORITY = 110
_EASE_AGAIN = 1
_EASE_GOOD = 3
_REVIEW_KINDS = ("reviewQuestion", "reviewAnswer")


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
        "- **choice** while a card is new or shaky: four options, a click grades it.\n"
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
        "- **choice** khi thẻ còn mới hoặc chưa chắc: bốn lựa chọn, bấm là chấm.\n"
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
        self._grader = ScoreGrader()
        self._hints = HintMaker()
        self._setups: dict[str, NoteTypeSetup] = {}
        self._chains: dict[str, UnlockChain] = {}
        self._lapsed: set[int] = set()
        self._scores: dict[int, TemplateScore] = {}
        self._picks: dict[int, ChoicePick] = {}
        # The plan of the showing on screen, by (card id, reps): one plan per showing.
        self._plans: dict[tuple[int, int], Optional[ShowPlan]] = {}
        # (card id, card.type) of the question on screen — the state BEFORE it is answered.
        self._asked: Optional[tuple[int, int]] = None
        self._sweeps = SweepSchedule(self.id)
        self._renderer: Optional[CardRenderer] = None
        # The answer panel of this enable; None while disabled or when nothing asks.
        self._overlay: Optional[OverlayOps] = None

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
        self._grader = ScoreGrader(slow_ms=settings.slow_answer_ms)
        self._setups = settings.note_type_map().setups(
            anki_compat.note_type_template_names,
            anki_compat.note_type_typed_template_names,
        )
        self._chains = {
            name: UnlockChain.of(setup.templates)
            for name, setup in self._setups.items()
        }
        self._plans.clear()
        overlay = AnswerOverlay(
            self._setups, self._plan_for, hands_free=AutoFlipBridge.flips_question
        )
        self._overlay = OverlayOps(overlay, self._on_pick) if overlay.active else None
        self._renderer = CardRenderer(self._plan_for)
        self._renderer.install()
        self._sweeps.open(ctx, settings, self._setups, self._lapsed)
        anki_compat.subscribe_hook("card_will_show", self._on_card_will_show)
        anki_compat.subscribe_hook("reviewer_did_show_question", self._on_question)
        anki_compat.subscribe_hook("reviewer_will_end", self._on_review_end)
        anki_compat.subscribe_hook("reviewer_did_answer_card", self._on_answer)
        anki_compat.subscribe_hook("sync_did_finish", self._sweeps.on_sync)
        anki_compat.subscribe_hook("day_did_change", self._on_new_day)
        ctx.web.add_handler(self.id, "score", self._on_score)
        if self._overlay is not None:
            self._overlay.install(ctx, self.id)
        ctx.ease.add_transformer(self.id, self._transform, priority=_PRIORITY)
        ctx.ease.add_describer(self.id, self._status, priority=_PRIORITY)
        ctx.ease.add_score_adjuster(self.id, self._adjust, priority=_PRIORITY)
        self._sweeps.arm_first_sweep()

    def on_disable(self, ctx: PluginContext) -> None:
        ctx.ease.remove_transformer(self.id)
        ctx.ease.remove_describer(self.id)
        ctx.ease.remove_score_adjuster(self.id)
        ctx.web.remove(self.id)
        anki_compat.unsubscribe_hook("card_will_show", self._on_card_will_show)
        anki_compat.unsubscribe_hook("reviewer_did_show_question", self._on_question)
        anki_compat.unsubscribe_hook("reviewer_will_end", self._on_review_end)
        anki_compat.unsubscribe_hook("reviewer_did_answer_card", self._on_answer)
        anki_compat.unsubscribe_hook("sync_did_finish", self._sweeps.on_sync)
        anki_compat.unsubscribe_hook("day_did_change", self._on_new_day)
        if self._renderer is not None:
            self._renderer.remove()
        if self._overlay is not None:
            self._overlay.remove()
        # Switched off by the user (not a profile close, not a settings reload — both leave the
        # flag on): leave no trace.
        self._sweeps.close(switched_off=not ctx.config.is_enabled(self.id))
        self._ctx = None
        self._setups = {}
        self._chains = {}
        self._renderer = None
        self._overlay = None
        self._lapsed.clear()
        self._scores.clear()
        self._picks.clear()
        self._plans.clear()
        self._asked = None

    def custom_config_dialog(self, repo: Any, parent: Any) -> Optional[Any]:
        """Note types and their card templates need a map editor the flat form cannot draw."""
        from omnia.gui.reviewing.word_mastery.dialog import WordMasteryDialog

        return WordMasteryDialog(repo, parent)

    def _on_new_day(self) -> None:
        """A failure yesterday says nothing about today's session."""
        self._lapsed.clear()
        self._plans.clear()

    # --- the plan of a showing ----------------------------------------------------------
    def _plan_for(self, card: Any) -> Optional[ShowPlan]:
        """The plan of ``card``'s showing; None for a card Memory Stages leaves alone.

        Decided once per showing (card id and review count) and kept: the renderer, the panel,
        the describer and the grade all read the same plan, though R moves while the learner
        thinks.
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
        if spec is None or not (spec.asks or spec.switches_audio):
            return None
        reader = CardReader.for_collection(
            anki_compat.main_window().col, frozenset(self._lapsed)
        )
        return ShowPlanner(setup.policy, self._hints).plan(
            card_id=int(card.id),
            reps=int(getattr(card, "reps", 0) or 0),
            spec=spec,
            memory=reader.memory(card),
            fields=anki_compat.card_note_fields(card),
        )

    # --- reviewer hooks ---------------------------------------------------------------
    def _on_question(self, card: Any) -> None:
        # A new card is on screen: a grade staged for the previous one must not grade this one.
        self._asked = (int(card.id), int(getattr(card, "type", 0))) if card else None
        if self._scores or self._picks or self._overlay_scores(card):
            self._scores.clear()
            self._picks.clear()
            # The question may already have been described without the panel drawn on it, or
            # with the previous card's grade (the web injector draws before this hook runs).
            self._announce()

    def _on_review_end(self) -> None:
        """Leaving the reviewer: a staged grade belongs to no card of the next session."""
        self._scores.clear()
        self._picks.clear()
        self._plans.clear()
        if self._overlay is not None:
            self._overlay.review_ended()

    def _announce(self) -> None:
        if self._ctx is not None:
            self._ctx.ease.announce_status_change()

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

    def _on_card_will_show(self, text: str, card: Any, kind: str) -> str:
        """Prepend ``window.omniaMastery`` (identity only) until the samples read omniaCard."""
        if kind not in _REVIEW_KINDS or card is None:
            return text
        try:
            payload = {
                "card_id": int(card.id),
                "reps": int(getattr(card, "reps", 0) or 0),
                "lapses": int(getattr(card, "lapses", 0) or 0),
            }
        except (AttributeError, TypeError, ValueError):
            return text
        return f"<script>{mastery_js(payload)}</script>" + text

    # --- grading ------------------------------------------------------------------------
    def _on_score(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        """Stage the grade a template's own quiz (or a self-marked cue) earned.

        Refused unless the message came from the reviewer itself (``context`` is the object
        whose webview sent it) while it shows a card: Card Layout and the Previewer render the
        same template, and a score from there must not grade the card the reviewer happens to
        have open. A report naming a card id must name that card.
        """
        card = reviewer_card(context)
        # A refusal's "error" is for the calling script and the log; no Omnia window shows it.
        if card is None:
            return {"ok": False, "error": "not from the reviewer"}  # i18n: keep
        score = TemplateScore.parse(data)
        if score is None:
            return {"ok": False, "error": "invalid score"}  # i18n: keep
        if score.card_id is not None and score.card_id != int(card.id):
            return {"ok": False, "error": "score is for another card"}  # i18n: keep
        self._scores[int(card.id)] = score
        # Drawn before this grade existed: the interval label and the grading-status pill
        # listen on the pipeline's status bus and redraw.
        self._announce()
        # None for "nothing asked": the button decides.
        return {"ok": True, "ease": self._grader.ease_for(score)}

    def _on_pick(self, card: Any, pick: ChoicePick) -> dict[str, Any]:
        """Stage the grade of an option clicked on ``card``."""
        self._picks[int(card.id)] = pick
        self._announce()
        return {"ok": True, "correct": pick.correct, "ease": pick.ease}

    def _transform(self, card: Any, ease: int, *, apply: bool = True) -> Optional[int]:
        """The grade staged for this card: a pick, a quiz score, or a self-marked cue.

        * A pick is a plain ``int`` (Good or Again): it replaces any measurement of the picked
          word typed into the box, and is no recall for Overdue Guard to trust.
        * A quiz score is measured, as the template reported it.
        * A self-marked cue yields to a spoken answer already measured (Voice Answer, ADR-033).
        * Nothing staged: the press (or Auto Flip's Good) stands.

        The real answer CONSUMES what was staged (so it grades exactly once); a preview peeks.
        """
        cid = int(card.id)
        pick = self._picks.pop(cid, None) if apply else self._picks.get(cid)
        score = self._scores.pop(cid, None) if apply else self._scores.get(cid)
        if pick is not None:
            return pick.ease
        if score is None:
            return None
        if isinstance(ease, MeasuredEase) and self._overlay_self_marks(card):
            return None
        graded = self._grader.ease_for(score)
        return None if graded is None else MeasuredEase(graded, score.share)

    def _adjust(self, card: Any, score: float) -> Optional[float]:
        """A score answered with a cue loses the cue style's penalty (ADR-092 adjuster)."""
        plan = self._plan_for(card)
        if plan is None or plan.form is not AnswerForm.CUE or plan.hint is None:
            return None
        setup = self._setups.get(anki_compat.card_note_type_name(card))
        if setup is None:
            return None
        return score * (1.0 - setup.penalties.for_style(plan.hint))

    def _status(self, card: Any) -> Optional[GraderStatus]:
        """Describer: a choice's pick, a cue's penalty, or a template quiz's score."""
        front, back = anki_compat.card_template_sources(card)
        if TemplateScore.reported_by(front + back) or self._scores.get(int(card.id)):
            return self._grader.status(
                self.id,
                self.name,
                self._scores.get(int(card.id)),
                reports_scores=True,
                answer_side=anki_compat.reviewer_side() == ANSWER,
            )
        plan = self._plan_for(card)
        if plan is None or plan.form is None:
            return None
        pick = self._picks.get(int(card.id))
        if pick is not None:
            return GraderStatus(
                self.id,
                self.name,
                t("Choice", "Chọn"),
                t("picked: {grade}", "đã chọn: {grade}", grade=EASE_NAMES[pick.ease]),
                t(
                    "Your pick grades this card; it replaces the button you press.",
                    "Lựa chọn của bạn chấm thẻ này; nó thay cho nút bạn bấm.",
                ),
            )
        if plan.form is AnswerForm.CHOICE and self._overlay_scores(card):
            return GraderStatus(
                self.id,
                self.name,
                t("Choice", "Chọn"),
                t("choice", "choice"),
                t(
                    "Your pick grades it: right → Good, wrong → Again.",
                    "Lựa chọn của bạn chấm thẻ: đúng → Good, sai → Again.",
                ),
            )
        setup = self._setups.get(anki_compat.card_note_type_name(card))
        if plan.form is AnswerForm.CUE and plan.hint is not None and setup is not None:
            penalty = setup.penalties.for_style(plan.hint)
            return GraderStatus(
                self.id,
                self.name,
                t("Cue", "Gợi ý"),
                t(
                    "cue hint ({style})",
                    "gợi ý cue ({style})",
                    style=plan.hint.value.replace("_", "-"),
                ),
                t(
                    "Answered with a hint: the measured score loses {percent} %.",
                    "Trả lời có gợi ý: điểm đo bị trừ {percent} %.",
                    percent=f"{penalty * 100:g}",
                ),
            )
        return None

    # --- answer panel -------------------------------------------------------------------
    def _overlay_scores(self, card: Any) -> bool:
        """The panel drew a choice or a self-marked cue on ``card``."""
        return self._overlay is not None and self._overlay.scores(card)

    def _overlay_self_marks(self, card: Any) -> bool:
        """The panel drew a self-marked cue on ``card``."""
        return self._overlay is not None and self._overlay.self_marks(card)
