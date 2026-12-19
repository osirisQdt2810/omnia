"""The listening chip's live meter: five dots up to the start level, and one line of why."""

from __future__ import annotations

from omnia.core.intelligence.speech.listening import SILENCE_DB, MeterReading
from omnia.plugins.reviewing.voice_answer.panel import MeterChip

FLOOR, START = -60.0, -50.0


def _reading(level: float, *, voiced: bool = False) -> MeterReading:
    return MeterReading(level, FLOOR, START, voiced)


class TestTheDots:
    def test_the_room_is_empty_and_the_start_level_is_full(self):
        assert MeterChip.dots(_reading(FLOOR)) == "○○○○○"
        assert MeterChip.dots(_reading(START)) == "●●●●●"
        assert MeterChip.dots(_reading(-20.0)) == "●●●●●"

    def test_half_way_is_half_full(self):
        assert MeterChip.dots(_reading(-55.0)) == "●●●○○"

    def test_digital_silence_lights_nothing(self):
        assert MeterChip.dots(_reading(SILENCE_DB)) == "○○○○○"


class TestWhy:
    def test_digital_silence_says_no_sound_comes(self):
        assert "No sound comes" in MeterChip.why(_reading(SILENCE_DB))

    def test_too_quiet_says_how_to_start(self):
        assert "Too quiet to start" in MeterChip.why(_reading(-58.0))

    def test_loud_but_not_voice_like_points_at_the_strictness(self):
        assert "Voice strictness" in MeterChip.why(_reading(-40.0))

    def test_a_voice_heard_says_so(self):
        assert "A voice is heard" in MeterChip.why(_reading(-40.0, voiced=True))

    def test_it_names_the_levels(self):
        assert "Level -58 dB; speech starts at -50 dB (room -60 dB)." in MeterChip.why(
            _reading(-58.0)
        )

    def test_the_label_is_listening_and_the_dots(self):
        assert MeterChip().label(_reading(START)) == "Listening… ●●●●●"
