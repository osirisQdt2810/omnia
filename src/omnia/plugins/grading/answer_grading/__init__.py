"""Answer Grading feature: grade typed cards from typing accuracy + an interactive stats panel.

On the answer side, injected JS measures Anki's typed-answer markup (``.typeGood`` /
``.typeBad`` / ``.typeMissed``), polling briefly for late-rendered markup, then ALWAYS reports
a result — including the empty / no-markup case, which forces Hard. Python maps the accuracy
ratio to an ease and stages it; when the card is answered, an ease transformer substitutes
that ease as a measured grade, which overdue_guard (a rule of thumb, later in the shared ease
pipeline) does not override.
Every outcome is also logged (good/bad/miss/empty) to a SQLite table in the collection, which
an interactive donut panel on the Statistics screen queries.

The grade lands LATE, and that is visible. The JS measures on the answer side and reports over
``pycmd``, which is after ``reviewer_did_show_answer`` — so display_interval has already drawn
its "interval: …" label for an ungraded Good by the time the ease is staged. Staging therefore
announces it on the ease pipeline's status bus (``announce_status_change``); whoever draws from
the pipeline (display_interval's label, the grading-status pill) listens there and redraws, and
with nobody listening nothing happens. Plugins never import each other.

Single-application note: the cooperative ease pipeline is the one place an answer's ease is
rewritten. Pressing any review button (Enter included — Anki maps it to a button) routes
through the wrapped ``_answerCard``, where the staged ease is substituted; ``auto_answer="no"``
stages nothing so the user's own press stands. This already reproduces the reference's
rated-answer Enter behaviour, so we intentionally do NOT add a separate Enter interceptor /
``answer_ease`` op: that would risk grading the card twice. See the audit notes in the plan.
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
from omnia.core.reviewer.ease_pipeline import (
    EasePipeline,
    GraderStatus,
    GradeSource,
    MeasuredEase,
)
from omnia.core.reviewer.web_injector import WebAsset
from omnia.core.system import anki_compat
from omnia.gui.grading.answer_grading.stats_injector import StatsInjector
from omnia.gui.shell.kit.assets import read_asset
from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings
from omnia.plugins.grading.answer_grading.scoring.comparison import (
    GradingBands,
    result_code,
)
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


@register("answer_grading")
class AnswerGradingPlugin(FeaturePlugin):
    """Auto-grades typed cards (again/hard/good/easy) and shows an interactive stats panel."""

    name = "Answer Grading"
    # Typing Accuracy until ADR-094: its section, note types and switch are moved on start.
    former_ids = ("typed_accuracy",)
    description = Text(
        "Grade typed cards again/hard/good/easy from how accurately you typed, "
        "and show an interactive accuracy panel on the Statistics screen.",
        "Chấm thẻ gõ đáp án là Again/Hard/Good/Easy theo độ chính xác khi gõ, và thêm "
        "một bảng độ chính xác tương tác vào màn hình Statistics.",
    )
    group = "Grading"
    tooltip = Text(
        "**What it is**\n"
        "- Grades a typing card for you from how accurately you typed the answer.\n"
        "\n"
        "**What it does on your cards**\n"
        "- Scores the characters Anki's comparison marks right, wrong and missing, "
        "and turns the score into a grade.\n"
        "- By default under 70% is Hard and 70% or more is Good; the Again and Easy "
        "bands are off until you set them.\n"
        "- Adds an accuracy panel to Anki's Statistics screen.\n"
        "\n"
        "**Example**\n"
        "- The answer is “necessary” and you type “neccesary”: about 80% right, so "
        "the card is graded Good whichever button you press.\n"
        "\n"
        "**Tips**\n"
        "- Overdue Guard leaves a typed grade alone, so the two can be on together.\n"
        "- On its page, click a band to switch it to “No”: your own press then "
        "stands.",
        "**Đây là gì**\n"
        "- Tự chấm thẻ gõ đáp án dựa trên độ chính xác bạn gõ.\n"
        "\n"
        "**Tác dụng trên thẻ của bạn**\n"
        "- Đếm các ký tự mà phần so sánh của Anki đánh dấu đúng, sai và thiếu, rồi đổi "
        "điểm đó thành mức chấm.\n"
        "- Mặc định dưới 70% là Hard, từ 70% trở lên là Good; dải Again và Easy tắt cho "
        "tới khi bạn đặt.\n"
        "- Thêm bảng độ chính xác vào màn hình Statistics của Anki.\n"
        "\n"
        "**Ví dụ**\n"
        "- Đáp án là “necessary” và bạn gõ “neccesary”: đúng khoảng 80%, nên thẻ được "
        "chấm Good dù bạn nhấn nút nào.\n"
        "\n"
        "**Mẹo**\n"
        "- Overdue Guard không đụng tới điểm đo từ phần gõ, nên có thể bật cả hai cùng "
        "lúc.\n"
        "- Trên trang của nó, bấm vào một dải để chuyển nó sang “Không”: khi đó nút bạn "
        "nhấn được giữ nguyên.",
    )
    usage = Text(
        "Turn it on and type the answer on a card with a typing box; the grade then "
        "follows how accurately you typed.",
        "Bật tính năng rồi gõ đáp án trên thẻ có ô gõ; điểm sẽ theo mức bạn gõ chính "
        "xác tới đâu.",
    )
    guide = "answer-grading"
    order = 20
    config_model = AnswerGradingSettings

    def __init__(self) -> None:
        self._pending: dict[int, int] = {}
        # The accuracy measured per card, kept beside the staged ease so the grade can be
        # explained ("82% typed correctly"); cleared with it.
        self._ratios: dict[Optional[int], float] = {}
        self._ease: Optional[EasePipeline] = None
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
        return i18n.join(" · ", parts)

    def describe_target(self, repo: Any, target: FeatureTarget) -> str:
        """For the Assistant: which of a note type's templates it grades (the typing ones)."""
        if not target.note_type:
            return ""
        if not target.typing_templates:
            return (
                "no card template of this note type asks to type the answer ({{type:}}), "
                "so it grades none of its cards"
            )
        names = ", ".join(
            json.dumps(n, ensure_ascii=False) for n in target.typing_templates
        )
        return f"grades the cards of the templates that ask to type the answer: {names}"

    def on_enable(self, ctx: PluginContext) -> None:
        settings = ctx.settings
        self._per_type = NoteTypeSettings.of(ctx, AnswerGradingSettings)
        # Only build the stats-panel injector when the user wants the donut; leaving it None
        # (and skipping the style hook below) means the panel is never injected.
        self._injector = StatsInjector(_WEB_DIR) if settings.show_stats else None

        ctx.web.add_asset(self.id, WebAsset(answer_js=_ANSWER_JS))
        ctx.web.add_handler(self.id, "rated", self._on_rated)
        ctx.web.add_handler(self.id, "query", self._on_query)
        ctx.web.add_handler(self.id, "get_current_did", self._on_get_current_did)
        ctx.web.add_handler(
            self.id, "get_session_open_ms", self._on_get_session_open_ms
        )
        ctx.web.add_handler(self.id, "dbg", self._on_dbg)
        ctx.ease.add_transformer(
            self.id,
            self._transform,
            _PRIORITY,
            measures=frozenset({GradeSource.TYPED}),
            describer=self._status,
        )
        self._ease = ctx.ease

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
        self._ease = None
        anki_compat.unsubscribe_hook("reviewer_did_show_question", self._on_question)
        anki_compat.unsubscribe_hook("reviewer_will_end", self._on_review_end)
        anki_compat.unsubscribe_hook("state_did_change", self._on_state_change)
        anki_compat.unsubscribe_hook(
            "webview_did_inject_style_into_page", self._on_inject_style
        )
        self._pending.clear()
        self._ratios.clear()
        self._sessions.clear()
        self._injector = None
        self._per_type = None

    # --- ease pipeline --------------------------------------------------------------
    def _transform(self, card: Any, _ease: int, *, apply: bool = True) -> Optional[int]:
        # The real grade CONSUMES the staged ease (pop), so it is applied exactly once (a
        # second answer path finds nothing staged; the pipeline is the only apply point). A
        # non-destructive preview (apply=False, e.g. display_interval's label) only PEEKS, so
        # it can never silently eat the typing grade before the card is actually answered.
        # The staged ease is a measurement of this answer's recall, so it is returned as one,
        # with the accuracy it was read off: a rule of thumb later in the pipeline
        # (overdue_guard) weighs that score against its own trust mark.
        cid = getattr(card, "id", None)
        ease = self._pending.pop(cid, None) if apply else self._pending.get(cid)
        # Its explanation goes with it: a card shown again at once (Again) is unmeasured.
        ratio = self._ratios.pop(cid, None) if apply else self._ratios.get(cid)
        if ease is None:
            return None
        return MeasuredEase(ease, 0.0 if ratio is None else ratio, GradeSource.TYPED)

    def _status(self, card: Any) -> GraderStatus:
        """Describer: applies to cards with a typing box; says the band result once measured."""
        return self._bands_for(card).status(
            self.id,
            self.name,
            has_typing_box=anki_compat.card_has_typing_box(card),
            ratio=self._ratios.get(getattr(card, "id", None)),
        )

    def _bands_for(self, card: Any) -> GradingBands:
        """The bands ``card``'s note type grades by (its own, or the feature's)."""
        if self._per_type is None:
            return GradingBands()
        return self._per_type.derived(card, GradingBands.from_settings)

    # --- pycmd handlers (data, context) -> result ----------------------------------
    def _on_rated(self, data: dict[str, Any], _context: Any) -> dict[str, Any]:
        """Stage the decided ease for the current card and log the 4-way result."""
        cid = self._current_cid()
        if cid is None:
            # Not shown: the answer script ignores the reply.
            return {"ok": False, "error": "no current card"}  # i18n: keep

        ratio = float(data.get("ratio", 0.0))
        card = anki_compat.current_card()
        if self._ease is not None:
            # An answer given with help (a hint shown) loses the help it was given (ADR-094):
            # the lowered score is the one graded, explained and carried by the measured ease.
            ratio *= 1.0 - self._ease.penalty(card)
        ease = self._bands_for(card).ease_for(ratio)
        self._ratios[cid] = ratio
        if ease is not None:
            self._pending[cid] = ease
        else:
            # That band is switched to "no": stage nothing so the user's own press stands.
            self._pending.pop(cid, None)

        # The label in the grading bar was drawn at show-answer, BEFORE this measurement
        # existed, so it is showing the interval for an ungraded Good. Announce the staged
        # ease so it is drawn again; without this a mistyped answer read "1mo" next to a
        # button about to grade the card Hard. The grading-status pill redraws the same way.
        self._announce()

        result = result_code(
            bool(data.get("hasGood")),
            bool(data.get("hasBad")),
            bool(data.get("hasMiss")),
        )
        self._insert_log(cid, result)
        return {"ok": True}

    def _on_query(self, data: dict[str, Any], _context: Any) -> dict[str, Any]:
        """Aggregate stats for a deck/time-window (drives the panel donut)."""
        store = self._log_store()
        if store is None:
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
        return {
            "ok": True,
            "data": store.query_stats(did, include_subdecks, start_ms, end_ms),
        }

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
    def _on_question(self, card: Any) -> None:
        self._pending.pop(getattr(card, "id", None), None)
        # Only the card on screen has anything to explain; nothing else pops these. The
        # question may already have been described from them (the web injector draws before
        # this hook runs), so a cleared measurement is announced.
        if self._ratios:
            self._ratios.clear()
            self._announce()

    def _on_review_end(self) -> None:
        """Leaving the reviewer: nothing staged or measured belongs to the next session."""
        self._pending.clear()
        self._ratios.clear()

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
