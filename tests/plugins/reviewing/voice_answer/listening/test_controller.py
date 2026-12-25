"""The record → transcribe → deliver flow, headless (bridge, recorder and provider faked)."""

from __future__ import annotations

import json

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.stt.provider import Transcript
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.tiers import MEANING_ENGLISH_ONLY
from omnia.plugins.reviewing.voice_answer.listening.controller import (
    MAX_RECORDING_MS,
    STOP_WATCHDOG_MS,
    VoiceController,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition import HintAids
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
    scoped,
    scoped_section,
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
    section=None,
    listen_note=str,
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
        scoped=scoped(section) if section is not None else None,
        listen_note=listen_note,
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


#: Advanced › Show the answer after transcribing, off.
_SUBMIT_OFF = VoiceAnswerSettings(submit_after_transcribing=False)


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
            settings=_SUBMIT_OFF,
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
    def test_a_card_whose_note_type_is_switched_off_is_not_recorded(self):
        section = scoped_section(
            {}, {"Card 2": {}}, switches={"": False, "Card 2": True}
        )
        controller, bridge, recorder, *_ = _build(section=section)
        controller.toggle()

        assert recorder.starts == 0
        assert "Voice Answer is off for this card" in bridge.tooltips[-1]
        assert "On/Off" in bridge.tooltips[-1]

    def test_a_card_switched_back_on_is_recorded_in_its_own_language(self):
        section = scoped_section(
            {},
            {"Card 1": {"language": "fr"}},
            switches={"": False, "Card 1": True},
        )
        controller, _bridge, recorder, stt, _ = _build(section=section)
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

    def test_a_pressed_answer_has_no_latency(self):
        # Manual mode: the press starts the answer, so the speed factor cannot time it.
        controller, bridge, *_ = _build()
        _speak(controller)

        result = controller.result_for(bridge.card)
        assert result.latency_s is None
        assert result.spoken().transcript == "It will pay off"

    def test_on_the_answer_side_it_draws_at_once(self):
        controller, bridge, *_ = _build(bridge=FakeBridge(side="answer"))
        _speak(controller)
        assert bridge.answers_shown == 0
        assert "window.omniaVoice = payload" in bridge.evals[-1]

    def test_submit_off_keeps_the_question_and_labels_the_button(self):
        controller, bridge, *_ = _build(settings=_SUBMIT_OFF)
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
        section = scoped_section({"answer_fields": "Model", "key_phrases_field": "P"})
        bridge = FakeBridge(card=FakeCard(fields={"Model": "x", "P": "pay off"}))
        controller, *_ = _build(bridge=bridge, section=section)
        _speak(controller)
        assert controller.result_for(bridge.card).report.phrase_coverage == 1.0


class TestTheAnswerPanel:
    """The panel is drawn as the card's own "Answer panel" says (card > note type > page)."""

    def test_by_default_the_full_panel_is_drawn(self):
        controller, bridge, *_ = _build()
        _speak(controller)

        assert controller.result_for(bridge.card).panel == "full"
        assert '}, "full");' in controller.answer_js(bridge.card)

    def test_a_note_types_own_choice_is_drawn_and_redrawn(self):
        section = scoped_section({"answer_panel": "compact"})
        controller, bridge, *_ = _build(
            bridge=FakeBridge(side="answer"), section=section
        )
        _speak(controller)

        assert controller.result_for(bridge.card).panel == "compact"
        assert '}, "compact");' in bridge.evals[-1]

    def test_the_verdict_reaches_the_panel_and_the_template(self):
        controller, bridge, *_ = _build()
        _speak(controller)

        # "It will pay off" says one of the card's two key phrases: not right.
        assert controller.result_for(bridge.card).payload()["verdict"] == "incorrect"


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
            section=scoped_section({"language": "vi"}, language="en"),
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

    @pytest.mark.parametrize(
        ("panel", "pending"),
        [("compact", {"meaning", "feedback"}), ("off", {"meaning"})],
    )
    def test_no_panel_asks_the_ai_nothing(self, panel, pending):
        bridge = FakeBridge()
        bridge.defer = True
        settings = VoiceAnswerSettings(
            semantic_check=True, llm_feedback=True, answer_panel=panel
        )
        controller, *_ = _build(bridge=bridge, settings=settings)
        controller.toggle()
        controller.toggle()
        bridge.run_deferred()  # the transcription

        assert controller.result_for(bridge.card).pending == pending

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

    def test_how_the_take_was_listened_to_is_a_line_of_its_panel(self):
        controller, bridge, *_ = _build(
            listen_note=lambda: "Heard as Robust: it is off."
        )

        _speak(controller)

        assert controller.result_for(bridge.card).notes == [
            "Heard as Robust: it is off."
        ]

    def test_a_dropped_takes_line_is_not_the_next_ones(self):
        waiting = ["Heard as Robust: it is off."]
        controller, bridge, *_ = _build(
            listen_note=lambda: waiting.pop() if waiting else ""
        )
        controller.toggle()
        controller.cancel()

        _speak(controller)

        assert controller.result_for(bridge.card).notes == []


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


_SURF = "surf."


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
        assert taken == [(42, b"RIFF-said", "en", _SURF, None)]

    def test_the_take_carries_its_prompt_even_when_grading_is_not_hinted(self):
        # The check's own "Hint the expected answer" decides whether it is sent there.
        stt = FakeSTT()
        controller, taken = self._controller(
            stt=stt, settings=VoiceAnswerSettings(hint_strength="off")
        )
        _speak(controller)
        assert stt.prompts == []
        assert taken == [(42, b"RIFF-said", "en", _SURF, None)]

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
    def test_a_word_card_sends_its_word_alone_never_its_example(self):
        bridge = FakeBridge(
            card=FakeCard(
                fields={"Front": "ride waves", "Back": "surf", "Example": "We surf."}
            )
        )
        controller, _b, _r, stt, _ = _build(bridge=bridge)

        _speak(controller)

        assert stt.prompts == [_SURF]

    def test_a_typing_card_sends_the_boxs_answer(self):
        bridge = FakeBridge(box=True)
        bridge.expected_typed = "surf"
        controller, _b, _r, stt, _ = _build(bridge=bridge)

        _speak(controller)

        assert stt.prompts == [_SURF]

    def test_a_sentence_card_sends_the_sentence_whole(self):
        controller, _b, _r, stt, _ = _build()

        _speak(controller)

        assert stt.prompts == ["Training pays off in the long run."]

    def test_the_setting_off_sends_no_prompt(self):
        controller, _b, _r, stt, _ = _build(
            settings=VoiceAnswerSettings(hint_strength="off")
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
        assert "recognition hint: full, expected 'surf'" in logged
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
        # The check still gets the card's prompt: its own hint decides whether to send it.
        assert taken == [(42, b"RIFF-said", "en", _SURF, None)]


class TestTheFixedRetry:
    """The retry is always on: an empty or unsure prompted take is heard again plainly."""

    @pytest.mark.parametrize(
        "settings, calls", [({}, 2), ({"hint_strength": "off"}, 1)]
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
        section = scoped_section(
            {"key_phrases_field": "KeyPhrases", **card}, grade_from_coverage=True
        )
        controller, *_ = _build(
            bridge=bridge, section=section, stt=FakeSTT(text="handstand")
        )
        _speak(controller)
        return controller.result_for(bridge.card)

    def test_on_by_default_voice_answer_grades(self):
        assert self._result().grades is True

    def test_off_it_still_checks_but_grades_nothing(self):
        result = self._result(grade_from_coverage=False)

        assert result.grades is False and result.report is not None


class TestTheAcousticCheck:
    """Heard untold, then scored: the answer graded over what was heard, said where it shows."""

    def _controller(self, side="answer", box=False, scores=(-0.9004, -0.9648)):
        taken: list[tuple] = []
        settings = VoiceAnswerSettings(hint_strength="acoustic")
        bridge = FakeBridge(FakeCard(42, {"Back": "pounce"}), side=side, box=box)
        bridge.expected_typed = "pounce"
        stt = FakeSTT("Pounds.")
        controller = VoiceController(
            settings,
            bridge=bridge,
            recorder=FakeRecorder(b"RIFF-said"),
            transcriber=lambda: stt,
            checker=AnswerChecker(settings, embedder=_Vectors, llm=_LLM),
            on_take=lambda *take: taken.append(take),
            hint_aids=HintAids(scorer=lambda audio, candidates, language: list(scores)),
        )
        return controller, bridge, stt, taken

    def test_the_answer_is_graded_and_the_panel_and_the_check_say_why(self):
        controller, _bridge, stt, taken = self._controller()

        _speak(controller)

        result = controller.result_for(FakeCard(42))
        assert stt.prompts == []
        assert result.transcript == "Pounce" and result.acceptance.heard == "Pounds."
        assert "→ acoustic check: “pounce.”" in str(result.notes[0]).lower()
        assert result.payload()["acoustic"]["heard"] == "Pounds."
        assert "→ acoustic check: “pounce.”" in str(taken[0][4]).lower()

    def test_below_the_ratio_what_was_heard_is_graded(self):
        controller, *_ = self._controller(scores=(-0.5, -3.0))

        _speak(controller)

        result = controller.result_for(FakeCard(42))
        assert result.transcript == "Pounds" and result.acceptance is None
        # The panel says why what was heard stays.
        (note,) = result.notes
        assert "→ Acoustic check: kept “Pounds.”" in str(note)

    def test_a_typed_take_says_it_in_the_button_s_line(self):
        controller, bridge, *_ = self._controller(side="question", box=True)

        _speak(controller)

        assert any("acoustic check" in str(js).lower() for js in bridge.evals)


class TestTheCardsOwnSpeechModel:
    """A note type's own speech model hears its answers (ADR-115); others keep Voice Answer's."""

    def _controller(self, card):
        pins: list[dict] = []
        settings = VoiceAnswerSettings()
        stt = FakeSTT("pounce")
        controller = VoiceController(
            settings,
            bridge=FakeBridge(card, side="answer"),
            recorder=FakeRecorder(b"RIFF-said"),
            transcriber=lambda **pin: pins.append(pin) or stt,
            checker=AnswerChecker(settings, embedder=_Vectors, llm=_LLM),
            scoped=scoped(
                scoped_section(
                    {"own_speech_provider": "custom:home", "own_speech_model": "tiny"}
                )
            ),
        )
        return controller, pins

    def test_its_own_model_is_pinned(self):
        controller, pins = self._controller(FakeCard(42, {"Back": "pounce"}))
        _speak(controller)
        assert pins == [{"provider": "custom:home", "model": "tiny", "mode": ""}]

    def test_another_note_type_uses_voice_answer_s_choice(self):
        card = FakeCard(42, {"Back": "pounce"}, note_type_id=2002)
        controller, pins = self._controller(card)
        _speak(controller)
        assert pins == [{}]
