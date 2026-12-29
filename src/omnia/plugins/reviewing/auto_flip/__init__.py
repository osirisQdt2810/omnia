"""Auto Flip feature: auto-advance question -> answer -> grade after a delay.

A faithful port of the "Automatically flip cards 2" add-on onto Omnia's seams. Each
reviewer side schedules a one-shot timer; the question side flips to the answer and the
answer side auto-grades Good (routed through the ease pipeline, so it cooperates with
answer_grading / overdue_guard). On top of the plain delay this feature adds:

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
* **Two semi-auto modes**: "Semi-auto: move on only" (``mode = "semi_auto"``) never flips the
  question for you; once you flip it yourself, the answer side moves on after the usual answer
  delay. "Semi-auto: flip only" (``"semi_auto_flip"``) flips the question on its timer and
  leaves the answer to you (a key, or Voice Answer moving on by voice).
* **Nothing moves while something is read over the card** (``ctx.reading``): both sides wait
  while a panel is open over the card, and the side on screen is timed from the start again once it
  is closed.
* **A card asked in steps** (``core.reviewer.side.CardSteps``) is timed step by step: the
  question's delay turns the step to its answer, the answer's delay turns it to the next one,
  with the same settings, waits and toggle.
* **Two-stage Enter cancel**: the first Enter while a timer is pending cancels it (the
  countdown ring turns "cancelled") without flipping/grading; a second Enter performs the
  real action.

The countdown overlay (``reviewer/countdown.py``) and grading-through-the-ease-pipeline are Omnia
improvements kept over the reference's bottom-bar recolor / ``onEnterKey`` grade.

Also in this package:

- ``config``: Auto-flip settings model (the plugin's own Pydantic v1 config).
- ``timing``: when a side flips or grades, and its delays (pure, no Anki imports).
- ``reviewer``: the pending step's timer (:class:`FlipTimer`) and countdown, the audio wait
  (:class:`AudioWait`, with the HTML5 media watcher), the reviewer controls
  (:class:`FlipControls`) the plugin wires, and what it offers other plugins while it runs
  (:class:`AutoFlipRuntime`, ADR-019).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Optional

from omnia.core.components import services
from omnia.core.components.config.note_types import (
    CardSwitch,
    NoteTypeOverrides,
    NoteTypeSettings,
)
from omnia.core.language import i18n
from omnia.core.language.i18n import Text
from omnia.core.plugin import FeaturePlugin, FeatureTarget, PluginContext
from omnia.core.registry import register
from omnia.core.reviewer.ease_pipeline import GraderStatus
from omnia.core.reviewer.reading_pause import ReadingPause
from omnia.core.reviewer.side import ANSWER, QUESTION, CardSteps
from omnia.core.reviewer.web_injector import WebAsset
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings
from omnia.plugins.reviewing.auto_flip.reviewer.audio_wait import (
    AudioWait,
    build_media_watch_js,
)
from omnia.plugins.reviewing.auto_flip.reviewer.controls import (
    DECK_MENU_HOOK,
    FlipControls,
)
from omnia.plugins.reviewing.auto_flip.reviewer.runtime import (
    RUNTIME_SERVICE,
    AutoFlipRuntime,
)
from omnia.plugins.reviewing.auto_flip.reviewer.timer import FlipTimer
from omnia.plugins.reviewing.auto_flip.timing.delays import (
    FlipState,
    describe_deck,
    effective_delays,
    parse_mpv_range_extra_seconds,
)

_EASE_GOOD = 3

# Its line on the settings overview (``status_summary``).
_SUMMARY_TIMING = Text(
    "Question {q} s, answer {a} s", "Câu hỏi {q} giây, đáp án {a} giây"
)
_SUMMARY_SEMI = Text("You flip; answer {a} s", "Bạn tự lật; đáp án {a} giây")
_SUMMARY_FLIP_ONLY = Text(
    "Question {q} s; you move on", "Câu hỏi {q} giây; bạn tự qua thẻ"
)
_SUMMARY_WAITS = Text("waits for audio", "chờ audio phát xong")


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
        "- Semi-auto: move on only: you flip the question yourself; the card moves on "
        "by itself. Semi-auto: flip only: the question flips by itself; you move on.\n"
        "- Moving on records Good, or the grade Voice Answer or Answer Grading "
        "measured.\n"
        "\n"
        "**Example**\n"
        "- With 3 s / 3 s: the front's audio plays, 3 s later the back appears, its "
        "audio plays, and 3 s later the card is graded Good.\n"
        "\n"
        "**Tips**\n"
        "- Ctrl+J pauses or resumes it; it starts paused each time Anki opens.\n"
        "- Press Enter once to cancel the pending step, again to do it yourself.\n"
        "- Per-deck delays: deck gear menu → Omnia: Auto-Flip…\n"
        "\n"
        "An improved version of the Automatically flip cards 2 add-on.",
        "**Đây là gì**\n"
        "- Ôn rảnh tay: thẻ được lật và chấm điểm giúp bạn sau một khoảng chờ.\n"
        "\n"
        "**Tác dụng trên thẻ của bạn**\n"
        "- Hiện câu hỏi trong khoảng chờ của nó, lật sang đáp án, rồi chấm Good sau "
        "khoảng chờ của đáp án.\n"
        "- Chờ âm thanh của thẻ phát xong trước, và hiện một vòng đếm ngược ở góc.\n"
        "- Bán tự động: chỉ tự qua thẻ: bạn tự lật câu hỏi; thẻ tự qua. Bán tự động: chỉ "
        "tự lật: câu hỏi tự lật; bạn tự qua thẻ.\n"
        "- Qua thẻ ghi Good, hoặc mức điểm Voice Answer hay Answer Grading đã đo.\n"
        "\n"
        "**Ví dụ**\n"
        "- Với 3 s / 3 s: âm thanh mặt trước phát, 3 s sau mặt sau hiện ra, âm thanh "
        "của nó phát, và 3 s sau thẻ được chấm Good.\n"
        "\n"
        "**Mẹo**\n"
        "- Ctrl+J tạm dừng hoặc chạy tiếp; mỗi lần mở Anki nó bắt đầu ở trạng thái tạm "
        "dừng.\n"
        "- Nhấn Enter một lần để hủy bước đang chờ, nhấn lần nữa để tự làm.\n"
        "- Khoảng chờ riêng cho từng deck: menu bánh răng của deck → Omnia: Auto-Flip…\n"
        "\n"
        "Bản cải tiến của add-on Automatically flip cards 2.",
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
        # The settings per note type or card (ADR-090, ADR-098): each card's mode and delays are
        # its own scope's, else its note type's.
        self._per_type: Optional[NoteTypeSettings[AutoFlipSettings]] = None
        self._subs: list[tuple[str, Callable[..., Any]]] = []
        # Runtime suspend/resume (Ctrl+J), independent of the plugin being enabled. Starts OFF
        # each session (set again in on_enable) so a fresh launch never auto-flips until Ctrl+J.
        self._active = False
        # The pending flip/grade, the audio wait that arms it, and the learner's controls.
        self._timer = FlipTimer(side=self._side)
        self._audio = AudioWait(
            self._timer,
            {"question": self._arm_question, "answer": self._arm_answer},
            self._side,
            waits=self._waits,
        )
        self._controls = FlipControls(
            self._timer,
            is_active=lambda: self._active,
            announce=self._announce_status,
            context=lambda: self._ctx,
            passes=lambda: CardSteps.of(anki_compat.current_card()) is not None,
        )
        # A card whose question must not be flipped by timer (``hold_question``), until it is
        # answered; and one whose answer must not be graded by timer (``hold_answer``), until
        # it is released or answered.
        self._held_question: Optional[int] = None
        self._held_answer: Optional[int] = None
        # The card its learner grades (``leave_grade``), until it is answered.
        self._left_grade: Optional[int] = None
        # What is being read over a card (``ctx.reading``), and what ends following it.
        self._reading = ReadingPause()
        self._unfollow_reading: Callable[[], None] = lambda: None

    def status_summary(
        self,
        values: Mapping[str, Any],
        *,
        describe_shortcut: Callable[[str], str] = str,
    ) -> str:
        """``"Question 3 s, answer 3 s · waits for audio"``: its timing, on the overview."""
        settings = AutoFlipSettings.parse_obj(values)
        answer = f"{settings.delay_answer_seconds:g}"
        question = f"{settings.delay_question_seconds:g}"
        if not settings.flips_question:
            timing = _SUMMARY_SEMI.format(a=answer)
        elif not settings.grades_answer:
            timing = _SUMMARY_FLIP_ONLY.format(q=question)
        else:
            timing = _SUMMARY_TIMING.format(q=question, a=answer)
        parts = [timing]
        if settings.wait_for_audio:
            parts.append(_SUMMARY_WAITS)
        return i18n.join(" · ", parts)

    def describe_target(self, repo: Any, target: FeatureTarget) -> str:
        """For the Assistant: this deck's per-deck row, or the global delays it gets, and the
        deck's note types and cards whose own mode differs from the feature's."""
        if target.deck_id is None:
            return ""
        section = repo.raw_section(self.id)
        settings = AutoFlipSettings.parse_obj(section)
        own = tuple(
            f"{entry.name or entry.note_type_id}"
            + (f" › {entry.card}" if entry.card else "")
            for entry in NoteTypeOverrides.of_section(section).entries()
            if entry.name in target.deck_note_types
            and entry.values.get("mode", settings.mode) != settings.mode
        )
        return describe_deck(settings, target.deck_id, own)

    def on_enable(self, ctx: PluginContext) -> None:
        self._ctx = ctx
        self._per_type = NoteTypeSettings.of(ctx, AutoFlipSettings)
        every = self._per_type.every()
        # Start every session SUSPENDED: even with the plugin enabled, auto-flip does nothing
        # until the user turns it on with Ctrl+J (the Tools-menu toggle). This is deliberate —
        # auto-advancing cards you didn't ask for is surprising, so a fresh Anki launch never
        # auto-flips; the runtime toggle opts in per session and is not persisted.
        self._active = False
        self._subscribe("reviewer_will_answer_card", self._on_will_answer)
        self._subscribe(DECK_MENU_HOOK, self._controls.on_deck_menu)
        self._subscribe("state_did_change", self._on_state_change)
        self._audio.media_busy = False
        if any(each.wait_for_audio for each in every):
            # Arm off the audio hooks so a card with sound never flips before it finishes.
            self._subscribe(
                "reviewer_will_play_question_sounds", self._audio.on_question_sounds
            )
            self._subscribe(
                "reviewer_will_play_answer_sounds", self._audio.on_answer_sounds
            )
            # The FINAL list for the side (TODO 45): fired after every plugin's
            # reviewer_will_play_*_sounds handler, so a side that another plugin (e.g. Voice
            # Answer's verdict) prepended clips to is correctly seen as "plays something" no
            # matter the hook-subscription order.
            self._subscribe("av_player_will_play_tags", self._audio.on_will_play_tags)
            # Tracks a clip actually playing (TODO 44): av_player's own queue is already empty
            # while the last clip of a side plays, so on_media_idle needs this to not arm early.
            self._subscribe("av_player_will_play", self._audio.on_clip_started)
            self._subscribe("av_player_did_end_playing", self._audio.on_audio_end)
            # Also watch HTML5 <audio>/<video> the template plays itself (no [sound:] AV
            # tags -> invisible to av_player): inject the watcher on both sides and hold /
            # re-arm the countdown off its media_busy/media_idle pycmd reports.
            web = getattr(ctx, "web", None)
            if web is not None:
                watcher_js = build_media_watch_js()
                web.add_asset(
                    self.id, WebAsset(question_js=watcher_js, answer_js=watcher_js)
                )
                web.add_handler(self.id, "media_busy", self._audio.on_media_busy)
                web.add_handler(self.id, "media_idle", self._audio.on_media_idle)
        if not all(each.wait_for_audio for each in every):
            # A card whose settings do not wait is timed as soon as its side shows.
            self._subscribe("reviewer_did_show_question", self._on_question)
            self._subscribe("reviewer_did_show_answer", self._on_answer)
        self._controls.install(self._on_toggle, active=self._active)
        self._reading = ctx.reading
        self._unfollow_reading = ctx.reading.subscribe(self._on_reading)
        services.provide(
            RUNTIME_SERVICE,
            AutoFlipRuntime(
                self._grades,
                self._hold_question,
                self._flips_card_question,
                self._hold_answer,
                self._release_answer,
                self._leave_grade,
            ),
        )
        CardSteps.follow(self.id, self._on_step)
        CardSwitch(
            self.id,
            self._per_type,
            getattr(ctx, "config", None),
            is_on=self._times,
            on_set=self._on_card_switch,
        ).publish()
        # Listed first (a presser's default place): the Good it presses is what is then graded.
        ctx.ease.add_describer(self.id, self._status)

    def on_disable(self, ctx: PluginContext) -> None:
        services.revoke(RUNTIME_SERVICE)
        CardSteps.unfollow(self.id)
        CardSwitch.withdraw(self.id)
        self._unfollow_reading()
        ctx.ease.remove_describer(self.id)
        self._timer.cancel()
        web = getattr(ctx, "web", None)
        if web is not None:
            web.remove(self.id)  # drop the media watcher asset + pycmd handlers
        self._audio.media_busy = False
        self._held_question = self._held_answer = self._left_grade = None
        self._controls.remove()
        for hook_name, callback in self._subs:
            anki_compat.unsubscribe_hook(hook_name, callback)
        self._subs.clear()
        self._ctx = None
        self._per_type = None

    # --- scheduling -----------------------------------------------------------------
    def _subscribe(self, hook_name: str, callback: Callable[..., Any]) -> None:
        anki_compat.subscribe_hook(hook_name, callback)
        self._subs.append((hook_name, callback))

    # --- reviewer events (no-audio path: arm on show) -------------------------------
    def _on_question(self, card: Any) -> None:
        if not self._waits(card):
            self._arm_question(card)

    def _on_answer(self, card: Any) -> None:
        if not self._waits(card):
            self._arm_answer(card)

    def _waits(self, card: Any) -> bool:
        """Whether ``card`` is timed once its audio has ended ("Wait for the card's audio")."""
        per_type = self._per_type
        return per_type is not None and per_type.for_card(card).wait_for_audio is True

    def _hold_question(self, card_id: int) -> None:
        """``hold_question``: the question of ``card_id`` waits for the learner, not the timer.

        Called when the question is drawn, so the timer may already be armed for it (stopped
        here, through the same hold the media watcher uses) or not yet (``_arm_question`` sees
        the hold). An answer releases it.
        """
        self._held_question = int(card_id)
        if self._is_held(anki_compat.current_card()) and self._side() == "question":
            self._timer.hold()

    def _is_held(self, card: Any) -> bool:
        """``card``'s question waits for the learner. A card asked in steps never does: each step
        turns with whatever is done first, the timer or the learner."""
        return (
            self._held_question is not None
            and getattr(card, "id", None) == self._held_question
            and CardSteps.of(card) is None
        )

    def _hold_answer(self, card_id: int) -> None:
        """``hold_answer``: ``card_id``'s answer waits for the learner, not the timer.

        As :meth:`_hold_question`, for the answer side: an armed countdown stops through the
        timer's hold (which keeps the side), and ``_arm_answer`` sees the hold.
        """
        self._held_answer = int(card_id)
        if self._answer_held(anki_compat.current_card()) and self._side() == "answer":
            self._timer.hold()

    def _leave_grade(self, card_id: int) -> None:
        """``leave_grade``: ``card_id``'s learner grades it. Its question or step is timed on."""
        if self._left_grade == int(card_id):
            return
        self._left_grade = int(card_id)
        card = anki_compat.current_card()
        back = self._side() == ANSWER and CardSteps.of(card) is None
        if back and self._left_to_learner(card):
            self._timer.cancel()
        self._announce_status()

    def _left_to_learner(self, card: Any) -> bool:
        """Whether ``card`` is one its learner grades (``leave_grade``)."""
        left = self._left_grade
        return left is not None and getattr(card, "id", None) == left

    def _release_answer(self, card_id: int) -> None:
        """``release_answer``: the answer is timed again, its whole delay from now.

        Through the same arming as a shown answer: still-playing audio arms it once it ends.
        """
        if self._held_answer != int(card_id):
            return
        self._held_answer = None
        card = anki_compat.current_card()
        if getattr(card, "id", None) != int(card_id):
            return
        if self._side() != "answer" or self._timer.enter_cancelled:
            return
        self._arm_side_on_screen(card)

    def _on_reading(self, _held: bool) -> None:
        """Something was opened to read over the card, or closed: the side on screen stops, or
        is timed again, its whole delay from now (unless Enter had cancelled it; another hold
        on it still stands)."""
        card = anki_compat.current_card()
        if self._read_over(card):
            self._timer.hold()
        elif card is not None and not (
            self._timer.enter_cancelled or self._timer.armed
        ):
            self._arm_side_on_screen(card)

    def _read_over(self, card: Any) -> bool:
        return self._reading.held(getattr(card, "id", None))

    def _answer_held(self, card: Any) -> bool:
        return (
            self._held_answer is not None
            and getattr(card, "id", None) == self._held_answer
        )

    # --- a card asked in steps ------------------------------------------------------
    @staticmethod
    def _side() -> Optional[str]:
        """The side on screen: the step's, on a card asked in steps, else the reviewer's."""
        steps = CardSteps.of(anki_compat.current_card())
        return steps.side if steps is not None else anki_compat.reviewer_side()

    def _on_step(self, card: Any) -> None:
        """The step on screen changed: time its side as a card's just shown, or nothing."""
        self._timer.cancel()
        side = self._side()
        if side is not None:
            self._timer.new_side(side)
            self._arm_side_on_screen(card)

    @staticmethod
    def _turns_step(side: str) -> bool:
        """Turn the step on screen, whose ``side``'s time is up; False on an ordinary card."""
        steps = CardSteps.of(anki_compat.current_card())
        if steps is None:
            return False
        if steps.side == side:
            steps.go_on()
        return True

    # --- arming helpers -------------------------------------------------------------
    def _show_ring_on(self, card: Any) -> None:
        """Draw the countdown on ``card`` or not, as its settings say ("Show the countdown ring")."""
        if self._per_type is not None:
            self._timer.show_ring = self._per_type.for_card(card).show_timer

    def _arm_question(self, card: Any) -> None:
        self._show_ring_on(card)
        steps = CardSteps.of(card)
        if steps is not None and steps.side != QUESTION:
            self._timer.cancel()  # shown, and no step asked yet
            return
        if not self._active or not self._flips_question(card):
            # Semi-auto leaves the question to the user: their own flip arms the answer side.
            self._timer.cancel()
            return
        enabled, q_delay, _a_delay = self._delays_for(card)
        if not enabled:
            self._timer.cancel()
            return
        if self._audio.media_busy:
            # Template-JS audio is playing; media_idle re-arms this side when it ends.
            self._timer.pending_side = "question"
            return
        if self._is_held(card) or self._read_over(card):
            # A question on the card awaits the learner (hold_question), or something is read
            # over it: no timer flips it.
            self._timer.hold()
            self._timer.pending_side = "question"
            return
        extra_ms = self._mpv_extra_ms(card, "question") if steps is None else 0
        self._timer.pending_side = "question"
        self._timer.schedule(
            q_delay + extra_ms, self._flip, steps.counting if steps else None
        )

    def _arm_answer(self, card: Any) -> None:
        self._show_ring_on(card)
        if (
            not self._active
            or not self._grades_answer(card)
            # A step's answer is no back of the card: it is timed on to the next step.
            or (self._left_to_learner(card) and CardSteps.of(card) is None)
        ):
            # Semi-auto flip leaves the answer to the learner: a key, or moving on by voice.
            self._timer.cancel()
            return
        enabled, _q_delay, a_delay = self._delays_for(card)
        if not enabled:
            self._timer.cancel()
            return
        if self._audio.media_busy:
            self._timer.pending_side = "answer"
            return
        if self._answer_held(card) or self._read_over(card):
            # Something on the answer is being read (hold_answer): no timer grades it.
            self._timer.hold()
            self._timer.pending_side = "answer"
            return
        steps = CardSteps.of(card)
        extra_ms = self._mpv_extra_ms(card, "answer") if steps is None else 0
        self._timer.pending_side = "answer"
        self._timer.schedule(
            a_delay + extra_ms, self._grade, steps.counting if steps else None
        )

    def _times(self, card: Any) -> bool:
        """The runtime toggle is on and ``card``'s deck auto-flips."""
        return self._active and self._delays_for(card)[0]

    def _grades(self, card: Any) -> bool:
        """The answer timer will run for ``card`` (the same gate as :meth:`_arm_answer`)."""
        return (
            self._times(card)
            and self._grades_answer(card)
            and not self._left_to_learner(card)
        )

    def _flips_card_question(self, card: Any) -> bool:
        """The question timer will run for ``card`` (the same gate as :meth:`_arm_question`)."""
        return self._times(card) and self._flips_question(card)

    def _status(self, card: Any) -> GraderStatus:
        """Describer: will the timer grade ``card`` Good, and if not, why not."""
        if self._per_type is not None and not self._per_type.enabled_on(card):
            return GraderStatus.off_here(
                self.id, self.name, i18n.t("Auto-flip", "Tự lật")
            )
        deck_enabled, q_delay, a_delay = self._delays_for(card)
        state = FlipState(
            active=self._active,
            deck_enabled=deck_enabled,
            flips_question=self._flips_question(card),
            grades_answer=self._grades_answer(card),
            question_ms=q_delay,
            answer_ms=a_delay,
            cancelled=self._timer.enter_cancelled,
            left_to_learner=self._left_to_learner(card),
        )
        return state.status(self.id, self.name)

    def _announce_status(self) -> None:
        """Tell whoever shows the graders' status that Auto Flip's changed on screen."""
        if self._ctx is not None:
            self._ctx.ease.announce_status_change()

    def _flips_question(self, card: Any) -> bool:
        """Whether ``card`` (its own scope, else its note type) has its question flipped."""
        per_type = self._per_type
        return per_type is not None and bool(per_type.for_card(card).flips_question)

    def _grades_answer(self, card: Any) -> bool:
        """Whether ``card`` (its own scope, else its note type) moves on from its answer."""
        per_type = self._per_type
        return per_type is not None and bool(per_type.for_card(card).grades_answer)

    def _delays_for(self, card: Any) -> tuple[bool, int, int]:
        """Resolve (enabled, q_delay_ms, a_delay_ms) for ``card``'s home deck.

        A deck's own row wins over the card's own delays, which win over its note type's,
        which win over the feature's (ADR-090, ADR-098); a row that defers to the global delays
        reads the card's or note type's. A card whose scope is switched off never flips.
        """
        if self._per_type is None or not self._per_type.enabled_on(card):
            return (False, 0, 0)
        # Filtered/cram cards: key the override off the original (home) deck, not the
        # temporary filtered deck — matching how Anki resolves per-deck config.
        deck_id = anki_compat.effective_deck_id(card)
        return effective_delays(self._per_type.for_card(card), deck_id)

    def _mpv_extra_ms(self, card: Any, side: str) -> int:
        """Extra wait (ms) so an external mpv ``--range=`` clip isn't cut off."""
        text = anki_compat.card_side_av_text(card, side)
        return int(parse_mpv_range_extra_seconds(text) * 1000)

    def _on_will_answer(self, ease: Any, *_args: Any) -> Any:
        # A manual (or our own) answer fired — drop any pending timer and any hold.
        # Filter hook: pass the ease through unchanged.
        self._timer.cancel()
        self._held_question = self._held_answer = self._left_grade = None
        return ease

    def _on_state_change(self, new_state: Any, old_state: Any) -> None:
        # Leaving the reviewer (e.g. back to the deck list) — tear down any pending timer
        # and countdown ring so nothing fires against a card that's no longer shown.
        if old_state == "review" and new_state != "review":
            self._timer.cancel()

    # --- Ctrl+J runtime toggle ------------------------------------------------------
    def _on_card_switch(self, card: Any, on: bool) -> None:
        """The card's own switch was pressed: on, it runs now (out of its session pause)."""
        if on and not self._active:
            self._controls.show_active(True)
            self._on_toggle(True)
            return
        self._announce_status()
        if on:
            self._arm_side_on_screen(card)
        else:
            self._timer.cancel()

    def _on_toggle(self, active: bool) -> None:
        self._active = active
        self._announce_status()
        if not active:
            self._timer.cancel()
            return
        # Re-arm the current side immediately (the reference resumes the live card).
        card = anki_compat.current_card()
        if card is not None:
            self._arm_side_on_screen(card)

    def _arm_side_on_screen(self, card: Any) -> None:
        """Time ``card``'s side on screen, its whole delay from now."""
        side = self._side()
        # Respect wait_for_audio: if a clip is still playing (av_player queue or template-JS
        # HTML5 media), don't arm now — record the side and let the audio wait arm it once
        # everything drains (mirrors the sounds path).
        if self._waits(card) and self._audio.playing():
            self._timer.pending_side = side
            return
        if side == "question":
            self._arm_question(card)
        elif side == "answer":
            self._arm_answer(card)

    # --- actions --------------------------------------------------------------------
    def _flip(self) -> None:
        if self._turns_step(QUESTION):
            return
        if anki_compat.reviewer_side() == "question":
            anki_compat.reviewer_show_answer()

    def _grade(self) -> None:
        # Answering advances to the NEXT card, which synchronously fires
        # reviewer_did_show_question -> _arm_question and installs the next card's timer.
        # Only tear down when our fired timer is still the current one (nothing re-armed);
        # otherwise an unconditional cancel would stop the just-armed next timer and stall
        # the auto-grade chain. Mirrors _flip's re-schedule reasoning.
        if self._turns_step(ANSWER):
            return
        fired = self._timer.timer
        if anki_compat.reviewer_side() == "answer":
            anki_compat.reviewer_answer_card(_EASE_GOOD)
        if self._timer.timer is fired:
            self._timer.cancel()
