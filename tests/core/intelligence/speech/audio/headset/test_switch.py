"""``ProfileSwitch``: the hold over one switch, fed a timeline of the speakers' profile (a fake
clock stands in for time)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.speech.audio.headset import (
    CALL,
    ELSEWHERE,
    MUSIC,
    ProfileSwitch,
)
from omnia.core.intelligence.speech.audio.headset.switch import (
    CAP_S,
    FALLBACK_S,
    MARGIN_S,
    OPEN_WINDOW_S,
)


class _Clock:
    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock() -> _Clock:
    return _Clock()


@pytest.fixture
def switch(clock) -> ProfileSwitch:
    return ProfileSwitch(clock)


def _feed(switch: ProfileSwitch, clock: _Clock, timeline: list[tuple[float, str]]):
    """Each ``(seconds later, profile)`` seen in turn."""
    for later, profile in timeline:
        clock.now += later
        switch.observe(profile)


class TestTheMicrophoneClosed:
    def test_it_waits_until_the_music_profile_is_back_then_the_margin(
        self, switch, clock
    ):
        switch.begin(CALL, MUSIC)
        _feed(switch, clock, [(1.0, CALL), (1.3, CALL)])

        # Still in its call profile 2.3 s on: held, for as long as the cap allows.
        assert switch.watching
        assert switch.remaining() == pytest.approx(CAP_S - 2.3)

        _feed(switch, clock, [(0.02, MUSIC)])
        assert not switch.watching
        assert switch.remaining() == pytest.approx(MARGIN_S)

        clock.now += MARGIN_S
        assert switch.remaining() == 0.0

    def test_with_no_switch_seen_nothing_waits(self, switch):
        switch.begin(MUSIC, MUSIC)

        assert not switch.watching
        assert switch.remaining() == 0.0

    def test_it_waits_five_minutes_at_most(self, switch, clock):
        switch.begin(CALL, MUSIC)
        _feed(switch, clock, [(CAP_S - 0.1, CALL)])
        assert switch.watching

        _feed(switch, clock, [(0.1, CALL)])

        assert CAP_S == 300.0
        assert switch.remaining() == 0.0
        assert switch.cut == "the switch was not seen over"

    def test_the_output_changing_ends_the_wait_at_once(self, switch, clock):
        switch.begin(CALL, MUSIC)
        _feed(switch, clock, [(0.5, ELSEWHERE)])

        assert switch.remaining() == 0.0
        assert switch.cut == "the output changed"


class TestTheMicrophoneKeptOpen:
    def test_it_waits_until_the_call_profile_is_reached_then_the_margin(
        self, switch, clock
    ):
        switch.begin(MUSIC, CALL)
        _feed(switch, clock, [(0.4, MUSIC), (0.4, CALL)])

        assert switch.remaining() == pytest.approx(MARGIN_S)

    def test_an_output_that_never_leaves_its_music_profile_is_waited_on_briefly(
        self, switch, clock
    ):
        switch.begin(MUSIC, CALL)
        _feed(switch, clock, [(OPEN_WINDOW_S, MUSIC)])

        assert switch.remaining() == 0.0
        assert switch.cut == "the output never left its music profile"


class TestNothingToRead:
    def test_it_waits_the_fixed_time(self, switch, clock):
        switch.begin(None, MUSIC)

        assert FALLBACK_S == 0.8
        assert not switch.watching
        assert switch.remaining() == pytest.approx(FALLBACK_S)
        clock.now += FALLBACK_S
        assert switch.remaining() == 0.0

    def test_a_read_failing_midway_falls_back_from_the_switchs_start(
        self, switch, clock
    ):
        switch.begin(CALL, MUSIC)
        _feed(switch, clock, [(0.5, None)])

        assert switch.remaining() == pytest.approx(FALLBACK_S - 0.5)

    def test_stopped_nothing_is_held(self, switch):
        switch.begin(CALL, MUSIC)
        switch.stop()

        assert switch.remaining() == 0.0
