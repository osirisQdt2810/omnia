"""When the side's own audio has ended: Anki's clips, its queue, and the template's audio."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.plugins.reviewing.voice_answer.listening.audio_gate import (
    QuestionAudioGate,
)


class _Rig:
    def __init__(self) -> None:
        self.queued = False
        self.gate = QuestionAudioGate(still_playing=lambda: self.queued)
        self.heard: list[str] = []
        self.gate.subscribe(
            lambda: self.heard.append("quiet"), lambda: self.heard.append("busy")
        )


class TestAnkisClips:
    def test_a_question_without_sounds_is_quiet_at_once(self):
        rig = _Rig()

        rig.gate.question_sounds(object(), [])

        assert rig.gate.quiet

    def test_a_question_with_sounds_is_busy_until_the_last_clip_ends(self):
        rig = _Rig()
        rig.gate.question_sounds(object(), ["a.mp3", "b.mp3"])
        rig.gate.on_will_play_tags(["a.mp3", "b.mp3"], "question", None)
        assert not rig.gate.quiet

        rig.queued = True  # the first clip ended; the second is queued
        rig.gate.clip_ended(None)
        assert not rig.gate.quiet and rig.heard == []

        rig.queued = False
        rig.gate.clip_ended(None)
        assert rig.gate.quiet and rig.heard == ["quiet"]

    def test_a_clip_started_later_is_busy_again(self):
        # The learner pressed R to hear the question again.
        rig = _Rig()
        rig.gate.question_sounds(object(), [])

        rig.gate.clip_started(None)

        assert not rig.gate.quiet and rig.heard == ["busy"]


class TestTheTemplatesAudio:
    def test_media_busy_then_idle(self):
        rig = _Rig()
        rig.gate.question_sounds(object(), [])

        rig.gate.media_busy({}, None)
        assert not rig.gate.quiet

        rig.gate.media_idle({}, None)
        assert rig.gate.quiet and rig.heard == ["busy", "quiet"]

    def test_idle_template_audio_is_not_quiet_while_a_clip_still_plays(self):
        rig = _Rig()
        rig.gate.question_sounds(object(), ["a.mp3"])
        rig.gate.on_will_play_tags(["a.mp3"], "question", None)
        rig.gate.media_busy({}, None)

        rig.gate.media_idle({}, None)

        assert not rig.gate.quiet and rig.heard == ["busy"]

    def test_a_new_question_forgets_the_last_ones_template_audio(self):
        rig = _Rig()
        rig.gate.media_busy({}, None)

        rig.gate.question_sounds(object(), [])

        assert rig.gate.quiet


class TestTheAnswerSide:
    def test_an_answer_with_sounds_is_busy_until_they_end(self):
        rig = _Rig()
        rig.gate.media_busy(
            {}, None
        )  # the question's template audio, gone with its page

        rig.gate.answer_sounds(object(), ["back.mp3"])
        rig.gate.on_will_play_tags(["back.mp3"], "answer", None)
        assert not rig.gate.quiet

        rig.gate.clip_ended(None)
        assert rig.gate.quiet and rig.heard == ["busy", "quiet"]

    def test_every_listener_is_told(self):
        rig = _Rig()
        also: list[str] = []
        rig.gate.subscribe(lambda: also.append("quiet"), lambda: also.append("busy"))

        rig.gate.media_busy({}, None)
        rig.gate.media_idle({}, None)

        assert rig.heard == also == ["busy", "quiet"]


def _clip(name: str) -> SimpleNamespace:
    return SimpleNamespace(filename=name)


class TestWhoseAudio:
    """What Omnia names just before playing it is its own; everything else is the card's."""

    def _omnia_plays(self, rig: _Rig, name: str = "right.wav") -> None:
        rig.gate.own_clip(name)
        rig.gate.clip_started(_clip(name))

    def test_a_named_clip_is_omnias(self):
        rig = _Rig()
        self._omnia_plays(rig)
        assert (rig.gate.quiet, rig.gate.card_quiet) == (False, True)

        rig.gate.clip_ended()
        assert rig.gate.quiet and rig.gate.card_quiet

    @pytest.mark.parametrize("tag", [_clip("a.mp3"), None])
    def test_any_other_clip_is_the_cards(self, tag):
        rig = _Rig()

        rig.gate.clip_started(tag)

        assert not rig.gate.card_quiet

    def test_the_templates_own_audio_is_the_cards_even_under_omnias(self):
        rig = _Rig()
        self._omnia_plays(rig)

        rig.gate.media_busy()
        assert not rig.gate.card_quiet

    def test_the_same_file_again_is_the_cards(self):
        rig = _Rig()
        self._omnia_plays(rig, "word.mp3")
        rig.gate.clip_ended()

        rig.gate.clip_started(_clip("word.mp3"))

        assert not rig.gate.card_quiet

    def test_a_replay_that_cuts_omnias_clip_is_the_cards(self):
        rig = _Rig()
        self._omnia_plays(rig)
        rig.queued = (
            True  # R: the card's clip waits for the cut one to be reported ended
        )
        rig.gate.clip_ended()
        rig.queued = False

        rig.gate.clip_started(_clip("a.mp3"))

        assert not rig.gate.card_quiet

    def test_a_silence_put_in_front_of_omnias_clip_goes_with_it(self):
        # A headset still switching: the player starts a silence first, the clip queued.
        rig = _Rig()
        rig.gate.own_clip("right.wav")
        rig.queued = True
        rig.gate.clip_started(_clip("silence.wav"))
        assert rig.gate.card_quiet

        rig.queued = False
        rig.gate.clip_started(_clip("right.wav"))
        assert rig.gate.card_quiet

    def test_a_side_shown_forgets_what_was_named(self):
        rig = _Rig()
        rig.gate.own_clip("right.wav")

        rig.gate.on_will_play_tags([_clip("right.wav")], "answer", None)
        assert not rig.gate.card_quiet
        rig.gate.clip_started(_clip("right.wav"))

        assert not rig.gate.card_quiet
