"""The room's own colour, taken out of a frame by its level over the floor (ADR-117)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.speech.listening.activity.robust.room_colour import (
    MIN_VOICE_SHARE,
    RoomColour,
)
from omnia.core.intelligence.speech.listening.features import SpectralShape

FAN = SpectralShape(voice_ratio=0.5, flatness=0.6)


def _room(*shapes: SpectralShape) -> RoomColour:
    room = RoomColour()
    for shape in shapes:
        room.learn(shape)
    return room


class TestLearning:
    def test_unknown_until_a_room_frame_is_seen(self):
        room = RoomColour()

        assert not room.known
        assert room.unmixed(0.4, 0.7, 3.0) == (0.4, 0.7)

    def test_the_first_frames_are_averaged(self):
        room = _room(
            SpectralShape(voice_ratio=0.4, flatness=0.5),
            SpectralShape(voice_ratio=0.6, flatness=0.7),
        )

        # At 0 dB (the floor) the frame is the room: the room's colour comes back.
        assert room.unmixed(0.6, 0.5, 0.0) == pytest.approx((0.6, 0.5))


class TestUnmixing:
    def test_a_loud_frame_is_judged_as_itself(self):
        flatness, ratio = _room(FAN).unmixed(0.2, 0.9, 40.0)

        assert (flatness, ratio) == pytest.approx((0.2, 0.9), abs=1e-3)

    def test_near_the_floor_the_rooms_colour_is_taken_out(self):
        # 6 dB over a fan: three quarters voice. The mixture looks flat and spread; the voice
        # inside it does not.
        flatness, ratio = _room(FAN).unmixed(0.42, 0.7, 6.0)

        assert flatness < 0.42 and ratio > 0.7
        assert flatness == pytest.approx((0.42 - 0.25 * 0.6) / 0.75, abs=0.01)

    def test_at_the_floor_the_share_is_never_below_half(self):
        flatness, _ratio = _room(FAN).unmixed(0.6, 0.5, 0.0)

        assert MIN_VOICE_SHARE == 0.5
        assert flatness == pytest.approx(0.6)
