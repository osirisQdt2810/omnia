"""When the side's own audio has ended: Anki's clips, its queue, and the template's audio."""

from __future__ import annotations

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
