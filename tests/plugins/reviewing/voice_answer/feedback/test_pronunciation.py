"""The Pronunciation check, headless: the kept take, the panel's steps, and what it never does.

The bridge runs background work inline; the provider hub is a fake whose speech models answer
from a table; the take is written under ``tmp_path``.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.stt.provider import (
    DetailedTranscript,
    TimedWord,
    Transcript,
)
from omnia.core.intelligence.speech.pronunciation import TakeFile
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.check_options import (
    StoredCheckOptions,
)
from omnia.plugins.reviewing.voice_answer.feedback.pronunciation import (
    PronunciationCheck,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    HINTS,
    HintAids,
    HintCard,
)
from omnia.plugins.reviewing.voice_answer.matching.sounds import DEFAULT_RULE
from omnia.plugins.reviewing.voice_answer.panel.pronunciation_view import (
    PronunciationView,
)
from tests.plugins.reviewing.voice_answer.voice_fakes import FakeBridge, FakeCard

EXPECTED = "I thought it was a beautiful day"


def _words(text: str, unsure: str = "") -> tuple[TimedWord, ...]:
    return tuple(
        TimedWord(w, i * 0.3, i * 0.3 + 0.25, 0.3 if w == unsure else 0.95)
        for i, w in enumerate(text.split())
    )


class _Stt:
    def __init__(self, name: str, model: str, hears: dict[bytes, str]) -> None:
        self.name, self.model, self.hears = name, model, hears
        self.calls: list[tuple[bytes, str, str]] = []
        #: The prompt it was asked to send (``with_prompt``), once per transcription.
        self.prompts: list[str] = []

    def with_prompt(self, prompt: str):
        self.prompts.append(prompt)
        return self

    def pending_download(self) -> str:
        return ""

    def transcribe(self, audio, *, mime="audio/wav", language=""):
        """What grading's hint hears (a level in Fit to the answer)."""
        self.calls.append((audio, mime, language))
        return Transcript(self.hears.get(audio, ""), 0.8, "en")

    def transcribe_detailed(self, audio, *, mime="audio/wav", language=""):
        self.calls.append((audio, mime, language))
        text = self.hears.get(audio, "")
        return DetailedTranscript(
            text, _words(text, "taught"), 0.8, "en", self.model, 2.0
        )


class _Tts:
    audio_ext = "mp3"

    def __init__(self) -> None:
        self.spoken: list[tuple[str, str, object]] = []

    def synthesize(self, text, *, lang=None, voice=None, speed=1.0):
        self.spoken.append((text, lang, voice))
        return b"SYNTH:" + text.encode()


class _Hub:
    """The plugin's provider view: ``stt()`` is the grading model, pins pick another."""

    def __init__(self, *, synthetic_heard: str = EXPECTED) -> None:
        self.tts_provider = _Tts()
        self.grading = _Stt(
            "faster_whisper",
            "small.en",
            {
                b"RIFF-take": "I taught it was a beautiful day",
                b"SYNTH:" + EXPECTED.encode(): synthetic_heard,
            },
        )
        self.bigger: dict[str, _Stt] = {}
        self.stt_calls: list[tuple[str, str]] = []
        #: The mode each call named (``X-Omnia-Mode``), in the order of :attr:`stt_calls`.
        self.stt_modes: list[str] = []

    def stt(self, *, provider="", model="", mode="", sounds=False):
        self.stt_calls.append((provider, model))
        self.stt_modes.append(mode)
        if not provider and not model:
            return self.grading
        return self.bigger.setdefault(
            model,
            _Stt(provider, model, {b"RIFF-take": EXPECTED}),
        )

    def tts(self, *, provider="", voice=""):
        return self.tts_provider

    def endpoints(self):
        return ["custom:infer"]

    def endpoint_models(self, endpoint, kind):
        return []

    def preset_choice(self, kind):
        from omnia.core.intelligence.providers.presets import AIChoice

        # Voice Answer's own speech-to-text choice (distinct from the grading model), for the
        # re-check's "nothing stored, follow my own choice" fallback.
        return AIChoice("openai", "whisper-1")

    def offered(self, kind, registry):
        """As a fresh profile's hub: no OpenAI speech key set, so it is not offered."""
        from omnia.core.components.config.models import (
            LLMSettings,
            STTSettings,
            TTSSettings,
        )
        from omnia.core.intelligence.providers.hub.views import ProviderOffer

        offer = ProviderOffer(LLMSettings(), TTSSettings(), STTSettings())
        return offer.registry(kind, registry)

    def resolve_auto_voice(self, lang, *, reason=""):
        if lang == "en":
            return "edge_tts", "en-US-AriaNeural"
        raise ProviderError("no voice")


class _Cards:
    """Voice Answer's CardReader as the check reads it: the card's level, its hints over the
    expected answer, its own speech model and its Scoring model."""

    def __init__(self, scorer=None, level="off", pin=None, method="words") -> None:
        self.scorer, self._level, self.pin = scorer, level, dict(pin or {})
        self.method = method
        #: Each level a hint was built for, in order.
        self.hinted: list[str] = []

    def level(self, card):
        return self._level

    def hint(self, card, strength=None):
        level = strength or self._level
        self.hinted.append(level)
        return HINTS.build(
            level, HintCard(expected=EXPECTED, language="en"), self.aids(card)
        )

    def speech_pin(self, card):
        return dict(self.pin)

    def aids(self, card):
        return HintAids(scorer=self.scorer)

    def scoring_method(self, card):
        return self.method

    def sound_rule(self, card):
        return DEFAULT_RULE


class _Env:
    def __init__(
        self, tmp_path: Path, *, settings=None, side="answer", hub=None, **extra
    ) -> None:
        self.bridge = FakeBridge(FakeCard(7), side=side)
        self.hub = hub or _Hub()
        self.played: list[str] = []
        self.clips: list[tuple[bytes, str]] = []
        self.take = TakeFile("omnia-take-test-", tmp_path)
        self.available: list[bool] = []
        self.remembered: list = []
        self.options: list = []
        if "scorer" in extra:
            # A Scoring model is the card's: read through what the card's settings say.
            self.cards = _Cards(
                extra.pop("scorer"), level=extra.pop("level", "acoustic")
            )
            extra["cards"] = lambda: self.cards
        self.check = PronunciationCheck(
            settings or VoiceAnswerSettings(),
            bridge=self.bridge,
            providers=lambda: self.hub,
            expected=lambda card: EXPECTED,
            play_file=self.played.append,
            play_audio=lambda data, ext: self.clips.append((data, ext)),
            take=self.take,
            on_available=self.available.append,
            remember_choice=self.remembered.append,
            remember_options=self.options.append,
            **extra,
        )

    def payload(self) -> dict:
        """The last panel drawn, read back from its RENDER snippet."""
        for js in reversed(self.bridge.evals):
            if "omnia-pron-panel" in js and "})(" in js and '"labels"' in js:
                # Drawn after Anki's render: the snippet sits inside VoiceView.after_render.
                body = js.removesuffix("\n});")
                return json.loads(body.rsplit("})(", 1)[1].rsplit(");", 1)[0])
        raise AssertionError("no panel was drawn")


@pytest.fixture
def env(tmp_path) -> _Env:
    environment = _Env(tmp_path)
    environment.check.keep(7, b"RIFF-take", "en")
    return environment


class TestTheTake:
    def test_a_card_with_no_answer_to_check_against_keeps_no_recording(self, tmp_path):
        """In Auto mode every card listens; a take kept where no check can use it was the
        learner's voice on disk for nothing."""
        environment = _Env(tmp_path)
        environment.check._expected = lambda card: "  "

        environment.check.keep(7, b"RIFF-take", "en")

        assert not environment.take.holds(7)
        assert environment.check.answer_js(FakeCard(7)) == ""

    def test_a_take_is_kept_in_the_temp_folder_for_its_card(self, env):
        assert env.take.holds(7)
        assert Path(env.take.path).read_bytes() == b"RIFF-take"

    def test_a_take_on_the_answer_side_draws_no_button_on_the_card(self, env):
        # The bottom bar's 🗣 opens the check; a button on the card pushed its content down.
        assert not any("omnia-pron-open" in js for js in env.bridge.evals)

    def test_the_answer_side_offers_the_check_for_the_card_with_a_take_only(self, env):
        assert "omnia-pron-open" not in env.check.answer_js(FakeCard(7))
        assert env.check.available() if hasattr(env.check, "available") else True
        assert env.check.answer_js(FakeCard(8)) == ""

    def test_forget_deletes_the_take(self, env):
        path = env.take.path
        env.check.forget()
        assert not Path(path).exists()
        assert env.check.answer_js(FakeCard(7)) == ""

    def test_a_take_that_cannot_be_written_leaves_no_check(self, tmp_path):
        environment = _Env(tmp_path / "missing-folder")
        environment.check.keep(7, b"RIFF-take", "en")
        assert environment.check.answer_js(FakeCard(7)) == ""


class TestOpening:
    def test_open_hears_the_take_word_by_word_with_the_grading_model(self, env):
        env.check.open()

        assert env.hub.grading.calls == [(b"RIFF-take", "audio/wav", "en")]
        payload = env.payload()
        assert payload["heard"]["model"] == "small.en"
        assert [(w["text"], w["band"]) for w in payload["heard"]["words"]][:2] == [
            ("I", "sure"),
            ("taught", "doubtful"),
        ]
        assert payload["expected"]["score"] == "✗ 6 of 7 words heard right"
        rows = payload["expected"]["rows"]
        assert ("sub", "thought", "taught") in [
            (r["op"], r["expected"], r["heard"]) for r in rows
        ]
        (verdict,) = payload["verdicts"]
        assert verdict["kind"] == "unchecked" and verdict["word"] == "thought"

    def test_the_take_is_transcribed_once_however_often_it_is_opened(self, env):
        env.check.open()
        env.check.close()
        env.check.open()
        assert len(env.hub.grading.calls) == 1

    def test_without_a_take_for_the_card_it_says_so(self, tmp_path):
        environment = _Env(tmp_path)
        environment.check.open()
        assert "answer it by voice first" in environment.bridge.tooltips[-1]

    def test_a_reopened_answer_side_draws_the_open_panel_again(self, env):
        env.check.open()
        assert "omnia-pron-panel" in env.check.answer_js(FakeCard(7))

    def test_a_failure_is_a_line_in_the_panel(self, env):
        def broken(**_kwargs):
            raise ProviderError("speech runtime isn't installed")

        env.hub.stt = broken
        env.check.open()
        assert env.payload()["error"] == "speech runtime isn't installed"


class TestTheSteps:
    def test_replay_plays_the_kept_take(self, env):
        env.check.replay()
        assert env.played == [env.take.path]

    def test_say_speaks_in_the_answers_auto_detect_voice_once(self, env):
        env.check.say("thought")
        env.check.say("thought")
        assert env.hub.tts_provider.spoken == [("thought", "en", "en-US-AriaNeural")]
        assert env.clips == [(b"SYNTH:thought", "mp3")] * 2

    def test_a_clip_that_arrives_after_the_card_changed_is_not_played(self, env):
        env.bridge.defer = True
        env.check.say("thought")
        env.check.forget()
        env.bridge.run_deferred()
        assert env.clips == []

    def test_a_section_with_nothing_stored_follows_voice_answers_own_choice(self, env):
        # Nothing stored (provider and model both blank): follows Voice Answer's own
        # speech-to-text choice (the fake hub's ``preset_choice``), not the grading model.
        env.check.open()
        env.check.recheck("", "")
        assert env.hub.stt_calls[-1] == ("openai", "whisper-1")
        payload = env.payload()
        assert payload["recheck"]["selected"] == {
            "provider": "openai",
            "model": "whisper-1",
            "mode": "",
        }

    def test_the_picker_starts_on_the_last_pick(self, tmp_path):
        environment = _Env(
            tmp_path,
            settings=VoiceAnswerSettings(
                check_provider="custom:infer", check_model="whisper-large-v3"
            ),
        )
        environment.check.keep(7, b"RIFF-take", "en")
        environment.check.open()
        assert environment.payload()["recheck"]["selected"] == {
            "provider": "custom:infer",
            "model": "whisper-large-v3",
            "mode": "",
        }

    def test_a_last_pick_with_no_provider_is_discarded(self, tmp_path):
        # A model with no provider to pair it with is dropped in favour of the model that
        # transcribed the take (Voice Answer's own choice), never guessed at.
        environment = _Env(
            tmp_path, settings=VoiceAnswerSettings(check_model="large-v3")
        )
        environment.check.keep(7, b"RIFF-take", "en")
        environment.check.open()
        assert environment.payload()["recheck"]["selected"] == {
            "provider": "openai",
            "model": "whisper-1",
            "mode": "",
        }

    def test_the_last_pick_is_the_recheck_model(self, tmp_path):
        environment = _Env(
            tmp_path,
            settings=VoiceAnswerSettings(
                check_provider="openai", check_model="whisper-1"
            ),
        )
        environment.check.keep(7, b"RIFF-take", "en")
        environment.check.open()
        environment.check.recheck("", "")
        assert environment.hub.stt_calls[-1] == ("openai", "whisper-1")

    def test_an_explicit_pin_wins_over_the_last_pick(self, tmp_path):
        environment = _Env(
            tmp_path,
            settings=VoiceAnswerSettings(
                check_provider="openai", check_model="whisper-1"
            ),
        )
        environment.check.keep(7, b"RIFF-take", "en")
        environment.check.open()
        environment.check.recheck("custom:infer", "whisper-large-v3")
        assert environment.hub.stt_calls[-1] == ("custom:infer", "whisper-large-v3")

    def test_a_pick_in_the_panel_is_remembered_and_the_next_panel_starts_on_it(
        self, env
    ):
        env.check.open()
        env.check.recheck("custom:infer", "whisper-large-v3", "gpu")
        env.check.keep(7, b"RIFF-take", "en")  # the next take: a fresh check
        env.check.open()

        (remembered,) = env.remembered
        assert remembered.to_values() == {
            "check_provider": "custom:infer",
            "check_model": "whisper-large-v3",
            "check_mode": "gpu",
        }
        assert env.payload()["recheck"]["selected"] == {
            "provider": "custom:infer",
            "model": "whisper-large-v3",
            "mode": "gpu",
        }

    def test_with_no_pick_yet_it_starts_on_the_model_that_heard_the_take(self, env):
        env.check.open()

        assert env.payload()["recheck"]["selected"]["model"] == "whisper-1"
        assert env.remembered == []

    def test_the_picker_offers_cloud_providers_and_endpoints(self, env):
        env.check.open()
        recheck = env.payload()["recheck"]
        providers = {p["id"]: p for p in recheck["sources"]["providers"]}
        # OpenAI has no 🔑 Keys card: with no key set by hand it is a dead end, not offered.
        assert "openai" not in providers
        assert providers["custom:infer"]["label"] == "infer"
        assert recheck["labels"]["provider"] == "Provider"

    def test_a_remote_endpoint_rechecks_with_the_model_it_names(self, env):
        env.check.open()
        env.check.recheck("custom:infer", "  whisper-large-v3 ")
        assert env.hub.stt_calls[-1] == ("custom:infer", "whisper-large-v3")
        payload = env.payload()
        assert payload["rechecks"][0]["model"] == "whisper-large-v3"

    def test_a_recheck_names_the_mode_its_picker_chose(self, env):
        env.check.open()
        env.check.recheck("custom:infer", "whisper-large-v3", "gpu")
        assert env.hub.stt_modes[-1] == "gpu"

    def test_a_mode_omnia_does_not_know_is_left_to_the_server(self, env):
        env.check.open()
        env.check.recheck("custom:infer", "whisper-large-v3", "<b>tpu</b>")

        assert env.hub.stt_modes[-1] == ""
        assert env.payload()["recheck"]["selected"]["mode"] == ""

    def test_an_untouched_picker_rechecks_in_the_stored_mode(self, tmp_path):
        environment = _Env(
            tmp_path,
            settings=VoiceAnswerSettings(
                check_provider="custom:infer",
                check_model="whisper-large-v3",
                check_mode="cpu",
            ),
        )
        environment.check.keep(7, b"RIFF-take", "en")
        environment.check.open()
        starts_on = environment.payload()["recheck"]["selected"]
        environment.check.recheck("", "")

        assert starts_on["mode"] == "cpu"
        assert environment.hub.stt_modes[-1] == "cpu"

    def test_the_mode_picked_in_the_panel_stays_after_the_recheck(self, env):
        env.check.open()
        env.check.recheck("custom:infer", "whisper-large-v3", "gpu")

        assert env.payload()["recheck"]["selected"] == {
            "provider": "custom:infer",
            "model": "whisper-large-v3",
            "mode": "gpu",
        }

    def test_the_probe_hearing_the_synthetic_voice_right_says_practise(self, env):
        env.check.open()
        env.check.probe()
        # The synthetic voice went to the SAME model as the take, as audio/mpeg.
        assert env.hub.grading.calls[-1][1:] == ("audio/mpeg", "en")
        (verdict,) = env.payload()["verdicts"]
        assert verdict["kind"] == "practise"
        assert "Practise" in verdict["line"]

    def test_the_probe_mishearing_the_synthetic_voice_too_blames_the_model(
        self, tmp_path
    ):
        environment = _Env(
            tmp_path, hub=_Hub(synthetic_heard="I taught it was a beautiful day")
        )
        environment.check.keep(7, b"RIFF-take", "en")
        environment.check.open()
        environment.check.probe()
        (verdict,) = environment.payload()["verdicts"]
        assert verdict["kind"] == "hard_for_model"

    def test_steps_wait_while_one_runs(self, env):
        env.bridge.defer = True
        env.check.open()
        env.check.recheck("", "")
        env.check.probe()
        assert len(env.bridge.deferred) == 1
        assert env.payload()["busy"] == "open"

    def test_a_failed_hear_it_leaves_a_running_recheck_busy(self, env):
        env.check.open()
        env.bridge.defer = True
        env.check.recheck("faster_whisper", "medium.en")

        def no_voice(**_kwargs):
            raise ProviderError("no voice set up")

        env.hub.tts = no_voice
        env.check.say("thought")
        op, ok, failed = env.bridge.deferred.pop()  # the 🔊, failing first
        try:
            ok(op())
        except ProviderError as exc:
            failed(exc)

        payload = env.payload()
        assert payload["busy"] == "recheck"
        assert payload["status"] == "Re-checking with medium.en…"
        assert payload["error"] == "no voice set up"
        env.check.recheck(
            "faster_whisper", "large-v3"
        )  # still busy: no second re-check races the first
        assert len(env.bridge.deferred) == 1

    def test_a_failed_recheck_names_its_step(self, env):
        env.check.open()

        def no_model(**_kwargs):
            raise ProviderError("This endpoint has no speech model chosen")

        env.hub.stt = no_model
        env.check.recheck("custom:infer", "")

        assert env.payload()["error"] == (
            "Re-check failed: This endpoint has no speech model chosen"
        )

    def test_a_failed_probe_names_its_step(self, env):
        env.check.open()
        env.bridge.defer = True
        env.check.probe()
        _op, _ok, failed = env.bridge.deferred.pop()
        failed(ProviderError("no voice set up"))

        assert (
            env.payload()["error"] == "Is it me or the model? failed: no voice set up"
        )

    def test_a_recheck_result_is_named_by_the_model_that_made_it(self, env):
        env.check.open()
        env.check.recheck("faster_whisper", "small")
        env.bridge.defer = True
        env.check.recheck("faster_whisper", "medium.en")  # still running

        payload = env.payload()
        assert payload["recheck"]["selected"] == {
            "provider": "faster_whisper",
            "model": "medium.en",
            "mode": "",
        }
        assert [card["model"] for card in payload["rechecks"]] == ["small"]
        (verdict,) = payload["verdicts"]
        assert "small hears it right" in verdict["line"]
        assert "medium.en" not in verdict["line"]

    def test_a_late_result_for_a_forgotten_take_is_dropped(self, env):
        env.bridge.defer = True
        env.check.open()
        env.check.forget()
        drawn = len(env.bridge.evals)
        env.bridge.run_deferred()
        assert len(env.bridge.evals) == drawn


class TestNeverAGrade:
    def test_without_a_prompt_only_the_language_is_sent(self, env):
        env.check.open()
        env.check.recheck("", "")
        env.check.probe()
        # Every transcription is asked with the answer's language and nothing else.
        for stt in [env.hub.grading, *env.hub.bigger.values()]:
            assert stt.prompts == []
            for _audio, _mime, language in stt.calls:
                assert language == "en"


class TestThePrompt:
    def test_every_transcription_carries_the_takes_prompt(self, env):
        env.check.keep(7, b"RIFF-take", "en", "English vocabulary practice.")

        env.check.open()
        env.check.recheck("custom:infer", "whisper-large-v3")
        env.check.probe()

        # The take and the probe by the grading model, the take again by the bigger one.
        assert env.hub.grading.prompts == ["English vocabulary practice."] * 2
        assert env.hub.bigger["whisper-large-v3"].prompts == [
            "English vocabulary practice."
        ]


class TestWhatGradingsHintSaid:
    def test_the_panel_says_the_answer_was_accepted_by_the_acoustic_check(self, env):
        from omnia.core.language.i18n import Text

        env.check.keep(
            7,
            b"RIFF-take",
            "en",
            "surf.",
            Text("Accepted by acoustic check: heard “Stove.”", "Được chấp nhận"),
        )
        env.check.open()

        assert (
            env.payload()["hint_note"] == "Accepted by acoustic check: heard “Stove.”"
        )

    def test_nothing_said_is_no_line(self, env):
        env.check.open()
        assert env.payload()["hint_note"] == ""


class TestTheWindowsOwnPicks:
    """Hint, Listen to and the sounds model live in the check's window, never the form."""

    def test_unticking_the_hint_sends_no_prompt_and_hears_the_take_again(self, env):
        env.check.keep(7, b"RIFF-take", "en", "English vocabulary practice.")
        env.check.open()

        env.check.options({"hint": False})
        env.check.recheck("custom:infer", "whisper-large-v3")

        assert env.hub.grading.prompts == ["English vocabulary practice."]
        assert len(env.hub.grading.calls) == 2  # heard again, plainly
        assert env.hub.bigger["whisper-large-v3"].prompts == []
        assert [StoredCheckOptions.values(o)["check_hint"] for o in env.options] == [
            False
        ]

    def test_a_stored_hint_off_starts_the_window_unticked(self, tmp_path):
        environment = _Env(tmp_path, settings=VoiceAnswerSettings(check_hint=False))
        environment.check.keep(7, b"RIFF-take", "en", "English vocabulary practice.")

        environment.check.open()

        assert environment.hub.grading.prompts == []
        assert environment.payload()["options"]["hint"] is False

    def test_the_same_pick_again_is_not_remembered_twice(self, env):
        env.check.open()

        env.check.options({"hint": True})

        assert env.options == []

    def test_the_payload_offers_words_and_sounds_without_a_picker_in_words(self, env):
        env.check.open()

        options = env.payload()["options"]

        assert [m["id"] for m in options["modes"]] == ["words", "sounds"]
        assert (options["listens_to"], options["sounds"]) == ("words", None)
        assert options["labels"]["hint"] == "Hint the expected answer"

    def test_picking_sounds_offers_the_endpoints_sounds_picker(self, env):
        env.check.open()

        env.check.options({"listens_to": "sounds"})

        sounds = env.payload()["options"]["sounds"]
        assert sounds["sources"]["kind"] == "phonemes"
        assert [p["id"] for p in sounds["sources"]["providers"]] == ["custom:infer"]
        assert (
            StoredCheckOptions.values(env.options[-1])["check_listens_to"] == "sounds"
        )

    def test_a_mode_this_build_does_not_know_reads_as_words(self, env):
        env.check.open()

        env.check.options({"listens_to": "vibes"})

        assert env.options == []


class TestFromAnywhere:
    """The 🗣 in the bar and the shortcut: available only on the answer of a card with a take."""

    def test_a_take_on_the_answer_side_makes_it_available(self, env):
        assert env.available[-1] is True

    def test_the_answer_of_another_card_is_not_available(self, env):
        assert env.check.answer_js(FakeCard(8)) == ""
        assert env.available[-1] is False

    def test_toggle_opens_and_brings_the_panel_into_view_then_closes(self, env):
        env.check.toggle()
        assert any('"reveal": true' in js for js in env.bridge.evals)
        env.check.toggle()
        assert env.bridge.evals[-1] == PronunciationView.close_js()
        assert env.check._check.open is False

    def test_on_the_question_side_it_asks_for_the_answer_first(self, tmp_path):
        environment = _Env(tmp_path, side="question")
        environment.check.keep(7, b"RIFF-take", "en")
        environment.check.toggle()
        assert "Show the answer first" in environment.bridge.tooltips[-1]


class TestTheSidePanel:
    """The check opens in a resizable panel on the right, its width remembered."""

    def test_the_payload_carries_the_stored_width(self, tmp_path):
        environment = _Env(tmp_path)
        environment.check = PronunciationCheck(
            VoiceAnswerSettings(),
            bridge=environment.bridge,
            providers=lambda: environment.hub,
            expected=lambda card: EXPECTED,
            play_file=environment.played.append,
            play_audio=lambda data, ext: None,
            take=environment.take,
            width=1200,
        )
        environment.check.keep(7, b"RIFF-take", "en")
        environment.check.open()
        drawer = environment.payload()["drawer"]
        assert (drawer["width"], drawer["min"], drawer["max"]) == (900, 280, 900)
        assert drawer["labels"]["resize"] == "Drag to resize"

    def test_resize_is_coerced_clamped_debounced_and_remembered(self, tmp_path):
        kept: list[int] = []
        check = PronunciationCheck(
            VoiceAnswerSettings(),
            bridge=FakeBridge(FakeCard(7)),
            providers=lambda: _Hub(),
            expected=lambda card: EXPECTED,
            play_file=lambda path: None,
            play_audio=lambda data, ext: None,
            take=TakeFile("omnia-take-test-", tmp_path),
            width=420,
            remember_width=kept.append,
        )
        for width in ("500", 504.4, "wide", None, float("inf"), 5000, 100):
            check.resize(width)
        assert kept == [500, 900, 280]

    def test_the_next_question_removes_it(self, env):
        env.check.open()
        env.check.on_question(FakeCard(8))
        assert env.bridge.evals[-1] == PronunciationView.remove_js()

    def test_forgetting_the_take_removes_it(self, env):
        env.check.forget()
        assert env.bridge.evals[-1] == PronunciationView.remove_js()


class TestAutoFlip:
    """While the panel is open, Auto Flip's answer timer waits (ADR-019 capability)."""

    def test_opening_holds_and_closing_releases(self, env):
        env.check.open()
        env.check.close()
        assert env.bridge.answer_holds == [("hold", 7), ("release", 7)]

    def test_a_panel_drawn_open_again_holds_again(self, env):
        env.check.open()
        env.check.answer_js(FakeCard(7))
        assert env.bridge.answer_holds == [("hold", 7), ("hold", 7)]

    def test_the_next_question_releases_an_open_panel(self, env):
        env.check.open()
        env.check.on_question(FakeCard(8))
        assert env.bridge.answer_holds[-1] == ("release", 7)

    def test_closing_a_panel_never_opened_releases_nothing(self, env):
        env.check.close()
        assert env.bridge.answer_holds == []


class TestUndo:
    """The take outlives its card by one question, for an Undo."""

    def test_the_next_question_puts_the_take_aside(self, env):
        env.check.on_question(FakeCard(8))
        assert env.take.holds(7)
        assert env.check.answer_js(FakeCard(7)) == ""  # not this card's check any more
        assert env.available[-1] is False

    def test_undo_takes_the_check_back_for_its_card(self, env):
        env.check.open()
        env.check.on_question(FakeCard(8))
        env.check.undone()
        env.check.on_question(FakeCard(7))
        js = env.check.answer_js(FakeCard(7))
        # The take comes back (the bar's 🗣 offers it); the panel, closed (no panel drawing).
        assert (
            "omniaPronunciationPanel(payload" not in js and env.check._check is not None
        )
        assert env.check._check.open is False

    def test_a_question_without_undo_lets_the_take_go(self, env):
        env.check.on_question(FakeCard(8))
        env.check.on_question(FakeCard(9))
        assert not env.take.holds(7) and env.take.path == ""

    def test_undo_to_another_card_lets_the_take_go(self, env):
        env.check.on_question(FakeCard(8))
        env.check.undone()
        env.check.on_question(FakeCard(9))
        assert env.take.path == ""

    def test_a_later_take_replaces_the_one_put_aside(self, env):
        env.check.on_question(FakeCard(8))
        env.check.keep(8, b"RIFF-later", "en")
        env.check.undone()
        env.check.on_question(FakeCard(7))
        assert env.check.answer_js(FakeCard(7)) == ""


class _Sounds(_Stt):
    """A sounds model: hears /s t oʊ v/ in any audio, and records each reference asked."""

    def __init__(self) -> None:
        super().__init__("custom:infer", "wav2vec2-phonemes-large", {})
        self.references: list[str] = []

    def with_prompt(self, prompt: str):  # pragma: no cover - never prompted
        raise AssertionError("a sounds model was given a prompt")

    def transcribe_phonemes(
        self, audio, *, mime="audio/wav", language="", reference=""
    ):
        from omnia.core.intelligence.providers.stt.phonemes import (
            PhonemeTranscript,
            TimedPhoneme,
            WordPhonemes,
        )

        self.calls.append((audio, mime, language))
        self.references.append(reference)
        return PhonemeTranscript(
            tuple(TimedPhoneme(s) for s in ["s", "t", "oʊ", "v"]),
            tuple(WordPhonemes(w, ("s", "ˈɜː", "v")) for w in reference.split()[:1]),
            "espeak-ipa",
            model=self.model,
        )


def _sounds_env(tmp_path, **settings) -> _Env:
    environment = _Env(
        tmp_path,
        settings=VoiceAnswerSettings.parse_obj(
            {"check_listens_to": "sounds", **settings}
        ),
    )
    environment.keep_sounds = _Sounds()
    hub_stt = environment.hub.stt

    def stt(*, provider="", model="", mode="", sounds=False):
        if model == "wav2vec2-phonemes-large":
            assert sounds  # only Sounds mode may ask for a model that hears sounds
            environment.hub.stt_calls.append((provider, model))
            environment.hub.stt_modes.append(mode)
            return environment.keep_sounds
        return hub_stt(provider=provider, model=model, mode=mode)

    environment.hub.stt = stt
    environment.check.keep(7, b"RIFF-take", "en", prompt="Expected answer: x.")
    return environment


class TestSounds:
    """Sounds mode (ADR-101): the take heard by the sounds model too, against the answer."""

    def test_the_take_is_heard_by_the_sounds_model_with_the_answer_as_reference(
        self, tmp_path
    ):
        environment = _sounds_env(
            tmp_path,
            sounds_provider="custom:infer",
            sounds_model="wav2vec2-phonemes-large",
            sounds_mode="cpu",
        )

        environment.check.open()

        sounds = environment.keep_sounds
        assert sounds.calls == [(b"RIFF-take", "audio/wav", "en")]
        assert sounds.references == [EXPECTED]
        assert ("custom:infer", "wav2vec2-phonemes-large") in environment.hub.stt_calls
        assert "cpu" in environment.hub.stt_modes
        assert environment.hub.grading.prompts == ["Expected answer: x."]
        section = environment.payload()["sounds"]
        assert section["heard"] == "s t oʊ v" and section["rows"][0]["word"] == "I"
        assert [d["line"] for d in section["rows"][0]["diffs"]] == [
            "extra /t/",
            "/ɜː/ heard as /oʊ/",
        ]

    def test_no_sounds_model_chosen_says_where_and_the_words_still_show(self, tmp_path):
        environment = _sounds_env(tmp_path)

        environment.check.open()

        payload = environment.payload()
        assert "Sounds model" in payload["sounds"]["error"]
        assert payload["heard"]["model"] == "small.en"

    def test_a_sounds_model_picked_in_the_window_hears_the_take_at_once(self, tmp_path):
        environment = _sounds_env(tmp_path)
        environment.check.open()

        environment.check.options(
            {
                "sounds": {
                    "provider": "custom:infer",
                    "model": "wav2vec2-phonemes-large",
                    "mode": "cpu",
                }
            }
        )

        assert environment.keep_sounds.calls == [(b"RIFF-take", "audio/wav", "en")]
        assert StoredCheckOptions.values(environment.options[-1])["sounds_model"] == (
            "wav2vec2-phonemes-large"
        )
        # Grading's speech model is untouched: the words are still the grading model's.
        assert environment.payload()["heard"]["model"] == "small.en"

    def test_words_mode_shows_no_sounds_but_asks_the_picked_model_ahead(self, tmp_path):
        environment = _sounds_env(
            tmp_path,
            check_listens_to="words",
            sounds_provider="custom:infer",
            sounds_model="wav2vec2-phonemes-large",
        )

        environment.check.open()

        assert environment.payload()["sounds"] is None
        # Asked once, after the words were shown: a switch to Sounds is then instant.
        assert environment.keep_sounds.calls == [(b"RIFF-take", "audio/wav", "en")]

    def test_words_mode_with_no_sounds_model_asks_none(self, tmp_path):
        environment = _sounds_env(tmp_path, check_listens_to="words")

        environment.check.open()

        assert environment.keep_sounds.calls == []

    def test_the_probe_s_voice_goes_through_the_sounds_model_too(self, tmp_path):
        environment = _sounds_env(
            tmp_path,
            sounds_provider="custom:infer",
            sounds_model="wav2vec2-phonemes-large",
        )
        environment.check.open()

        environment.check.probe()

        assert environment.keep_sounds.calls[-1][0] == b"SYNTH:" + EXPECTED.encode()


class TestSwitchingModes:
    """Words ↔ Sounds used to hear the take again each time (about 5 s): each part is kept for
    as long as the take is, so a switch back is instant."""

    def _env(self, tmp_path) -> _Env:
        environment = _sounds_env(
            tmp_path,
            check_listens_to="words",
            sounds_provider="custom:infer",
            sounds_model="wav2vec2-phonemes-large",
        )
        environment.check.open()
        return environment

    def test_switching_back_and_forth_hears_the_take_once_per_model(self, tmp_path):
        environment = self._env(tmp_path)

        for mode in ("sounds", "words", "sounds", "words"):
            environment.check.options({"listens_to": mode})

        assert len(environment.hub.grading.calls) == 1
        assert len(environment.keep_sounds.calls) == 1  # the prefetch, never again
        assert environment.payload()["sounds"] is None

    def test_a_switch_draws_its_result_at_once(self, tmp_path):
        environment = self._env(tmp_path)
        drawn = len(environment.bridge.evals)

        environment.check.options({"listens_to": "sounds"})

        # One drawing, the result itself: nothing was waited for.
        assert len(environment.bridge.evals) == drawn + 1
        payload = environment.payload()
        assert payload["sounds"]["heard"] == "s t oʊ v" and not payload["busy"]

    def test_a_mode_not_heard_yet_says_so_at_once_then_shows_it(self, tmp_path):
        environment = _sounds_env(tmp_path, check_listens_to="words")
        environment.check.open()
        later = []
        environment.bridge.run_in_background = (
            lambda work, done, failed, label=None: later.append((work, done))
        )

        environment.check.options(
            {
                "listens_to": "sounds",
                "sounds": {
                    "provider": "custom:infer",
                    "model": "wav2vec2-phonemes-large",
                    "mode": "cpu",
                },
            }
        )

        waiting = environment.payload()
        assert waiting["busy"] and waiting["status"].startswith(
            "Listening to your sounds with wav2vec2-phonemes-large"
        )
        ((work, done),) = later  # only the sounds: the words were heard already
        done(work())
        assert environment.payload()["sounds"]["heard"] == "s t oʊ v"

    def test_a_new_hint_is_a_new_hearing_and_the_old_one_comes_back_free(
        self, tmp_path
    ):
        environment = self._env(tmp_path)

        environment.check.options({"hint": False})
        environment.check.options({"hint": True})

        assert environment.hub.grading.prompts == ["Expected answer: x."]
        assert len(environment.hub.grading.calls) == 2

    def test_the_options_wait_while_a_recheck_runs(self, tmp_path):
        environment = self._env(tmp_path)
        environment.bridge.run_in_background = lambda *args, **kwargs: None

        environment.check.recheck("custom:infer", "whisper-large-v3")

        assert environment.payload()["options"]["locked"] is True


def test_the_sounds_link_opens_ai_settings_on_keys(env):
    opened: list[bool] = []
    env.check._open_keys = lambda: opened.append(True)
    env.check.open()
    env.check.options({"listens_to": "sounds"})

    env.check.open_keys()

    assert opened == [True]
    assert env.payload()["options"]["labels"]["keys_link"].startswith(
        "Download a sounds model"
    )


class _Scorer:
    """The Scoring model: every candidate after what was heard fits ``ratio`` as well."""

    def __init__(self, ratio: float = 0.42) -> None:
        self.ratio = ratio
        self.calls: list[tuple[bytes, list[str], str]] = []

    def __call__(self, audio, candidates, language):
        import math

        self.calls.append((audio, list(candidates), language))
        return [0.0] + [math.log(self.ratio)] * (len(candidates) - 1)


class TestFitToTheAnswer:
    """Every result card says how well the take fits the answer, weighed by the Scoring
    model; with none chosen, one line says where to choose one."""

    def test_the_takes_card_carries_its_meter_under_what_was_heard(self, tmp_path):
        scorer = _Scorer()
        environment = _Env(tmp_path, scorer=scorer)
        environment.check.keep(7, b"RIFF-take", "en")
        environment.check.open()

        # The Acoustic check weighs the take as it hears it, then the fit weighs what it heard.
        assert scorer.calls[-1] == (
            b"RIFF-take",
            ["I taught it was a beautiful day", "I thought it was a beautiful day"],
            "en",
        )
        (meter,) = environment.payload()["heard"]["fit"]["meters"]
        assert (meter["percent"], meter["band"]) == (42, "else")
        assert meter["band_label"] == "Sounds like something else"

    def test_a_long_answer_has_a_meter_per_key_phrase(self, tmp_path):
        environment = _Env(
            tmp_path,
            scorer=_Scorer(0.7),
            key_phrases=lambda card: ("thought", "beautiful day"),
        )
        environment.check.keep(7, b"RIFF-take", "en")
        environment.check.open()
        meters = environment.payload()["heard"]["fit"]["meters"]
        assert [(m["target"], m["percent"]) for m in meters] == [
            ("thought", 70),
            ("beautiful day", 100),
        ]
        assert meters[0]["line"] == "Your audio fits “thought” 70% as well as “taught”."

    def test_without_a_scoring_model_one_line_says_where(self, env):
        env.check.open()
        fit = env.payload()["heard"]["fit"]
        assert fit["meters"] == [] and "Scoring model" in fit["hint"]

    def test_each_recheck_is_a_card_of_its_own_newest_first(self, tmp_path):
        environment = _Env(tmp_path, scorer=_Scorer())
        environment.check.keep(7, b"RIFF-take", "en")
        environment.check.open()
        environment.check.recheck("faster_whisper", "medium.en")
        environment.check.recheck("faster_whisper", "large-v3")
        cards = environment.payload()["rechecks"]
        assert [card["model"] for card in cards] == ["large-v3", "medium.en"]
        # Heard right by the bigger model: full, with no score asked for it.
        assert cards[0]["fit"]["meters"][0]["band"] == "right"
        assert cards[0]["ok"] is True


class TestTryAgain:
    """↻ Try again records a new take in the panel; it is heard and weighed as the first."""

    def _env(self, tmp_path, recorder=None):
        from tests.plugins.reviewing.voice_answer.voice_fakes import FakeRecorder

        recorder = recorder or FakeRecorder(audio=b"RIFF-again")
        environment = _Env(tmp_path, scorer=_Scorer(), recorder=recorder)
        environment.hub.grading.hears[b"RIFF-again"] = EXPECTED
        environment.check.keep(7, b"RIFF-take", "en")
        environment.check.open()
        return environment, recorder

    def test_its_button_is_drawn_with_the_panel(self, tmp_path):
        environment, _ = self._env(tmp_path)
        retake = environment.payload()["retake"]
        assert retake == {
            "label": "↻ Try again",
            "title": retake["title"],
            "recording": False,
        }

    def test_press_records_and_press_again_hears_the_new_take(self, tmp_path):
        environment, recorder = self._env(tmp_path)
        environment.check.recheck("faster_whisper", "medium.en")

        environment.check.retake()
        recording = environment.payload()
        assert recording["retake"]["label"] == "■ Stop"
        assert recording["busy"] == "retake" and recording["options"]["locked"]
        assert environment.check.retaking

        environment.check.retake()
        assert recorder.stops == 1 and not environment.check.retaking
        assert Path(environment.take.path).read_bytes() == b"RIFF-again"
        assert environment.hub.grading.calls[-1][0] == b"RIFF-again"
        payload = environment.payload()
        assert payload["expected"]["ok"] is True and payload["rechecks"] == []
        assert payload["heard"]["fit"]["meters"][0]["band"] == "right"
        environment.check.replay()
        assert environment.played[-1] == environment.take.path

    def test_a_step_under_way_holds_it(self, tmp_path):
        environment, recorder = self._env(tmp_path)
        environment.bridge.defer = True
        environment.check.recheck("faster_whisper", "medium.en")
        environment.check.retake()
        assert recorder.starts == 0

    def test_a_microphone_that_cannot_open_is_a_line(self, tmp_path):
        from tests.plugins.reviewing.voice_answer.voice_fakes import FakeRecorder

        broken = FakeRecorder()
        broken.fail_start = OSError("no device")
        environment, _ = self._env(tmp_path, broken)
        environment.check.retake()
        payload = environment.payload()
        assert payload["error"] == "Could not open the microphone: no device"
        assert payload["busy"] == ""

    def test_closing_the_panel_drops_a_take_in_progress(self, tmp_path):
        from tests.plugins.reviewing.voice_answer.voice_fakes import FakeRecorder

        held = FakeRecorder(audio=b"RIFF-again")
        held.hold = True
        environment, _ = self._env(tmp_path, held)
        environment.check.retake()
        environment.check.close()
        assert not environment.check.retaking
        assert Path(environment.take.path).read_bytes() == b"RIFF-take"

    def test_without_a_microphone_there_is_no_button(self, env):
        env.check.open()
        assert env.payload()["retake"] is None


class TestTheCardsOwnModels:
    """A note type's or card's own speech model hears the take; its Scoring model weighs it
    (ADR-115)."""

    def test_the_take_and_the_probe_are_heard_by_the_card_s_speech_model(
        self, tmp_path
    ):
        cards = _Cards(_Scorer(), pin={"provider": "custom:home", "model": "base.en"})
        environment = _Env(tmp_path, cards=lambda: cards)
        environment.hub.bigger["base.en"] = environment.hub.grading
        environment.check.keep(7, b"RIFF-take", "en")
        environment.check.open()
        environment.check.probe()
        assert set(environment.hub.stt_calls) == {("custom:home", "base.en")}

    def _own(self, tmp_path, settings=None):
        cards = _Cards(
            pin={"provider": "custom:home", "model": "base.en", "mode": "cpu"}
        )
        environment = _Env(tmp_path, settings=settings, cards=lambda: cards)
        environment.check.keep(7, b"RIFF-take", "en")
        environment.check.open()
        return environment

    def test_re_check_with_starts_on_the_card_s_speech_model(self, tmp_path):
        environment = self._own(tmp_path)
        assert environment.payload()["recheck"]["selected"] == {
            "provider": "custom:home",
            "model": "base.en",
            "mode": "cpu",
        }
        environment.check.recheck("", "")
        assert environment.hub.stt_calls[-1] == ("custom:home", "base.en")

    def test_a_last_pick_still_wins_over_the_card_s_model(self, tmp_path):
        environment = self._own(
            tmp_path,
            VoiceAnswerSettings(
                check_provider="custom:infer", check_model="whisper-large-v3"
            ),
        )
        assert environment.payload()["recheck"]["selected"]["model"] == (
            "whisper-large-v3"
        )


class TestFitLevelsInTheCheck:
    """Fit to the answer's Bias recognition picker on the take's card (TODO 24c)."""

    def _env(self, tmp_path, level="off"):
        environment = _Env(tmp_path, scorer=_Scorer(), level=level)
        environment.check.keep(7, b"RIFF-take", "en")
        environment.check.open()
        return environment

    def test_it_starts_on_the_card_s_level_and_off_shows_only_its_transcript(
        self, tmp_path
    ):
        environment = self._env(tmp_path)
        fit = environment.payload()["heard"]["fit"]
        assert fit["levels"]["selected"] == "off"
        assert (
            fit["levels"]["heard"] == "Heard at Off: “I taught it was a beautiful day”"
        )
        assert fit["meters"] == [] and fit["levels"]["words"] == []

    def test_the_acoustic_check_weighs_what_it_heard(self, tmp_path):
        environment = self._env(tmp_path, level="acoustic")
        fit = environment.payload()["heard"]["fit"]
        assert fit["levels"]["selected"] == "acoustic"
        assert fit["meters"] and fit["levels"]["heard"].startswith(
            "Heard at Acoustic check"
        )

    def test_switching_acoustic_off_light_leaves_no_meter_behind(self, tmp_path):
        """TODO 41: each level renders only its own result."""
        environment = self._env(tmp_path, level="acoustic")
        assert environment.payload()["heard"]["fit"]["meters"]

        environment.check.fit_level("off")
        fit = environment.payload()["heard"]["fit"]
        assert fit["meters"] == []
        assert fit["levels"]["heard"].startswith("Heard at Off")

        environment.check.fit_level("light")
        fit = environment.payload()["heard"]["fit"]
        assert fit["meters"] == [] and fit["levels"]["missing"]
        assert fit["levels"]["heard"] == "" and fit["levels"]["words"] == []

    def test_a_prompting_level_shows_its_words_as_chips_and_no_meter(self, tmp_path):
        environment = self._env(tmp_path)
        environment.check.fit_level("full")
        fit = environment.payload()["heard"]["fit"]
        words = fit["levels"]["words"]
        assert fit["meters"] == [] and fit["levels"]["heard"].startswith(
            "Heard at Full"
        )
        assert [w["text"] for w in words][:2] == ["I", "taught"]
        assert {w["text"]: w["match"] for w in words}["taught"] is False
        assert {w["text"]: w["match"] for w in words}["beautiful"] is True

    def test_another_level_is_heard_with_the_card_s_settings(self, tmp_path):
        environment = self._env(tmp_path)
        environment.check.fit_level("full")
        fit = environment.payload()["heard"]["fit"]
        assert fit["levels"]["selected"] == "full"
        assert environment.cards.hinted[-1] == "full"
        assert EXPECTED + "." in environment.hub.grading.prompts

    def test_a_level_that_lacks_a_setting_shows_only_its_red_line(self, tmp_path):
        environment = self._env(tmp_path)
        heard = len(environment.hub.grading.calls)
        environment.check.fit_level("light")
        fit = environment.payload()["heard"]["fit"]
        assert fit["levels"]["missing"].startswith("Missing: Context fields.")
        assert fit["meters"] == [] and len(environment.hub.grading.calls) == heard

    def test_the_which_models_link_opens_the_guide(self, tmp_path):
        opened: list[bool] = []
        environment = _Env(tmp_path, open_guide=lambda: opened.append(True))
        environment.check.open_guide()
        assert opened == [True]


class TestRerunOnThisAudio:
    def test_the_same_take_is_heard_and_weighed_again_from_the_start(self, tmp_path):
        scorer = _Scorer()
        environment = _Env(tmp_path, scorer=scorer)
        environment.check.keep(7, b"RIFF-take", "en")
        environment.check.open()
        environment.check.recheck("faster_whisper", "medium.en")
        calls = len(environment.hub.grading.calls)

        environment.check.rerun()

        payload = environment.payload()
        assert payload["rerun"]["label"] == "↺ Re-run on this audio"
        assert payload["rechecks"] == []
        assert environment.hub.grading.calls[calls][0] == b"RIFF-take"
        # Weighed again: a new hearing and a new fit, the same candidates asked once more.
        half = len(scorer.calls) // 2
        assert half and scorer.calls[:half] == scorer.calls[half:]

    def test_it_waits_while_a_step_runs(self, tmp_path):
        environment = _Env(tmp_path, scorer=_Scorer())
        environment.check.keep(7, b"RIFF-take", "en")
        environment.check.open()
        environment.bridge.defer = True
        environment.check.recheck("faster_whisper", "medium.en")
        calls = len(environment.hub.grading.calls)
        environment.check.rerun()
        assert len(environment.hub.grading.calls) == calls
