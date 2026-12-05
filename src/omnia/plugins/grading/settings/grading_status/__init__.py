"""Grading Status feature: a small label in the reviewer saying who will grade the card.

Typing Accuracy, Word Mastery's quiz score, Overdue Guard and Auto Flip can all decide the grade
a card gets, and with several of them on a learner cannot tell why a card was graded Hard. This
plugin draws a compact label in Anki's bottom bar, right after Edit (or, by its ``position``
setting, in a corner of the card area):

* question side — the active graders for this card ("⚖ Typing · Overdue · Auto-flip Good"),
  and the previous card's outcome when a grader decided it ("Last card: Hard by Overdue Guard");
* answer side — the grade the card is about to get and from whom ("→ Hard by Overdue Guard");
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

Always on, with no card in the settings grid: it explains the pipeline rather than being a
feature to choose. Its settings — including ``show_label``, which replaced the old on/off switch
and starts from it — are a tab of the Grading category's settings window (ADR-041).
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any, Optional, cast

import omnia.gui.grading_status as _gs_gui
from omnia.core import anki_compat
from omnia.core.i18n import Text, tr
from omnia.core.logging import get_logger
from omnia.core.plugin import FeaturePlugin, PluginContext
from omnia.core.registry import get_registered, register
from omnia.core.reviewer.bottom_bar import (
    BAR_PLACEMENTS,
    BOTTOM_BAR,
    POPOVER_CSS,
    BarButton,
    ButtonLook,
)
from omnia.core.reviewer.corner import corner_css
from omnia.core.reviewer.ease_pipeline import (
    EaseDecision,
    EasePipeline,
    EaseStep,
    GraderStatus,
)
from omnia.core.reviewer.web_injector import WebAsset
from omnia.gui.assets import read_asset
from omnia.plugins.grading.settings.grading_status.config import GradingStatusSettings
from omnia.plugins.grading.settings.grading_status.logic import (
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
    "typed_accuracy",
    "Typing Accuracy",
    Text("Typing", "Gõ"),
    Text("measured: Good", "đã đo: Good"),
)
_EXAMPLE_DECISION = EaseDecision(
    None, _EASE_GOOD, _EASE_GOOD, (EaseStep("typed_accuracy", 3, 3, True),)
)


def _section(name: str) -> str:
    """Return the body of the ``// ===<name>===`` section of ``pill.js``, trimmed."""
    text = read_asset(_gs_gui.__file__, "web", "pill.js")
    for block in text.split("// ===")[1:]:
        header, _, body = block.partition("\n")
        if header.strip() == f"{name}===":
            return body.strip()
    raise KeyError(f"pill.js section not found: {name}")


_CSS = (
    POPOVER_CSS
    + corner_css("#omnia-grading-status", "omnia-gs--")
    + read_asset(_gs_gui.__file__, "web", "pill.css")
)
_RENDER_JS = _section("RENDER")
_CLEAR_JS = _section("CLEAR")
_REMOVE_JS = _section("REMOVE")


def render_js(payload: dict[str, Any]) -> str:
    """The self-contained statement that draws (or redraws) the label from ``payload``."""
    return _RENDER_JS.replace("__PAYLOAD__", json.dumps(payload))


@register("grading_status")
class GradingStatusPlugin(FeaturePlugin):
    """Shows which features will change the grade of the card on screen, and why."""

    name = "Grading Status"
    description = Text(
        "Show, in the reviewer's bottom bar, which features will change the card's grade "
        "and why.",
        "Hiện ở thanh dưới cùng của màn hình ôn những tính năng nào sẽ đổi điểm của thẻ, và "
        "vì sao.",
    )
    group = "Grading"
    tooltip = Text(
        "**What it is**\n"
        "- A small label in Anki's bottom bar, right after Edit, that names the "
        "features able to change this card's grade.\n"
        "\n"
        "**What it does on your cards**\n"
        "- Question side: the active graders, e.g. ⚖ Typing · Overdue · Auto-flip Good.\n"
        "- Answer side: the grade the card is about to get and who decides it, "
        "e.g. → Hard by Overdue Guard.\n"
        "- Hover it for each feature's state and reason, and the previous card's "
        "outcome; click it to keep them open.\n"
        "- Features that are switched off are not listed; with none on, no label.\n"
        "\n"
        "**Example**\n"
        "- A card 12 days late on a 10-day interval, Auto Flip on: the label reads "
        "→ Hard by Overdue Guard, and the panel says why.\n"
        "\n"
        "**Tips**\n"
        "- Move it to a corner of the card, show only the icon, or hide it in Grading "
        "→ Settings → Grading Status.\n",
        "**Đây là gì**\n"
        "- Một nhãn nhỏ trong thanh dưới cùng của Anki, ngay sau nút Edit, nêu tên các "
        "tính năng có thể đổi điểm của thẻ này.\n"
        "\n"
        "**Tác dụng trên thẻ của bạn**\n"
        "- Mặt câu hỏi: các bộ chấm đang hoạt động, ví dụ ⚖ Gõ · Quá hạn · Tự lật Good.\n"
        "- Mặt đáp án: điểm thẻ sắp nhận và ai quyết định, ví dụ → Hard do Overdue "
        "Guard.\n"
        "- Rê chuột lên nhãn để xem trạng thái và lý do của từng tính năng, cùng kết quả "
        "của thẻ trước; bấm vào để giữ chúng mở.\n"
        "- Tính năng đang tắt không được liệt kê; không bật tính năng nào thì không có "
        "nhãn.\n"
        "\n"
        "**Ví dụ**\n"
        "- Một thẻ trễ 12 ngày với interval 10 ngày, Auto Flip đang bật: nhãn ghi "
        "→ Hard do Overdue Guard, và bảng chi tiết nói vì sao.\n"
        "\n"
        "**Mẹo**\n"
        "- Chuyển nhãn sang một góc của thẻ, chỉ hiện biểu tượng, hoặc ẩn nhãn trong "
        "Chấm điểm → Cài đặt → Grading Status.\n",
    )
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
    # switch an earlier build stored.
    always_on = True
    switch_setting = "show_label"
    # A tab of Grading's settings window (ADR-041), beside Display Interval.
    settings_section = True
    config_model = GradingStatusSettings

    def __init__(self) -> None:
        self._ctx: Optional[PluginContext] = None
        self._settings = GradingStatusSettings()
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
        self._settings = cast(GradingStatusSettings, ctx.settings)
        if not self._settings.show_label:
            return  # hidden: nothing to draw, so nothing is hooked (on_disable is idempotent)
        self._names = {pid: cls.name for pid, cls in get_registered().items()}
        self._in_bar = normalize_position(self._settings.position) == BOTTOM_BAR
        if self._in_bar:
            ctx.bar.add_button(self.id, BarButton(order=_BAR_ORDER, panel=True))
        ctx.web.add_asset(self.id, WebAsset(css=_CSS))
        ctx.web.add_dynamic(
            self.id,
            on_question=lambda card: self._render(card, QUESTION),
            on_answer=lambda card: self._render(card, ANSWER),
        )
        ctx.ease.add_status_listener(self.id, self._refresh)

    def on_disable(self, ctx: PluginContext) -> None:
        ctx.web.remove(self.id)
        ctx.ease.remove_status_listener(self.id)
        ctx.bar.remove_button(self.id)
        anki_compat.reviewer_eval(_REMOVE_JS)
        self._ctx = None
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
        if self._ctx is None or card is None:
            return None
        try:
            report = self._report(self._ctx.ease, card, side)
            if report.is_empty():
                self._show_in_bar(None)
                return _CLEAR_JS
            self._show_in_bar(report.bar_look(compact=self._settings.compact))
            return render_js(
                report.payload(
                    position=self._settings.position, compact=self._settings.compact
                )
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
            return GradingReport(ANSWER, statuses, self._names, preview=preview)
        last = ease.last_decision
        return GradingReport(
            QUESTION,
            statuses,
            self._names,
            last=last,
            last_reason=self._last_reason(last),
        )

    def _last_reason(self, last: Optional[EaseDecision]) -> str:
        """The deciding grader's reason as drawn on the previous card's answer side."""
        step = last.decided_by if last is not None else None
        card_id, statuses = self._answered
        if last is None or step is None or last.card_id != card_id:
            return ""
        status = statuses.get(step.plugin_id)
        return status.reason if status is not None else ""
