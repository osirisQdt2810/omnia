"""``SpeechEdges``: the silence before and after the speech is cut, with a margin, never more."""

from __future__ import annotations

import math
import random

from omnia.core.intelligence.providers.stt.upload.edges import (
    LEAD_MARGIN,
    TAIL_MARGIN,
    Span,
    SpeechEdges,
)

RATE = 16000


def _quiet(noise: random.Random, seconds: float, floor: int) -> list[int]:
    return [noise.randint(-floor, floor) for _ in range(int(RATE * seconds))]


def _take(before: float, speech: float, after: float, floor: int = 6) -> list[int]:
    noise = random.Random(1)
    word = [
        int(6000 * math.sin(2 * math.pi * 300 * i / RATE))
        for i in range(int(RATE * speech))
    ]
    return _quiet(noise, before, floor) + word + _quiet(noise, after, floor)


class TestSpeechEdges:
    def test_the_wait_before_and_the_end_silence_are_cut_with_their_margins(self):
        samples = _take(2.0, 0.8, 3.0)

        span = SpeechEdges(RATE).span(samples)

        assert abs(span.start - (2.0 - LEAD_MARGIN) * RATE) <= RATE * 0.02
        assert abs(span.end - (2.8 + TAIL_MARGIN) * RATE) <= RATE * 0.02

    def test_a_click_long_before_the_speech_does_not_keep_the_wait(self):
        rate = 16000
        click, wait = [9000] * 160, [20, -20] * (rate * 2)
        word = [6000, -6000] * (rate // 4)
        samples = click + wait + word + [20, -20] * (rate // 2)
        began = (len(click) + len(wait)) / rate

        assert SpeechEdges(rate).span(samples).start == 0
        kept = SpeechEdges(rate).span(samples, began)

        assert kept.start == int(began * rate) - int(LEAD_MARGIN * rate)
        assert kept.end >= len(click) + len(wait) + len(word)

    def test_a_start_past_the_speech_cuts_nothing_more(self):
        rate = 16000
        samples = [6000, -6000] * (rate // 4) + [20, -20] * rate

        assert SpeechEdges(rate).span(samples, 9.0) == SpeechEdges(rate).span(samples)

    def test_a_soft_sound_inside_the_speech_is_never_cut(self):
        samples = _take(1.0, 0.5, 0.0) + _take(0.0, 0.0, 0.7) + _take(0.0, 0.5, 2.0)

        span = SpeechEdges(RATE).span(samples)

        assert span.start < 1.0 * RATE and span.end > 2.7 * RATE

    def test_a_take_with_nothing_spoken_is_kept_whole(self):
        samples = _take(3.0, 0.0, 0.0)

        assert SpeechEdges(RATE).span(samples) == Span(0, len(samples))

    def test_a_cut_that_saves_too_little_is_not_made(self):
        samples = _take(0.1, 1.0, 0.1)

        assert SpeechEdges(RATE).span(samples) == Span(0, len(samples))

    def test_an_empty_take_is_its_own_span(self):
        assert SpeechEdges(RATE).span([]) == Span(0, 0)
