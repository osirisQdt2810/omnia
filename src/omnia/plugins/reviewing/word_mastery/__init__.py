"""Memory Stages feature: card templates and relation cards follow how well a note is known NOW.

Shown to learners as "Memory Stages"; the id ``word_mastery`` (config section, pycmd prefix
``omnia:word_mastery:``, custom-data keys) is persisted and a template contract (ADR-010/026),
so it keeps its original name. Works for any note type: nothing here reads a field.

Four things, all driven by the forgetting curve (see :mod:`.domain.memory`) rather than the
interval:

1. **Template exposure.** Both sides of every reviewed card get ``window.omniaMastery`` —
   prepended through ``card_will_show`` like display_interval's ``window.omniaIntervals``, so it
   exists before the template's own scripts run — and an ``omnia:mastery`` event carrying the
   same object as its ``detail``. Keys: see :meth:`.domain.memory.MasteryReport.payload`. A
   template reads the global (the event has already fired by the time its listener could
   register) and falls back to its own logic when the global is absent (feature off, a preview,
   the editor).
   The question side needs it too: a typing card chooses WHICH cloze to ask on the front.

2. **Relation cards lifecycle** for the note types configured with relation templates: locked
   (suspended + marked) until the word is secure, released within a daily cap, held back for
   the day when the word gets shaky. Swept in the background (``CollectionOp``) on profile open,
   after a sync, and after answering a core card (that note only). See :mod:`.domain.sweep`.

3. **Template score seam.** A template running its own quiz reports
   ``pycmd("omnia:word_mastery:score:<correct>:<total>:<elapsed_ms>[:<card_id>]")``; an ease
   transformer then grades the card from that report (:mod:`.domain.grading`) — including the
   Good Auto Flip presses on a timer, which flows through the same ease pipeline. A report is only
   taken from the REVIEWER's webview, for the card it is showing (ADR-026): Card Layout and the
   Previewer render the same template and call the same ``pycmd``.

4. **Answer overlay.** A ticked note type that names an answer field gets a panel on the
   question side of its Core and Truth cards that asks in the chosen format itself — no
   template editing (:mod:`.domain.overlay`, :mod:`.integration.answer_overlay`). Drawn through
   the web injector outside the card's own HTML; a choice (and a spoken answer's self-marked cue)
   reports through the template-score seam, a typed attempt is checked here
   (``omnia:word_mastery:check``) and staged the same way. A spoken produce card only prompts
   to say the answer; the grade stays the learner's (or Auto Flip's).

The stage a card showed is recorded on the card when it is answered (configured note types
only), as the anchor of the stage hysteresis; that write joins the answer's own undo step.

Layered: :mod:`.domain` (pure: memory and stages, grading, the relation sweep plan, the setup
checks, the answer overlay's settings, questions and text), :mod:`.integration` (the collection
sweeper, the answer overlay at review time, and the template bridge), :mod:`.config` (the
settings model), ``gui/word_mastery`` (the settings dialog and the overlay's web assets). This
module is the plugin and its hooks.
"""

from __future__ import annotations

from typing import Any, Optional, cast

from omnia.core import anki_compat, services
from omnia.core.i18n import Text, t
from omnia.core.logging import get_logger
from omnia.core.plugin import FeaturePlugin, FeatureTarget, PluginContext
from omnia.core.registry import register
from omnia.core.reviewer.ease_pipeline import GraderStatus, MeasuredEase
from omnia.core.reviewer.web_injector import WebAsset
from omnia.plugins.reviewing.word_mastery.config import NoteTypeMap, WordMasterySettings
from omnia.plugins.reviewing.word_mastery.domain.formats import (
    FormatPolicy,
    SupportedFormats,
)
from omnia.plugins.reviewing.word_mastery.domain.grading import (
    ScoreGrader,
    TemplateScore,
)
from omnia.plugins.reviewing.word_mastery.domain.memory import (
    CardState,
    MasteryPolicy,
    MasteryReport,
    WordMastery,
)
from omnia.plugins.reviewing.word_mastery.domain.relations.relation_gate import (
    RelationGate,
)
from omnia.plugins.reviewing.word_mastery.domain.relations.sweep import (
    SweepPlanner,
    UnlockBudget,
)
from omnia.plugins.reviewing.word_mastery.domain.roles import NoteTypeRoles
from omnia.plugins.reviewing.word_mastery.integration.answer_overlay import (
    CLEAR_JS,
    OVERLAY_CSS,
    OVERLAY_LIB_JS,
    REMOVE_JS,
    AnswerOverlay,
)
from omnia.plugins.reviewing.word_mastery.integration.sweeper import (
    CardReader,
    CollectionSweeper,
    SweepRunner,
)
from omnia.plugins.reviewing.word_mastery.integration.template_bridge import (
    _Shown,
    mastery_js,
)

logger = get_logger()

# After typed_accuracy (100): both MEASURE the answer, and a template that reports its own score
# knows more about this card than a character diff does, so it has the last word. Before
# overdue_guard (200), a rule of thumb that steps aside for any measured grade.
_PRIORITY = 110
_EASE_AGAIN = 1
_EASE_GOOD = 3
_REVIEW_KINDS = ("reviewQuestion", "reviewAnswer")
# Long enough for the main window to settle after the profile opens; the sweep itself runs on
# the collection thread.
_FIRST_SWEEP_DELAY_MS = 2000
# Published by other plugins (core.services, ADR-019) — asked for by NAME, never imported.
_AUTO_FLIP_SERVICE = "auto_flip.runtime"


@register("word_mastery")
class WordMasteryPlugin(FeaturePlugin):
    """Drives template emphasis and relation cards from current recall."""

    name = "Memory Stages"
    description = Text(
        "Let card templates and relation cards of any note type follow how well each card "
        "is remembered now, not how long its interval is.",
        "Cho card template và thẻ quan hệ của mọi note type đi theo việc bạn nhớ từng thẻ "
        "tới đâu ngay lúc này, không theo interval dài bao nhiêu.",
    )
    group = "Reviewing"
    tooltip = Text(
        "**What it is**\n"
        "- Card templates and relation cards follow how well you remember each card "
        "right now — a chance that falls during a break, unlike the interval. Works "
        "with any note type you tick; no special field is needed.\n"
        "\n"
        "**What it does on your cards**\n"
        "- Tells templates each card's stage and question format (see Terms).\n"
        "- Relation cards (synonyms, related phrases, …) of the note types you set up "
        "stay locked until the note is secure, then unlock up to 10 notes a day. When "
        "the note gets shaky, they wait a day.\n"
        "- A template can report its own quiz score; the card is graded from it.\n"
        "- Choose a note type's answer field and it asks the question itself, in a "
        "panel under the card: buttons, a hint, a typing box or a prompt to say it, no "
        "template editing.\n"
        "\n"
        "**Example**\n"
        "- A card with 30 days' stability has a 90% recall chance on its due day: "
        "transfer. 60 days after that review it is 83%: usage, so its template "
        "shows the example sentence again.\n"
        "\n"
        "**Terms**\n"
        "- **Meaning / usage / transfer** — show the definition / the item in use / "
        "harder prompts.\n"
        "- **Choice / cued / produce** — pick from options / recall with a hint / type "
        "or say it with no hint.\n"
        "- **Secure** — 21 days' stability and an 85% recall chance (default).",
        "**Đây là gì**\n"
        "- Card template và thẻ quan hệ đi theo việc bạn nhớ từng thẻ tới đâu ngay lúc "
        "này — một khả năng nhớ giảm dần khi bạn nghỉ, khác với interval. Dùng được với "
        "mọi note type bạn chọn; không cần field đặc biệt nào.\n"
        "\n"
        "**Tác dụng trên thẻ của bạn**\n"
        "- Báo cho template giai đoạn và dạng câu hỏi của từng thẻ (xem Thuật ngữ).\n"
        "- Thẻ Relation (đồng nghĩa, cụm từ liên quan, …) của các note type bạn thiết lập "
        "bị khóa tới khi note đã vững, rồi mở tối đa 10 note mỗi ngày. Khi note bắt đầu "
        "lung lay, chúng chờ một ngày.\n"
        "- Template có thể tự báo điểm bài kiểm tra của nó; thẻ được chấm theo điểm đó.\n"
        "- Chọn field đáp án của một note type là nó tự đặt câu hỏi, trong một khung dưới "
        "thẻ: nút bấm, gợi ý, ô gõ hoặc lời nhắc nói to đáp án, không cần sửa template.\n"
        "\n"
        "**Ví dụ**\n"
        "- Thẻ có stability 30 ngày thì vào ngày đến hạn có 90% khả năng nhớ: transfer. "
        "60 ngày sau lượt ôn đó còn 83%: usage, nên template hiện lại câu ví dụ.\n"
        "\n"
        "**Thuật ngữ**\n"
        "- **Meaning / usage / transfer** — hiện định nghĩa / từ trong ngữ cảnh / câu "
        "hỏi khó hơn.\n"
        "- **Choice / cued / produce** — chọn trong các phương án / nhớ lại có gợi ý / "
        "gõ hoặc nói ra không cần gợi ý.\n"
        "- **Secure** (vững) — stability 21 ngày và 85% khả năng nhớ (mặc định).",
    )
    usage = Text(
        "In its window, add a note type from the search box and give each card "
        "template a role: Core, Truth or Relation.",
        "Trong cửa sổ của nó, thêm note type từ ô tìm kiếm và gán vai trò cho từng card "
        "template: Core, Truth hoặc Relation.",
    )
    guide = "memory-stages"
    order = 35
    config_model = WordMasterySettings

    def __init__(self) -> None:
        self._ctx: Optional[PluginContext] = None
        self._settings = WordMasterySettings()
        self._policy = MasteryPolicy()
        self._formats = FormatPolicy()
        self._gate = RelationGate()
        self._grader = ScoreGrader()
        self._roles: dict[str, NoteTypeRoles] = {}
        # Per enabled note type: the question formats its templates can show.
        self._supported: dict[str, SupportedFormats] = {}
        self._lapsed: set[int] = set()
        self._scores: dict[int, TemplateScore] = {}
        self._shown: Optional[_Shown] = None
        # (card id, card.type) of the question on screen — the state BEFORE it is answered.
        self._asked: Optional[tuple[int, int]] = None
        self._runner: Optional[SweepRunner] = None
        # The answer overlay of this enable; None while disabled or when no note type has one.
        self._overlay: Optional[AnswerOverlay] = None
        # Bumped per enable, so a first-sweep timer armed by an earlier enable (before a
        # settings reload) does not fire a second full sweep.
        self._generation = 0

    def describe_target(self, repo: Any, target: FeatureTarget) -> str:
        """For the Assistant: whether this note type is set up, and its template roles."""
        if not target.note_type:
            return ""
        stored = repo.raw_section(self.id).get("note_types")
        return NoteTypeMap(stored).summary(target.note_type)

    def on_enable(self, ctx: PluginContext) -> None:
        settings = cast(WordMasterySettings, ctx.settings)
        self._ctx = ctx
        self._settings = settings
        self._policy = MasteryPolicy.from_settings(settings)
        self._formats = FormatPolicy.from_settings(settings)
        self._gate = RelationGate.from_settings(settings)
        self._grader = ScoreGrader(slow_ms=settings.slow_answer_ms)
        self._roles = self._resolve_roles(settings)
        note_types = settings.note_type_map()
        self._supported = {name: note_types.formats(name) for name in self._roles}
        overlay = AnswerOverlay(
            {name: note_types.overlay(name) for name in self._roles},
            self._roles,
            self._supported,
            self._report,
            hands_free=self._auto_flip_flips_question,
        )
        self._overlay = overlay if overlay.active else None
        self._runner = SweepRunner(self._make_sweeper, ctx.log, self._on_swept)
        if settings.expose_to_templates:
            anki_compat.subscribe_hook("card_will_show", self._on_card_will_show)
        anki_compat.subscribe_hook("reviewer_did_show_question", self._on_question)
        anki_compat.subscribe_hook("reviewer_will_end", self._on_review_end)
        anki_compat.subscribe_hook("reviewer_did_answer_card", self._on_answer)
        anki_compat.subscribe_hook("sync_did_finish", self._on_sync)
        anki_compat.subscribe_hook("day_did_change", self._on_new_day)
        ctx.web.add_handler(self.id, "score", self._on_score)
        if self._overlay is not None:
            lib = WebAsset(
                css=OVERLAY_CSS, question_js=OVERLAY_LIB_JS, answer_js=OVERLAY_LIB_JS
            )
            ctx.web.add_asset(self.id, lib)
            ctx.web.add_dynamic(
                self.id,
                on_question=self._draw_overlay,
                on_answer=lambda _card: CLEAR_JS,
            )
            ctx.web.add_handler(self.id, "check", self._on_check)
            ctx.web.add_handler(self.id, "flip", self._on_flip)
            self._overlay.warm()
        ctx.ease.add_transformer(self.id, self._transform, priority=_PRIORITY)
        ctx.ease.add_describer(self.id, self._status, priority=_PRIORITY)
        self._generation += 1
        generation = self._generation
        anki_compat.single_shot(
            _FIRST_SWEEP_DELAY_MS, lambda: self._first_sweep(generation)
        )

    def on_disable(self, ctx: PluginContext) -> None:
        ctx.ease.remove_transformer(self.id)
        ctx.ease.remove_describer(self.id)
        ctx.web.remove(self.id)
        anki_compat.unsubscribe_hook("card_will_show", self._on_card_will_show)
        anki_compat.unsubscribe_hook("reviewer_did_show_question", self._on_question)
        anki_compat.unsubscribe_hook("reviewer_will_end", self._on_review_end)
        anki_compat.unsubscribe_hook("reviewer_did_answer_card", self._on_answer)
        anki_compat.unsubscribe_hook("sync_did_finish", self._on_sync)
        anki_compat.unsubscribe_hook("day_did_change", self._on_new_day)
        if self._runner is not None:
            self._runner.close()
        if self._overlay is not None:
            anki_compat.reviewer_eval(REMOVE_JS)
        # Switched off by the user (not a profile close, not a settings reload — both leave the
        # flag on): leave no trace. Every card Omnia locked is unsuspended and every mark goes.
        if not ctx.config.is_enabled(self.id):
            anki_compat.run_collection_op(
                CollectionSweeper.clear_all, on_failure=self._clear_failed
            )
        self._runner = None
        self._ctx = None
        self._roles = {}
        self._supported = {}
        self._overlay = None
        self._lapsed.clear()
        self._scores.clear()
        self._shown = None
        self._asked = None

    def custom_config_dialog(self, repo: Any, parent: Any) -> Optional[Any]:
        """Note types and their template roles need a map editor the flat form cannot draw."""
        from omnia.gui.word_mastery.dialog import WordMasteryDialog

        return WordMasteryDialog(repo, parent)

    # --- setup ------------------------------------------------------------------------
    @staticmethod
    def _resolve_roles(settings: WordMasterySettings) -> dict[str, NoteTypeRoles]:
        """Enabled note types' roles; with no truth template named, the typed ones are it."""
        return {
            name: roles.with_default_truth(
                anki_compat.note_type_typed_template_names(name)
            )
            for name, roles in settings.note_type_map().enabled_roles().items()
        }

    def _make_sweeper(self) -> CollectionSweeper:
        to_front = self._settings.release_to_front
        return CollectionSweeper(
            self._roles,
            SweepPlanner(self._policy, self._gate, release_to_front=to_front),
            lapsed=frozenset(self._lapsed),
            budget=self._budget(),
            catch_up=to_front and not self._caught_up(),
        )

    def _budget(self) -> UnlockBudget:
        """Today's unlock budget, read FRESH: the stored count changes while enabled."""
        stored = None
        if self._ctx is not None:
            stored = self._ctx.config.raw_section(self.id).get("unlock_counter")
        return UnlockBudget.from_stored(self._settings.daily_unlock_cap, stored)

    def _caught_up(self) -> bool:
        """The one-off "move earlier releases to the front" already ran on this collection.

        Read FRESH, like the budget: the first full sweep sets it while the plugin is enabled.
        Kept in the plugin's config, which lives in (and syncs with) the collection — so it is
        once per collection, not per device. Two devices sweeping before they sync both catch
        up, which only moves the same cards to the front twice.
        """
        # ponytail: cards released while the option is switched off are not caught up when it
        # is switched back on -- clear ``front_catch_up`` when the option goes off if that
        # matters to anyone.
        if self._ctx is None:
            return False
        stored = self._ctx.config.raw_section(self.id).get("front_catch_up")
        return isinstance(stored, dict) and stored.get("done") is True

    # --- sweeps -----------------------------------------------------------------------
    def _first_sweep(self, generation: int) -> None:
        if generation == self._generation and self._runner is not None:
            self._runner.request(None)

    def _on_sync(self, *_args: Any) -> None:
        # A sync landing before the startup sweep's timer replaces it: one full sweep, not two.
        self._generation += 1
        if self._runner is not None:
            self._runner.request(None)

    def _on_new_day(self) -> None:
        """A failure yesterday says nothing about today's session."""
        self._lapsed.clear()

    def _on_swept(self, sweeper: CollectionSweeper) -> None:
        """Persist what a sweep leaves behind for the next one.

        The unlock count, so the daily cap holds across restarts and devices; and that the
        one-off catch-up ran, so it runs once.
        """
        if self._ctx is None:
            return
        values: dict[str, Any] = {}
        if sweeper.budget is not None and sweeper.plan.released_notes:
            values["unlock_counter"] = sweeper.budget.stored()
        if sweeper.caught_up:
            values["front_catch_up"] = {"done": True}
        if not values:
            return
        try:
            self._ctx.config.update_section(self.id, values)
        # Broad at this boundary: what a failed config write raises depends on the storage
        # backend. A lost count only lets a few more words unlock today; a lost catch-up flag
        # only moves the same cards to the front once more.
        except Exception:
            logger.exception("word_mastery: could not save the sweep's state")

    @staticmethod
    def _clear_failed(exc: Exception) -> None:
        logger.error("word_mastery: could not release locked cards: %s", exc)
        anki_compat.show_tooltip(
            t(
                "Omnia: Memory Stages could not unsuspend its locked cards — see the Omnia "
                "log.",
                "Omnia: Memory Stages không bỏ tạm ngưng được các thẻ nó đã khóa — xem log "
                "của Omnia.",
            )
        )

    # --- reviewer hooks ---------------------------------------------------------------
    def _on_question(self, card: Any) -> None:
        # A new card is on screen: a score staged for the previous one must not grade this one.
        self._asked = (int(card.id), int(getattr(card, "type", 0))) if card else None
        if self._scores or self._overlay_scores(card):
            self._scores.clear()
            # The question may already have been described without the quiz drawn on it, or
            # with the previous card's score (the web injector draws before this hook runs).
            self._announce()

    def _on_review_end(self) -> None:
        """Leaving the reviewer: a staged score belongs to no card of the next session."""
        self._scores.clear()
        if self._overlay is not None:
            self._overlay.forget()
            self._overlay.warm()

    def _announce(self) -> None:
        if self._ctx is not None:
            self._ctx.ease.announce_status_change()

    def _on_answer(self, reviewer: Any, card: Any, ease: int) -> None:
        """Remember a lapse, record the stage shown, and re-sweep the note if it matters.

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
        shown, self._shown = self._shown, None
        roles = self._roles.get(anki_compat.card_note_type_name(card))
        if roles is None or self._runner is None:
            return
        stages = {}
        if shown is not None and shown.card_id == cid:
            stage = shown.report.card.stage
            if stage != shown.stored_stage:
                stages[cid] = int(stage)
        template = anki_compat.card_template_name(card)
        gates = bool(roles.relation_templates) and (
            roles.is_core(template) or roles.is_truth(template)
        )
        if gates or stages:
            self._runner.request(
                [int(card.nid)],
                stages=stages,
                initiator=reviewer,
                # Read NOW, while the answer is the step on top: the sweep runs later.
                join_step=anki_compat.undo_last_step(),
            )

    def _on_card_will_show(self, text: str, card: Any, kind: str) -> str:
        """Prepend ``window.omniaMastery`` (+ the ``omnia:mastery`` event) to a review side.

        On any failure the card renders exactly as it would without the plugin.
        """
        if kind not in _REVIEW_KINDS or card is None:
            return text
        try:
            payload = self._report(card).payload()
        except Exception:
            logger.exception("word_mastery: could not compute the template payload")
            return text
        return f"<script>{mastery_js(payload)}</script>" + text

    def _report(self, card: Any) -> MasteryReport:
        """The card's report — computed on the question side, reused on the answer side.

        Reused so both sides say the same thing about one showing (R moves a little while the
        learner thinks), and so the stage recorded at answer time is the one they were shown.
        """
        cid = int(card.id)
        if self._shown is not None and self._shown.card_id == cid:
            return self._shown.report
        reader = CardReader.for_collection(
            anki_compat.main_window().col, frozenset(self._lapsed)
        )
        memory = reader.memory(card)
        note_type = anki_compat.card_note_type_name(card)
        roles = self._roles.get(note_type)
        if roles is None:
            word = WordMastery.of(self._policy, [memory])
        else:
            siblings = [
                (anki_compat.card_template_name(c), c)
                for c in anki_compat.sibling_cards(card)
            ]
            word = WordMastery.of(
                self._policy,
                (reader.memory(c) for t, c in siblings if roles.is_core(t)),
                (reader.memory(c) for t, c in siblings if roles.is_truth(t)),
            )
        wanted = self._formats.format_for(memory)
        supported = self._supported.get(note_type, SupportedFormats())
        report = MasteryReport(
            card=self._policy.assess(memory),
            word=word,
            format=supported.fit(wanted),
            format_wanted=wanted,
            auto_flip_active=self._auto_flip_grades(card),
            card_id=cid,
            reps=int(getattr(card, "reps", 0) or 0),
            lapses=int(getattr(card, "lapses", 0) or 0),
        )
        self._shown = _Shown(cid, report, memory.last_stage)
        return report

    @classmethod
    def _auto_flip_grades(cls, card: Any) -> bool:
        return cls._ask_auto_flip(("grades",), card)

    @classmethod
    def _auto_flip_flips_question(cls, card: Any) -> bool:
        """A timer will turn ``card``'s question over (Auto mode, not Semi-auto).

        An Auto Flip without ``flips_question`` (an older build) is asked ``grades`` instead:
        in its Semi-auto mode a spoken cue is then a plain hint, which costs a measurement
        but never leaves a panel waiting under a question the timer turns over.
        """
        return cls._ask_auto_flip(("flips_question", "grades"), card)

    @staticmethod
    def _ask_auto_flip(calls: tuple[str, ...], card: Any) -> bool:
        """The answer of the first of ``calls`` Auto Flip's runtime offers; False: none."""
        runtime = services.lookup(_AUTO_FLIP_SERVICE)
        ask = next(
            (
                getattr(runtime, name)
                for name in calls
                if callable(getattr(runtime, name, None))
            ),
            None,
        )
        if ask is None:
            return False
        try:
            return bool(ask(card))
        except (
            Exception
        ):  # another plugin's answer is never worth losing the payload over
            logger.exception("word_mastery: could not ask auto_flip about the card")
            return False

    # --- template score -----------------------------------------------------------------
    def _on_score(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        """Stage the grade a template's own quiz earned, for the card on screen.

        Refused unless the message came from the reviewer itself (``context`` is the object
        whose webview sent it) while it shows a card: Card Layout and the Previewer render the
        same template, and a score from there must not grade the card the reviewer happens to
        have open. A report naming a card id must name that card.
        """
        card = self._reviewer_card(context)
        # A refusal's "error" is for the calling script (a template's or the overlay's) and the
        # log; no Omnia window shows it.
        if card is None:
            return {"ok": False, "error": "not from the reviewer"}  # i18n: keep
        score = TemplateScore.parse(data)
        if score is None:
            return {"ok": False, "error": "invalid score"}  # i18n: keep
        return self._stage(card, score)

    @staticmethod
    def _reviewer_card(context: Any) -> Any:
        """The reviewer's card when ``context`` is the reviewer showing one; else None."""
        reviewer = getattr(anki_compat.main_window(), "reviewer", None)
        card = getattr(reviewer, "card", None)
        if reviewer is None or context is not reviewer:
            return None
        return card

    def _stage(self, card: Any, score: TemplateScore) -> dict[str, Any]:
        """Keep ``score`` as the grade of ``card`` (refused when it names another card)."""
        if score.card_id is not None and score.card_id != int(card.id):
            return {"ok": False, "error": "score is for another card"}  # i18n: keep
        self._scores[int(card.id)] = score
        # Drawn before this grade existed: the interval label and the grading-status pill
        # listen on the pipeline's status bus and redraw.
        self._announce()
        return {"ok": True, "ease": self._grader.ease_for(score)}

    def _transform(self, card: Any, _ease: int, *, apply: bool = True) -> Any:
        """The staged score's grade, as a measurement; nothing when no score was reported.

        The real answer CONSUMES the score (so it grades exactly once); a preview only peeks.
        """
        cid = int(card.id)
        score = self._scores.pop(cid, None) if apply else self._scores.get(cid)
        if score is None:
            return None
        return MeasuredEase(self._grader.ease_for(score))

    def _status(self, card: Any) -> Optional[GraderStatus]:
        """Describer: the staged quiz grade, or that one is awaited on a reporting template."""
        front, back = anki_compat.card_template_sources(card)
        return self._grader.status(
            self.id,
            self.name,
            self._scores.get(int(card.id)),
            reports_scores=TemplateScore.reported_by(front + back)
            or self._overlay_scores(card),
        )

    # --- answer overlay -----------------------------------------------------------------
    def _overlay_scores(self, card: Any) -> bool:
        """The overlay drew a quiz on ``card`` whose answer will be scored."""
        return self._overlay is not None and self._overlay.scores(card)

    def _draw_overlay(self, card: Any) -> Optional[str]:
        """Question side: the panel's JS; a quiz drawn on it holds Auto Flip's question timer.

        A choice, a typing box or a self-marked cue waits for the learner. Auto Flip's timer
        would otherwise turn the card over mid-answer and its answer timer would grade Good,
        unmeasured. A plain cue and a prompt to say the answer measure nothing: no hold.
        """
        if self._overlay is None:
            return None
        js = self._overlay.question_js(card)
        if self._overlay.scores(card):
            self._hold_auto_flip(int(card.id))
        question = self._overlay.question
        expectation = question.voice_expectation if question is not None else None
        if expectation is not None and self._ctx is not None:
            # Said aloud, it is answered by the panel exactly as a tap or a typed word.
            self._ctx.voice.expect(int(card.id), expectation)
        return js

    @staticmethod
    def _hold_auto_flip(card_id: int) -> None:
        runtime = services.lookup(_AUTO_FLIP_SERVICE)
        hold = getattr(runtime, "hold_question", None)
        if not callable(hold):
            return
        try:
            hold(card_id)
        # Another plugin's failure must not cost the panel; the timer then simply runs.
        except Exception:
            logger.exception("word_mastery: could not hold Auto Flip's question timer")

    def _on_flip(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        """The panel asks to turn its card over (after a result, or "Show answer").

        Only from the reviewer, on the question side, for the card the panel was drawn on:
        a late message after the learner flipped (or moved on) must not redraw the answer side
        or flip the next card.
        """
        card = self._reviewer_card(context)
        args = data.get("args")
        wanted = args[0] if isinstance(args, list) and args else None
        if (
            card is None
            or self._overlay is None
            or not self._overlay.shows(card)
            or str(wanted) != str(int(card.id))
            or anki_compat.reviewer_side() != "question"
        ):
            return {"ok": False, "error": "not the question on screen"}  # i18n: keep
        anki_compat.reviewer_reveal_answer()
        return {"ok": True}

    def _on_check(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        """Check a typed attempt from the overlay's box and stage its score.

        Checked here rather than in the page, so there is one comparison
        (:meth:`.domain.overlay.quiz.AnswerText.matches`); staged in the same round trip as the
        reply, so the grade is in place whatever flips the card next. The same rules as a template
        score: only from the reviewer, only for the card it shows and the question drawn on it.
        """
        card = self._reviewer_card(context)
        if card is None or self._overlay is None:
            return {"ok": False, "error": "not from the reviewer"}  # i18n: keep
        score, reply = self._overlay.check_typed(card, data)
        if score is None:
            return reply
        staged = self._stage(card, score)
        return {**staged, **reply} if staged.get("ok") else staged
