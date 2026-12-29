"""Grading Status feature: a small label in the reviewer saying who will grade the card.

Answer Grading, Voice Answer, Overdue Guard and Auto Flip can all decide the grade a card gets,
and with several of them on a learner cannot tell why a card was graded Hard. This plugin draws
a compact label in Anki's bottom bar, right after Edit (or, by its ``position`` setting, in a
corner of the card area):

* question side — the active graders for this card ("⚖ Typing · Overdue · Auto-flip Good"),
  and the previous card's outcome when a grader decided it ("Last card: Hard by Overdue Guard");
* answer side — the grade the card is about to get and from whom ("→ Hard by Overdue Guard"),
  and in the panel, after the last grader's row, one line with the grade, who decided it and
  its score after its adjustments ("penalty (cue hint −5%) → Hard by Voice Answer: 71%");
* hover or click — a panel listing each active grader with its state and one-line reason. From
  the bar it opens above the bar, in the card webview (the bar's own webview is too short).

It knows nothing about those plugins. Each one describes itself to the shared ease pipeline
(``ctx.ease.add_describer``), the pipeline traces every fold, and a grader whose description
changes after the card is drawn (a typed answer measured, a quiz score reported, Ctrl+J) calls
``ctx.ease.announce_status_change()``, which this plugin listens to. A disabled grader has no
describer, so it simply is not listed.

Drawn through the web injector: the CSS as a static asset, the label and its panel as per-card
JS, ``position:fixed`` outside Anki's ``#qa`` so the card's layout never moves. In the bottom bar
(``ctx.bar``, ADR-038) the label is the bar's button and the card webview holds only the panel,
which the bar's popover opens; both are drawn from the same report.

It also owns the learner's ORDER of the graders and rules (ADR-094, ADR-104): its
``grader_order`` (a note type's own, under its override entry, and a card template's own, under
``template_overrides``) is handed to the pipeline on enable, whether the label is shown or not
(``ctx.ease.set_order_overrides``); the pipeline never reads the section.

Always on, with no card in the settings grid: it explains the pipeline rather than being a
feature to choose. Its settings — including ``show_label``, which replaced the old on/off switch
and starts from it — are a tab of the Grading category's settings window (ADR-041).
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any, Optional, cast

import omnia.gui.grading.settings.grading_status as _gs_gui
from omnia.core.components.config.note_types import (
    NoteTypeOverrides,
    NoteTypeSettings,
)
from omnia.core.components.logs import get_logger
from omnia.core.components.sections import SectionSetting
from omnia.core.language.i18n import Text, tr
from omnia.core.plugin import PluginContext
from omnia.core.registry import get_registered, register
from omnia.core.reviewer.bottom_bar import (
    BAR_PLACEMENTS,
    BOTTOM_BAR,
    POPOVER_CSS,
    BarButton,
    ButtonLook,
)
from omnia.core.reviewer.ease_pipeline import (
    EaseDecision,
    EasePipeline,
    EaseStep,
    GraderStatus,
    GradeSource,
)
from omnia.core.reviewer.placement.corner import corner_css
from omnia.core.reviewer.web_injector import WebAsset
from omnia.core.system import anki_compat
from omnia.gui.shell.kit.assets import ScriptSections, read_asset
from omnia.plugins.grading.settings.grading_status.config import GradingStatusSettings
from omnia.plugins.grading.settings.grading_status.ordering import GraderOrder
from omnia.plugins.grading.settings.grading_status.pill.label import (
    ANSWER,
    QUESTION,
    GradingReport,
    normalize_position,
)

# What a learner presses when nothing presses for them: the preview is phrased for Good, as
# display_interval's label is.
_EASE_GOOD = 3
# Its place in the bottom bar: after Voice Answer's 🎤 (10), so the row reads Edit 🎤 ⚖ (ADR-038).
_BAR_ORDER = 20

# The card its settings preview labels: the answer side of a typed card measured Good. Only an
# example, drawn by the same report the reviewer's label is.
_EXAMPLE_GRADER = GraderStatus(
    "answer_grading",
    "Answer Grading",
    Text("Typing", "Gõ"),
    Text("measured: Good", "đã đo: Good"),
)
_EXAMPLE_DECISION = EaseDecision(
    None,
    _EASE_GOOD,
    _EASE_GOOD,
    (EaseStep("answer_grading", 3, 3, True, 1.0, GradeSource.TYPED),),
)


#: The label's snippets (``pill.js``).
_PILL = ScriptSections(_gs_gui.__file__, "web", "pill.js")

_CSS = (
    POPOVER_CSS
    + corner_css("#omnia-grading-status", "omnia-gs--")
    + read_asset(_gs_gui.__file__, "web", "pill.css")
)
_RENDER_JS = _PILL["RENDER"]
_CLEAR_JS = _PILL["CLEAR"]
_REMOVE_JS = _PILL["REMOVE"]


@register("grading_status")
class GradingStatusSetting(SectionSetting):
    """Shows which features will change the grade of the card on screen, and why."""

    name = "Grading Status"
    description = Text(
        "Show, in the reviewer's bottom bar, which features will change the card's grade "
        "and why.",
        "Hiện ở thanh dưới cùng của màn hình ôn những tính năng nào sẽ đổi điểm của thẻ, và "
        "vì sao.",
    )
    group = "Grading"
    usage = Text(
        "Keep it on and review: the label after Edit in the bottom bar names the "
        "features that will change the grade; hover it for why.",
        "Cứ để bật rồi ôn: nhãn sau nút Edit ở thanh dưới cùng nêu những tính năng sẽ "
        "đổi điểm; rê chuột lên nhãn để xem vì sao.",
    )
    guide = "grading-status"
    order = 50
    # No card and no switch: the label explains how the grading features combine, so it is
    # not one of them to turn on. Hiding it is a setting (``show_label``), which inherits the
    # switch an earlier build stored. A tab of Grading's settings window (ADR-041), beside
    # Display Interval.
    switch_setting = "show_label"
    config_model = GradingStatusSettings

    @staticmethod
    def render_js(payload: dict[str, Any]) -> str:
        """The self-contained statement that draws (or redraws) the label from ``payload``."""
        return _RENDER_JS.replace("__PAYLOAD__", json.dumps(payload))

    def __init__(self) -> None:
        self._ctx: Optional[PluginContext] = None
        # The label's settings on each note type or card (its order is the pipeline's).
        self._per_type: Optional[NoteTypeSettings[GradingStatusSettings]] = None
        self._in_bar = False
        self._names: dict[str, str] = {}
        # The statuses drawn on the last ANSWER side, by card id: the reason behind the
        # "Last card" line, which is drawn after that card is gone.
        self._answered: tuple[Any, dict[str, GraderStatus]] = (None, {})

    def settings_preview(
        self, values: Mapping[str, Any], example: Mapping[str, Any]
    ) -> dict[str, Any]:
        """The label on an example card, for its settings preview, as the reviewer words it.

        ``text`` is ``""`` with Icon only on; ``place`` names where it sits, as the Position
        setting does.
        """
        settings = GradingStatusSettings.parse_obj(values)
        report = GradingReport(ANSWER, (_EXAMPLE_GRADER,), preview=_EXAMPLE_DECISION)
        look = report.bar_look(compact=settings.compact)
        place = normalize_position(settings.position)
        return {
            "icon": look.icon,
            "text": look.label,
            "position": place,
            "place": tr(BAR_PLACEMENTS.labels[place]),
        }

    def on_enable(self, ctx: PluginContext) -> None:
        self._ctx = ctx
        settings = cast(GradingStatusSettings, ctx.settings)
        self._per_type = NoteTypeSettings.of(ctx, GradingStatusSettings)
        self._names = {pid: cls.name for pid, cls in get_registered().items()}
        # The learner's order grades the cards whether the label shows or not.
        ctx.ease.set_order_overrides(
            settings.grader_order,
            self.orders_by_note_type(ctx),
            settings.template_overrides,
        )
        shown = [each for each in self._per_type.every() if each.show_label]
        if not shown:
            return  # hidden everywhere: nothing to draw, so nothing is hooked (on_disable is idempotent)
        self._in_bar = any(
            normalize_position(each.position) == BOTTOM_BAR for each in shown
        )
        if self._in_bar:
            ctx.bar.add_button(self.id, BarButton(order=_BAR_ORDER, panel=True))
        ctx.web.add_asset(self.id, WebAsset(css=_CSS))
        ctx.web.add_dynamic(
            self.id,
            on_question=lambda card: self._render(card, QUESTION),
            on_answer=lambda card: self._render(card, ANSWER),
        )
        ctx.ease.add_status_listener(self.id, self._refresh)

    @staticmethod
    def orders_by_note_type(ctx: PluginContext) -> dict[str, Any]:
        """Each note type's own order, as stored in its override entry (``grader_order``).

        Note-type level only: a card scope (ADR-098) has no order of its own; a card
        template's is ``template_overrides`` (ADR-104).
        """
        reader = getattr(getattr(ctx, "config", None), "raw_section", None)
        section = reader(ctx.plugin_id) if callable(reader) else {}
        overrides = NoteTypeOverrides.of_section(
            section if isinstance(section, Mapping) else {}
        )
        return {
            entry.note_type_id: dict(entry.values["grader_order"])
            for entry in overrides.entries()
            if not entry.card and isinstance(entry.values.get("grader_order"), Mapping)
        }

    def on_disable(self, ctx: PluginContext) -> None:
        ctx.ease.set_order_overrides({})
        ctx.web.remove(self.id)
        ctx.ease.remove_status_listener(self.id)
        ctx.bar.remove_button(self.id)
        anki_compat.reviewer_eval(_REMOVE_JS)
        self._ctx = None
        self._per_type = None
        self._in_bar = False
        self._answered = (None, {})

    # --- drawing ----------------------------------------------------------------------
    def _render(self, card: Any, side: str) -> Optional[str]:
        """The JS drawing the label for ``card`` on ``side`` (or clearing it).

        In the bottom bar, the label is shown on the bar's button here and the JS draws only
        the panel: both come from one report.

        None when there is no card, or when building the report failed: that is logged, and
        the card shows without a label rather than the reviewer losing its other scripts.
        """
        if self._ctx is None or self._per_type is None or card is None:
            return None
        try:
            settings = self._per_type.for_card(card)
            if not (settings.show_label and self._per_type.enabled_on(card)):
                self._show_in_bar(None)
                return _CLEAR_JS
            report = self._report(self._ctx.ease, card, side)
            if report.is_empty():
                self._show_in_bar(None)
                return _CLEAR_JS
            in_bar = normalize_position(settings.position) == BOTTOM_BAR
            self._show_in_bar(
                report.bar_look(compact=settings.compact) if in_bar else None
            )
            return self.render_js(
                report.payload(position=settings.position, compact=settings.compact)
            )
        # Broad at this boundary: it runs on every card shown, and a describer or preview bug
        # must cost the label, never the review.
        except Exception:
            get_logger().exception("grading_status: could not build the label")
            return None

    def _show_in_bar(self, look: Optional[ButtonLook]) -> None:
        """Put ``look`` on the bar's button (None: no button on this card); bar only."""
        if self._in_bar and self._ctx is not None:
            self._ctx.bar.show(self.id, look)

    def _refresh(self) -> None:
        """Redraw for the card on screen: a grader's description changed (listener)."""
        side = anki_compat.reviewer_side()
        if side not in (QUESTION, ANSWER):
            return
        js = self._render(anki_compat.current_card(), side)
        if js:
            anki_compat.reviewer_eval(js)

    def _report(self, ease: EasePipeline, card: Any, side: str) -> GradingReport:
        """Gather what the pipeline says about ``card`` on ``side``."""
        statuses = tuple(ease.describe_all(card))
        if side == ANSWER:
            presser = GradingReport.presser_of(statuses)
            preview = ease.decide(
                card,
                presser.presses if presser and presser.presses else _EASE_GOOD,
                apply=False,
            )
            self._answered = (
                getattr(card, "id", None),
                {s.plugin_id: s for s in statuses},
            )
            warning, after = self._order_warning(ease, card)
            return GradingReport(
                ANSWER,
                statuses,
                self._names,
                preview=preview,
                order_warning=warning,
                order_warning_after=after,
            )
        last = ease.last_decision
        warning, after = self._order_warning(ease, card)
        return GradingReport(
            QUESTION,
            statuses,
            self._names,
            last=last,
            last_reason=self._last_reason(last),
            order_warning=warning,
            order_warning_after=after,
        )

    def _order_warning(self, ease: EasePipeline, card: Any) -> tuple[str, str]:
        """``(warning, rule)``: a rule moved before a grader on ``card``'s order, or blanks."""
        order = GraderOrder(ease.grader_order(card), self._names)
        rows = order.rows()
        for index, row in enumerate(rows):
            later = [r.plugin_id for r in rows[index + 1 :] if not r.rule]
            if row.rule and later:
                return order.warnings([row.plugin_id, *later])[0], row.plugin_id
        return "", ""

    def _last_reason(self, last: Optional[EaseDecision]) -> str:
        """The deciding grader's reason as drawn on the previous card's answer side."""
        step = last.decided_by if last is not None else None
        card_id, statuses = self._answered
        if last is None or step is None or last.card_id != card_id:
            return ""
        status = statuses.get(step.plugin_id)
        return status.reason if status is not None else ""
