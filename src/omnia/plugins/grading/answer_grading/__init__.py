"""Answer Grading: grade the answer given on a card, typed or chosen (ADR-094).

Typing Accuracy until ADR-094 (``former_ids``). Two sections, each with its own bands, both
per note type (ADR-090):

* **Typing.** On the answer side, injected JS measures Anki's typed-answer markup
  (``.typeGood`` / ``.typeBad`` / ``.typeMissed``), polling briefly for late-rendered markup,
  then ALWAYS reports a result — the empty / no-markup case included. The accuracy, with the
  adjustments declared for the card's typed answer (a hint's penalty, a Level-2 reward:
  :meth:`EasePipeline.adjust`), falls into the Typing bands; the grade is staged. Where the
  card's settings say case does not count, the accuracy is the one measured with each
  stretch that differs from the key only by case counted right.
* **Choice.** An option picked or a template's own quiz arrives as a core answer event
  (``ctx.answers``); its share right, less its own slow deduction and with the adjustments
  declared for a choice, falls into the Choice bands (:mod:`.scoring.choice`). A choice wins
  over the box: a hidden box a pick was typed into is never graded as typing
  (:mod:`.staging.grades`).

When the card is answered, its grader (``measures`` typed and choice) hands the staged grade to
the shared pipeline as a :class:`MeasuredEase`; Overdue Guard weighs it by its source. Every
outcome is logged to a table in the collection that the Statistics panel's two tabs read.

A feature that asks its card in steps has each answer graded by the same bands through the core
``AnswerMarks`` seam (:mod:`.scoring.given`), and grades the card itself.

The grade lands LATE, and that is visible: it is measured after ``reviewer_did_show_answer`` (or
on the question side, by a click), so staging announces it on the pipeline's status bus
(``announce_status_change``); whoever draws from the pipeline (display_interval's label, the
grading-status pill) listens there and redraws. Plugins never import each other.

Single-application note: the pipeline is the one place an answer's ease is rewritten. Pressing
any review button (Enter included) routes through the wrapped ``_answerCard``, where the staged
grade is substituted; a band switched to "no" stages nothing, so the learner's press stands. We
intentionally do NOT add an Enter interceptor: it would risk grading the card twice.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, Optional

import omnia.gui.grading.answer_grading.stats_injector as _ta_gui
from omnia.core.components.config.note_types import NoteTypeSettings
from omnia.core.components.logs import get_logger
from omnia.core.language import i18n
from omnia.core.language.i18n import Text, t
from omnia.core.plugin import FeaturePlugin, FeatureTarget, PluginContext
from omnia.core.registry import register
from omnia.core.reviewer.answer_events import AnswerEvent, AnswerEvents, reports_quiz
from omnia.core.reviewer.ease_pipeline import (
    AdjustedScore,
    EasePipeline,
    GraderStatus,
    GradeSource,
    MeasuredEase,
)
from omnia.core.reviewer.side import ANSWER
from omnia.core.reviewer.web_injector import WebAsset
from omnia.core.system import anki_compat
from omnia.gui.grading.answer_grading.stats_injector import StatsInjector
from omnia.gui.shell.kit.assets import read_asset
from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings
from omnia.plugins.grading.answer_grading.scoring.choice import ChoiceBands
from omnia.plugins.grading.answer_grading.scoring.comparison import (
    GradingBands,
    result_code,
)
from omnia.plugins.grading.answer_grading.scoring.given import GivenAnswerMarks
from omnia.plugins.grading.answer_grading.staging import StagedGrades
from omnia.plugins.grading.answer_grading.stats.choice_log import ChoiceAnswerLog
from omnia.plugins.grading.answer_grading.stats.store import (
    SessionTracker,
    TypedAnswerLog,
)

logger = get_logger()

# Its place in the grading order (ADR-094): first by default; the learner may move it in Grading
# Status. Overdue Guard (200) weighs the grade by its source.
_PRIORITY = 100

# The panel's web assets now live in the feature GUI package's ``web/`` folder
# (``gui/grading/answer_grading/web/``) and are read directly off disk (module-relative paths, not
# web-export), so they resolve in both the dev symlink and the packaged zip.
_WEB_DIR = Path(_ta_gui.__file__).resolve().parent / "web"

# Measures Anki's typed-answer comparison on the answer side and reports BOTH the accuracy
# ratio and a 4-way result code. It polls up to 40 times at ~50ms for late-rendered markup,
# then reports anyway: a type-answer card with no markup is an EMPTY answer (ratio 0 -> Hard).
# Non-type-answer cards (no #typeans) report nothing, so they are unaffected. The script body
# lives in the GUI package's ``web/answer.js``.
_ANSWER_JS = read_asset(_ta_gui.__file__, "web", "answer.js").strip()


# Its line on the settings overview (``status_summary``).
_SUMMARY_PASS = Text("Pass mark {pass_mark}%", "Ngưỡng đạt {pass_mark}%")
_SUMMARY_AGAIN = Text("Again below {cutoff}%", "Again dưới {cutoff}%")
_SUMMARY_EASY = Text("Easy from {cutoff}%", "Easy từ {cutoff}%")
_SUMMARY_CHOICE = Text("Choice: Good from {cutoff}%", "Chọn: Good từ {cutoff}%")


@register("answer_grading")
class AnswerGradingPlugin(FeaturePlugin):
    """Grades the answer given on a card, typed or chosen, and shows a stats panel."""

    name = "Answer Grading"
    # Typing Accuracy until ADR-094: its section, note types and switch are moved on start.
    former_ids = ("typed_accuracy",)
    description = Text(
        "Grade the answer you give on a card: how accurately you typed it, or whether you "
        "picked the right option, with a panel for each on the Statistics screen.",
        "Answer Grading (chấm câu trả lời): chấm câu trả lời bạn đưa ra trên thẻ, theo mức "
        "bạn gõ chính xác tới đâu, hoặc bạn có chọn đúng đáp án không, kèm một bảng cho mỗi "
        "loại trên màn hình Statistics.",
    )
    group = "Grading"
    tooltip = Text(
        "**What it is**\n"
        "- Grades a card for you from the answer you gave: typed into its typing box, or "
        "picked among options (a Memory Stages choice, a card's own quiz).\n"
        "\n"
        "**What it does on your cards**\n"
        "- **Typing:** scores the characters Anki marks right, wrong and missing. By "
        "default under 70% is Hard and 70% or more is Good; Again and Easy are off until "
        "you set them.\n"
        "- **Choice:** a right pick is Good, a wrong one Again. A slow answer loses the "
        "Slow deduction (25% after 10 seconds per question), so a slow right pick is Hard.\n"
        "- An answer given with a hint loses its Help deduction, and a harder question "
        "(Memory Stages' Level 2) earns its reward, before it is graded.\n"
        "- Adds a Typing and a Choice tab to Anki's Statistics screen.\n"
        "\n"
        "**Example**\n"
        "- The answer is “necessary” and you type “neccesary”: about 80% right, so "
        "the card is graded Good whichever button you press.\n"
        "\n"
        "**Tips**\n"
        "- Overdue Guard keeps a typed grade on a late card; tick Choice under its Trusted "
        "answers to keep a choice too.\n"
        "- Click a Typing band to switch it to “No”: your own press then stands.",
        "**Đây là gì**\n"
        "- Tự chấm thẻ từ câu trả lời bạn đưa ra: gõ vào ô gõ đáp án, hoặc chọn giữa các "
        "lựa chọn (choice của Memory Stages, bài kiểm tra riêng của thẻ).\n"
        "\n"
        "**Tác dụng trên thẻ của bạn**\n"
        "- **Gõ:** đếm các ký tự Anki đánh dấu đúng, sai và thiếu. Mặc định dưới 70% là "
        "Hard, từ 70% trở lên là Good; Again và Easy tắt cho tới khi bạn đặt.\n"
        "- **Chọn:** chọn đúng là Good, chọn sai là Again. Trả lời chậm bị trừ điểm khi "
        "chậm (25% sau 10 giây mỗi câu), nên chọn đúng mà chậm là Hard.\n"
        "- Câu trả lời có gợi ý bị trừ điểm trợ giúp, và câu hỏi khó hơn (Level 2 của "
        "Memory Stages) được cộng điểm thưởng, trước khi chấm.\n"
        "- Thêm thẻ Gõ và Chọn vào màn hình Statistics của Anki.\n"
        "\n"
        "**Ví dụ**\n"
        "- Đáp án là “necessary” và bạn gõ “neccesary”: đúng khoảng 80%, nên thẻ được "
        "chấm Good dù bạn nhấn nút nào.\n"
        "\n"
        "**Mẹo**\n"
        "- Overdue Guard giữ điểm gõ trên thẻ trễ; tick Chọn trong mục Câu trả lời đáng "
        "tin của nó để giữ cả điểm chọn.\n"
        "- Bấm vào một dải Gõ để chuyển nó sang “Không”: khi đó nút bạn nhấn được giữ "
        "nguyên.",
    )
    usage = Text(
        "Turn it on and answer as usual: type into the typing box, or pick an option; "
        "the grade then follows your answer.",
        "Bật tính năng rồi trả lời như thường: gõ vào ô gõ, hoặc chọn một đáp án; điểm sẽ "
        "theo câu trả lời của bạn.",
    )
    guide = "answer-grading"
    order = 20
    config_model = AnswerGradingSettings

    def __init__(self) -> None:
        # What each card on screen was measured at, typed or chosen, until it is answered.
        self._staged = StagedGrades()
        self._ease: Optional[EasePipeline] = None
        self._answers: Optional[AnswerEvents] = None
        # One given answer graded for a feature that asks its card in steps.
        self._given: Optional[GivenAnswerMarks] = None
        self._sessions = SessionTracker()
        self._injector: Optional[StatsInjector] = None
        # The settings per note type (ADR-090): each card is graded by its note type's bands.
        self._per_type: Optional[NoteTypeSettings[AnswerGradingSettings]] = None

    def status_summary(
        self,
        values: Mapping[str, Any],
        *,
        describe_shortcut: Callable[[str], str] = str,
    ) -> str:
        """``"Again below 40% · Pass mark 80%"``: its marks, on the settings overview.

        A band switched off ("No") or a mark left at 0 is not said: it grades nothing.
        """
        settings = AnswerGradingSettings.parse_obj(values)

        def percent(value: float) -> str:
            return str(round(value * 100))

        parts = [_SUMMARY_PASS.format(pass_mark=percent(settings.threshold))]
        if settings.again_threshold > 0 and settings.again_ease != "no":
            parts.insert(
                0, _SUMMARY_AGAIN.format(cutoff=percent(settings.again_threshold))
            )
        if settings.high_threshold > 0 and settings.high_ease != "no":
            parts.append(_SUMMARY_EASY.format(cutoff=percent(settings.high_threshold)))
        parts.append(_SUMMARY_CHOICE.format(cutoff=percent(settings.choice_good_from)))
        return i18n.join(" · ", parts)

    def describe_target(self, repo: Any, target: FeatureTarget) -> str:
        """For the Assistant: which of a note type's templates it grades, and how."""
        if not target.note_type:
            return ""
        choice = (
            "; a choice picked or a template's own quiz on any of its cards is graded by "
            "the Choice section"
        )
        if not target.typing_templates:
            return (
                "no card template of this note type asks to type the answer ({{type:}}), "
                "so the Typing section grades none of its cards" + choice
            )
        names = ", ".join(
            json.dumps(n, ensure_ascii=False) for n in target.typing_templates
        )
        return (
            "the Typing section grades the cards of the templates that ask to type the "
            f"answer: {names}" + choice
        )

    def on_enable(self, ctx: PluginContext) -> None:
        settings = ctx.settings
        self._per_type = NoteTypeSettings.of(ctx, AnswerGradingSettings)
        # Only build the stats-panel injector when the user wants the donut; leaving it None
        # (and skipping the style hook below) means the panel is never injected.
        self._injector = StatsInjector(_WEB_DIR) if settings.show_stats else None

        ctx.web.add_asset(self.id, WebAsset(answer_js=_ANSWER_JS))
        ctx.web.add_handler(self.id, "rated", self._on_rated)
        ctx.web.add_handler(self.id, "query", self._on_query)
        ctx.web.add_handler(self.id, "choice_query", self._on_choice_query)
        ctx.web.add_handler(self.id, "get_current_did", self._on_get_current_did)
        ctx.web.add_handler(
            self.id, "get_session_open_ms", self._on_get_session_open_ms
        )
        ctx.web.add_handler(self.id, "dbg", self._on_dbg)
        ctx.ease.add_transformer(
            self.id,
            self._transform,
            _PRIORITY,
            measures=frozenset({GradeSource.TYPED, GradeSource.CHOICE}),
            describer=self._status,
        )
        self._ease = ctx.ease
        self._answers = ctx.answers
        ctx.answers.subscribe(self.id, self._on_answer)
        self._given = GivenAnswerMarks(
            self._settings_on,
            self._adjust,
            lambda card, result: self._insert_log(int(card.id), result),
            self._insert_choice_log,
        )
        self._given.publish()

        # Clear any stale pending ease when a card's question is shown, so a score from a
        # prior (abandoned) review can never leak onto a later answer of the same card.
        anki_compat.subscribe_hook("reviewer_did_show_question", self._on_question)
        anki_compat.subscribe_hook("reviewer_will_end", self._on_review_end)
        # Record the session-open time per deck when review begins (for the "current" range).
        anki_compat.subscribe_hook("state_did_change", self._on_state_change)
        # Mount the interactive panel onto the Statistics screen (only when show_stats is on).
        if settings.show_stats:
            anki_compat.subscribe_hook(
                "webview_did_inject_style_into_page", self._on_inject_style
            )

    def on_disable(self, ctx: PluginContext) -> None:
        ctx.web.remove(self.id)
        ctx.ease.remove_transformer(self.id)
        ctx.answers.unsubscribe(self.id)
        if self._given is not None:
            self._given.withdraw()
        self._given = None
        self._ease = None
        self._answers = None
        anki_compat.unsubscribe_hook("reviewer_did_show_question", self._on_question)
        anki_compat.unsubscribe_hook("reviewer_will_end", self._on_review_end)
        anki_compat.unsubscribe_hook("state_did_change", self._on_state_change)
        anki_compat.unsubscribe_hook(
            "webview_did_inject_style_into_page", self._on_inject_style
        )
        self._staged.forget()
        self._sessions.clear()
        self._injector = None
        self._per_type = None

    # --- ease pipeline --------------------------------------------------------------
    def _transform(
        self, card: Any, _ease: int, *, apply: bool = True
    ) -> Optional[MeasuredEase]:
        """The grade measured for ``card``: its choice, else its typed answer.

        The real answer CONSUMES it (it is applied exactly once); a preview (display_interval's
        label) only PEEKS, so it can never eat the grade before the card is answered. A choice
        is logged then, once: a template may report its quiz again on every change.
        """
        cid = getattr(card, "id", None)
        if cid is None:
            return None
        event = self._staged.event(cid) if apply else None
        graded = self._staged.take(cid, apply=apply)
        if event is not None:
            self._insert_choice_log(card, event)
        return graded

    def _status(self, card: Any) -> Optional[GraderStatus]:
        """Describer: the Choice section once a choice or quiz is on the card, else Typing."""
        if self._off_on(card):
            return GraderStatus.off_here(self.id, self.name, self.name)
        event = self._answers.latest(card) if self._answers is not None else None
        front, back = anki_compat.card_template_sources(card)
        bands = self._choice_bands_for(card)
        choice = bands.status(
            self.id,
            self.name,
            event,
            reports=reports_quiz(front + back),
            answer_side=anki_compat.reviewer_side() == ANSWER,
            back_reports=reports_quiz(back),
            adjusted=(
                self._adjust(card, GradeSource.CHOICE, bands.score(event))
                if event is not None and event.asked
                else None
            ),
        )
        if choice is not None:
            return choice
        has_typing_box = anki_compat.card_has_typing_box(card)
        if not has_typing_box and self._asked_elsewhere(card):
            return None  # whoever asks it says how it is graded
        return self._bands_for(card).status(
            self.id,
            self.name,
            has_typing_box=has_typing_box,
            ratio=self._staged.ratio(getattr(card, "id", 0)),
        )

    def _adjust(self, card: Any, source: GradeSource, score: float) -> AdjustedScore:
        """``score`` with the adjustments declared for ``card``'s ``source`` answer."""
        if self._ease is None:
            return AdjustedScore.unchanged(score)
        return self._ease.adjust(card, source, score)

    def _off_on(self, card: Any) -> bool:
        """``card``'s note type or card is switched off: nothing is graded or logged there."""
        return self._per_type is not None and not self._per_type.enabled_on(card)

    def _asked_elsewhere(self, card: Any) -> bool:
        """Another feature asks ``card``'s question itself."""
        answers = self._answers
        return answers is not None and answers.askers.asker_of(card) is not None

    def _settings_on(self, card: Any) -> Optional[AnswerGradingSettings]:
        """The settings ``card`` reads; None where it is switched off."""
        if self._per_type is None or self._off_on(card):
            return None
        return self._per_type.for_card(card)

    def _bands_for(self, card: Any) -> GradingBands:
        """The Typing bands ``card``'s note type grades by (its own, or the feature's)."""
        if self._per_type is None:
            return GradingBands()
        return self._per_type.derived(card, GradingBands.from_settings)

    def _choice_bands_for(self, card: Any) -> ChoiceBands:
        """The Choice bands ``card``'s note type grades by (its own, or the feature's)."""
        if self._per_type is None:
            return ChoiceBands()
        return self._per_type.derived(card, ChoiceBands.from_settings)

    def _on_answer(self, card: Any, event: AnswerEvent) -> dict[str, Any]:
        """A choice was picked or a quiz reported (core answer event): grade it.

        ``0`` of ``0`` grades nothing: the press decides. A grade staged here keeps the
        card's typing box out (a pick typed into a hidden box is not typing). The grade goes
        back to a template that reported, so it can say how the card was graded. A card
        switched off grades nothing.
        """
        if self._off_on(card):
            return {"ease": None}
        bands = self._choice_bands_for(card)
        graded = bands.grade(event)
        ease: Optional[int] = None
        if graded is not None:
            # The click's own score, then the adjustments declared for a choice (a Level-2
            # reward), graded by the Choice bands.
            adjusted = self._adjust(card, GradeSource.CHOICE, graded.score)
            ease = bands.ease_for(adjusted.final)
            self._staged.stage_choice(
                int(card.id),
                ease,
                adjusted.final,
                event,
                graded.raw,
                graded.deductions,
                adjusted,
            )
        self._announce()
        return {"ease": ease}

    # --- pycmd handlers (data, context) -> result ----------------------------------
    def _on_rated(self, data: dict[str, Any], _context: Any) -> dict[str, Any]:
        """Stage the decided ease for the current card and log the 4-way result."""
        cid = self._current_cid()
        if cid is None:
            # Not shown: the answer script ignores the reply.
            return {"ok": False, "error": "no current card"}  # i18n: keep

        if self._staged.chose(cid):
            # A choice graded this card: its box only holds the pick (Memory Stages types
            # it in), which is no typed answer to grade or log.
            return {"ok": True, "skipped": "chose"}  # i18n: keep
        card = anki_compat.current_card()
        if self._off_on(card):
            # Switched off here: the learner's own press stands, and nothing is logged.
            return {"ok": True, "skipped": "off"}  # i18n: keep
        measured = self._measured(card, data)
        # The accuracy, with the adjustments declared for a typed answer (a hint's penalty,
        # a Level-2 reward, ADR-112): the adjusted score is the one graded, explained and
        # carried by the measured ease.
        adjusted = self._adjust(
            card, GradeSource.TYPED, float(measured.get("ratio", 0.0))
        )
        # A band switched to "no" stages no ease, so the learner's own press stands.
        self._staged.stage_typed(
            cid,
            self._bands_for(card).ease_for(adjusted.final),
            adjusted.final,
            adjusted,
        )

        # The label in the grading bar was drawn at show-answer, BEFORE this measurement
        # existed, so it is showing the interval for an ungraded Good. Announce the staged
        # ease so it is drawn again; without this a mistyped answer read "1mo" next to a
        # button about to grade the card Hard. The grading-status pill redraws the same way.
        self._announce()

        result = result_code(
            bool(measured.get("hasGood")),
            bool(measured.get("hasBad")),
            bool(measured.get("hasMiss")),
        )
        self._insert_log(cid, result)
        return {"ok": True}

    def _measured(self, card: Any, data: Mapping[str, Any]) -> Mapping[str, Any]:
        """The typed measure ``card`` is graded by: ``data``'s own, or its ``caseless`` one
        where the card's note type or card says case does not count (``case_sensitive``).

        A report without ``caseless`` (an empty answer: no markup to read) is graded as it is.
        """
        caseless = data.get("caseless")
        if self._per_type is None or not isinstance(caseless, Mapping):
            return data
        settings = self._per_type.for_card(card)
        return data if getattr(settings, "case_sensitive", True) else caseless

    def _on_query(self, data: dict[str, Any], _context: Any) -> dict[str, Any]:
        """Aggregate the typed answers for a deck/time-window (the Typing tab's donut)."""
        store = self._log_store()
        return self._queried(data, store.query_stats if store is not None else None)

    def _on_choice_query(self, data: dict[str, Any], _context: Any) -> dict[str, Any]:
        """Aggregate the choices and quizzes for a deck/time-window (the Choice tab)."""
        store = self._choice_store()
        return self._queried(data, store.query if store is not None else None)

    @staticmethod
    def _queried(
        data: dict[str, Any], query: Optional[Callable[[int, bool, int, int], Any]]
    ) -> dict[str, Any]:
        """``query`` over the deck and window the panel asked for, as its reply."""
        if query is None:
            # Shown by the stats panel ("Query failed: …").
            error = t("collection unavailable", "chưa mở được bộ sưu tập")
            return {"ok": False, "error": error}
        try:
            did = int(data["did"])
            include_subdecks = bool(data.get("includeSubdecks", False))
            start_ms = int(data["startMs"])
            end_ms = int(data["endMs"])
        except (KeyError, TypeError, ValueError) as exc:
            return {"ok": False, "error": f"missing/invalid fields: {exc}"}
        return {"ok": True, "data": query(did, include_subdecks, start_ms, end_ms)}

    def _on_get_current_did(
        self, _data: dict[str, Any], _context: Any
    ) -> dict[str, Any]:
        """Return the currently selected deck id (for the panel's default scope)."""
        did = self._current_deck_id()
        if did is None:
            # Not shown: the panel falls back to the deck its own select names.
            return {"ok": False, "error": "no current deck"}  # i18n: keep
        return {"ok": True, "did": did}

    def _on_get_session_open_ms(
        self, data: dict[str, Any], _context: Any
    ) -> dict[str, Any]:
        """Return the session-open time for a deck (the 'current' range start)."""
        try:
            did = int(data["did"])
        except (KeyError, TypeError, ValueError) as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True, "openMs": self._sessions.get_open_ms(did)}

    def _on_dbg(self, data: dict[str, Any], _context: Any) -> dict[str, Any]:
        """Forward a JS debug message to the Omnia logger."""
        from omnia.core.components.logs import get_logger

        get_logger().debug("answer_grading[JS] %s", data.get("msg", ""))
        return {"ok": True}

    # --- hooks ----------------------------------------------------------------------
    def _on_question(self, _card: Any) -> None:
        # Only the card on screen has anything to explain, and a grade measured for an
        # earlier showing must never grade this one. The question may already have been
        # described from it (the web injector draws before this hook runs): announced.
        if self._staged:
            self._staged.forget()
            self._announce()

    def _on_review_end(self) -> None:
        """Leaving the reviewer: nothing staged or measured belongs to the next session."""
        self._staged.forget()

    def _announce(self) -> None:
        if self._ease is not None:
            self._ease.announce_status_change()

    def _on_state_change(self, new_state: str, old_state: str) -> None:
        """Record the session-open time when entering the review state."""
        if new_state == "review" and old_state != "review":
            did = self._current_deck_id()
            if did is not None:
                self._sessions.mark_review_entered(did)

    def _on_inject_style(self, webview: Any) -> None:
        """Inject the stats panel after Anki finishes styling a page (gets the webview).

        Anki's ``webview_did_inject_style_into_page`` passes the styled ``AnkiWebView``. The
        panel JS gates itself to the stats DOM, so injecting on every styled page is safe;
        the asset eval is cheap and idempotent.
        """
        if self._injector is None:
            return
        if webview is not None and hasattr(webview, "eval"):
            self._injector.inject(webview)

    # --- helpers --------------------------------------------------------------------
    def _insert_log(self, cid: int, result: int) -> None:
        store = self._log_store()
        if store is None:
            return
        did = self._current_deck_id() or 0
        card_did = self._current_card_did() or did
        store.insert_log(cid, did, card_did, result)

    def _insert_choice_log(self, card: Any, event: AnswerEvent) -> None:
        """Log the choice that graded ``card``; a failure costs the row, never the grade."""
        store = self._choice_store()
        if store is None:
            return
        did = self._current_deck_id() or 0
        card_did = getattr(card, "odid", 0) or getattr(card, "did", 0) or did
        ntid = anki_compat.card_note_type_id(card) or 0
        try:
            store.insert(int(card.id), did, int(card_did), int(ntid), event)
        # Broad at this boundary: it runs inside the answer; the stats are not worth a grade.
        except Exception:
            logger.exception("answer_grading: could not log a choice")

    def _choice_store(self) -> Optional[ChoiceAnswerLog]:
        """A :class:`ChoiceAnswerLog` over the live collection DB, or None if unavailable."""
        col = getattr(anki_compat.main_window(), "col", None)
        db = getattr(col, "db", None) if col is not None else None
        if db is None:
            return None
        decks = getattr(col, "decks", None)
        return ChoiceAnswerLog(
            db,
            deck_provider=self._deck_provider(decks) if decks is not None else None,
            note_type_names=lambda: dict(anki_compat.note_type_id_names(col)),
        )

    def _log_store(self) -> Optional[TypedAnswerLog]:
        """Build a :class:`TypedAnswerLog` over the live collection DB, or None if unavailable."""
        col = getattr(anki_compat.main_window(), "col", None)
        db = getattr(col, "db", None) if col is not None else None
        if db is None:
            return None
        decks = getattr(col, "decks", None)
        provider = self._deck_provider(decks) if decks is not None else None
        return TypedAnswerLog(db, deck_provider=provider)

    @staticmethod
    def _deck_provider(decks: Any) -> Any:
        """Return a callable yielding ``(deck_id, deck_name)`` pairs from Anki's decks."""

        def provider() -> list[tuple[int, str]]:
            return [(int(d["id"]), str(d["name"])) for d in decks.all()]

        return provider

    @staticmethod
    def _current_cid() -> Optional[int]:
        reviewer = getattr(anki_compat.main_window(), "reviewer", None)
        card = getattr(reviewer, "card", None)
        return getattr(card, "id", None) if card is not None else None

    @staticmethod
    def _current_card_did() -> Optional[int]:
        """Return the HOME deck id of the card under review, or None.

        In a filtered/cram deck ``card.did`` is the temporary deck while ``card.odid`` holds
        the home deck. Record the home deck (``odid`` when set, else ``did``) so the
        include-subdecks stats rollup isn't missed for cards being reviewed in a filtered deck.
        """
        reviewer = getattr(anki_compat.main_window(), "reviewer", None)
        card = getattr(reviewer, "card", None)
        if card is None:
            return None
        return getattr(card, "odid", 0) or getattr(card, "did", None)

    @staticmethod
    def _current_deck_id() -> Optional[int]:
        """Return the currently selected (study) deck id, or None if unavailable."""
        col = getattr(anki_compat.main_window(), "col", None)
        decks = getattr(col, "decks", None) if col is not None else None
        getter = getattr(decks, "get_current_id", None) if decks is not None else None
        if not callable(getter):
            return None
        try:
            return int(getter())
        except (TypeError, ValueError):
            return None
