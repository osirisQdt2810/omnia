"""Auto Flip feature: auto-advance question -> answer -> grade after a delay.

A faithful port of the "Automatically flip cards 2" add-on onto Omnia's seams. Each
reviewer side schedules a one-shot timer; the question side flips to the answer and the
answer side auto-grades Good (routed through the ease pipeline, so it cooperates with
typed_accuracy / overdue_guard). On top of the plain delay this feature adds:

* **Audio-aware arming** (``wait_for_audio``): the timer only arms once a card's audio has
  finished — it starts immediately only when a side plays no sounds, otherwise it arms when
  ``av_player`` drains.
* **HTML5 media awareness** (same flag): templates that play audio through their own JS on an
  HTML5 ``<audio>``/``<video>`` element (no ``[sound:...]`` AV tags) are invisible to
  ``av_player`` — a watcher injected via the web-injector seam reports ``media_busy`` /
  ``media_idle`` over ``pycmd``, and the countdown is held while any such media plays.
* **mpv ``--range=`` extension**: a side whose audio is an external "myview.mpv" clip carries
  the clip duration in its command; that duration is added to the wait so a clip never gets
  cut off.
* **Ctrl+J runtime toggle**: a checkable Tools-menu action suspends/resumes auto-flip without
  disabling the plugin (a runtime ``_active`` flag, distinct from plugin-enabled). It starts
  OFF every session — a fresh Anki launch never auto-flips until you press Ctrl+J.
* **Semi-auto mode** (``mode = "semi_auto"``): the question side is never flipped for you;
  once you flip it yourself, the answer side is graded after the usual answer delay.
* **Two-stage Enter cancel**: the first Enter while a timer is pending cancels it (the
  countdown ring turns "cancelled") without flipping/grading; a second Enter performs the
  real action.

The countdown overlay (``countdown.py``) and grading-through-the-ease-pipeline are Omnia
improvements kept over the reference's bottom-bar recolor / ``onEnterKey`` grade.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Optional

from omnia.core import anki_compat, i18n, services
from omnia.core.i18n import Text
from omnia.core.plugin import FeaturePlugin, FeatureTarget, PluginContext
from omnia.core.registry import register
from omnia.core.reviewer.ease_pipeline import GraderStatus
from omnia.core.reviewer.web_injector import WebAsset
from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings
from omnia.plugins.reviewing.auto_flip.countdown import (
    build_countdown_js,
    clear_countdown_js,
    mark_countdown_cancelled_js,
)
from omnia.plugins.reviewing.auto_flip.logic import (
    FlipState,
    describe_deck,
    effective_delays,
    parse_mpv_range_extra_seconds,
)
from omnia.plugins.reviewing.auto_flip.media_watch import build_media_watch_js

_EASE_GOOD = 3
_DECK_MENU_HOOK = "deck_browser_will_show_options_menu"
_TOOLS_ACTION_LABEL = "Omnia · Auto-Flip (Ctrl+J)"
_TOOLS_ACTION_SHORTCUT = "Ctrl+J"
# Listed before every ease transformer: the Good it presses is what they then rewrite.
_DESCRIBER_PRIORITY = 0

# Its line on the settings overview (``status_summary``).
_SUMMARY_TIMING = Text(
    "Question {q} s, answer {a} s", "Câu hỏi {q} giây, đáp án {a} giây"
)
_SUMMARY_SEMI = Text("You flip; answer {a} s", "Bạn tự lật; đáp án {a} giây")
_SUMMARY_WAITS = Text("waits for audio", "chờ audio phát xong")

#: Published while this plugin is enabled: an object with ``grades(card) -> bool``, for a
#: plugin that must know whether the card on screen will be graded by timer (word_mastery
#: tells card templates, so a template does not wait for a click that will never come),
#: ``flips_question(card) -> bool``, for one that must know whether a timer will turn THIS
#: question over (false in Semi-auto mode, where the learner flips it: word_mastery's answer
#: overlay asks the learner to mark a spoken answer only then), and ``hold_question(card_id)``,
#: for a plugin that draws a question on the card which the learner must answer before it may
#: be turned over (word_mastery's answer overlay). Calls are only ever added to it.
RUNTIME_SERVICE = "auto_flip.runtime"


class _Runtime:
    """What :data:`RUNTIME_SERVICE` hands out: three calls, not the plugin."""

    def __init__(
        self,
        grades: Callable[[Any], bool],
        hold: Callable[[int], None],
        flips_question: Callable[[Any], bool],
    ) -> None:
        self._grades = grades
        self._hold = hold
        self._flips_question = flips_question

    def grades(self, card: Any) -> bool:
        """Auto Flip is switched on (Ctrl+J) and will grade ``card``'s deck by timer."""
        return self._grades(card)

    def flips_question(self, card: Any) -> bool:
        """A timer will turn ``card``'s question over: on, its deck flips, and not Semi-auto."""
        return self._flips_question(card)

    def hold_question(self, card_id: int) -> None:
        """Never turn ``card_id``'s question over by timer: something on it awaits an answer.

        The hold lasts until that card is answered; its answer side is timed as usual.
        """
        self._hold(card_id)


@register("auto_flip")
class AutoFlipPlugin(FeaturePlugin):
    """Auto-advances the reviewer after configurable delays."""

    name = "Auto Flip"
    description = Text(
        "Auto-advance question -> answer -> grade after a configurable delay.",
        "Tự lật từ câu hỏi sang đáp án rồi chấm điểm, sau một khoảng chờ bạn đặt.",
    )
    group = "Reviewing"
    tooltip = Text(
        "**What it is**\n"
        "- Hands-free reviewing: the card is turned over and graded for you after a "
        "delay.\n"
        "\n"
        "**What it does on your cards**\n"
        "- Shows the question for its delay, flips to the answer, then grades Good "
        "after the answer's delay.\n"
        "- Waits for the card's audio to finish first, and shows a countdown ring "
        "in the corner.\n"
        "- Semi-auto mode: you flip the question yourself; only the answer is "
        "graded for you.\n"
        "\n"
        "**Example**\n"
        "- With 3 s / 3 s: the front's audio plays, 3 s later the back appears, its "
        "audio plays, and 3 s later the card is graded Good.\n"
        "\n"
        "**Tips**\n"
        "- Ctrl+J pauses or resumes it; it starts paused each time Anki opens.\n"
        "- Press Enter once to cancel the pending step, again to do it yourself.\n"
        "- Per-deck delays: deck gear menu → Omnia: Auto-Flip…",
        "**Đây là gì**\n"
        "- Ôn rảnh tay: thẻ được lật và chấm điểm giúp bạn sau một khoảng chờ.\n"
        "\n"
        "**Tác dụng trên thẻ của bạn**\n"
        "- Hiện câu hỏi trong khoảng chờ của nó, lật sang đáp án, rồi chấm Good sau "
        "khoảng chờ của đáp án.\n"
        "- Chờ âm thanh của thẻ phát xong trước, và hiện một vòng đếm ngược ở góc.\n"
        "- Chế độ Bán tự động: bạn tự lật câu hỏi; chỉ đáp án được chấm giúp bạn.\n"
        "\n"
        "**Ví dụ**\n"
        "- Với 3 s / 3 s: âm thanh mặt trước phát, 3 s sau mặt sau hiện ra, âm thanh "
        "của nó phát, và 3 s sau thẻ được chấm Good.\n"
        "\n"
        "**Mẹo**\n"
        "- Ctrl+J tạm dừng hoặc chạy tiếp; mỗi lần mở Anki nó bắt đầu ở trạng thái tạm "
        "dừng.\n"
        "- Nhấn Enter một lần để hủy bước đang chờ, nhấn lần nữa để tự làm.\n"
        "- Khoảng chờ riêng cho từng deck: menu bánh răng của deck → Omnia: Auto-Flip…",
    )
    usage = Text(
        "Turn it on, start reviewing and press Ctrl+J to start or pause the hands-free "
        "countdown.",
        "Bật tính năng, bắt đầu ôn rồi nhấn Ctrl+J để chạy hoặc tạm dừng việc tự lật "
        "thẻ.",
    )
    guide = "auto-flip"
    order = 10
    config_model = AutoFlipSettings

    def __init__(self) -> None:
        self._ctx: Optional[PluginContext] = None
        self._timer: Optional[Any] = None
        self._action: Optional[Callable[[], None]] = None
        self._delay: int = 0
        self._subs: list[tuple[str, Callable[..., Any]]] = []
        self._wait_for_audio = False
        self._show_timer = True
        # Runtime suspend/resume (Ctrl+J), independent of the plugin being enabled. Starts OFF
        # each session (set again in on_enable) so a fresh launch never auto-flips until Ctrl+J.
        self._active = False
        self._tools_action: Optional[Any] = None
        # Which side is currently armed/awaiting audio ("question" | "answer" | None).
        self._pending_side: Optional[str] = None
        # First Enter while a timer is pending cancels it; the second Enter acts for real.
        self._enter_cancelled = False
        # True while the reviewer webview reports HTML5 <audio>/<video> playing (template-JS
        # audio av_player can't see). Set/cleared by the media_busy/media_idle pycmd ops.
        self._media_busy = False
        # A card whose question must not be flipped by timer (``hold_question``), until it is
        # answered.
        self._held_question: Optional[int] = None

    def status_summary(
        self,
        values: Mapping[str, Any],
        *,
        describe_shortcut: Callable[[str], str] = str,
    ) -> str:
        """``"Question 3 s, answer 3 s · waits for audio"``: its timing, on the overview."""
        settings = AutoFlipSettings.parse_obj(values)
        answer = f"{settings.delay_answer_seconds:g}"
        if settings.flips_question:
            question = f"{settings.delay_question_seconds:g}"
            timing = _SUMMARY_TIMING.format(q=question, a=answer)
        else:
            timing = _SUMMARY_SEMI.format(a=answer)
        parts = [timing]
        if settings.wait_for_audio:
            parts.append(_SUMMARY_WAITS)
        return i18n.join(" · ", parts)

    def describe_target(self, repo: Any, target: FeatureTarget) -> str:
        """For the Assistant: this deck's per-deck row, or the global delays it gets."""
        if target.deck_id is None:
            return ""
        settings = AutoFlipSettings.parse_obj(repo.raw_section(self.id))
        return describe_deck(settings, target.deck_id)

    def on_enable(self, ctx: PluginContext) -> None:
        settings = ctx.settings
        self._ctx = ctx
        self._wait_for_audio = settings.wait_for_audio
        self._show_timer = settings.show_timer
        # Start every session SUSPENDED: even with the plugin enabled, auto-flip does nothing
        # until the user turns it on with Ctrl+J (the Tools-menu toggle). This is deliberate —
        # auto-advancing cards you didn't ask for is surprising, so a fresh Anki launch never
        # auto-flips; the runtime toggle opts in per session and is not persisted.
        self._active = False
        self._subscribe("reviewer_will_answer_card", self._on_will_answer)
        self._subscribe(_DECK_MENU_HOOK, self._on_deck_menu)
        self._subscribe("state_did_change", self._on_state_change)
        self._media_busy = False
        if self._wait_for_audio:
            # Arm off the audio hooks so a card with sound never flips before it finishes.
            self._subscribe(
                "reviewer_will_play_question_sounds", self._on_question_sounds
            )
            self._subscribe("reviewer_will_play_answer_sounds", self._on_answer_sounds)
            self._subscribe("av_player_did_end_playing", self._on_audio_end)
            # Also watch HTML5 <audio>/<video> the template plays itself (no [sound:] AV
            # tags -> invisible to av_player): inject the watcher on both sides and hold /
            # re-arm the countdown off its media_busy/media_idle pycmd reports.
            web = getattr(ctx, "web", None)
            if web is not None:
                watcher_js = build_media_watch_js()
                web.add_asset(
                    self.id, WebAsset(question_js=watcher_js, answer_js=watcher_js)
                )
                web.add_handler(self.id, "media_busy", self._on_media_busy)
                web.add_handler(self.id, "media_idle", self._on_media_idle)
        else:
            self._subscribe("reviewer_did_show_question", self._on_question)
            self._subscribe("reviewer_did_show_answer", self._on_answer)
        self._tools_action = anki_compat.add_tools_menu_action(
            _TOOLS_ACTION_LABEL,
            self._on_toggle,
            checkable=True,
            checked=self._active,
            shortcut=_TOOLS_ACTION_SHORTCUT,
        )
        anki_compat.wrap_reviewer_enter_key(self._on_enter_key)
        services.provide(
            RUNTIME_SERVICE,
            _Runtime(self._grades, self._hold_question, self._flips_card_question),
        )
        ctx.ease.add_describer(self.id, self._status, priority=_DESCRIBER_PRIORITY)

    def on_disable(self, ctx: PluginContext) -> None:
        services.revoke(RUNTIME_SERVICE)
        ctx.ease.remove_describer(self.id)
        self._cancel()
        web = getattr(ctx, "web", None)
        if web is not None:
            web.remove(self.id)  # drop the media watcher asset + pycmd handlers
        self._media_busy = False
        self._held_question = None
        anki_compat.restore_reviewer_enter_key()
        anki_compat.remove_tools_menu_action(self._tools_action)
        self._tools_action = None
        for hook_name, callback in self._subs:
            anki_compat.unsubscribe_hook(hook_name, callback)
        self._subs.clear()
        self._ctx = None

    # --- scheduling -----------------------------------------------------------------
    def _subscribe(self, hook_name: str, callback: Callable[..., Any]) -> None:
        anki_compat.subscribe_hook(hook_name, callback)
        self._subs.append((hook_name, callback))

    def _cancel(self) -> None:
        if self._timer is not None:
            self._timer.stop()
            self._timer = None
        self._action = None
        self._pending_side = None
        self._enter_cancelled = False
        # No-op when not reviewing; tears down any visible countdown ring.
        anki_compat.reviewer_eval(clear_countdown_js())

    def _schedule(self, ms: int, action: Callable[[], None]) -> None:
        self._cancel()
        self._action, self._delay = action, ms
        if ms <= 0:
            action()
        else:
            self._timer = anki_compat.run_after(ms, action)
            if self._show_timer:
                anki_compat.reviewer_eval(build_countdown_js(ms / 1000))

    # --- reviewer events (no-audio path: arm on show) -------------------------------
    def _on_question(self, card: Any) -> None:
        self._arm_question(card)

    def _on_answer(self, card: Any) -> None:
        self._arm_answer(card)

    # --- reviewer events (audio path: arm only once sounds are absent/finished) -----
    def _on_question_sounds(self, card: Any, sounds: Any) -> None:
        # A new side is presented — clear any Enter-cancel from the previous side so the
        # audio path's _on_audio_end isn't left permanently disabled (the sounds path never
        # goes through _cancel, which is the only other place this flag is reset).
        self._enter_cancelled = False
        # The previous side's HTML5 media died with its DOM (detached elements can't reach
        # our document-level listeners), so a new side always starts "not busy" — the
        # watcher re-reports busy if this side's template autoplays.
        self._media_busy = False
        self._pending_side = "question"
        # Arm now only when this side plays nothing; otherwise wait for av_player to drain.
        if not sounds:
            self._arm_question(card)

    def _on_answer_sounds(self, card: Any, sounds: Any) -> None:
        self._enter_cancelled = False
        self._media_busy = False
        self._pending_side = "answer"
        if not sounds:
            self._arm_answer(card)

    def _on_audio_end(self, *_args: Any) -> None:
        # Audio finished — arm the side we were waiting on (counts the delay from now).
        if not self._wait_for_audio or self._enter_cancelled:
            return
        if self._media_busy or anki_compat.audio_still_playing():
            return  # more clips queued / HTML5 media playing; arm only when all are done
        self._arm_pending_side()

    # --- HTML5 media watcher (pycmd ops from media_watch.js) -------------------------
    def _on_media_busy(self, _data: dict[str, Any], _context: Any) -> None:
        """Template-JS audio started: hold any pending countdown until it finishes.

        Deliberately NOT ``_cancel()``: ``_enter_cancelled`` must survive (an
        Enter-cancelled side stays cancelled), and the held side is recorded in
        ``_pending_side`` so ``media_idle`` knows what to re-arm — scheduling cleared it
        (``_schedule`` -> ``_cancel``), so it's restored from the shown side here.
        """
        self._media_busy = True
        self._hold_timer()

    def _hold_timer(self) -> None:
        """Stop the pending countdown but keep the side it was for (unlike ``_cancel``)."""
        if self._timer is not None:
            self._timer.stop()
            self._timer = None
            self._action = None
            anki_compat.reviewer_eval(clear_countdown_js())
            self._pending_side = anki_compat.reviewer_side() or self._pending_side

    def _hold_question(self, card_id: int) -> None:
        """``hold_question``: the question of ``card_id`` waits for the learner, not the timer.

        Called when the question is drawn, so the timer may already be armed for it (stopped
        here, through the same hold the media watcher uses) or not yet (``_arm_question`` sees
        the hold). An answer releases it.
        """
        self._held_question = int(card_id)
        if (
            self._is_held(anki_compat.current_card())
            and anki_compat.reviewer_side() == "question"
        ):
            self._hold_timer()

    def _is_held(self, card: Any) -> bool:
        return (
            self._held_question is not None
            and getattr(card, "id", None) == self._held_question
        )

    def _on_media_idle(self, _data: dict[str, Any], _context: Any) -> None:
        """Template-JS audio finished: arm the held side (counts the delay from now)."""
        self._media_busy = False
        if self._enter_cancelled or self._timer is not None:
            return
        if anki_compat.audio_still_playing():
            return  # av_player clips still queued; _on_audio_end arms when they drain
        self._arm_pending_side()

    def _arm_pending_side(self) -> None:
        """Arm the shown side if it's the one we were waiting on (audio just finished)."""
        card = anki_compat.current_card()
        if card is None:
            return
        side = anki_compat.reviewer_side()
        if side == "question" and self._pending_side == "question":
            self._arm_question(card)
        elif side == "answer" and self._pending_side == "answer":
            self._arm_answer(card)

    # --- arming helpers -------------------------------------------------------------
    def _arm_question(self, card: Any) -> None:
        if not self._active or not self._flips_question():
            # Semi-auto leaves the question to the user: their own flip arms the answer side.
            self._cancel()
            return
        enabled, q_delay, _a_delay = self._delays_for(card)
        if not enabled:
            self._cancel()
            return
        if self._media_busy:
            # Template-JS audio is playing; media_idle re-arms this side when it ends.
            self._pending_side = "question"
            return
        if self._is_held(card):
            # A question on the card awaits the learner (hold_question): no timer flips it.
            self._hold_timer()
            self._pending_side = "question"
            return
        extra_ms = self._mpv_extra_ms(card, "question")
        self._pending_side = "question"
        self._schedule(q_delay + extra_ms, self._flip)

    def _arm_answer(self, card: Any) -> None:
        if not self._active:
            self._cancel()
            return
        enabled, _q_delay, a_delay = self._delays_for(card)
        if not enabled:
            self._cancel()
            return
        if self._media_busy:
            self._pending_side = "answer"
            return
        extra_ms = self._mpv_extra_ms(card, "answer")
        self._pending_side = "answer"
        self._schedule(a_delay + extra_ms, self._grade)

    def _grades(self, card: Any) -> bool:
        """The runtime toggle is on and ``card``'s deck auto-flips."""
        return self._active and self._delays_for(card)[0]

    def _flips_card_question(self, card: Any) -> bool:
        """The question timer will run for ``card`` (the same gate as :meth:`_arm_question`)."""
        return self._grades(card) and self._flips_question()

    def _status(self, card: Any) -> GraderStatus:
        """Describer: will the timer grade ``card`` Good, and if not, why not."""
        deck_enabled, q_delay, a_delay = self._delays_for(card)
        state = FlipState(
            active=self._active,
            deck_enabled=deck_enabled,
            flips_question=self._flips_question(),
            question_ms=q_delay,
            answer_ms=a_delay,
            cancelled=self._enter_cancelled,
        )
        return state.status(self.id, self.name)

    def _announce_status(self) -> None:
        """Tell whoever shows the graders' status that Auto Flip's changed on screen."""
        if self._ctx is not None:
            self._ctx.ease.announce_status_change()

    def _flips_question(self) -> bool:
        settings = self._ctx.settings if self._ctx is not None else None
        return settings is not None and bool(settings.flips_question)

    def _delays_for(self, card: Any) -> tuple[bool, int, int]:
        """Resolve (enabled, q_delay_ms, a_delay_ms) for ``card``'s home deck."""
        settings = self._ctx.settings if self._ctx is not None else None
        if settings is None:
            return (False, 0, 0)
        # Filtered/cram cards: key the override off the original (home) deck, not the
        # temporary filtered deck — matching how Anki resolves per-deck config.
        deck_id = anki_compat.effective_deck_id(card)
        return effective_delays(settings, deck_id)

    def _mpv_extra_ms(self, card: Any, side: str) -> int:
        """Extra wait (ms) so an external mpv ``--range=`` clip isn't cut off."""
        text = anki_compat.card_side_av_text(card, side)
        return int(parse_mpv_range_extra_seconds(text) * 1000)

    def _on_will_answer(self, ease: Any, *_args: Any) -> Any:
        # A manual (or our own) answer fired — drop any pending timer and any question hold.
        # Filter hook: pass the ease through unchanged.
        self._cancel()
        self._held_question = None
        return ease

    def _on_state_change(self, new_state: Any, old_state: Any) -> None:
        # Leaving the reviewer (e.g. back to the deck list) — tear down any pending timer
        # and countdown ring so nothing fires against a card that's no longer shown.
        if old_state == "review" and new_state != "review":
            self._cancel()

    # --- Ctrl+J runtime toggle ------------------------------------------------------
    def _on_toggle(self, active: bool) -> None:
        self._active = active
        self._announce_status()
        if not active:
            self._cancel()
            return
        # Re-arm the current side immediately (the reference resumes the live card).
        card = anki_compat.current_card()
        if card is None:
            return
        side = anki_compat.reviewer_side()
        # Respect wait_for_audio: if a clip is still playing (av_player queue or template-JS
        # HTML5 media), don't arm now — record the side and let _on_audio_end /
        # _on_media_idle arm once everything drains (mirrors the sounds path).
        if self._wait_for_audio and (
            self._media_busy or anki_compat.audio_still_playing()
        ):
            self._pending_side = side
            return
        if side == "question":
            self._arm_question(card)
        elif side == "answer":
            self._arm_answer(card)

    # --- two-stage Enter cancel -----------------------------------------------------
    def _on_enter_key(self, _reviewer: Any, original: Callable[[], None]) -> None:
        # No pending timer (or feature suspended) -> behave exactly like Anki's Enter.
        if not self._active or self._timer is None:
            original()
            return
        if not self._enter_cancelled:
            # First Enter: cancel the pending auto-flip and mark the ring, but don't act.
            self._enter_cancelled = True
            self._timer.stop()
            self._timer = None
            self._action = None
            anki_compat.reviewer_eval(mark_countdown_cancelled_js())
            self._announce_status()
            return
        # Second Enter: perform Anki's real action.
        original()

    # --- deck-list gear menu --------------------------------------------------------
    def _on_deck_menu(self, menu: Any, deck_id: int) -> None:
        # Add the per-deck "Omnia: Auto-Flip…" action to the deck's options menu. The
        # deck_options module is imported lazily: it subclasses QDialog (needs aqt.qt), so
        # importing it at module top would break the headless import of this feature.
        from omnia.gui.auto_flip.deck_options import add_deck_menu_action

        if self._ctx is not None:
            add_deck_menu_action(menu, deck_id, self._ctx)

    # --- actions --------------------------------------------------------------------
    def _flip(self) -> None:
        if anki_compat.reviewer_side() == "question":
            anki_compat.reviewer_show_answer()

    def _grade(self) -> None:
        # Answering advances to the NEXT card, which synchronously fires
        # reviewer_did_show_question -> _arm_question and installs the next card's timer in
        # self._timer. Only tear down when our fired timer is still the current one (nothing
        # re-armed); otherwise an unconditional _cancel() would stop the just-armed next
        # timer and stall the auto-grade chain. Mirrors _flip's re-schedule reasoning.
        fired = self._timer
        if anki_compat.reviewer_side() == "answer":
            anki_compat.reviewer_answer_card(_EASE_GOOD)
        if self._timer is fired:
            self._cancel()
