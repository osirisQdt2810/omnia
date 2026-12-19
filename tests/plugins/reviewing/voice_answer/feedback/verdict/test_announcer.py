"""``feedback/verdict/announcer``: the verdict clip and its pause, put in front of the answer's
sounds through Anki's ``reviewer_will_play_answer_sounds``."""

from __future__ import annotations

import random
from pathlib import Path
from types import SimpleNamespace

from omnia.plugins.reviewing.voice_answer.cards.spoken_verdict import (
    SpokenVerdictSetup,
)
from omnia.plugins.reviewing.voice_answer.feedback.verdict import (
    VerdictAnnouncer,
    VerdictClips,
)
from tests.plugins.reviewing.voice_answer.feedback.verdict.test_clips import _FOLDER
from tests.plugins.reviewing.voice_answer.feedback.verdict.test_judge import (
    _long,
    _short,
)

_CARD = SimpleNamespace(id=7)


def _announcer(tmp_path: Path, result, **setup) -> VerdictAnnouncer:
    settings = SimpleNamespace(
        say_verdict=setup.get("say", True),
        verdict_pause_seconds=setup.get("pause", 1.0),
        verdict_when_correct=setup.get("when_correct", False),
    )
    return VerdictAnnouncer(
        lambda card: result,
        lambda card: SpokenVerdictSetup.of(settings),
        VerdictClips(_FOLDER, tmp_path, random.Random(3)),
        lambda path: ("tag", Path(path).name),
    )


class TestTheHook:
    def test_a_wrong_answer_is_said_then_the_pause_then_the_card_s_audio(
        self, tmp_path
    ):
        sounds = ["card-audio"]
        _announcer(tmp_path, _short("pounced")).answer_sounds(_CARD, sounds)

        (kind, clip), pause, rest = sounds[0], sounds[1], sounds[2:]
        assert kind == "tag" and clip in {
            n for n, _w in VerdictClips.WORDS["incorrect"]
        }
        assert pause == ("tag", "silence-1000ms.wav") and rest == ["card-audio"]

    def test_it_plays_when_the_deck_does_not_autoplay(self, tmp_path):
        # Anki hands the hook an empty list then, and plays whatever it holds after.
        sounds: list = []
        _announcer(tmp_path, _long(True, False)).answer_sounds(_CARD, sounds)
        assert len(sounds) == 2

    def test_the_pause_follows_the_setting(self, tmp_path):
        sounds: list = []
        _announcer(tmp_path, _short("x"), pause=2.5).answer_sounds(_CARD, sounds)
        assert sounds[1] == ("tag", "silence-2500ms.wav")

    def test_a_correct_answer_is_said_only_when_asked(self, tmp_path):
        quiet: list = []
        _announcer(tmp_path, _short("pounce")).answer_sounds(_CARD, quiet)
        said: list = []
        _announcer(tmp_path, _short("pounce"), when_correct=True).answer_sounds(
            _CARD, said
        )
        assert quiet == []
        assert said[0][1] in {n for n, _w in VerdictClips.WORDS["correct"]}

    def test_no_answer_is_said(self, tmp_path):
        sounds: list = []
        _announcer(tmp_path, _short("")).answer_sounds(_CARD, sounds)
        assert sounds[0][1] in {"no-answer.mp3", "didnt-hear.mp3"}

    def test_off_or_no_spoken_answer_says_nothing(self, tmp_path):
        off: list = []
        _announcer(tmp_path, _short("x"), say=False).answer_sounds(_CARD, off)
        none: list = []
        _announcer(tmp_path, None).answer_sounds(_CARD, none)
        assert off == [] and none == []

    def test_a_verdict_that_cannot_be_written_leaves_the_audio_alone(self, tmp_path):
        blocked = tmp_path / "file"
        blocked.write_text("not a folder")
        announcer = VerdictAnnouncer(
            lambda card: _short("x"),
            lambda card: SpokenVerdictSetup(say=True),
            VerdictClips(_FOLDER, blocked / "cache"),
            lambda path: path,
        )
        sounds = ["card-audio"]
        announcer.answer_sounds(_CARD, sounds)
        assert sounds == ["card-audio"]
