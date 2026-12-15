"""The record → transcribe → deliver flow, headless (bridge, recorder and provider faked)."""

from __future__ import annotations

import json

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.stt.base import Transcript
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.tiers import MEANING_ENGLISH_ONLY
from omnia.plugins.reviewing.voice_answer.listening.controller import (
    MAX_RECORDING_MS,
    STOP_WATCHDOG_MS,
    VoiceController,
)
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.panel.view import (
    ERROR,
    IDLE,
    LABELS,
    RECORDING,
    TRANSCRIBING,
)
from tests.plugins.reviewing.voice_answer.voice_fakes import (
    FakeBridge,
    FakeCard,
    FakeRecorder,
    FakeSTT,
)


def _build(
    *,
    bridge=None,
    recorder=None,
    stt=None,
    settings=None,
    embedder=None,
    llm=None,
    embedding_model="",
):
    settings = settings or VoiceAnswerSettings()
    bridge = bridge or FakeBridge()
    recorder = recorder or FakeRecorder()
    stt = stt or FakeSTT()
    changes: list[int] = []
    controller = VoiceController(
        settings,
        bridge=bridge,
        recorder=recorder,
        transcriber=lambda: stt,
        checker=AnswerChecker(
            settings,
            embedder=embedder or (lambda: _Vectors()),
            llm=llm or (lambda: _LLM()),
            embedding_model=lambda: embedding_model,
        ),
        on_change=lambda: changes.append(1),
    )
    return controller, bridge, recorder, stt, changes


class _Vectors:
    def embed(self, texts):
        return [[1.0, 0.0] for _ in texts]


class _LLM:
    def generate_text(self, prompt, *, system=None, temperature=None, max_tokens=None):
        return '{"covered": ["cost"], "missed": [], "suggestion": "Add an example."}'


def _states(bridge: FakeBridge) -> list[str]:
    """The phases the button was put in, in order (read off the STATE snippets)."""
    phases = []
    for js in bridge.evals:
        if '"phase": "' in js:
            phases.append(js.split('"phase": "', 1)[1].split('"', 1)[0])
    return phases


def _speak(controller) -> None:
    controller.toggle()
    controller.toggle()


class TestRecording:
    def test_first_toggle_records_and_says_so(self):
        controller, bridge, recorder, _stt, _ = _build()
        controller.toggle()
        assert recorder.starts == 1
        assert controller.phase == RECORDING
        assert _states(bridge) == [RECORDING]
        assert bridge.timers[0][0] == MAX_RECORDING_MS

    def test_a_microphone_failure_is_reported_not_raised(self):
        recorder = FakeRecorder()
        recorder.fail_start = OSError("no input device")
        controller, bridge, *_ = _build(recorder=recorder)
        controller.toggle()
        assert controller.phase == IDLE
        assert bridge.tooltips == ["Could not open the microphone: no input device"]
        assert _states(bridge) == [ERROR]

    def test_without_the_button_a_tooltip_says_how_to_stop(self):
        controller, bridge, *_ = _build(settings=VoiceAnswerSettings(show_button=False))
        controller.toggle()
        assert bridge.tooltips == ["Recording… press Ctrl+Shift+R again to stop"]

    def test_nothing_happens_outside_the_reviewer(self):
        bridge = FakeBridge()
        bridge.card = None
        controller, _bridge, recorder, *_ = _build(bridge=bridge)
        controller.toggle()
        assert recorder.starts == 0

    def test_a_forgotten_recording_stops_itself(self):
        controller, bridge, recorder, stt, _ = _build(bridge=FakeBridge(box=True))
        controller.toggle()
        bridge.fire_timers(MAX_RECORDING_MS)
        assert recorder.stops == 1 and len(stt.calls) == 1


class TestTypingCard:
    def test_the_transcript_is_typed_into_the_box_and_submitted(self):
        controller, bridge, _rec, stt, _ = _build(bridge=FakeBridge(box=True))
        _speak(controller)

        assert stt.calls[0] == (b"RIFF-audio", {"mime": "audio/wav", "language": "en"})
        fill = bridge.evals[-1]
        assert 'getElementById("typeans")' in fill
        assert '("It will pay off", true)' in fill  # cleaned: no final full stop
        assert controller.result_for(bridge.card).typed
        assert _states(bridge) == [RECORDING, TRANSCRIBING, IDLE]

    def test_submit_off_fills_without_answering(self):
        controller, bridge, *_ = _build(
            bridge=FakeBridge(box=True),
            settings=VoiceAnswerSettings(submit_after_transcribing=False),
        )
        _speak(controller)
        assert '("It will pay off", false)' in bridge.evals[-1]
        assert bridge.answers_shown == 0

    def test_a_typed_result_draws_no_panel_on_the_back(self):
        controller, bridge, *_ = _build(bridge=FakeBridge(box=True))
        _speak(controller)
        assert "omniaVoice" not in controller.answer_js(bridge.card)

    def test_the_typed_take_is_checked_against_the_box_and_the_key_phrases(self):
        bridge = FakeBridge(box=True)
        bridge.expected_typed = "Training pays off."
        controller, bridge, _rec, _stt, changes = _build(bridge=bridge)
        _speak(controller)

        result = controller.result_for(bridge.card)
        assert result.typed and result.answer.text == "Training pays off."
        assert result.answer.key_phrases == ("pay off", "in the long run")
        assert result.report.summary() == "1/2 key phrases (50%)"
        assert changes == [1]

    def test_a_late_meaning_check_draws_no_panel_for_a_typed_take(self):
        bridge = FakeBridge(box=True)
        bridge.defer = True
        controller, bridge, *_ = _build(
            bridge=bridge, settings=VoiceAnswerSettings(semantic_check=True)
        )
        _speak(controller)
        bridge.run_deferred()  # the transcription
        bridge.side_value = "answer"
        drawn = len(bridge.evals)
        bridge.run_deferred()  # the meaning check, landing on the back

        assert controller.result_for(bridge.card).pending == set()
        assert not any("omniaVoice" in js for js in bridge.evals[drawn:])

    def test_a_page_without_the_box_falls_back_to_the_display_path(self):
        controller, bridge, *_ = _build(bridge=FakeBridge(box=True))
        _speak(controller)
        controller.on_no_box()
        result = controller.result_for(bridge.card)
        assert not result.typed and result.report is not None
        assert bridge.answers_shown == 1


class TestCardsItRunsOn:
    def test_a_card_not_ticked_is_not_recorded(self):
        settings = VoiceAnswerSettings(
            note_types={"Interview": {"cards": {"Card 2": {"key_phrases_field": ""}}}}
        )
        controller, bridge, recorder, *_ = _build(settings=settings)
        controller.toggle()

        assert recorder.starts == 0
        assert "not set up for this card" in bridge.tooltips[-1]

    def test_a_ticked_card_is_recorded_in_its_own_language(self):
        settings = VoiceAnswerSettings(
            note_types={"Interview": {"cards": {"Card 1": {"language": "fr"}}}}
        )
        controller, _bridge, recorder, stt, _ = _build(settings=settings)
        _speak(controller)

        assert recorder.starts == 1
        assert stt.calls[0][1]["language"] == "fr"


class TestSpeakingCard:
    def test_flips_and_shows_the_transcript_with_its_coverage(self):
        controller, bridge, _rec, _stt, changes = _build()
        _speak(controller)

        assert bridge.answers_shown == 1
        result = controller.result_for(bridge.card)
        assert result.transcript == "It will pay off"
        assert result.report.summary() == "1/2 key phrases (50%)"
        assert changes == [1]

        payload = result.payload()
        assert payload["transcript"] == "It will pay off"
        assert payload["coverage"]["phrases"][0]["covered"] is True
        js = controller.answer_js(bridge.card)
        assert json.dumps({**payload, "labels": LABELS}) in js

    def test_on_the_answer_side_it_draws_at_once(self):
        controller, bridge, *_ = _build(bridge=FakeBridge(side="answer"))
        _speak(controller)
        assert bridge.answers_shown == 0
        assert "window.omniaVoice = payload" in bridge.evals[-1]

    def test_submit_off_keeps_the_question_and_labels_the_button(self):
        controller, bridge, *_ = _build(
            settings=VoiceAnswerSettings(submit_after_transcribing=False)
        )
        _speak(controller)
        assert bridge.answers_shown == 0
        assert '"text": "It will pay off"' in bridge.evals[-1]

    def test_a_note_with_nothing_to_compare_shows_only_the_transcript(self):
        bridge = FakeBridge(card=FakeCard(fields={"Front": "Say anything"}))
        controller, *_ = _build(bridge=bridge)
        _speak(controller)
        result = controller.result_for(bridge.card)
        assert result.report is None and result.payload()["coverage"] is None

    def test_per_note_type_field_names_are_used(self):
        settings = VoiceAnswerSettings(
            note_types={
                "Interview": {"answer_fields": "Model", "key_phrases_field": "P"}
            }
        )
        bridge = FakeBridge(card=FakeCard(fields={"Model": "x", "P": "pay off"}))
        controller, *_ = _build(bridge=bridge, settings=settings)
        _speak(controller)
        assert controller.result_for(bridge.card).report.phrase_coverage == 1.0


class TestLanguage:
    def test_the_settings_language_reaches_the_provider_and_the_check(self):
        bridge = FakeBridge(
            card=FakeCard(fields={"Back": "x", "KeyPhrases": "tiết kiệm"})
        )
        controller, _b, _r, stt, _ = _build(
            bridge=bridge,
            stt=FakeSTT(text="Tôi muốn tiết kiệm."),
            settings=VoiceAnswerSettings(language="vi"),
        )
        _speak(controller)
        assert stt.calls[0][1]["language"] == "vi"
        result = controller.result_for(bridge.card)
        assert result.language == "vi"
        assert result.report.phrase_coverage == 1.0

    def test_a_note_types_own_language_reaches_the_provider(self):
        bridge = FakeBridge(
            card=FakeCard(fields={"Back": "x", "KeyPhrases": "tiết kiệm"})
        )
        controller, _b, _r, stt, _ = _build(
            bridge=bridge,
            stt=FakeSTT(text="Tôi muốn tiết kiệm."),
            settings=VoiceAnswerSettings(
                language="en", note_types={"Interview": {"language": "vi"}}
            ),
        )
        _speak(controller)
        assert stt.calls[0][1]["language"] == "vi"
        assert controller.result_for(bridge.card).language == "vi"

    def test_without_a_setting_the_detected_language_is_used(self):
        controller, bridge, *_ = _build(
            stt=FakeSTT(text="投資は報われる", language="ja"),
            settings=VoiceAnswerSettings(language=""),
        )
        _speak(controller)
        assert controller.result_for(bridge.card).report.unsupported == "ja"

    def test_the_meaning_check_is_skipped_with_a_note_for_other_languages(self):
        def embedder():
            raise AssertionError("not for French")

        controller, bridge, *_ = _build(
            settings=VoiceAnswerSettings(language="fr", semantic_check=True),
            embedder=embedder,
        )
        _speak(controller)
        assert controller.result_for(bridge.card).notes == [MEANING_ENGLISH_ONLY]

    def test_a_multilingual_model_checks_the_meaning_of_other_languages(self):
        controller, bridge, *_ = _build(
            settings=VoiceAnswerSettings(language="fr", semantic_check=True),
            embedding_model="paraphrase-multilingual-MiniLM-L12-v2",
        )
        _speak(controller)

        result = controller.result_for(bridge.card)
        assert result.notes == []
        assert result.report.similarity is not None


class TestWhichAnswer:
    def test_the_card_says_which_field_is_its_answer(self):
        card = FakeCard(
            fields={"Front": "der Hund", "Back": "the dog"},
            front="{{Back}}",
            back="{{FrontSide}}<hr id=answer>{{Front}}",
            ord=1,
        )
        controller, bridge, *_ = _build(
            bridge=FakeBridge(card=card), stt=FakeSTT(text="der Hund")
        )
        _speak(controller)

        assert controller.result_for(bridge.card).answer.text == "der Hund"

    def test_a_note_that_cannot_be_read_still_shows_what_was_said(self):
        class _Broken(FakeBridge):
            def card_view(self, card):
                raise KeyError("note type gone")

        controller, bridge, *_ = _build(bridge=_Broken())
        _speak(controller)

        result = controller.result_for(bridge.card)
        assert result.transcript
        assert result.answer.is_empty()


class TestSlowTiers:
    def test_meaning_and_feedback_arrive_after_tier_one(self):
        bridge = FakeBridge()
        bridge.defer = True
        settings = VoiceAnswerSettings(semantic_check=True, llm_feedback=True)
        controller, *_ = _build(bridge=bridge, settings=settings)
        controller.toggle()
        controller.toggle()
        bridge.run_deferred()  # the transcription
        result = controller.result_for(bridge.card)
        assert result.pending == {"meaning", "feedback"}
        assert result.report.similarity is None

        bridge.run_deferred()  # both slow tiers

        assert result.pending == set()
        assert result.report.similarity == 1.0
        assert result.report.feedback.suggestion == "Add an example."
        # The answer side was showing (submit flipped it), so the panel was redrawn.
        assert "window.omniaVoice" in bridge.evals[-1]

    def test_a_failing_tier_leaves_a_note_and_keeps_tier_one(self):
        def broken():
            raise ProviderError("Speech recognition isn't installed")

        controller, bridge, *_ = _build(
            settings=VoiceAnswerSettings(semantic_check=True), embedder=broken
        )
        _speak(controller)
        result = controller.result_for(bridge.card)
        assert result.notes == [
            "The meaning check is unavailable: Speech recognition isn't installed"
        ]
        assert result.report.summary() == "1/2 key phrases (50%)"


class TestFailures:
    def test_a_provider_error_is_a_tooltip_and_back_to_idle(self):
        stt = FakeSTT(error=ProviderError("server unreachable"))
        controller, bridge, *_ = _build(stt=stt)
        _speak(controller)
        assert controller.phase == IDLE
        assert bridge.tooltips == ["Transcription failed: server unreachable"]

    def test_nothing_recorded(self):
        controller, bridge, *_ = _build(recorder=FakeRecorder(audio=b"", error=""))
        _speak(controller)
        assert bridge.tooltips == ["Nothing was recorded."]

    def test_silence_is_reported(self):
        controller, bridge, *_ = _build(stt=FakeSTT(text=" . "))
        _speak(controller)
        assert bridge.tooltips[0].startswith("Nothing was heard")
        assert controller.result_for(bridge.card) is None

    def test_a_recorder_that_never_answers_is_abandoned(self):
        recorder = FakeRecorder()
        recorder.hold = True
        controller, bridge, *_ = _build(recorder=recorder)
        _speak(controller)
        bridge.fire_timers(STOP_WATCHDOG_MS)
        assert controller.phase == IDLE
        assert bridge.tooltips == ["The recording could not be saved."]

    def test_the_watchdog_leaves_a_working_provider_alone(self):
        bridge = FakeBridge()
        bridge.defer = True
        controller, *_ = _build(bridge=bridge)
        _speak(controller)
        bridge.fire_timers(STOP_WATCHDOG_MS)
        assert controller.phase == TRANSCRIBING
        assert bridge.tooltips == []

    def test_toggling_while_transcribing_only_says_so(self):
        bridge = FakeBridge()
        bridge.defer = True
        controller, _b, recorder, *_ = _build(bridge=bridge)
        _speak(controller)
        controller.toggle()
        assert bridge.tooltips == ["Still transcribing your last answer…"]
        assert recorder.starts == 1

    def test_a_first_use_download_gets_a_labelled_progress_dialog(self):
        stt = FakeSTT(pending="the speech model small.en (~484 MB)")
        controller, bridge, *_ = _build(stt=stt)
        _speak(controller)
        assert bridge.labels[0] == (
            "Downloading the speech model small.en (~484 MB) — first use only, then "
            "everything is offline…"
        )

    def test_an_everyday_transcription_has_no_dialog(self):
        controller, bridge, *_ = _build()
        _speak(controller)
        assert bridge.labels[0] is None


class TestAttempts:
    def test_a_late_transcription_never_lands_on_the_next_card(self):
        bridge = FakeBridge(box=True)
        bridge.defer = True
        controller, *_ = _build(bridge=bridge)
        _speak(controller)
        controller.on_question(bridge.card)  # Again: the same card, a new attempt
        bridge.run_deferred()
        assert controller.result_for(bridge.card) is None
        assert not any("typeans" in js for js in bridge.evals)

    def test_a_first_takes_timers_never_touch_a_re_recording_on_the_same_card(self):
        bridge = FakeBridge(side="answer")
        controller, _b, recorder, stt, _ = _build(bridge=bridge)
        _speak(controller)  # take 1, shown on the answer side
        controller.toggle()  # take 2 starts on the same card
        bridge.fire_timers(MAX_RECORDING_MS)  # both takes' auto-stop timers fire
        bridge.fire_timers(STOP_WATCHDOG_MS)  # and take 1's watchdog
        # Only take 2's own auto-stop stopped it: one stop per take, no false failure.
        assert recorder.stops == 2 and len(stt.calls) == 2
        assert bridge.tooltips == []

    def test_a_late_result_of_a_superseded_take_is_dropped(self):
        bridge = FakeBridge(side="answer")
        recorder = FakeRecorder()
        recorder.hold = True
        controller, *_ = _build(bridge=bridge, recorder=recorder)
        controller.toggle()
        controller.toggle()  # take 1 stops; its file is not written yet
        controller.on_question(bridge.card)  # a new question: take 1 is superseded
        recorder.held[0](b"RIFF", "")
        assert controller.result_for(bridge.card) is None
        assert bridge.tooltips == []

    def test_a_new_question_discards_a_recording_in_progress(self):
        controller, _bridge, recorder, *_ = _build()
        controller.toggle()
        controller.on_question(FakeCard(cid=8))
        assert recorder.stops == 1 and controller.phase == IDLE

    def test_a_new_question_clears_results_and_announces_it(self):
        controller, bridge, _rec, _stt, changes = _build()
        _speak(controller)
        controller.on_question(FakeCard(cid=8))
        assert controller.result_for(bridge.card) is None
        assert changes == [1, 1]

    def test_take_result_consumes(self):
        controller, bridge, *_ = _build()
        _speak(controller)
        assert controller.take_result(bridge.card) is not None
        assert controller.result_for(bridge.card) is None

    def test_question_js_draws_an_idle_button(self):
        controller, bridge, *_ = _build()
        js = controller.question_js(bridge.card)
        assert "omnia-voice-btn" in js and '"phase": "idle"' in js


_SURF = "English vocabulary practice. Expected answer: surf."


class TestTheTakeIsHandedOn:
    """A recording that heard something reaches ``on_take`` (the Pronunciation check)."""

    def _controller(self, recorder=None, stt=None, settings=None):
        taken: list[tuple] = []
        settings = settings or VoiceAnswerSettings()
        controller = VoiceController(
            settings,
            bridge=FakeBridge(FakeCard(42, {"Back": "surf"})),
            recorder=recorder or FakeRecorder(b"RIFF-said"),
            transcriber=lambda: stt or FakeSTT(),
            checker=AnswerChecker(settings, embedder=_Vectors, llm=_LLM),
            on_take=lambda *take: taken.append(take),
        )
        return controller, taken

    def test_the_recording_goes_with_its_card_language_and_prompt(self):
        controller, taken = self._controller()
        _speak(controller)
        assert taken == [(42, b"RIFF-said", "en", _SURF)]

    def test_the_check_is_prompted_even_when_grading_is_not(self):
        stt = FakeSTT()
        controller, taken = self._controller(
            stt=stt, settings=VoiceAnswerSettings(recognition_in_grading=False)
        )
        _speak(controller)
        assert stt.prompts == []
        assert taken == [(42, b"RIFF-said", "en", _SURF)]

    def test_out_of_the_checks_scope_the_take_goes_without_a_prompt(self):
        stt = FakeSTT()
        controller, taken = self._controller(
            stt=stt, settings=VoiceAnswerSettings(recognition_in_check=False)
        )
        _speak(controller)
        assert stt.prompts == [_SURF]
        assert taken == [(42, b"RIFF-said", "en", "")]

    def test_nothing_recorded_hands_nothing_on(self):
        controller, taken = self._controller(FakeRecorder(b"", "too short"))
        _speak(controller)
        assert taken == []

    def test_a_transcription_that_failed_hands_nothing_on(self):
        controller, taken = self._controller(stt=FakeSTT(error=RuntimeError("down")))
        _speak(controller)
        assert taken == []

    def test_a_transcription_that_heard_nothing_hands_nothing_on(self):
        controller, taken = self._controller(stt=FakeSTT(text="  "))
        _speak(controller)
        assert taken == []


class TestRecognitionHint:
    def test_a_word_card_sends_its_word_and_example(self):
        bridge = FakeBridge(
            card=FakeCard(
                fields={"Front": "ride waves", "Back": "surf", "Example": "We surf."}
            )
        )
        controller, _b, _r, stt, _ = _build(bridge=bridge)

        _speak(controller)

        assert stt.prompts == [f"{_SURF} Example: We surf."]

    def test_a_typing_card_sends_the_boxs_answer(self):
        bridge = FakeBridge(box=True)
        bridge.expected_typed = "surf"
        controller, _b, _r, stt, _ = _build(bridge=bridge)

        _speak(controller)

        assert stt.prompts == [_SURF]

    def test_a_sentence_card_sends_nothing_by_default(self):
        controller, _b, _r, stt, _ = _build()

        _speak(controller)

        assert stt.prompts == []

    def test_a_sentence_card_sends_the_sentence_when_asked(self):
        controller, _b, _r, stt, _ = _build(
            settings=VoiceAnswerSettings(recognition_content="sentence")
        )

        _speak(controller)

        assert stt.prompts == [
            "English vocabulary practice. Expected answer: Training pays off in the "
            "long run."
        ]

    def test_the_setting_off_sends_no_prompt(self):
        controller, _b, _r, stt, _ = _build(
            settings=VoiceAnswerSettings(bias_recognition=False)
        )

        _speak(controller)

        assert stt.prompts == [] and len(stt.calls) == 1

    def test_a_card_with_no_answer_sends_no_prompt(self):
        bridge = FakeBridge(card=FakeCard(fields={"Front": "Say anything"}))
        controller, _b, _r, stt, _ = _build(bridge=bridge)

        _speak(controller)

        assert stt.prompts == []

    def test_the_log_names_the_word_never_the_example(self, caplog):
        bridge = FakeBridge(
            card=FakeCard(fields={"Back": "surf", "Example": "A private sentence."})
        )
        controller, *_ = _build(bridge=bridge)

        with caplog.at_level("INFO"):
            _speak(controller)

        logged = " ".join(record.getMessage() for record in caplog.records)
        assert "recognition prompt: expected 'surf', with an example" in logged
        assert "private" not in logged


class _PromptLosingSTT(FakeSTT):
    """Hears nothing with a prompt (as Whisper did with "surf"), the plain take without."""

    def __init__(self) -> None:
        super().__init__("Staroff")
        self.prompted = False

    def with_prompt(self, prompt: str):
        super().with_prompt(prompt)
        twin = _PromptLosingSTT()
        twin.calls, twin.prompts, twin.prompted = self.calls, self.prompts, True
        return twin

    def transcribe(self, audio: bytes, *, mime="audio/wav", language=""):
        heard = super().transcribe(audio, mime=mime, language=language)
        return Transcript("", 0.03) if self.prompted else heard


class TestAPromptThatLosesTheWord:
    def test_the_plain_take_is_used_and_handed_on_without_its_prompt(self):
        taken: list[tuple] = []
        settings = VoiceAnswerSettings()
        stt = _PromptLosingSTT()
        controller = VoiceController(
            settings,
            bridge=FakeBridge(FakeCard(42, {"Back": "surf"})),
            recorder=FakeRecorder(b"RIFF-said"),
            transcriber=lambda: stt,
            checker=AnswerChecker(settings, embedder=_Vectors, llm=_LLM),
            on_take=lambda *take: taken.append(take),
        )

        _speak(controller)

        assert len(stt.calls) == 2
        assert controller.result_for(FakeCard(42)).transcript == "Staroff"
        assert taken == [(42, b"RIFF-said", "en", "")]


class TestEveryRecognitionSettingReachesTheRequest:
    """Each Recognition setting changes what the provider is asked, on a word card."""

    @pytest.mark.parametrize(
        "settings, prompts",
        [
            ({}, [f"{_SURF} Example: We surf."]),
            ({"bias_recognition": False}, []),
            ({"recognition_content": "answer"}, [_SURF]),
            ({"recognition_content": "sentence"}, [f"{_SURF} Example: We surf."]),
            ({"recognition_template": "Word: {answer}"}, ["Word: surf"]),
            ({"recognition_in_grading": False}, []),
            ({"recognition_in_check": False}, [f"{_SURF} Example: We surf."]),
        ],
    )
    def test_the_prompt_sent(self, settings, prompts):
        bridge = FakeBridge(
            card=FakeCard(fields={"Back": "surf", "Example": "We surf."})
        )
        controller, _b, _r, stt, _ = _build(
            bridge=bridge, settings=VoiceAnswerSettings(**settings)
        )

        _speak(controller)

        assert stt.prompts == prompts

    @pytest.mark.parametrize(
        "settings, calls",
        [({}, 2), ({"recognition_retry": False}, 1), ({"recognition_floor": 0.0}, 2)],
    )
    def test_the_retry_of_an_empty_prompted_take(self, settings, calls):
        stt = _PromptLosingSTT()
        bridge = FakeBridge(card=FakeCard(fields={"Back": "surf"}))
        controller, *_ = _build(
            bridge=bridge, stt=stt, settings=VoiceAnswerSettings(**settings)
        )

        _speak(controller)

        assert len(stt.calls) == calls


class TestARepairedAnswer:
    """The matching strategy runs on every path; its cleaned answer is typed and shown."""

    def test_on_a_typing_card_only_the_answer_goes_into_the_box(self):
        bridge = FakeBridge(
            card=FakeCard(fields={"Word": "handstand", "KeyPhrases": "handstand"}),
            box=True,
        )
        bridge.expected_typed = "handstand"
        controller, *_ = _build(bridge=bridge, stt=FakeSTT(text="Headstand Handstand"))

        _speak(controller)

        assert '("handstand", true)' in bridge.evals[-1]
        result = controller.result_for(bridge.card)
        assert (result.transcript, result.heard) == ("handstand", "Headstand Handstand")
        assert result.report.attempt.verdict == "self_corrected"

    def test_on_a_speaking_card_the_panel_shows_the_answer_and_what_was_heard(self):
        bridge = FakeBridge(card=FakeCard(fields={"Back": "handstand"}))
        controller, *_ = _build(bridge=bridge, stt=FakeSTT(text="Headstand Handstand"))

        _speak(controller)

        payload = controller.result_for(bridge.card).payload()
        assert (payload["transcript"], payload["heard"]) == (
            "handstand",
            "Headstand Handstand",
        )

    def test_a_fluent_answer_is_shown_as_said(self):
        bridge = FakeBridge(card=FakeCard(fields={"Back": "handstand"}))
        controller, *_ = _build(bridge=bridge, stt=FakeSTT(text="Handstand."))

        _speak(controller)

        result = controller.result_for(bridge.card)
        assert (result.transcript, result.heard) == ("Handstand", "")


class TestTheNoteTypesGradingSwitch:
    def _result(self, **card):
        bridge = FakeBridge(
            card=FakeCard(fields={"Back": "handstand", "KeyPhrases": "handstand"})
        )
        settings = VoiceAnswerSettings(
            grade_from_coverage=True,
            note_types={"Interview": {"key_phrases_field": "KeyPhrases", **card}},
        )
        controller, *_ = _build(
            bridge=bridge, settings=settings, stt=FakeSTT(text="handstand")
        )
        _speak(controller)
        return controller.result_for(bridge.card)

    def test_on_by_default_voice_answer_grades(self):
        assert self._result().grades is True

    def test_off_it_still_checks_but_grades_nothing(self):
        result = self._result(grades=False)

        assert result.grades is False and result.report is not None
