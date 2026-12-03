"""The record → transcribe → deliver flow, headless (bridge, recorder and provider faked)."""

from __future__ import annotations

import json

from voice_fakes import FakeBridge, FakeCard, FakeRecorder, FakeSTT

from omnia.core.providers.errors import ProviderError
from omnia.plugins.voice_answer.checker import AnswerChecker
from omnia.plugins.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.voice_answer.controller import (
    MAX_RECORDING_MS,
    STOP_WATCHDOG_MS,
    VoiceController,
)
from omnia.plugins.voice_answer.view import (
    ERROR,
    IDLE,
    LABELS,
    RECORDING,
    TRANSCRIBING,
)


def _build(
    *,
    bridge=None,
    recorder=None,
    stt=None,
    settings=None,
    embedder=None,
    llm=None,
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

    def test_a_page_without_the_box_falls_back_to_the_display_path(self):
        controller, bridge, *_ = _build(bridge=FakeBridge(box=True))
        _speak(controller)
        controller.on_no_box()
        result = controller.result_for(bridge.card)
        assert not result.typed and result.report is not None
        assert bridge.answers_shown == 1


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
