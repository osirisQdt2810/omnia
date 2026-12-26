"""Tests for the auto_flip feature (delay helper + scheduling/flip behavior)."""

from __future__ import annotations

import types

import pytest

from omnia.core.reviewer.ease_pipeline import EasePipeline
from omnia.core.reviewer.reading_pause import ReadingPause
from omnia.plugins.reviewing.auto_flip import AutoFlipPlugin
from omnia.plugins.reviewing.auto_flip.config import (
    AutoFlipDeckOverride,
    AutoFlipSettings,
)
from omnia.plugins.reviewing.auto_flip.reviewer.countdown import (
    build_countdown_js,
    clear_countdown_js,
    mark_countdown_cancelled_js,
)
from omnia.plugins.reviewing.auto_flip.timing.delays import (
    FlipState,
    delay_ms,
    effective_delays,
    parse_mpv_range_extra_seconds,
)


class TestDelayMs:
    def test_delay_ms(self):
        assert delay_ms(3) == 3000
        assert delay_ms(0) == 0
        assert delay_ms(2.5) == 2500


class TestCountdownJs:
    def test_build_references_element_id_and_duration(self):
        js = build_countdown_js(3)
        assert "omnia-autoflip-timer" in js
        assert "setInterval" in js
        assert "3000" in js  # 3s expressed as ms in the script

    def test_build_honours_custom_element_id(self):
        js = build_countdown_js(2, element_id="custom-ring")
        assert "custom-ring" in js

    def test_clear_references_same_element_id(self):
        js = clear_countdown_js()
        assert "omnia-autoflip-timer" in js
        assert "clearInterval" in js


class TestEffectiveDelays:
    def test_global_delays_when_no_override(self):
        settings = AutoFlipSettings(delay_question_seconds=3, delay_answer_seconds=2)
        enabled, q_ms, a_ms = effective_delays(settings, 42)
        assert enabled is True
        assert (q_ms, a_ms) == (3000, 2000)

    def test_global_delays_when_deck_id_none(self):
        settings = AutoFlipSettings(delay_question_seconds=1, delay_answer_seconds=1)
        assert effective_delays(settings, None) == (True, 1000, 1000)

    def test_per_deck_override_values_used(self):
        settings = AutoFlipSettings(
            delay_question_seconds=3,
            delay_answer_seconds=3,
            per_deck={
                "42": AutoFlipDeckOverride(
                    delay_question_seconds=5, delay_answer_seconds=4
                )
            },
        )
        enabled, q_ms, a_ms = effective_delays(settings, 42)
        assert enabled is True
        assert (q_ms, a_ms) == (5000, 4000)

    def test_disabled_deck_returns_enabled_false(self):
        settings = AutoFlipSettings(per_deck={"7": AutoFlipDeckOverride(enabled=False)})
        enabled, _q_ms, _a_ms = effective_delays(settings, 7)
        assert enabled is False

    def test_use_global_returns_global_delays_despite_override(self):
        # use_global -> defer to the global delays even though a per-deck row exists.
        settings = AutoFlipSettings(
            delay_question_seconds=3,
            delay_answer_seconds=2,
            per_deck={
                "9": AutoFlipDeckOverride(
                    use_global=True,
                    delay_question_seconds=9,
                    delay_answer_seconds=9,
                )
            },
        )
        assert effective_delays(settings, 9) == (True, 3000, 2000)

    def test_use_global_wins_over_disabled(self):
        # use_global keeps the deck on (global delays) regardless of enabled.
        settings = AutoFlipSettings(
            delay_question_seconds=1,
            delay_answer_seconds=1,
            per_deck={"9": AutoFlipDeckOverride(use_global=True, enabled=False)},
        )
        assert effective_delays(settings, 9) == (True, 1000, 1000)

    def test_deck_delays_when_not_use_global_and_enabled(self):
        settings = AutoFlipSettings(
            delay_question_seconds=3,
            delay_answer_seconds=3,
            per_deck={
                "9": AutoFlipDeckOverride(
                    use_global=False,
                    enabled=True,
                    delay_question_seconds=6,
                    delay_answer_seconds=7,
                )
            },
        )
        assert effective_delays(settings, 9) == (True, 6000, 7000)

    def test_disabled_and_not_use_global_is_off(self):
        settings = AutoFlipSettings(
            per_deck={"9": AutoFlipDeckOverride(use_global=False, enabled=False)}
        )
        enabled, _q_ms, _a_ms = effective_delays(settings, 9)
        assert enabled is False


class TestParseMpvRangeExtraSeconds:
    def test_no_range_returns_zero(self):
        assert parse_mpv_range_extra_seconds("[sound:hello.mp3]") == 0.0
        assert parse_mpv_range_extra_seconds("") == 0.0

    def test_requires_both_markers(self):
        # The myview.mpv marker without --range= (and vice versa) yields nothing.
        assert parse_mpv_range_extra_seconds("myview.mpv 00:00:01,000") == 0.0
        assert parse_mpv_range_extra_seconds("--range=00:00:01,000-00:00:02,000") == 0.0

    def test_single_range_comma_millis(self):
        cmd = "myview.mpv --range=00:00:01,000-00:00:04,500 clip.mkv"
        assert parse_mpv_range_extra_seconds(cmd) == 3.5

    def test_dot_millis_supported(self):
        cmd = "myview.mpv --range=00:01:00.000-00:01:02.250 clip.mkv"
        assert parse_mpv_range_extra_seconds(cmd) == 2.25

    def test_multiple_ranges_sum(self):
        cmd = (
            "myview.mpv --range=00:00:00,000-00:00:02,000 a.mkv "
            "myview.mpv --range=00:00:10,000-00:00:13,000 b.mkv"
        )
        assert parse_mpv_range_extra_seconds(cmd) == 5.0

    def test_hours_minutes_seconds(self):
        cmd = "myview.mpv --range=01:00:00,000-01:02:03,000 clip.mkv"
        assert parse_mpv_range_extra_seconds(cmd) == 123.0


class _FakeTimer:
    def __init__(self, parent=None) -> None:
        self.stopped = False
        self.deleted = False
        self.parent = parent

    def stop(self) -> None:
        self.stopped = True

    def deleteLater(self) -> None:
        self.deleted = True


def _settings(**kw):
    from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings

    return AutoFlipSettings(**kw)


def _fake_mw(monkeypatch, schedule, calls, *, card=None):
    import aqt

    def timer(ms, cb, repeat, *, parent=None):
        t = _FakeTimer(parent)
        schedule.append((ms, cb, t))
        return t

    reviewer = types.SimpleNamespace(
        state="question",
        card=card,
        _showAnswer=lambda: calls.append("show_answer"),
        _answerCard=lambda ease: calls.append(("answer", ease)),
    )
    menu_tools = types.SimpleNamespace(
        addAction=lambda action: calls.append(("menu_add", action)),
        removeAction=lambda action: calls.append(("menu_remove", action)),
    )
    mw = types.SimpleNamespace(
        progress=types.SimpleNamespace(timer=timer),
        reviewer=reviewer,
        form=types.SimpleNamespace(menuTools=menu_tools),
    )
    monkeypatch.setattr(aqt, "mw", mw)
    # Reset the av_player queue + the onEnterKey wrap so tests don't leak into each other.
    aqt.sound.av_player._enqueued = []
    return mw


def _record_reviewer_eval(monkeypatch):
    """Capture JS pushed via ``anki_compat.reviewer_eval`` into a list."""
    from omnia.core.system import anki_compat

    evals: list[str] = []
    monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
    return evals


class TestAutoFlipPlugin:
    def test_show_question_schedules_then_flips(self, gui_hooks, monkeypatch):
        schedule: list = []
        calls: list = []
        mw = _fake_mw(monkeypatch, schedule, calls)
        evals = _record_reviewer_eval(monkeypatch)

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(
                delay_question_seconds=3,
                delay_answer_seconds=2,
                wait_for_audio=False,
                show_timer=True,
            ),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._on_toggle(
            True
        )  # auto-flip starts suspended each session; Ctrl+J on for the test

        gui_hooks.reviewer_did_show_question.fire(object())
        assert schedule and schedule[-1][0] == 3000  # scheduled with question delay
        # show_timer is on -> a countdown was pushed into the reviewer webview.
        assert any("omnia-autoflip-timer" in js for js in evals)

        schedule[-1][1]()  # fire the timer callback -> _flip
        assert "show_answer" in calls

        # On the answer side, the grade timer fires Good (3).
        mw.reviewer.state = "answer"
        gui_hooks.reviewer_did_show_answer.fire(object())
        assert schedule[-1][0] == 2000
        schedule[-1][1]()
        assert ("answer", 3) in calls

        plugin.on_disable(ctx)

    def test_the_timer_has_a_parent_and_goes_once_it_fired(
        self, gui_hooks, monkeypatch
    ):
        """Anki warns on every ``progress.timer`` without a parent; Auto Flip armed one per
        card side. A parented timer lives as long as its parent, so it is let go once fired.
        """
        schedule, calls = [], []
        mw = _fake_mw(monkeypatch, schedule, calls)
        _record_reviewer_eval(monkeypatch)
        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(delay_question_seconds=3, wait_for_audio=False),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._on_toggle(True)

        gui_hooks.reviewer_did_show_question.fire(object())
        _ms, fire, timer = schedule[-1]
        assert timer.parent is mw and not timer.deleted
        fire()
        assert timer.deleted

        plugin.on_disable(ctx)

    def test_no_countdown_when_show_timer_off(self, gui_hooks, monkeypatch):
        schedule: list = []
        calls: list = []
        _fake_mw(monkeypatch, schedule, calls)
        evals = _record_reviewer_eval(monkeypatch)

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(
                delay_question_seconds=3, wait_for_audio=False, show_timer=False
            ),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._on_toggle(
            True
        )  # auto-flip starts suspended each session; Ctrl+J on for the test

        gui_hooks.reviewer_did_show_question.fire(object())
        # Scheduling happened but no countdown was built.
        assert schedule and schedule[-1][0] == 3000
        assert not any("setInterval" in js for js in evals)

        plugin.on_disable(ctx)

    def test_disabled_deck_skips_auto_flip(self, gui_hooks, monkeypatch):
        schedule: list = []
        calls: list = []
        _fake_mw(monkeypatch, schedule, calls)
        _record_reviewer_eval(monkeypatch)

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(
                wait_for_audio=False,
                per_deck={"99": AutoFlipDeckOverride(enabled=False)},
            ),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._on_toggle(
            True
        )  # auto-flip starts suspended each session; Ctrl+J on for the test

        gui_hooks.reviewer_did_show_question.fire(types.SimpleNamespace(did=99))
        # Override disables this deck -> nothing scheduled.
        assert schedule == []

        plugin.on_disable(ctx)

    def test_manual_answer_cancels_pending_timer(self, gui_hooks, monkeypatch):
        schedule: list = []
        calls: list = []
        _fake_mw(monkeypatch, schedule, calls)

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=False, delay_question_seconds=5),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._on_toggle(
            True
        )  # auto-flip starts suspended each session; Ctrl+J on for the test

        gui_hooks.reviewer_did_show_question.fire(object())
        pending = schedule[-1][2]
        # User answers before the timer fires -> filter hook returns ease, timer stops.
        result = gui_hooks.reviewer_will_answer_card.fire(
            (3, False), object(), object()
        )
        assert result == (3, False)
        assert pending.stopped is True

        plugin.on_disable(ctx)

    def test_disable_unsubscribes_all_hooks(self, gui_hooks, monkeypatch):
        schedule: list = []
        calls: list = []
        _fake_mw(monkeypatch, schedule, calls)

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=False),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._on_toggle(
            True
        )  # auto-flip starts suspended each session; Ctrl+J on for the test
        assert gui_hooks.reviewer_did_show_question.count() == 1
        plugin.on_disable(ctx)
        for hook in (
            gui_hooks.reviewer_did_show_question,
            gui_hooks.reviewer_did_show_answer,
            gui_hooks.reviewer_will_answer_card,
            gui_hooks.deck_browser_will_show_options_menu,
        ):
            assert hook.count() == 0


class TestAudioAwareArming:
    def test_no_sounds_arms_immediately(self, gui_hooks, monkeypatch):
        schedule: list = []
        calls: list = []
        _fake_mw(monkeypatch, schedule, calls)

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=True, delay_question_seconds=4),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._on_toggle(
            True
        )  # auto-flip starts suspended each session; Ctrl+J on for the test

        # Anki's FINAL list (av_player_will_play_tags), empty -> arm right away.
        gui_hooks.reviewer_will_play_question_sounds.fire(object(), [])
        gui_hooks.av_player_will_play_tags.fire([], "question", object())
        assert schedule and schedule[-1][0] == 4000

        plugin.on_disable(ctx)

    def test_with_sounds_defers_until_audio_ends(self, gui_hooks, monkeypatch):
        schedule: list = []
        calls: list = []
        _fake_mw(monkeypatch, schedule, calls, card=object())

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=True, delay_question_seconds=5),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._active = (
            True  # activate WITHOUT rearming — this test drives the audio-hook path
        )

        # A card WITH audio: nothing is scheduled until the audio queue drains.
        gui_hooks.reviewer_will_play_question_sounds.fire(object(), ["snd.mp3"])
        assert schedule == []
        gui_hooks.av_player_did_end_playing.fire(object())
        assert len(schedule) == 1
        assert schedule[-1][0] == 5000

        plugin.on_disable(ctx)

    def test_audio_end_waits_for_remaining_queue(self, gui_hooks, monkeypatch):
        import aqt

        schedule: list = []
        calls: list = []
        _fake_mw(monkeypatch, schedule, calls, card=object())

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=True, delay_question_seconds=5),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._active = (
            True  # activate WITHOUT rearming — this test drives the audio-hook path
        )
        gui_hooks.reviewer_will_play_question_sounds.fire(object(), ["a.mp3", "b.mp3"])

        # First clip ends but another remains queued -> still don't arm.
        aqt.sound.av_player._enqueued = ["b.mp3"]
        gui_hooks.av_player_did_end_playing.fire(object())
        assert schedule == []
        # Last clip ends, queue empty -> arm.
        aqt.sound.av_player._enqueued = []
        gui_hooks.av_player_did_end_playing.fire(object())
        assert len(schedule) == 1

        plugin.on_disable(ctx)

    def test_audio_path_does_not_subscribe_show_hooks(self, gui_hooks, monkeypatch):
        schedule: list = []
        calls: list = []
        _fake_mw(monkeypatch, schedule, calls)

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=True),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._on_toggle(
            True
        )  # auto-flip starts suspended each session; Ctrl+J on for the test
        assert gui_hooks.reviewer_did_show_question.count() == 0
        assert gui_hooks.reviewer_will_play_question_sounds.count() == 1
        assert gui_hooks.av_player_did_end_playing.count() == 1
        plugin.on_disable(ctx)
        for hook in (
            gui_hooks.reviewer_will_play_question_sounds,
            gui_hooks.reviewer_will_play_answer_sounds,
            gui_hooks.av_player_did_end_playing,
        ):
            assert hook.count() == 0


class TestFilteredDeckResolution:
    def test_override_keyed_off_original_deck_for_filtered_card(
        self, gui_hooks, monkeypatch
    ):
        schedule: list = []
        calls: list = []
        _fake_mw(monkeypatch, schedule, calls)

        # Card is in a filtered deck (did=999) but its home deck (odid=42) is configured.
        card = types.SimpleNamespace(did=999, odid=42)
        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(
                wait_for_audio=False,
                per_deck={"42": AutoFlipDeckOverride(enabled=False)},
            ),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._on_toggle(
            True
        )  # auto-flip starts suspended each session; Ctrl+J on for the test

        gui_hooks.reviewer_did_show_question.fire(card)
        # The home deck (odid=42) disables auto-flip -> nothing scheduled.
        assert schedule == []

        plugin.on_disable(ctx)

    def test_no_odid_falls_back_to_did(self, gui_hooks, monkeypatch):
        schedule: list = []
        calls: list = []
        _fake_mw(monkeypatch, schedule, calls)

        card = types.SimpleNamespace(did=42, odid=0)
        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(
                wait_for_audio=False,
                per_deck={"42": AutoFlipDeckOverride(enabled=False)},
            ),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._on_toggle(
            True
        )  # auto-flip starts suspended each session; Ctrl+J on for the test

        gui_hooks.reviewer_did_show_question.fire(card)
        assert schedule == []

        plugin.on_disable(ctx)


class TestMpvRangeWiring:
    def test_clip_duration_added_to_question_delay(self, gui_hooks, monkeypatch):
        schedule: list = []
        calls: list = []
        _fake_mw(monkeypatch, schedule, calls)

        card = types.SimpleNamespace(
            did=1,
            odid=0,
            question=lambda: "myview.mpv --range=00:00:01,000-00:00:04,000 clip.mkv",
            answer=lambda: "",
        )
        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=False, delay_question_seconds=2),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._on_toggle(
            True
        )  # auto-flip starts suspended each session; Ctrl+J on for the test

        gui_hooks.reviewer_did_show_question.fire(card)
        # 2s base delay + 3s clip duration = 5000 ms.
        assert schedule and schedule[-1][0] == 5000

        plugin.on_disable(ctx)


class TestRuntimeToggle:
    def test_toggle_off_cancels_pending_timer(self, gui_hooks, monkeypatch):
        schedule: list = []
        calls: list = []
        _fake_mw(monkeypatch, schedule, calls)

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=False, delay_question_seconds=5),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._on_toggle(
            True
        )  # auto-flip starts suspended each session; Ctrl+J on for the test
        gui_hooks.reviewer_did_show_question.fire(object())
        pending = schedule[-1][2]

        plugin._on_toggle(False)  # Ctrl+J off
        assert pending.stopped is True

        # While off, showing a question arms nothing.
        gui_hooks.reviewer_did_show_question.fire(object())
        assert len(schedule) == 1

        plugin.on_disable(ctx)

    def test_toggle_on_rearms_current_side(self, gui_hooks, monkeypatch):
        schedule: list = []
        calls: list = []
        card = types.SimpleNamespace(did=1, odid=0)
        mw = _fake_mw(monkeypatch, schedule, calls, card=card)
        mw.reviewer.state = "answer"

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=False, delay_answer_seconds=4),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._on_toggle(
            True
        )  # auto-flip starts suspended each session; Ctrl+J on for the test
        plugin._on_toggle(False)
        plugin._on_toggle(True)  # mid-card resume -> re-arm the answer side

        assert schedule and schedule[-1][0] == 4000

        plugin.on_disable(ctx)


class TestTwoStageEnterCancel:
    def test_first_enter_cancels_second_enter_acts(self, gui_hooks, monkeypatch):
        import aqt

        schedule: list = []
        calls: list = []
        _fake_mw(monkeypatch, schedule, calls)
        evals = _record_reviewer_eval(monkeypatch)

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=False, delay_question_seconds=5),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._on_toggle(
            True
        )  # auto-flip starts suspended each session; Ctrl+J on for the test
        gui_hooks.reviewer_did_show_question.fire(object())
        pending = schedule[-1][2]

        reviewer = aqt.reviewer.Reviewer()
        before = reviewer.enter_calls
        # First Enter: cancel the pending auto-flip, mark the ring, don't act.
        reviewer.onEnterKey()
        assert pending.stopped is True
        assert reviewer.enter_calls == before  # no real action yet
        assert any("3b82f6" in js for js in evals)  # ring marked "cancelled"

        # Second Enter: perform Anki's real action.
        reviewer.onEnterKey()
        assert reviewer.enter_calls == before + 1

        plugin.on_disable(ctx)

    def test_enter_without_pending_timer_acts_immediately(self, gui_hooks, monkeypatch):
        import aqt

        schedule: list = []
        calls: list = []
        _fake_mw(monkeypatch, schedule, calls)

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=False),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._on_toggle(
            True
        )  # auto-flip starts suspended each session; Ctrl+J on for the test

        reviewer = aqt.reviewer.Reviewer()
        before = reviewer.enter_calls
        reviewer.onEnterKey()  # no timer pending -> straight to Anki's action
        assert reviewer.enter_calls == before + 1

        plugin.on_disable(ctx)

    def test_disable_restores_original_enter_key(self, gui_hooks, monkeypatch):
        import aqt

        schedule: list = []
        calls: list = []
        _fake_mw(monkeypatch, schedule, calls)

        original = aqt.reviewer.Reviewer.onEnterKey
        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=False),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._on_toggle(
            True
        )  # auto-flip starts suspended each session; Ctrl+J on for the test
        assert aqt.reviewer.Reviewer.onEnterKey is not original
        plugin.on_disable(ctx)
        assert aqt.reviewer.Reviewer.onEnterKey is original


class TestCancelledRingJs:
    def test_marks_ring_and_stops_interval(self):
        js = mark_countdown_cancelled_js()
        assert "omnia-autoflip-timer" in js
        assert "clearInterval" in js
        assert "3b82f6" in js


class TestAutoGradeChain:
    def test_grade_preserves_next_cards_timer(self, gui_hooks, monkeypatch):
        schedule: list = []
        calls: list = []
        card1 = types.SimpleNamespace(did=1, odid=0)
        card2 = types.SimpleNamespace(did=1, odid=0)
        mw = _fake_mw(monkeypatch, schedule, calls)
        _record_reviewer_eval(monkeypatch)

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(
                wait_for_audio=False,
                delay_question_seconds=3,
                delay_answer_seconds=2,
            ),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._on_toggle(True)

        # Card 1: question timer fires -> flip to the answer side.
        mw.reviewer.state = "question"
        gui_hooks.reviewer_did_show_question.fire(card1)
        schedule[-1][1]()
        assert "show_answer" in calls

        # Card 1: answer side arms the grade timer.
        mw.reviewer.state = "answer"
        gui_hooks.reviewer_did_show_answer.fire(card1)
        grade_timer = schedule[-1][2]

        # Grading card 1 advances to card 2, which (like real Anki) fires the answer-card
        # filter hook then shows card 2's question -> arms card 2's timer.
        def answer_card(ease):
            calls.append(("answer", ease))
            gui_hooks.reviewer_will_answer_card.fire((ease, False), object(), object())
            mw.reviewer.state = "question"
            gui_hooks.reviewer_did_show_question.fire(card2)

        mw.reviewer._answerCard = answer_card

        # Fire card 1's grade timer -> _grade -> answer -> re-arm card 2.
        schedule[-1][1]()
        assert ("answer", 3) in calls

        next_timer = schedule[-1][2]
        assert next_timer is not grade_timer
        # The just-armed next card's timer must survive (auto-grade chain continues).
        assert next_timer.stopped is False
        assert schedule[-1][0] == 3000  # card 2 armed with the question delay

        plugin.on_disable(ctx)


class TestAudioEnterCancelThenNextSide:
    def test_enter_cancel_does_not_disable_answer_side_autograde(
        self, gui_hooks, monkeypatch
    ):
        import aqt

        schedule: list = []
        calls: list = []
        card = types.SimpleNamespace(did=1, odid=0)
        mw = _fake_mw(monkeypatch, schedule, calls, card=card)
        _record_reviewer_eval(monkeypatch)

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(
                wait_for_audio=True,
                delay_question_seconds=5,
                delay_answer_seconds=4,
            ),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._active = True  # audio path: activate WITHOUT rearming

        # Question side with audio -> defer, then arm once the queue drains.
        mw.reviewer.state = "question"
        gui_hooks.reviewer_will_play_question_sounds.fire(card, ["q.mp3"])
        gui_hooks.av_player_did_end_playing.fire(object())
        assert len(schedule) == 1

        # First Enter cancels the pending question auto-flip (sets _enter_cancelled=True).
        reviewer = aqt.reviewer.Reviewer()
        reviewer.onEnterKey()
        assert schedule[-1][2].stopped is True

        # The answer side is presented (sounds play, then end). The enter-cancel flag must
        # be reset on the new side so answer-side auto-grade still arms.
        mw.reviewer.state = "answer"
        gui_hooks.reviewer_will_play_answer_sounds.fire(card, ["a.mp3"])
        gui_hooks.av_player_did_end_playing.fire(object())
        assert len(schedule) == 2  # grade timer armed despite the earlier Enter cancel
        assert schedule[-1][0] == 4000

        plugin.on_disable(ctx)


class TestReviewerExitTeardown:
    def test_leaving_review_cancels_pending_timer(self, gui_hooks, monkeypatch):
        schedule: list = []
        calls: list = []
        _fake_mw(monkeypatch, schedule, calls)
        _record_reviewer_eval(monkeypatch)

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=False, delay_question_seconds=5),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._on_toggle(True)

        gui_hooks.reviewer_did_show_question.fire(object())
        pending = schedule[-1][2]

        # Leaving the reviewer for the deck list tears the pending timer down.
        gui_hooks.state_did_change.fire("deckBrowser", "review")
        assert pending.stopped is True

        plugin.on_disable(ctx)


class TestToggleRespectsWaitForAudio:
    def test_toggle_on_while_audio_playing_defers_arming(self, gui_hooks, monkeypatch):
        import aqt

        schedule: list = []
        calls: list = []
        card = types.SimpleNamespace(did=1, odid=0)
        mw = _fake_mw(monkeypatch, schedule, calls, card=card)
        _record_reviewer_eval(monkeypatch)

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=True, delay_question_seconds=5),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)

        # A clip is still playing when the user hits Ctrl+J on the question side.
        mw.reviewer.state = "question"
        aqt.sound.av_player._enqueued = ["q.mp3"]
        plugin._on_toggle(True)
        assert schedule == []  # did not arm immediately; deferred to av_player drain

        # When the queue drains, the deferred side arms.
        aqt.sound.av_player._enqueued = []
        gui_hooks.av_player_did_end_playing.fire(object())
        assert len(schedule) == 1
        assert schedule[-1][0] == 5000

        plugin.on_disable(ctx)


class _FakeWeb:
    """Records web-injector registrations (asset + pycmd handlers + removal)."""

    def __init__(self) -> None:
        self.assets: dict = {}
        self.handlers: dict = {}
        self.removed: list = []

    def add_asset(self, plugin_id, asset):
        self.assets[plugin_id] = asset

    def add_handler(self, plugin_id, op, handler):
        self.handlers[(plugin_id, op)] = handler

    def remove(self, plugin_id):
        self.removed.append(plugin_id)


class TestHtml5MediaWait:
    """Template-JS audio (HTML5 <audio>/<video>, no [sound:] AV tags) holds the countdown.

    Regression for: a Back template that plays audio via its own JS on a hidden
    <audio id="dynPlayer"> (no AV tags) made the sounds hook report [] -> auto-flip armed
    immediately and graded mid-playback. The injected media watcher now reports
    media_busy/media_idle over pycmd and the countdown holds / re-arms off those.
    """

    def test_media_watch_js_mentions_ops_and_bridge(self):
        from omnia.plugins.reviewing.auto_flip.reviewer.audio_wait import (
            build_media_watch_js,
        )

        js = build_media_watch_js()
        assert "auto_flip" in js
        assert "media_busy" in js and "media_idle" in js
        assert "pycmd" in js
        # capture-phase listeners must cover start + every stop signal
        for event in ("play", "ended", "pause", "error", "emptied"):
            assert f'"{event}"' in js

    def test_registers_watcher_when_wait_for_audio(self, gui_hooks, monkeypatch):
        _fake_mw(monkeypatch, [], [])
        web = _FakeWeb()
        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=True),
            web=web,
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        asset = web.assets["auto_flip"]
        assert asset.question_js and asset.question_js == asset.answer_js
        assert ("auto_flip", "media_busy") in web.handlers
        assert ("auto_flip", "media_idle") in web.handlers
        plugin.on_disable(ctx)
        assert web.removed == ["auto_flip"]

    def test_no_watcher_when_wait_for_audio_off(self, gui_hooks, monkeypatch):
        _fake_mw(monkeypatch, [], [])
        web = _FakeWeb()
        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=False),
            web=web,
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        assert web.assets == {} and web.handlers == {}
        plugin.on_disable(ctx)

    def test_media_busy_holds_then_idle_rearms(self, gui_hooks, monkeypatch):
        schedule: list = []
        calls: list = []
        mw = _fake_mw(monkeypatch, schedule, calls, card=object())
        evals = _record_reviewer_eval(monkeypatch)

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=True, delay_question_seconds=4),
            web=_FakeWeb(),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._active = True

        # No AV tags -> arms immediately (the buggy old behavior would now grade mid-audio).
        gui_hooks.reviewer_will_play_question_sounds.fire(object(), [])
        gui_hooks.av_player_will_play_tags.fire([], "question", object())
        assert len(schedule) == 1
        pending = schedule[-1][2]

        # Template JS starts dynPlayer ~right after render -> busy holds the countdown.
        plugin._audio.on_media_busy({}, None)
        assert pending.stopped is True
        assert any("clearInterval" in js for js in evals)  # ring torn down

        # Audio chain finishes -> idle re-arms the SAME side with a fresh full delay.
        mw.reviewer.state = "question"
        plugin._audio.on_media_idle({}, None)
        assert len(schedule) == 2
        assert schedule[-1][0] == 4000

        plugin.on_disable(ctx)

    def test_arm_deferred_while_media_busy(self, gui_hooks, monkeypatch):
        # The _arm_* guard: any arm attempt while HTML5 media plays (e.g. _arm_pending_side
        # from an av_player drain) records the side and defers instead of scheduling.
        schedule: list = []
        mw = _fake_mw(monkeypatch, schedule, [], card=object())

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=True, delay_answer_seconds=3),
            web=_FakeWeb(),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._active = True

        mw.reviewer.state = "answer"
        plugin._audio.media_busy = True
        plugin._arm_answer(object())
        assert schedule == []  # deferred, not scheduled
        assert plugin._timer.pending_side == "answer"
        # ...until the media goes idle.
        plugin._audio.on_media_idle({}, None)
        assert len(schedule) == 1
        assert schedule[-1][0] == 3000

        plugin.on_disable(ctx)

    def test_media_idle_defers_to_av_player_queue(self, gui_hooks, monkeypatch):
        import aqt

        schedule: list = []
        mw = _fake_mw(monkeypatch, schedule, [], card=object())

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=True, delay_question_seconds=5),
            web=_FakeWeb(),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._active = True

        mw.reviewer.state = "question"
        gui_hooks.reviewer_will_play_question_sounds.fire(object(), ["a.mp3"])
        plugin._audio.on_media_busy({}, None)

        # HTML5 media ends but av_player still has a clip queued -> keep waiting.
        aqt.sound.av_player._enqueued = ["a.mp3"]
        plugin._audio.on_media_idle({}, None)
        assert schedule == []
        # av_player drains -> now arm.
        aqt.sound.av_player._enqueued = []
        gui_hooks.av_player_did_end_playing.fire(object())
        assert len(schedule) == 1

        plugin.on_disable(ctx)

    def test_media_idle_does_not_arm_while_the_last_clip_still_plays(
        self, gui_hooks, monkeypatch
    ):
        """TODO 44: ``av_player`` pops a clip off its queue the instant it starts, so the
        queue is already empty while that LAST clip (e.g. the spoken verdict's pause, then
        the card's own answer audio) is still audibly playing. A side query that does not
        come from ``av_player_did_end_playing`` (here, the unrelated HTML5 watcher's
        ``media_idle``) must not treat that empty queue as "nothing is playing"."""
        import aqt

        schedule: list = []
        _fake_mw(monkeypatch, schedule, [], card=object())

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=True, delay_question_seconds=5),
            web=_FakeWeb(),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._active = True

        gui_hooks.reviewer_will_play_question_sounds.fire(object(), ["a.mp3"])
        # av_player pops "a.mp3" off its queue the moment it starts playing it.
        aqt.sound.av_player._enqueued = []
        gui_hooks.av_player_will_play.fire(object())

        # An unrelated HTML5-media event fires while "a.mp3" is still the one playing: must
        # not arm — the queue being empty does not mean nothing is playing.
        plugin._audio.on_media_idle({}, None)
        assert schedule == []

        # The clip actually ends -> now arm.
        gui_hooks.av_player_did_end_playing.fire(object())
        assert len(schedule) == 1

        plugin.on_disable(ctx)

    def test_audio_end_waits_for_html5_media(self, gui_hooks, monkeypatch):
        import aqt

        schedule: list = []
        _fake_mw(monkeypatch, schedule, [], card=object())

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=True, delay_question_seconds=5),
            web=_FakeWeb(),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._active = True

        gui_hooks.reviewer_will_play_question_sounds.fire(object(), ["a.mp3"])
        plugin._audio.on_media_busy({}, None)
        # av_player drains but the template's HTML5 audio is still playing -> hold.
        aqt.sound.av_player._enqueued = []
        gui_hooks.av_player_did_end_playing.fire(object())
        assert schedule == []
        plugin._audio.on_media_idle({}, None)
        assert len(schedule) == 1

        plugin.on_disable(ctx)

    def test_enter_cancel_survives_media_idle(self, gui_hooks, monkeypatch):
        schedule: list = []
        calls: list = []
        mw = _fake_mw(monkeypatch, schedule, calls, card=object())
        _record_reviewer_eval(monkeypatch)

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=True, delay_question_seconds=4),
            web=_FakeWeb(),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._active = True

        gui_hooks.reviewer_will_play_question_sounds.fire(object(), [])
        gui_hooks.av_player_will_play_tags.fire([], "question", object())
        assert len(schedule) == 1
        # First Enter cancels the pending flip...
        plugin._controls.on_enter_key(None, lambda: calls.append("enter"))
        assert "enter" not in calls
        # ...and a later busy->idle cycle must NOT resurrect it.
        plugin._audio.on_media_busy({}, None)
        mw.reviewer.state = "question"
        plugin._audio.on_media_idle({}, None)
        assert len(schedule) == 1  # nothing new scheduled

        plugin.on_disable(ctx)

    def test_new_side_resets_media_busy(self, gui_hooks, monkeypatch):
        schedule: list = []
        _fake_mw(monkeypatch, schedule, [], card=object())

        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=True, delay_question_seconds=2),
            web=_FakeWeb(),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._active = True

        # Old side's media was "busy" when the card advanced (detached players can't
        # emit events we can see) -> the new side must not stay held forever.
        plugin._audio.on_media_busy({}, None)
        gui_hooks.reviewer_will_play_question_sounds.fire(object(), [])
        gui_hooks.av_player_will_play_tags.fire([], "question", object())
        assert (
            len(schedule) == 1
        )  # armed: the stale busy flag was reset by the new side

        plugin.on_disable(ctx)


class TestSemiAutoMode:
    """You flip the question yourself; only the answer side advances on its own."""

    def _enabled(self, monkeypatch, schedule, calls, **kw):
        mw = _fake_mw(monkeypatch, schedule, calls, card=object())
        _record_reviewer_eval(monkeypatch)
        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(
                mode="semi_auto", delay_question_seconds=3, delay_answer_seconds=2, **kw
            ),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        return mw, ctx, plugin

    def test_the_question_waits_and_the_answer_is_graded(self, gui_hooks, monkeypatch):
        schedule: list = []
        calls: list = []
        mw, ctx, plugin = self._enabled(
            monkeypatch, schedule, calls, wait_for_audio=False
        )
        plugin._on_toggle(True)

        gui_hooks.reviewer_did_show_question.fire(object())
        assert schedule == [] and "show_answer" not in calls

        mw.reviewer.state = "answer"  # the user flipped it
        gui_hooks.reviewer_did_show_answer.fire(object())
        assert schedule[-1][0] == 2000
        schedule[-1][1]()
        assert ("answer", 3) in calls
        plugin.on_disable(ctx)

    def test_the_question_waits_after_its_audio_too(self, gui_hooks, monkeypatch):
        schedule: list = []
        calls: list = []
        mw, ctx, plugin = self._enabled(
            monkeypatch, schedule, calls, wait_for_audio=True
        )
        plugin._active = True

        gui_hooks.reviewer_will_play_question_sounds.fire(object(), ["q.mp3"])
        gui_hooks.av_player_did_end_playing.fire(object())
        assert schedule == []

        mw.reviewer.state = "answer"
        gui_hooks.reviewer_will_play_answer_sounds.fire(object(), ["a.mp3"])
        gui_hooks.av_player_did_end_playing.fire(object())
        assert [ms for ms, _cb, _t in schedule] == [2000]
        plugin.on_disable(ctx)

    def test_turning_it_on_over_a_question_arms_nothing(self, gui_hooks, monkeypatch):
        schedule: list = []
        calls: list = []
        _mw, ctx, plugin = self._enabled(
            monkeypatch, schedule, calls, wait_for_audio=False
        )
        plugin._on_toggle(True)  # the reviewer is on the question side
        assert schedule == []
        plugin.on_disable(ctx)

    def test_enter_on_the_question_flips_at_once(self, gui_hooks, monkeypatch):
        """No timer is pending, so there is nothing for the two-stage cancel to eat."""
        schedule: list = []
        calls: list = []
        _mw, ctx, plugin = self._enabled(
            monkeypatch, schedule, calls, wait_for_audio=False
        )
        plugin._on_toggle(True)
        gui_hooks.reviewer_did_show_question.fire(object())
        plugin._controls.on_enter_key(None, lambda: calls.append("enter"))
        assert calls[-1] == "enter"
        plugin.on_disable(ctx)


class TestModeSetting:
    def test_auto_is_the_default_and_does_both_steps(self):
        assert AutoFlipSettings().mode == "auto"
        assert AutoFlipSettings().flips_question
        assert AutoFlipSettings().grades_answer

    def test_semi_auto_move_on_only_leaves_the_question_alone(self):
        settings = AutoFlipSettings(mode="semi_auto")
        assert not settings.flips_question and settings.grades_answer

    def test_semi_auto_flip_only_leaves_the_answer_alone(self):
        settings = AutoFlipSettings(mode="semi_auto_flip")
        assert settings.flips_question and not settings.grades_answer

    def test_a_mode_this_build_does_not_know_flips_both_sides(self):
        """A value from a newer build is kept, not refused (ADR-010), and acts as auto."""
        settings = AutoFlipSettings(mode="something_newer")
        assert settings.mode == "something_newer" and settings.flips_question
        assert settings.grades_answer

    def test_the_settings_form_offers_three_modes_on_one_row(self):
        from omnia.core.components.config.schema import schema_from_model
        from omnia.gui.shell.settings.form import control_for

        fields = {f.key: f for f in schema_from_model(AutoFlipSettings)}
        mode = fields["mode"]
        assert mode.kind == "choice"
        assert mode.choices == ("auto", "semi_auto", "semi_auto_flip")
        assert [str(mode.choice_labels[c]) for c in mode.choices] == [
            "Auto",
            "Semi-auto: move on only",
            "Semi-auto: flip only",
        ]
        # Three cards side by side, each with what picking it does.
        assert control_for(mode) == "segmented" and all(mode.choice_help.values())

    def test_its_info_says_what_moving_on_records(self):
        from omnia.core.language.i18n import Help

        info = AutoFlipSettings.__fields__["mode"].field_info.description
        sections = dict(Help.sections(info) or [])
        assert list(sections) == ["What it is", "What it's for", "Example", "Details"]
        assert any(
            "default grade, Good" in line and "Voice Answer" in line
            for line in sections["Details"]
        )


class TestRuntimeService:
    """Another plugin may ask whether a card will be graded by timer — by name, not import."""

    def test_published_while_enabled_and_answers_from_the_toggle(
        self, gui_hooks, monkeypatch
    ):
        from omnia.core.components import services
        from omnia.plugins.reviewing.auto_flip import RUNTIME_SERVICE

        _fake_mw(monkeypatch, [], [])
        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=False),
        )
        card = types.SimpleNamespace(did=1, odid=0)
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        runtime = services.lookup(RUNTIME_SERVICE)

        # The name IS the contract: memory_stage asks for it by this string, never by import.
        assert RUNTIME_SERVICE == "auto_flip.runtime"
        assert runtime is not None
        assert runtime.grades(card) is False  # every session starts suspended
        plugin._on_toggle(True)
        assert runtime.grades(card) is True

        plugin.on_disable(ctx)
        assert services.lookup(RUNTIME_SERVICE) is None

    @pytest.mark.parametrize(("mode", "flips"), [("auto", True), ("semi_auto", False)])
    def test_flips_question_only_when_a_timer_turns_the_question_over(
        self, gui_hooks, monkeypatch, mode, flips
    ):
        from omnia.core.components import services
        from omnia.plugins.reviewing.auto_flip import RUNTIME_SERVICE

        _fake_mw(monkeypatch, [], [])
        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(wait_for_audio=False, mode=mode),
        )
        card = types.SimpleNamespace(did=1, odid=0)
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        runtime = services.lookup(RUNTIME_SERVICE)

        assert runtime.flips_question(card) is False  # suspended: no timer at all
        plugin._on_toggle(True)
        assert runtime.grades(card) is True  # the answer side is timed in both modes
        assert runtime.flips_question(card) is flips
        plugin.on_disable(ctx)


class TestQuestionHold:
    """``hold_question``: a question awaiting the learner is not flipped by the timer."""

    def _enabled(self, monkeypatch, card):
        from omnia.core.components import services
        from omnia.plugins.reviewing.auto_flip import RUNTIME_SERVICE

        schedule: list = []
        calls: list = []
        _fake_mw(monkeypatch, schedule, calls, card=card)
        _record_reviewer_eval(monkeypatch)
        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(delay_question_seconds=3, wait_for_audio=False),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._on_toggle(True)
        return plugin, ctx, schedule, calls, services.lookup(RUNTIME_SERVICE)

    def test_an_armed_timer_is_stopped_by_the_hold(self, gui_hooks, monkeypatch):
        card = types.SimpleNamespace(id=7, did=1, odid=0)
        plugin, ctx, schedule, calls, runtime = self._enabled(monkeypatch, card)
        gui_hooks.reviewer_did_show_question.fire(card)
        armed = schedule[-1][2]

        runtime.hold_question(7)

        assert armed.stopped and plugin._timer.timer is None
        assert "show_answer" not in calls
        plugin.on_disable(ctx)

    def test_a_held_card_is_not_armed(self, gui_hooks, monkeypatch):
        card = types.SimpleNamespace(id=7, did=1, odid=0)
        plugin, ctx, schedule, _calls, runtime = self._enabled(monkeypatch, card)
        runtime.hold_question(
            7
        )  # (Ctrl+J armed the card on screen; the hold stopped it)
        gui_hooks.reviewer_did_show_question.fire(card)
        assert plugin._timer.timer is None
        assert all(timer.stopped for _ms, _action, timer in schedule)
        plugin.on_disable(ctx)

    def test_another_cards_hold_changes_nothing(self, gui_hooks, monkeypatch):
        card = types.SimpleNamespace(id=7, did=1, odid=0)
        plugin, ctx, schedule, _calls, runtime = self._enabled(monkeypatch, card)
        runtime.hold_question(8)
        gui_hooks.reviewer_did_show_question.fire(card)
        assert schedule and not schedule[-1][2].stopped
        plugin.on_disable(ctx)

    def test_the_answer_side_is_timed_as_usual(self, gui_hooks, monkeypatch):
        card = types.SimpleNamespace(id=7, did=1, odid=0)
        plugin, ctx, schedule, calls, runtime = self._enabled(monkeypatch, card)
        runtime.hold_question(7)
        gui_hooks.reviewer_did_show_question.fire(card)
        import aqt

        aqt.mw.reviewer.state = "answer"
        gui_hooks.reviewer_did_show_answer.fire(card)
        schedule[-1][1]()
        assert ("answer", 3) in calls
        plugin.on_disable(ctx)


class TestAnswerHold:
    """``hold_answer``: an answer the learner is reading is not graded by the timer."""

    def _on_answer(self, gui_hooks, monkeypatch, card):
        import aqt

        plugin, ctx, schedule, calls, runtime = TestQuestionHold()._enabled(
            monkeypatch, card
        )
        aqt.mw.reviewer.state = "answer"
        gui_hooks.reviewer_did_show_answer.fire(card)
        return plugin, ctx, schedule, calls, runtime

    def test_an_armed_answer_is_stopped_and_released_with_its_whole_delay(
        self, gui_hooks, monkeypatch
    ):
        card = types.SimpleNamespace(id=7, did=1, odid=0)
        plugin, ctx, schedule, calls, runtime = self._on_answer(
            gui_hooks, monkeypatch, card
        )
        armed = schedule[-1][2]

        runtime.hold_answer(7)
        assert armed.stopped and plugin._timer.timer is None

        runtime.release_answer(7)
        _ms, grade, rearmed = schedule[-1]
        assert rearmed is not armed and not rearmed.stopped
        grade()
        assert ("answer", 3) in calls
        plugin.on_disable(ctx)

    def test_a_held_answer_is_not_armed_when_shown(self, gui_hooks, monkeypatch):
        import aqt

        card = types.SimpleNamespace(id=7, did=1, odid=0)
        plugin, ctx, schedule, _calls, runtime = TestQuestionHold()._enabled(
            monkeypatch, card
        )
        runtime.hold_answer(7)
        before = len(schedule)
        aqt.mw.reviewer.state = "answer"
        gui_hooks.reviewer_did_show_answer.fire(card)
        assert len(schedule) == before and plugin._timer.timer is None
        plugin.on_disable(ctx)

    def test_another_cards_release_changes_nothing(self, gui_hooks, monkeypatch):
        card = types.SimpleNamespace(id=7, did=1, odid=0)
        plugin, ctx, schedule, _calls, runtime = self._on_answer(
            gui_hooks, monkeypatch, card
        )
        runtime.hold_answer(7)
        before = len(schedule)
        runtime.release_answer(8)
        assert len(schedule) == before and plugin._timer.timer is None
        plugin.on_disable(ctx)

    def test_answering_the_card_ends_the_hold(self, gui_hooks, monkeypatch):
        card = types.SimpleNamespace(id=7, did=1, odid=0)
        plugin, ctx, _schedule, _calls, runtime = self._on_answer(
            gui_hooks, monkeypatch, card
        )
        runtime.hold_answer(7)
        plugin._on_will_answer(3)
        assert plugin._held_answer is None
        plugin.on_disable(ctx)


class TestAGradeLeftToTheLearner:
    """``leave_grade``: a card its learner grades is timed, and its back never graded."""

    def _enabled(self, monkeypatch):
        card = types.SimpleNamespace(id=7, did=1, odid=0)
        return card, *TestQuestionHold()._enabled(monkeypatch, card)

    def test_its_question_is_turned_and_no_button_is_pressed(
        self, gui_hooks, monkeypatch
    ):
        import aqt

        card, plugin, ctx, schedule, calls, runtime = self._enabled(monkeypatch)
        runtime.leave_grade(7)
        gui_hooks.reviewer_did_show_question.fire(card)
        assert not schedule[-1][2].stopped
        before = len(schedule)

        aqt.mw.reviewer.state = "answer"
        gui_hooks.reviewer_did_show_answer.fire(card)

        assert len(schedule) == before and plugin._timer.timer is None
        assert not runtime.grades(card) and ("answer", 3) not in calls
        plugin.on_disable(ctx)

    def test_said_on_the_answer_it_stops_the_button_already_counted_to(
        self, gui_hooks, monkeypatch
    ):
        import aqt

        card, plugin, ctx, _schedule, _calls, runtime = self._enabled(monkeypatch)
        aqt.mw.reviewer.state = "answer"
        gui_hooks.reviewer_did_show_answer.fire(card)

        runtime.leave_grade(7)

        assert plugin._timer.timer is None
        plugin.on_disable(ctx)

    def test_it_says_so_from_the_start_until_the_card_is_answered(self, monkeypatch):
        card, plugin, ctx, _schedule, _calls, runtime = self._enabled(monkeypatch)
        assert plugin._status(card).presses == 3

        runtime.leave_grade(7)
        status = plugin._status(card)
        assert status.state == "you grade this card"
        assert not status.applies and status.presses is None

        plugin._on_will_answer(2)
        assert plugin._status(card).presses == 3
        plugin.on_disable(ctx)

    def test_switched_off_it_forgets_whose_card_that_was(self, monkeypatch):
        _card, plugin, ctx, _schedule, _calls, runtime = self._enabled(monkeypatch)
        runtime.leave_grade(7)

        plugin.on_disable(ctx)

        assert plugin._left_grade is None


class TestSemiAutoFlipMode:
    """It flips the question on its timer; the learner moves on from the answer."""

    def _enabled(self, monkeypatch, schedule, calls):
        mw = _fake_mw(monkeypatch, schedule, calls, card=object())
        _record_reviewer_eval(monkeypatch)
        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            ease=EasePipeline(),
            settings=_settings(
                mode="semi_auto_flip",
                delay_question_seconds=3,
                delay_answer_seconds=2,
                wait_for_audio=False,
            ),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._on_toggle(True)
        return mw, ctx, plugin

    def test_the_question_flips_and_the_answer_waits(self, gui_hooks, monkeypatch):
        schedule: list = []
        calls: list = []
        mw, ctx, plugin = self._enabled(monkeypatch, schedule, calls)

        gui_hooks.reviewer_did_show_question.fire(object())
        assert schedule[-1][0] == 3000
        schedule[-1][1]()
        assert "show_answer" in calls

        mw.reviewer.state = "answer"
        armed = len(schedule)
        gui_hooks.reviewer_did_show_answer.fire(object())
        assert len(schedule) == armed and ("answer", 3) not in calls
        plugin.on_disable(ctx)

    def test_it_never_presses_good_and_says_you_move_on(self, gui_hooks, monkeypatch):
        _mw, ctx, plugin = self._enabled(monkeypatch, [], [])

        status = plugin._status(types.SimpleNamespace(did=1, odid=0))

        assert (status.applies, status.presses, status.state) == (
            False,
            None,
            "you move on",
        )
        plugin.on_disable(ctx)

    def test_the_runtime_flips_the_question_but_grades_nothing(
        self, gui_hooks, monkeypatch
    ):
        from omnia.core.components import services
        from omnia.plugins.reviewing.auto_flip import RUNTIME_SERVICE

        _mw, ctx, plugin = self._enabled(monkeypatch, [], [])
        runtime = services.lookup(RUNTIME_SERVICE)
        card = types.SimpleNamespace(did=1, odid=0)

        assert runtime.flips_question(card) and not runtime.grades(card)
        plugin.on_disable(ctx)

    def test_a_move_on_by_voice_first_drops_any_pending_step(
        self, gui_hooks, monkeypatch
    ):
        """Whoever moves on first wins: any answer cancels Auto Flip's timer."""
        schedule: list = []
        calls: list = []
        _mw, ctx, plugin = self._enabled(monkeypatch, schedule, calls)
        gui_hooks.reviewer_did_show_question.fire(object())
        assert plugin._timer.armed

        assert (
            plugin._on_will_answer(3) == 3
        )  # the reviewer's default answer (Voice Answer)

        assert not plugin._timer.armed
        plugin.on_disable(ctx)


class TestFlipState:
    """What Auto Flip says about a card, for the grading-status label."""

    def _state(self, **kw):
        values = dict(
            active=True,
            deck_enabled=True,
            flips_question=True,
            question_ms=3000,
            answer_ms=2500,
        )
        values.update(kw)
        return FlipState(**values).status("auto_flip", "Auto Flip")

    def test_auto_mode_will_grade_good(self):
        status = self._state()
        assert (status.label, status.state, status.presses) == (
            "Auto-flip Good",
            "will grade Good",
            3,
        )
        assert status.reason == (
            "Flips the question after 3 s, then the answer is graded Good after 2.5 s. "
            "Enter cancels."
        )

    def test_semi_auto_leaves_the_question_to_you(self):
        status = self._state(flips_question=False)
        assert status.reason.startswith("You flip the question; the answer is graded")

    def test_semi_auto_flip_leaves_the_answer_to_you(self):
        status = self._state(grades_answer=False)
        assert (status.applies, status.presses) == (False, None)
        assert status.reason == (
            "Semi-auto: flip only: the question flips after 3 s; you move on from the "
            "answer yourself."
        )

    def test_paused_until_ctrl_j(self):
        status = self._state(active=False)
        assert (status.applies, status.state, status.presses) == (
            False,
            "paused (Ctrl+J)",
            None,
        )

    def test_paused_names_the_command_key_on_a_mac(self, monkeypatch):
        from omnia.core.language.i18n import shortcuts

        monkeypatch.setattr(shortcuts, "this_platform", lambda: "darwin")

        assert self._state(active=False).state == "paused (⌘J)"

    def test_off_for_the_deck(self):
        assert self._state(deck_enabled=False).state == "off for this deck"

    def test_cancelled_by_enter(self):
        status = self._state(cancelled=True)
        assert (status.applies, status.state) == (False, "cancelled (Enter)")


class TestAutoFlipDescriber:
    def _enable(self, monkeypatch, **settings):
        from omnia.core.reviewer.ease_pipeline import EasePipeline

        _fake_mw(monkeypatch, [], [])
        _record_reviewer_eval(monkeypatch)
        ease = EasePipeline()
        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            settings=_settings(wait_for_audio=False, **settings),
            ease=ease,
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        return plugin, ctx, ease

    def test_describes_the_runtime_toggle(self, gui_hooks, monkeypatch):
        plugin, ctx, ease = self._enable(monkeypatch, mode="semi_auto")
        card = types.SimpleNamespace(did=1, odid=0)

        assert ease.describe_all(card)[0].state == "paused (Ctrl+J)"
        plugin._on_toggle(True)
        [status] = ease.describe_all(card)
        assert status.state == "will grade Good"
        assert status.reason.startswith("You flip the question")
        plugin.on_disable(ctx)

    def test_the_toggle_and_an_enter_cancel_are_announced(self, gui_hooks, monkeypatch):
        import aqt

        plugin, ctx, ease = self._enable(monkeypatch, delay_question_seconds=5)
        heard: list = []
        ease.add_status_listener("probe", lambda: heard.append(True))

        plugin._on_toggle(True)
        assert heard == [True]
        gui_hooks.reviewer_did_show_question.fire(types.SimpleNamespace(did=1, odid=0))
        aqt.reviewer.Reviewer().onEnterKey()  # first Enter cancels the pending flip
        assert heard == [True, True]
        assert ease.describe_all(types.SimpleNamespace(did=1, odid=0))[0].state == (
            "cancelled (Enter)"
        )
        plugin.on_disable(ctx)

    def test_disable_removes_the_describer(self, gui_hooks, monkeypatch):
        plugin, ctx, ease = self._enable(monkeypatch)
        plugin.on_disable(ctx)
        assert ease.describe_all(object()) == []


class TestPerNoteType:
    """A card's or note type's own mode and delays, under a deck's own row (ADR-090, 098)."""

    @staticmethod
    def _enabled(monkeypatch, per_deck=None):
        from omnia.core.components.config.note_types import OVERRIDES_KEY

        _fake_mw(monkeypatch, [], [])
        _record_reviewer_eval(monkeypatch)
        section = {
            "delay_question_seconds": 3,
            "delay_answer_seconds": 3,
            "wait_for_audio": False,
            "per_deck": per_deck or {},
            OVERRIDES_KEY: {
                "42": {
                    "name": "Listening",
                    "values": {"delay_question_seconds": 7, "mode": "semi_auto"},
                    "cards": {
                        "Reverse": {
                            "values": {"delay_question_seconds": 2, "mode": "auto"}
                        }
                    },
                }
            },
        }
        settings = AutoFlipSettings.parse_obj(section)
        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            plugin_id="auto_flip",
            ease=EasePipeline(),
            settings=settings,
            config=types.SimpleNamespace(raw_section=lambda _id: section),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        return plugin, ctx

    @staticmethod
    def _card(note_type_id: int, template: str = "Card 1", did: int = 1):
        return types.SimpleNamespace(
            id=1,
            did=did,
            odid=0,
            note_type=lambda: {"id": note_type_id},
            template=lambda: {"name": template},
        )

    def test_a_cards_own_delays_win_over_its_note_types(self, gui_hooks, monkeypatch):
        plugin, ctx = self._enabled(monkeypatch)

        assert plugin._delays_for(self._card(42, "Reverse")) == (True, 2000, 3000)
        assert plugin._flips_question(self._card(42, "Reverse")) is True
        assert plugin._delays_for(self._card(42, "Card 1")) == (True, 7000, 3000)
        plugin.on_disable(ctx)

    def test_a_decks_own_row_wins_over_a_cards(self, gui_hooks, monkeypatch):
        rows = {"1": {"delay_question_seconds": 5, "delay_answer_seconds": 4}}
        plugin, ctx = self._enabled(monkeypatch, per_deck=rows)

        assert plugin._delays_for(self._card(42, "Reverse")) == (True, 5000, 4000)
        assert plugin._delays_for(self._card(42, "Reverse", did=2)) == (
            True,
            2000,
            3000,
        )
        plugin.on_disable(ctx)

    def test_delays_and_mode_follow_the_note_type(self, gui_hooks, monkeypatch):
        plugin, ctx = self._enabled(monkeypatch)

        assert plugin._delays_for(self._card(42)) == (True, 7000, 3000)
        assert plugin._flips_question(self._card(42)) is False
        assert plugin._delays_for(self._card(7)) == (True, 3000, 3000)
        assert plugin._flips_question(self._card(7)) is True
        plugin.on_disable(ctx)

    def test_a_decks_own_row_still_wins(self, gui_hooks, monkeypatch):
        rows = {
            "1": {"delay_question_seconds": 5, "delay_answer_seconds": 4},
            "2": {"use_global": True},
        }
        plugin, ctx = self._enabled(monkeypatch, per_deck=rows)
        deferring = types.SimpleNamespace(
            id=2, did=2, odid=0, note_type=lambda: {"id": 42}
        )

        assert plugin._delays_for(self._card(42)) == (True, 5000, 4000)
        # A row that defers to the global delays reads the note type's.
        assert plugin._delays_for(deferring) == (True, 7000, 3000)
        plugin.on_disable(ctx)

    def test_a_semi_auto_note_type_does_not_flip_its_question(
        self, gui_hooks, monkeypatch
    ):
        schedule: list = []
        _fake_mw(monkeypatch, schedule, [])
        plugin, ctx = self._enabled(monkeypatch)
        _fake_mw(monkeypatch, schedule, [])
        plugin._on_toggle(True)

        gui_hooks.reviewer_did_show_question.fire(self._card(42))
        assert schedule == []
        gui_hooks.reviewer_did_show_question.fire(self._card(7))
        assert schedule[-1][0] == 3000
        plugin.on_disable(ctx)


class TestSwitchedOff:
    """A note type or card switched off is never flipped; its settings are kept."""

    _card = staticmethod(TestPerNoteType._card)

    @staticmethod
    def _enabled(monkeypatch, schedule, overrides, **extra):
        from omnia.core.components.config.note_types import OVERRIDES_KEY

        _fake_mw(monkeypatch, schedule, [])
        _record_reviewer_eval(monkeypatch)
        section = {
            "delay_question_seconds": 3,
            "wait_for_audio": False,
            OVERRIDES_KEY: overrides,
            **extra,
        }
        ctx = types.SimpleNamespace(
            reading=ReadingPause(),
            plugin_id="auto_flip",
            ease=EasePipeline(),
            settings=AutoFlipSettings.parse_obj(section),
            config=types.SimpleNamespace(raw_section=lambda _id: section),
        )
        plugin = AutoFlipPlugin()
        plugin.on_enable(ctx)
        plugin._on_toggle(True)
        return plugin, ctx

    # Off with settings of its own (9 s), kept but not read: nothing arms at all.
    _OFF_TYPE = {
        "42": {
            "name": "Listening",
            "values": {"delay_question_seconds": 9},
            "enabled": False,
        }
    }

    def test_an_off_note_type_arms_nothing_and_another_flips(
        self, gui_hooks, monkeypatch
    ):
        schedule: list = []
        plugin, ctx = self._enabled(monkeypatch, schedule, self._OFF_TYPE)

        gui_hooks.reviewer_did_show_question.fire(self._card(42))
        gui_hooks.reviewer_did_show_answer.fire(self._card(42))
        assert schedule == []
        assert plugin._delays_for(self._card(42)) == (False, 0, 0)
        # Its own 9 s are kept for when it is switched back on.
        kept = plugin._per_type.for_card(self._card(42))
        assert kept.delay_question_seconds == 9
        gui_hooks.reviewer_did_show_question.fire(self._card(7))
        assert schedule[-1][0] == 3000
        plugin.on_disable(ctx)

    def test_the_runtime_neither_flips_nor_grades_an_off_card(
        self, gui_hooks, monkeypatch
    ):
        from omnia.core.components import services
        from omnia.plugins.reviewing.auto_flip import RUNTIME_SERVICE

        plugin, ctx = self._enabled(monkeypatch, [], self._OFF_TYPE)
        runtime = services.lookup(RUNTIME_SERVICE)

        assert not runtime.flips_question(self._card(42))
        assert not runtime.grades(self._card(42))
        assert runtime.grades(self._card(7))
        plugin.on_disable(ctx)

    def test_its_status_is_off_here(self, gui_hooks, monkeypatch):
        plugin, ctx = self._enabled(monkeypatch, [], self._OFF_TYPE)

        status = plugin._status(self._card(42))
        assert (status.applies, status.state, status.presses) == (
            False,
            "off here",
            None,
        )
        assert plugin._status(self._card(7)).state == "will grade Good"
        plugin.on_disable(ctx)

    def test_a_card_switched_off_under_an_on_note_type(self, gui_hooks, monkeypatch):
        overrides = {
            "42": {
                "name": "Listening",
                "values": {},
                "cards": {"Reverse": {"values": {}, "enabled": False}},
            }
        }
        schedule: list = []
        plugin, ctx = self._enabled(monkeypatch, schedule, overrides)

        gui_hooks.reviewer_did_show_question.fire(self._card(42, "Reverse"))
        assert schedule == []
        gui_hooks.reviewer_did_show_question.fire(self._card(42, "Card 1"))
        assert schedule[-1][0] == 3000
        plugin.on_disable(ctx)

    def test_run_unlisted_off_arms_nothing_on_an_unlisted_note_type(
        self, gui_hooks, monkeypatch
    ):
        listed = {"7": {"name": "Vocab", "values": {}}}
        schedule: list = []
        plugin, ctx = self._enabled(monkeypatch, schedule, listed, run_unlisted=False)

        gui_hooks.reviewer_did_show_question.fire(self._card(42))
        assert schedule == []
        gui_hooks.reviewer_did_show_question.fire(self._card(7))
        assert schedule[-1][0] == 3000
        plugin.on_disable(ctx)

    def test_nothing_stored_flips_as_before(self, gui_hooks, monkeypatch):
        schedule: list = []
        plugin, ctx = self._enabled(monkeypatch, schedule, {})

        gui_hooks.reviewer_did_show_question.fire(self._card(42))
        assert schedule[-1][0] == 3000
        plugin.on_disable(ctx)


class TestWhileSomethingIsRead:
    """``ctx.reading``: neither side moves while a panel is open over the card."""

    def _enabled(self, monkeypatch, card):
        return TestQuestionHold()._enabled(monkeypatch, card)

    def test_the_question_stops_and_is_timed_again_whole(self, gui_hooks, monkeypatch):
        card = types.SimpleNamespace(id=7, did=1, odid=0)
        plugin, ctx, schedule, _calls, _runtime = self._enabled(monkeypatch, card)
        gui_hooks.reviewer_did_show_question.fire(card)
        armed = schedule[-1][2]

        ctx.reading.hold("panel", 7)
        assert armed.stopped and plugin._timer.timer is None

        ctx.reading.release("panel")
        ms, _flip, again = schedule[-1]
        assert ms == 3000 and again is not armed and not again.stopped
        plugin.on_disable(ctx)

    def test_an_answer_shown_under_it_is_not_timed_until_it_closes(
        self, gui_hooks, monkeypatch
    ):
        import aqt

        card = types.SimpleNamespace(id=7, did=1, odid=0)
        plugin, ctx, schedule, calls, _runtime = self._enabled(monkeypatch, card)
        ctx.reading.hold("panel", 7)
        aqt.mw.reviewer.state = "answer"
        gui_hooks.reviewer_did_show_answer.fire(card)
        assert plugin._timer.timer is None

        ctx.reading.release("panel")
        schedule[-1][1]()
        assert ("answer", 3) in calls
        plugin.on_disable(ctx)

    def test_a_question_memory_stages_holds_stays_held(self, gui_hooks, monkeypatch):
        card = types.SimpleNamespace(id=7, did=1, odid=0)
        plugin, ctx, _schedule, _calls, runtime = self._enabled(monkeypatch, card)
        runtime.hold_question(7)

        ctx.reading.hold("panel", 7)
        ctx.reading.release("panel")

        assert plugin._timer.timer is None
        plugin.on_disable(ctx)

    def test_a_step_enter_cancelled_stays_cancelled(self, gui_hooks, monkeypatch):
        card = types.SimpleNamespace(id=7, did=1, odid=0)
        plugin, ctx, _schedule, _calls, _runtime = self._enabled(monkeypatch, card)
        gui_hooks.reviewer_did_show_question.fire(card)
        plugin._timer.cancel_by_enter()

        ctx.reading.hold("panel", 7)
        ctx.reading.release("panel")

        assert plugin._timer.timer is None and plugin._timer.enter_cancelled
        plugin.on_disable(ctx)

    def test_paused_or_switched_off_nothing_starts(self, gui_hooks, monkeypatch):
        card = types.SimpleNamespace(id=7, did=1, odid=0)
        plugin, ctx, schedule, _calls, _runtime = self._enabled(monkeypatch, card)
        plugin._on_toggle(False)
        before = len(schedule)

        ctx.reading.hold("panel", 7)
        ctx.reading.release("panel")
        plugin.on_disable(ctx)
        ctx.reading.hold("panel", 7)
        ctx.reading.release("panel")

        assert len(schedule) == before
