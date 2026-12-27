"""A line recorded, heard and measured, from the page's messages to what the page is told."""

from __future__ import annotations

import types
from pathlib import Path

import pytest

from omnia.core.components import services
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.stt.phonemes import PhonemeTranscript
from omnia.core.intelligence.providers.stt.provider import DetailedTranscript
from omnia.core.intelligence.speech.pronunciation import TakeFile
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.movie_listening.scene.page import SceneLink
from omnia.plugins.samples.sample.movie_listening.shadowing.config import (
    SceneShadowingNoteType,
    SceneShadowingSettings,
)
from omnia.plugins.samples.sample.movie_listening.shadowing.reviewer import (
    MEASURER,
    LineRecorder,
    TakeMeasurer,
)
from omnia.plugins.samples.sample.movie_listening.shadowing.reviewer.measurer import (
    PRACTICE,
)
from omnia.plugins.samples.sample.scope import FeatureScope
from omnia.plugins.samples.sample.shared_features.lesson_walk.reviewer import steps
from tests.plugins.samples.sample.movie_listening.shadowing.takes import LINE, said

_TEXT = "Theo the boat takes two bags"
_LINE = {
    "words": list(LINE.words),
    "starts": list(LINE.starts),
    "start": 0,
    "end": 3,
    "speed": 1,
}


class _Scene:
    """A film card on screen, Voice Answer's practice, a sounds model and the page."""

    def __init__(
        self, monkeypatch, folder: Path, entry: SceneShadowingNoteType
    ) -> None:
        self.told: list[dict] = []
        self.jobs: list = []
        self.played: list = []
        self.asked: list = []
        self.report = None
        self.cancelled = self.released = self.warmed = 0
        self.words: object = DetailedTranscript(_TEXT, said(_TEXT))
        self.sounds: object = PhonemeTranscript(())
        self.reviewer = types.SimpleNamespace(card=types.SimpleNamespace(id=7))
        window = types.SimpleNamespace(reviewer=self.reviewer)
        for name, value in {
            "main_window": lambda: window,
            "current_card": lambda: self.reviewer.card,
            "card_note_type_name": lambda _c: "Film",
            "run_in_background": self._run,
            "stop_card_audio": lambda: None,
            "play_audio_files": self.played.extend,
        }.items():
            monkeypatch.setattr(anki_compat, name, value)
        monkeypatch.setattr(
            SceneLink,
            "tell",
            lambda _s, kind, **v: self.told.append({"type": kind, **v}),
        )
        scope = FeatureScope(SceneShadowingSettings(), {"Film": entry})
        ctx = types.SimpleNamespace(
            providers=types.SimpleNamespace(stt=self._sounds_model)
        )
        self.folder = folder
        take = TakeFile("omnia-take-test-", folder)
        self.measurer = TakeMeasurer(ctx, SceneLink(scope), take)
        self.recorder = LineRecorder(SceneLink(scope), self.measurer, take)
        self.measurer.publish()
        services.provide(PRACTICE, self)

    # --- Voice Answer's practice, and the two models
    def record(self, report):
        self.report = report
        report({"phase": "listening", "done": False})
        return self._release

    def _release(self):
        self.released += 1

    def cancel(self):
        self.cancelled += 1

    def model(self):
        if isinstance(self.words, RuntimeError):
            raise self.words
        return self

    def _sounds_model(self, **choice):
        self.chosen = choice
        return self

    def warm(self):
        self.warmed += 1

    def says(self, transcript, answer):
        self.asked.append((transcript, answer))
        return True

    def transcribe_detailed(self, take, *, mime, language):
        assert (mime, language) == ("audio/wav", "en")
        return self._given(self.words)

    def transcribe_phonemes(self, take, *, mime, language, reference):
        assert reference == LINE.text
        return self._given(self.sounds)

    @staticmethod
    def _given(value):
        if isinstance(value, Exception):
            raise value
        return value

    def _run(self, op, *, on_success, on_failure, uses_collection):
        assert uses_collection is False

        def finish():
            try:
                result = op()
            except Exception as exc:
                on_failure(exc)
            else:
                on_success(result)

        self.jobs.append(finish)

    # --- the page
    def open(self) -> None:
        """Shadowing is opened: its first line is asked, and the models wake."""
        self.send("line", index=0, line=_LINE)
        self.finish()

    def send(self, op, **data):
        handler = self.recorder.handlers()[op]
        return handler({"card_id": 7, **data}, self.reviewer)

    def take(self, audio: bytes = b"RIFF", index: int = 0, **update) -> None:
        self.send("record", index=index, line=_LINE)
        self.report({"phase": "idle", "done": True, "audio": audio, **update})

    def finish(self) -> None:
        while self.jobs:
            self.jobs.pop(0)()

    def files(self) -> list[Path]:
        return list(self.folder.iterdir())

    @property
    def states(self) -> list[str]:
        return [message["state"] for message in self.told]


@pytest.fixture
def scene(monkeypatch, tmp_path):
    def made(**settings) -> _Scene:
        return _Scene(
            monkeypatch, tmp_path, SceneShadowingNoteType(enabled=True, **settings)
        )

    yield made
    for name in (PRACTICE, MEASURER):
        services.revoke(name)


class TestRecording:
    def test_a_line_is_recorded_heard_and_told(self, scene):
        film = scene()

        assert film.send("record", index=0, line=_LINE) == {"ok": True}
        film.report({"phase": "recording", "done": False})
        film.send("stop")
        film.report({"phase": "idle", "done": True, "audio": b"RIFF"})
        assert film.states == ["listening", "recording", "measuring"]
        film.finish()

        last = film.told[-1]
        assert (last["state"], last["right"], last["pending"]) == (
            "result",
            True,
            False,
        )
        assert last["result"]["completeness"]["got"] == 6
        assert film.released == 1 and film.asked == [(_TEXT, LINE.text)]

    @pytest.mark.parametrize(
        ("update", "state"),
        [({"audio": b""}, "nothing"), ({"error": "no microphone"}, "failed")],
    )
    def test_nothing_said_and_a_microphone_that_fails(self, scene, update, state):
        film = scene()
        film.take(**update)

        assert film.states[-1] == state and film.files() == []

    def test_one_that_was_dropped_is_no_news(self, scene):
        film = scene()
        film.send("record", index=0, line=_LINE)
        film.send("drop")
        film.report({"phase": "idle", "done": True, "audio": b"RIFF"})

        assert film.cancelled == 1 and film.states == ["listening"]

    def test_without_voice_answer_or_from_another_screen_it_does_not_start(self, scene):
        film = scene()
        handler = film.recorder.handlers()["record"]
        assert handler({"card_id": 7}, object()) == {"ok": False}
        services.revoke(PRACTICE)

        assert film.send("record", index=0, line=_LINE) == {"ok": False}


class TestTheRecording:
    def test_it_can_be_played_until_the_next_line(self, scene):
        film = scene()
        assert film.send("play") == {"ok": False}
        film.take()
        assert film.send("play") == {"ok": True}
        (file,) = film.files()
        assert film.played == [str(file)]

        film.send("line", index=0, line=_LINE)
        assert film.files() == [file], "the same line, played again"
        film.send("line", index=1, line=_LINE)

        assert film.files() == [] and film.send("play") == {"ok": False}

    def test_there_is_one_at_a_time_and_none_after_the_card(self, scene):
        film = scene()
        film.take(b"RIFF1")
        film.take(b"RIFF2")
        assert [f.read_bytes() for f in film.files()] == [b"RIFF2"]

        film.recorder.forget()

        assert film.files() == []

    def test_only_to_listen_to_oneself_no_model_is_asked(self, scene):
        film = scene(measures=False, sounds_model="s")
        film.take()

        assert film.states[-1] == "kept" and film.jobs == []


class TestWakingTheModels:
    def test_both_are_loaded_once_when_shadowing_is_opened(self, scene):
        film = scene(sounds_model="s")
        film.open()
        assert film.warmed == 2
        film.send("line", index=1, line=_LINE)

        assert film.jobs == [], "they are loaded: not again at each line"

    def test_only_the_ones_that_will_be_asked(self, scene):
        film = scene()
        film.open()
        assert film.warmed == 1
        only_listening = scene(measures=False, sounds_model="s")
        only_listening.open()

        assert only_listening.warmed == 0

    def test_a_model_that_is_not_set_up_is_told_with_the_take_not_here(self, scene):
        film = scene()
        film.words = RuntimeError("no key")
        film.open()

        assert film.told == [] and film.warmed == 0


class TestMeasuring:
    def test_the_sounds_follow_the_words(self, scene):
        film = scene(sounds_model="s", sounds_provider="custom:home")
        film.take()
        assert film.chosen == {
            "provider": "custom:home",
            "model": "s",
            "mode": "",
            "sounds": True,
        }, "without ``sounds`` the hub gives a model that hears words"
        words, sounds = film.jobs
        words()
        assert (film.told[-1]["pending"], film.told[-1]["result"]["sounds"]) == (
            True,
            None,
        )
        sounds()

        assert film.told[-1]["pending"] is False and film.states[-1] == "result"

    def test_sounds_that_come_first_wait_for_the_words(self, scene):
        film = scene(sounds_model="s")
        film.take()
        film.jobs.pop()()
        assert film.states[-1] == "measuring"
        film.finish()

        assert film.states[-1] == "result" and film.told[-1]["pending"] is False

    def test_a_sounds_model_that_fails_leaves_the_rest(self, scene):
        film = scene(sounds_model="s")
        film.sounds = ProviderError("too old")
        film.take()
        film.finish()

        last = film.told[-1]
        assert (last["state"], last["pending"], last["no_sounds"]) == (
            "result",
            False,
            "too old",
        )

    @pytest.mark.parametrize("words", [ProviderError("busy"), RuntimeError("no key")])
    def test_a_speech_model_that_fails_is_told(self, scene, words):
        film = scene()
        film.words = words
        film.take()
        film.finish()

        assert film.states[-1] == "failed" and film.told[-1]["error"] == str(words)

    def test_only_noise_is_nothing(self, scene):
        film = scene()
        film.words = DetailedTranscript(" ")
        film.take()
        film.finish()

        assert film.states[-1] == "nothing"

    def test_late_results_of_a_take_said_again_or_a_card_gone_are_no_news(self, scene):
        film = scene()
        film.take()
        late = film.jobs.pop()
        film.take()
        told = len(film.told)
        late()
        film.reviewer.card = types.SimpleNamespace(id=8)
        film.finish()

        assert len(film.told) == told


class TestSaidWhileVoiceAnswerListens:
    def test_the_one_who_asks_the_lines_hands_the_recording_over(self, scene):
        assert steps.MEASURER == MEASURER
        film = scene()
        film.send("line", index=2, line=_LINE)

        services.lookup(MEASURER).measure(film.reviewer.card, 2, b"RIFF")
        film.finish()

        assert film.states == ["measuring", "result"]

    def test_a_line_the_page_does_not_ask_now_is_left(self, scene):
        film = scene()
        film.send("line", index=2, line=_LINE)

        film.measurer.measure(film.reviewer.card, 1, b"RIFF")

        assert film.told == [] and film.files() == []
