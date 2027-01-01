"""Voice Answer's wiring: seams on enable, nothing left on disable, shortcut, pycmd, grading."""

from __future__ import annotations

import logging
import types
from functools import partialmethod
from pathlib import Path

import pytest

from omnia.core.components.config.schema import schema_from_model
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.intelligence.speech.listening.turn import (
    SPEECH_STARTED,
    TURN_ENDED,
)
from omnia.core.registry import COMPONENT_REGISTRY
from omnia.core.reviewer.answer_events import AnswerEvents
from omnia.core.reviewer.bottom_bar import BottomBar
from omnia.core.reviewer.ease_pipeline import (
    DifficultyReward,
    EasePipeline,
    GradeSource,
    HelpPenalty,
    MeasuredEase,
)
from omnia.core.reviewer.reading_pause import ReadingPause
from omnia.core.reviewer.voice_input import VoiceInput
from omnia.core.reviewer.web_injector import WebInjector
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.voice_answer import VoiceAnswerPlugin
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.matching.grading import CoverageGrader
from omnia.plugins.reviewing.voice_answer.matching.score.options import ScoreOptions
from omnia.plugins.reviewing.voice_answer.reviewer.listening_model import ListeningModel
from tests.plugins.reviewing.voice_answer.voice_fakes import (
    CARD_1,
    FakeBridge,
    FakeCard,
    FakeListener,
    FakeRecorder,
    FakeSTT,
    scoped_section,
)

#: A model answer of more than 15 words: an explanation, never one target to match.
_LONG_ANSWER = (
    "Training pays off in the long run because skilled staff stay longer and they "
    "teach the next people who join the team."
)
#: The back's "Start listening after" ("done"), as the default settings set it.
_DONE_SETTLE_MS = round(VoiceAnswerSettings().done_listen_after_seconds * 1000)


class _Providers:
    def __init__(self, stt: FakeSTT) -> None:
        self._stt = stt
        self.stt_calls: list[dict] = []
        #: The endpoints whose catalog was read (TODO 71).
        self.catalogs_read: list[str] = []

    def stt(self, *, provider: str = "", model: str = "", mode: str = ""):
        call = {"provider": provider, "model": model}
        if mode:
            call["mode"] = mode
        self.stt_calls.append(call)
        return self._stt

    def embedder(self):
        raise AssertionError("the meaning check is off in these tests")

    def embedding_model(self):
        return ""

    def llm(self):
        raise AssertionError("AI feedback is off in these tests")

    def read_catalog(self, provider: str) -> None:
        self.catalogs_read.append(provider)


@pytest.fixture
def env(monkeypatch, gui_hooks, tmp_path):
    """An enabled plugin over fakes; ``env.enable(**settings)`` builds it."""
    import tempfile

    # The Pronunciation check keeps each take in the temp folder: this test's, not the system's.
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    reviewer = object()
    evals: list[str] = []
    tooltips: list[str] = []
    monkeypatch.setattr(
        "omnia.plugins.reviewing.voice_answer.MicRecorder", FakeRecorder
    )
    timers: list[tuple[int, object]] = []
    window = types.SimpleNamespace(
        reviewer=reviewer,
        progress=types.SimpleNamespace(
            single_shot=lambda ms, callback: timers.append((ms, callback))
        ),
    )
    monkeypatch.setattr(anki_compat, "main_window", lambda: window)
    monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
    monkeypatch.setattr(
        anki_compat, "show_tooltip", lambda text, period_ms=None: tooltips.append(text)
    )
    monkeypatch.setattr(anki_compat, "shortcut_already_taken", lambda seq: [])
    monkeypatch.setattr(anki_compat, "audio_still_playing", lambda: False)
    listener = FakeListener()
    # Hands-free turns are driven through the fake: what the detector would have heard.
    monkeypatch.setattr(
        "omnia.plugins.reviewing.voice_answer.TurnListener", lambda *_a, **_k: listener
    )

    space = types.SimpleNamespace(
        reviewer=reviewer,
        evals=evals,
        tooltips=tooltips,
        hooks=gui_hooks,
        listener=listener,
        timers=timers,
        tmp_path=tmp_path,
    )

    def enable(bridge=None, section=None, **settings):
        plugin = VoiceAnswerPlugin()
        plugin.id = "voice_answer"
        plugin._bridge = bridge or FakeBridge()
        stt = FakeSTT()
        web = WebInjector()
        ctx = types.SimpleNamespace(
            plugin_id="voice_answer",
            settings=VoiceAnswerSettings(**settings),
            log=logging.getLogger("omnia.test"),
            ease=EasePipeline(),
            web=web,
            bar=BottomBar(web),
            voice=VoiceInput(web),
            answers=AnswerEvents(web),
            reading=ReadingPause(),
            providers=_Providers(stt),
            # The section as stored: the settings, and any scope's own (``section``).
            config=types.SimpleNamespace(
                raw_section=lambda _id: {**settings, **(section or {})}
            ),
            paths=types.SimpleNamespace(user_files_dir=tmp_path / "user_files"),
        )
        plugin.on_enable(ctx)
        space.plugin, space.ctx, space.stt = plugin, ctx, stt
        space.bridge = plugin._bridge
        return plugin

    space.enable = enable
    return space


def _record_spec(env) -> dict:
    """The 🎤's spec in the bar (the 🗣 of the Pronunciation check sits beside it)."""
    (spec,) = [s for s in env.ctx.bar.specs() if s["plugin"] == "voice_answer"]
    return spec


class TestRegistration:
    def test_registered_and_opt_in(self):
        import omnia.plugins  # noqa: F401 - runs every @register

        cls = COMPONENT_REGISTRY["voice_answer"]
        assert cls is VoiceAnswerPlugin
        assert cls.enabled_by_default is False
        assert cls.config_model is VoiceAnswerSettings

    def test_its_former_answer_by_voice_becomes_the_scope_switch(self):
        # Core moves a stored "answer_by_voice" into the scopes' switches once, at startup.
        assert VoiceAnswerPlugin.former_scope_switch == "answer_by_voice"
        assert "answer_by_voice" not in VoiceAnswerSettings.__fields__


class TestWhatItSays:
    """No word of the deleted local speech engine (§5.1): a model is picked, in EN and VI."""

    def test_the_tips_say_to_pick_a_speech_model_and_sentence_embedding(self):
        tooltip = VoiceAnswerPlugin.tooltip

        for half in (str(tooltip), tooltip.vi):
            assert "speech runtime" not in half
            assert "Local models" not in half and "Model trên máy" not in half
        assert "AI → Settings → Speech (" in str(tooltip)
        assert "AI → Cài đặt → Giọng nói (" in tooltip.vi
        assert "Sentence embedding" in str(tooltip)
        assert "nhúng câu (sentence embedding)" in tooltip.vi
        assert "offline and free" not in str(tooltip)

    def test_the_usage_line_says_to_pick_a_speech_model(self):
        usage = VoiceAnswerPlugin.usage

        for half in (str(usage), usage.vi):
            assert "Local models" not in half and "Model trên máy" not in half
        assert "AI → Settings → Speech" in str(usage)
        assert "AI → Cài đặt → Giọng nói" in usage.vi


class TestLifecycle:
    def test_enable_wires_web_hooks_and_no_grader_by_default(self, env):
        env.enable()
        web, ease = env.ctx.web, env.ctx.ease
        assert "voice_answer" in web._assets
        assert "voice_answer" in web._dynamic
        assert ("voice_answer", "toggle") in web._router._handlers
        assert env.hooks.reviewer_did_show_question.count() == 1
        assert env.hooks.state_shortcuts_will_change.count() == 1
        assert not ease.has_transformers()
        assert ease.describe_all(FakeCard()) == []

    def test_disable_leaves_no_trace(self, env):
        plugin = env.enable(grade_from_coverage=True)
        plugin.on_disable(env.ctx)
        web, ease = env.ctx.web, env.ctx.ease
        assert "voice_answer" not in web._assets
        assert "voice_answer" not in web._dynamic
        assert not web._router._handlers
        assert not ease.has_transformers()
        assert env.hooks.reviewer_did_show_question.count() == 0
        assert env.hooks.reviewer_will_end.count() == 0
        assert env.hooks.state_shortcuts_will_change.count() == 0
        assert "omnia-voice-btn" in env.evals[-1]  # the button is taken off the page
        assert "omnia-pron" in env.evals[-1]  # and the Pronunciation check's box

    def test_its_spoken_practice_is_published_while_it_is_on(self, env):
        from omnia.core.components import services
        from omnia.plugins.reviewing.voice_answer.feedback.practice import (
            CAPABILITY,
            SpokenPractice,
        )

        plugin = env.enable()
        assert isinstance(services.lookup(CAPABILITY), SpokenPractice)
        plugin.on_disable(env.ctx)
        assert services.lookup(CAPABILITY) is None

    def test_its_spoken_practice_hears_with_the_card_s_own_speech_model(self, env):
        from omnia.core.components import services
        from omnia.plugins.reviewing.voice_answer.feedback.practice import CAPABILITY

        own = {"own_speech_provider": "custom:home", "own_speech_model": "tiny"}
        plugin = env.enable(section=scoped_section(own))
        turn = services.lookup(CAPABILITY)._dictation()

        turn._transcription._transcriber()

        assert env.ctx.providers.stt_calls == [
            {"provider": "custom:home", "model": "tiny"}
        ]
        plugin.on_disable(env.ctx)

    def test_turning_on_reads_each_speech_endpoint_s_catalog(self, env):
        # So a By-words take is scored by default from its first take (TODO 71).
        own = {"own_speech_provider": "custom:home", "own_speech_model": "tiny"}

        plugin = env.enable(section=scoped_section(own))

        assert env.ctx.providers.catalogs_read == ["custom:home"]
        plugin.on_disable(env.ctx)


class TestPlacement:
    """The 🎤 button sits in Anki's bottom bar by default; the corners stay (ADR-038)."""

    def test_by_default_it_is_the_first_button_after_edit(self, env):
        plugin = env.enable()
        assert plugin._controller.question_js(FakeCard()) == ""  # nothing in the card
        [spec] = env.ctx.bar.specs()
        assert (spec["plugin"], spec["order"], spec["click"]) == (
            "voice_answer",
            10,
            "omnia:voice_answer:toggle",
        )
        assert (spec["icon"], spec["label"], spec["state"]) == ("🎤", "", "idle")
        assert spec["name"] == "Answer by voice (Ctrl+Shift+R)"

    def test_on_a_mac_the_button_names_the_keys_its_keyboard_shows(
        self, env, monkeypatch
    ):
        """Its name (the tip and the aria-label) said Ctrl+Shift+R where the Mac shows ⇧⌘R."""
        from omnia.core.language.i18n import shortcuts

        monkeypatch.setattr(shortcuts, "this_platform", lambda: "darwin")
        env.enable()._controller.question_js(FakeCard())

        [spec] = env.ctx.bar.specs()
        assert spec["name"] == "Answer by voice (⇧⌘R)"

    def test_recording_and_transcribing_show_on_the_bar_button(self, env):
        plugin = env.enable()
        plugin._controller.toggle()
        assert env.ctx.bar.specs()[0]["label"] == "Recording…"
        assert env.ctx.bar.specs()[0]["state"] == "recording"

    def test_a_stored_position_is_ignored_the_button_is_in_the_bar(self, env):
        # "Position" is gone: a section an older build wrote still puts it after Edit.
        env.enable(section={"position": "top_left"}, position="top_left")
        js = env.plugin._controller.question_js(FakeCard())
        assert "omnia-voice-btn" not in js
        assert [s["plugin"] for s in env.ctx.bar.specs()] == ["voice_answer"]

    def test_a_hidden_button_is_not_put_in_the_bar(self, env):
        plugin = env.enable(show_button=False)
        assert "(false, " in plugin._controller.question_js(FakeCard())
        assert env.ctx.bar.specs() == []

    def test_the_check_button_leaves_the_bar_with_the_record_button(self, env):
        plugin = env.enable(show_button=False)
        plugin._controller.question_js(FakeCard())
        env.hooks.reviewer_did_show_question.fire(env.bridge.card)
        env.ctx.web._dynamic["voice_answer"]["answer"](env.bridge.card)
        assert env.ctx.bar.specs() == []  # neither the 🎤 nor the 🗣

    def test_the_check_button_sits_beside_a_record_button_in_the_bar(self, env):
        plugin = env.enable()
        plugin._controller.question_js(FakeCard())
        env.hooks.reviewer_did_show_question.fire(env.bridge.card)
        assert [s["plugin"] for s in env.ctx.bar.specs()] == [
            "voice_answer",
            "voice_answer.pron",
        ]

    def test_disable_takes_the_bar_button_away(self, env):
        plugin = env.enable()
        controller = plugin._controller
        controller.question_js(FakeCard())
        plugin.on_disable(env.ctx)
        assert env.ctx.bar.specs() == []
        controller.toggle()  # a late callback of the old controller draws nothing
        assert env.ctx.bar.specs() == []


class TestPycmd:
    def test_the_bar_button_toggles_from_the_reviewers_bottom_bar(self, env):
        plugin = env.enable()
        from_bar = types.SimpleNamespace(reviewer=env.reviewer)  # ReviewerBottomBar
        handled, result = env.ctx.web._router.dispatch(
            "omnia:voice_answer:toggle", from_bar
        )
        assert handled and result == {"ok": True, "phase": "recording"}
        assert plugin._controller.phase == "recording"
        other_bar = types.SimpleNamespace(reviewer=object())
        _handled, refused = env.ctx.web._router.dispatch(
            "omnia:voice_answer:toggle", other_bar
        )
        assert refused["ok"] is False

    def test_the_button_toggles_from_the_reviewer(self, env):
        plugin = env.enable()
        handled, result = env.ctx.web._router.dispatch(
            "omnia:voice_answer:toggle", env.reviewer
        )
        assert handled and result == {"ok": True, "phase": "recording"}
        assert plugin._controller.phase == "recording"

    def test_another_webview_is_refused(self, env):
        plugin = env.enable()
        _handled, result = env.ctx.web._router.dispatch(
            "omnia:voice_answer:toggle", object()
        )
        assert result["ok"] is False
        assert plugin._controller.phase == "idle"

    def test_a_recording_pins_nothing_so_its_hub_resolves_the_choice(self, env):
        # Its own hub view applies Voice Answer's speech-to-text choice (ADR-034); a pin here
        # would override the learner's choice.
        env.enable(local_model="tiny.en", speech_provider="openai")
        env.plugin._controller.toggle()
        env.plugin._controller.toggle()
        assert env.ctx.providers.stt_calls == [{"provider": "", "model": ""}]

    def test_the_provider_is_asked_for_per_recording(self, env):
        # So a choice changed while reviewing applies to the next answer.
        env.enable()
        for _ in range(2):
            env.plugin._controller.toggle()
            env.plugin._controller.toggle()
        assert len(env.ctx.providers.stt_calls) == 2


class TestShortcut:
    def test_added_to_the_reviewer_keys(self, env):
        plugin = env.enable()
        keys = [("e", object())]
        plugin._on_shortcuts("review", keys)
        assert keys[1:] == [
            ("Ctrl+Shift+R", plugin._on_shortcut),
            ("Ctrl+Shift+K", plugin._on_check_shortcut),
        ]
        keys[1][1]()
        assert plugin._controller.phase == "recording"

    def test_the_check_key_opens_the_check_of_the_card_on_screen(self, env):
        plugin = env.enable(bridge=FakeBridge(side="answer"))
        plugin._controller.toggle()
        plugin._controller.toggle()
        keys: list = []
        plugin._on_shortcuts("review", keys)
        keys[-1][1]()
        assert any("omnia-pron-panel" in js for js in env.bridge.evals)
        assert ("hold", 7) in env.bridge.answer_holds
        keys[-1][1]()  # again: closes it, and Auto Flip times the answer again
        assert env.bridge.answer_holds[-1] == ("release", 7)

    def test_a_key_still_bound_after_disable_does_nothing(self, env):
        plugin = env.enable()
        keys: list = []
        plugin._on_shortcuts("review", keys)
        plugin.on_disable(env.ctx)
        keys[-1][1]()  # the reviewer has not rebuilt its key list yet
        assert plugin._controller is None

    def test_not_added_outside_review(self, env):
        plugin = env.enable()
        keys: list = []
        plugin._on_shortcuts("deckBrowser", keys)
        assert keys == []

    def test_a_clash_with_an_anki_key_is_not_bound_and_said_once(self, env):
        plugin = env.enable(shortcut="shift+v", check_shortcut="")
        keys = [("Shift+v", object())]
        plugin._on_shortcuts("review", keys)
        plugin._on_shortcuts("review", keys)
        assert len(keys) == 1
        assert len(env.tooltips) == 1
        assert (
            "shift+v is already used by one of Anki's reviewer keys" in env.tooltips[0]
        )

    def test_a_clash_with_a_menu_action_names_it(self, env, monkeypatch):
        monkeypatch.setattr(
            anki_compat, "shortcut_already_taken", lambda seq: ["Some Add-on"]
        )
        plugin = env.enable()
        keys: list = []
        plugin._on_shortcuts("review", keys)
        assert keys == []
        assert "already used by Some Add-on" in env.tooltips[0]

    def test_a_taken_check_key_names_the_button_that_still_works(self, env):
        plugin = env.enable(check_shortcut="shift+v")
        keys = [("Shift+v", object())]
        plugin._on_shortcuts("review", keys)
        assert [key for key, _action in keys] == ["Shift+v", "Ctrl+Shift+R"]
        assert "the 🗣 button still works" in env.tooltips[0]

    def test_an_empty_shortcut_binds_nothing(self, env):
        plugin = env.enable(shortcut="  ", check_shortcut="")
        keys: list = []
        plugin._on_shortcuts("review", keys)
        assert keys == [] and env.tooltips == []


#: The score options a card reads by default: Word match's own default (0.9), not the scorer's floor.
_DEFAULT_SCORE_OPTIONS = ScoreOptions(word_match=VoiceAnswerSettings().word_match)


class TestGrading:
    def _speak(self, env, card=None):
        if card is not None:
            env.bridge.card = card
        env.plugin._controller.toggle()
        env.plugin._controller.toggle()

    def test_coverage_becomes_a_measured_grade_consumed_once(self, env):
        env.enable(grade_from_coverage=True)
        self._speak(env)  # "It will pay off": 1 of 2 key phrases
        card = env.bridge.card
        ease = env.ctx.ease

        preview = ease.decide(card, 3, apply=False, ease_max=4)
        assert preview.final == 2 and preview.steps[0].measured
        real = ease.decide(card, 3, ease_max=4)
        assert real.final == 2
        assert ease.decide(card, 3, ease_max=4).final == 3  # consumed

    def test_a_card_switched_off_is_off_here_and_not_graded(self, env):
        env.enable(
            section=scoped_section(switches={CARD_1: False}), grade_from_coverage=True
        )
        card = env.bridge.card
        reader = env.plugin._controller.card
        assert not reader.runs_on(card) and reader.runs_on(FakeCard(template="Card 2"))
        # An answer heard while the card was on: switched off since, it is not graded.
        reader.runs_on = lambda _card: True
        self._speak(env)
        del reader.runs_on
        assert env.plugin._controller.result_for(card) is not None

        assert env.ctx.ease.decide(card, 3, ease_max=4).final == 3
        status = env.plugin._status(card)
        assert status is not None and not status.applies
        assert status.state == "off here"

    def test_a_card_switched_off_records_nothing(self, env):
        env.enable(
            section=scoped_section(switches={CARD_1: False}), grade_from_coverage=True
        )

        self._speak(env)

        assert env.plugin._controller.result_for(env.bridge.card) is None
        assert env.stt.calls == []

    def test_a_card_another_feature_asks_itself_is_not_graded_here(self, env):
        env.enable(grade_from_coverage=True)
        self._speak(env)
        card = env.bridge.card
        env.ctx.answers.askers.claim("step_through", lambda _card: True)

        assert env.ctx.ease.decide(card, 3, ease_max=4).final == 3
        assert env.plugin._status(card) is None

    def test_full_coverage_is_easy(self, env):
        env.enable(grade_from_coverage=True)
        env.stt.text = "It will pay off in the long run."
        self._speak(env)
        assert env.ctx.ease.decide(env.bridge.card, 3, ease_max=4).final == 4

    def test_the_three_marks_reach_the_grader(self, env):
        env.enable(
            grade_from_coverage=True, hard_from=0.4, good_from=0.6, easy_from=0.9
        )
        assert env.plugin._marks(env.bridge.card) == CoverageGrader(
            0.4, 0.6, 0.9, options=_DEFAULT_SCORE_OPTIONS
        )

    def test_a_card_reads_its_note_types_marks_and_another_the_global_ones(self, env):
        section = scoped_section({"hard_from": 0.2, "good_from": 0.3, "easy_from": 0.4})
        env.enable(
            section=section,
            grade_from_coverage=True,
            hard_from=0.4,
            good_from=0.6,
            easy_from=0.9,
        )
        other = FakeCard(note_type_id=2002)

        assert env.plugin._marks(env.bridge.card) == CoverageGrader(
            0.2, 0.3, 0.4, options=_DEFAULT_SCORE_OPTIONS
        )
        assert env.plugin._marks(other) == CoverageGrader(
            0.4, 0.6, 0.9, options=_DEFAULT_SCORE_OPTIONS
        )

    def test_one_note_type_grading_is_enough_to_grade_there_only(self, env):
        env.enable(section=scoped_section({"grade_from_coverage": True}))
        other = FakeCard(cid=8, note_type_id=2002)

        assert [s.state for s in env.ctx.ease.describe_all(other)] == []
        self._speak(env)
        assert env.ctx.ease.decide(env.bridge.card, 3, ease_max=4).final == 2

    def test_an_answer_side_re_record_on_a_typing_card_is_graded_too(self, env):
        # Every card shape it heard an answer on (ADR-095).
        bridge = FakeBridge(box=True, side="answer")
        env.enable(grade_from_coverage=True, bridge=bridge)
        self._speak(env)
        result = env.plugin._controller.result_for(bridge.card)
        assert result is not None and not result.typed  # shown, not typed
        assert env.ctx.ease.decide(bridge.card, 3, ease_max=4).final == 2

    def test_a_note_without_key_phrases_is_graded_by_its_answer_match(self, env):
        card = FakeCard(fields={"Back": "Training pays off in the long run."})
        env.enable(grade_from_coverage=True, bridge=FakeBridge(card=card))
        (waiting,) = env.ctx.ease.describe_all(card)
        assert waiting.state == "waiting for a spoken answer"
        env.stt.text = "Training pays off in the long run."
        self._speak(env)

        (status,) = env.ctx.ease.describe_all(card)
        assert status.reason.startswith("answer match 100%")
        assert env.ctx.ease.decide(card, 3, ease_max=4).final == 4

    def test_a_long_answer_without_key_phrases_is_shown_but_never_graded(self, env):
        card = FakeCard(fields={"Back": _LONG_ANSWER})
        env.enable(grade_from_coverage=True, bridge=FakeBridge(card=card))
        assert env.ctx.ease.describe_all(card) == []
        self._speak(env)
        result = env.plugin._controller.result_for(card)
        assert result.report.answer_overlap is not None  # the overlap is displayed
        assert env.ctx.ease.decide(card, 3, ease_max=4).steps == ()
        assert env.ctx.ease.describe_all(card) == []

    def test_a_typing_box_changes_nothing_about_whether_it_grades(self, env):
        card = FakeCard(fields={"Back": "Training pays off in the long run."})
        env.enable(grade_from_coverage=True, bridge=FakeBridge(card=card, box=True))
        env.bridge.expected_typed = "Training pays off in the long run."
        env.stt.text = "Training pays off in the long run."
        self._speak(env)

        decision = env.ctx.ease.decide(card, 3, ease_max=4)
        assert decision.final == 4 and decision.source is GradeSource.SPOKEN

    def test_a_note_type_that_does_not_grade_is_checked_but_not_graded(self, env):
        env.enable(
            grade_from_coverage=True,
            section=scoped_section(
                {"key_phrases_field": "KeyPhrases", "grade_from_coverage": False}
            ),
        )
        card = env.bridge.card
        assert env.ctx.ease.describe_all(card) == []
        self._speak(env)
        assert env.plugin._controller.result_for(card).report is not None
        assert env.ctx.ease.decide(card, 3, ease_max=4).steps == ()
        assert env.ctx.ease.describe_all(card) == []

    def test_a_self_corrected_answer_is_graded_hard(self, env):
        card = FakeCard(fields={"Back": "handstand", "KeyPhrases": "handstand"})
        env.enable(grade_from_coverage=True, bridge=FakeBridge(card=card))
        env.stt.text = "Headstand Handstand"
        self._speak(env)
        assert env.ctx.ease.decide(card, 3, ease_max=4).final == 2

    def test_a_language_without_spaces_is_never_graded(self, env):
        env.enable(grade_from_coverage=True, language="ja")
        self._speak(env)
        assert env.ctx.ease.decide(env.bridge.card, 3, ease_max=4).steps == ()

    def test_a_take_typed_into_the_box_is_measured_as_spoken(self, env):
        # Answer Grading measures the box too; the grading order decides (ADR-094).
        env.enable(grade_from_coverage=True, bridge=FakeBridge(box=True))
        self._speak(env)  # 1 of 2 key phrases

        decision = env.ctx.ease.decide(env.bridge.card, 3, ease_max=4)
        assert decision.final == 2 and decision.source is GradeSource.SPOKEN

    def test_at_a_choice_the_option_said_is_checked_against_the_cards_word(self, env):
        # Memory Stages' hidden box expects the correct option; the card's key phrases
        # field is its Word (no stems), so only the word itself is the right answer.
        section = scoped_section(
            cards={"mean2word": {"key_phrases_field": "Word", "stem": False}}
        )
        card = FakeCard(
            fields={"Word": "resilience", "Definition": "bouncing back"},
            template="mean2word",
        )
        bridge = FakeBridge(card=card, box=True)
        bridge.expected_typed = "resilience"
        plugin = env.enable(grade_from_coverage=True, bridge=bridge, section=section)

        env.stt.text = "Resilience."
        self._speak(env)
        right = plugin._transform(card, 3, apply=True)
        env.stt.text = "Resilient."
        self._speak(env)
        wrong = plugin._transform(card, 3, apply=True)

        assert (right.score, int(right)) == (1.0, 4)
        assert (wrong.score, int(wrong)) == (0.0, 1)

    def _vocab(self, env, **settings):
        """A one-word card (mean2word-like): its Word is the answer and its key phrase."""
        section = scoped_section(
            cards={"mean2word": {"key_phrases_field": "Word", "stem": False}}
        )
        card = FakeCard(
            fields={"Word": "resilient", "Definition": "bouncing back"},
            template="mean2word",
        )
        bridge = FakeBridge(card=card, box=True)
        bridge.expected_typed = "resilient"
        plugin = env.enable(
            grade_from_coverage=True, bridge=bridge, section=section, **settings
        )
        return plugin, card

    @pytest.mark.parametrize(
        ("said", "settings", "ease"),
        [
            ("Resilient.", {}, 4),  # fluent: today's grade
            ("Robust, strong… resilient.", {}, 2),  # self-corrected: 75%, Hard
            ("Robust, resilient.", {"self_correction_penalty": 0.1}, 3),  # 90%: Good
            ("Robust, resilient.", {"self_correction_penalty": 0.0}, 4),  # as fluent
            ("Cat, dog, bird, fish, resilient.", {}, 1),  # spraying: a guess
            ("Robust, resilient.", {"match_strategy": "exact"}, 4),  # today's coverage
        ],
    )
    def test_a_self_corrected_answer_grades_one_step_lower(
        self, env, said, settings, ease
    ):
        plugin, card = self._vocab(env, **settings)
        env.stt.text = said

        self._speak(env)

        assert int(plugin._transform(card, 3, apply=True)) == ease

    def test_grading_status_says_it_was_self_corrected(self, env):
        _plugin, card = self._vocab(env)
        env.stt.text = "Robust, resilient."

        self._speak(env)
        [status] = env.ctx.ease.describe_all(card)

        assert status.state == "measured: Hard"
        assert "Self-corrected (2 tries)" in status.reason

    def test_a_long_card_without_key_phrases_is_heard_but_not_graded(self, env):
        # "Points" is not named like key phrases, and nothing names it.
        card = FakeCard(fields={"Back": _LONG_ANSWER, "Points": "pay off"})
        env.enable(
            grade_from_coverage=True,
            section=scoped_section({"key_phrases_field": ""}),
            bridge=FakeBridge(card=card),
        )
        self._speak(env)

        assert env.plugin._controller.result_for(env.bridge.card) is not None
        assert env.ctx.ease.decide(env.bridge.card, 3, ease_max=4).steps == ()
        assert env.ctx.ease.describe_all(env.bridge.card) == []

    def test_it_registers_as_a_grader_of_spoken_answers(self, env):
        env.enable(grade_from_coverage=True)

        [slot] = env.ctx.ease.grader_order()

        assert (slot.plugin_id, slot.priority, slot.rule) == (
            "voice_answer",
            105,
            False,
        )
        assert slot.measures == frozenset({GradeSource.SPOKEN})

    def test_transformer_returns_a_measured_ease(self, env):
        plugin = env.enable(grade_from_coverage=True)
        self._speak(env)
        assert isinstance(
            plugin._transform(env.bridge.card, 3, apply=False), MeasuredEase
        )

    def test_the_declared_help_is_paid_too(self, env):
        # ADR-112: a spoken score takes the adjustments declared for a spoken answer.
        plugin = env.enable(grade_from_coverage=True)
        hint = HelpPenalty(0.5, {GradeSource.SPOKEN}, "hint")
        env.ctx.ease.declare("hint", env.bridge.card, hint)
        self._speak(env)  # 1 of 2 key phrases

        measured = plugin._transform(env.bridge.card, 3, apply=False)
        assert (measured.score, measured.adjusted.raw) == (0.25, 0.5)
        assert measured.source is GradeSource.SPOKEN
        (status,) = env.ctx.ease.describe_all(env.bridge.card)
        assert status.state == "measured: Again"

    def test_a_declared_reward_lifts_it(self, env):
        plugin = env.enable(grade_from_coverage=True)
        reward = DifficultyReward(0.5, {GradeSource.SPOKEN}, "Level 2")
        env.ctx.ease.declare("stages", env.bridge.card, reward)
        self._speak(env)  # 1 of 2 key phrases

        measured = plugin._transform(env.bridge.card, 3, apply=False)
        assert (measured.score, int(measured)) == (0.75, 2)
        (status,) = env.ctx.ease.describe_all(env.bridge.card)
        assert status.state == "measured: Hard"
        assert "reward (Level 2 +50%) → 75% · Hard" in status.reason

    def test_a_typed_only_penalty_is_not_paid(self, env):
        plugin = env.enable(grade_from_coverage=True)
        typed = HelpPenalty(0.5, {GradeSource.TYPED}, "hint")
        env.ctx.ease.declare("hint", env.bridge.card, typed)
        self._speak(env)

        assert plugin._transform(env.bridge.card, 3, apply=False).score == 0.5

    def test_the_measurement_carries_the_key_phrase_coverage(self, env):
        plugin = env.enable(grade_from_coverage=True)
        self._speak(env)  # 1 of 2 key phrases
        assert plugin._transform(env.bridge.card, 3, apply=False).score == 0.5

    def test_describer_waits_then_reports(self, env):
        env.enable(grade_from_coverage=True)
        ease = env.ctx.ease
        (waiting,) = ease.describe_all(env.bridge.card)
        assert waiting.state == "waiting for a spoken answer"
        self._speak(env)
        (measured,) = ease.describe_all(env.bridge.card)
        assert measured.state == "measured: Hard"
        assert measured.reason.startswith("1/2 key phrases (50%)")

    def test_describer_waits_on_typing_cards_and_is_silent_without_phrases(self, env):
        env.enable(grade_from_coverage=True, bridge=FakeBridge(box=True))
        (waiting,) = env.ctx.ease.describe_all(env.bridge.card)
        assert waiting.state == "waiting for a spoken answer"
        env.bridge.card = FakeCard(fields={"Front": "Hi"})
        assert env.ctx.ease.describe_all(env.bridge.card) == []


class TestTheOlderSpeechSettings:
    """``speech_provider`` / ``local_model`` became Voice Answer's first stt choice (ADR-024)."""

    @staticmethod
    def _choices(section: dict, machine: str = "faster_whisper") -> dict:
        active = {"text": "gemini", "image": "gemini", "stt": machine}
        return VoiceAnswerPlugin.legacy_ai_choices(section, active)

    def test_nothing_set_is_no_choice(self):
        assert self._choices({}) == {}
        assert self._choices({"speech_provider": "", "local_model": ""}) == {}

    def test_a_size_on_the_local_engine_is_kept(self):
        assert self._choices({"local_model": "tiny"}) == {
            "stt": AIChoice("faster_whisper", "tiny")
        }

    def test_a_size_the_machines_cloud_provider_would_not_use_is_no_choice(self):
        assert self._choices({"local_model": "tiny"}, machine="openai") == {}

    def test_a_named_provider_is_kept_without_the_local_size(self):
        section = {"speech_provider": "openai", "local_model": "tiny"}

        assert self._choices(section) == {"stt": AIChoice("openai", "")}

    def test_a_named_local_engine_keeps_its_size(self):
        section = {"speech_provider": "faster_whisper", "local_model": "large-v3"}

        assert self._choices(section, machine="openai") == {
            "stt": AIChoice("faster_whisper", "large-v3")
        }

    def test_the_fields_stay_on_the_model_for_older_builds(self):
        settings = VoiceAnswerSettings(speech_provider="openai", local_model="tiny")

        assert settings.dict()["speech_provider"] == "openai"
        assert settings.dict()["local_model"] == "tiny"

    def test_the_form_no_longer_offers_them(self):
        keys = {field.key for field in VoiceAnswerPlugin().config_schema()}

        assert not keys & {"speech_provider", "local_model"}
        assert "shortcut" in keys

    def test_it_declares_speech_to_text_text_sentence_embedding_and_sound(self):
        assert [need.kind for need in VoiceAnswerPlugin.ai_needs] == [
            "stt",
            "text",
            "embeddings",
            "tts",
        ]


class TestTheMeaningCheckModel:
    """The meaning check embeds with Voice Answer's own sentence-embedding choice."""

    def test_the_checker_is_handed_the_features_embedder(self, env):
        env.enable(semantic_check=True)

        checker = env.plugin._controller._checker
        assert checker._embedder == env.ctx.providers.embedder

    def test_it_embeds_with_the_chosen_endpoint_model_and_mode(self, config_repo):
        import json

        import omnia.plugins  # noqa: F401  (registers voice_answer, whose need it is)
        from omnia.core.intelligence.providers import ProviderHub
        from omnia.plugins.reviewing.voice_answer.matching.checker import (
            AnswerChecker,
        )
        from omnia.plugins.reviewing.voice_answer.matching.reference import (
            ModelAnswer,
        )
        from tests.conftest import FakeHttpClient

        provider = config_repo.add_custom_provider("llm", "gpu")
        config_repo.set_provider_fields(
            "llm", provider, [("base_url", "text", "http://gpu.example/v1")]
        )
        config_repo.set_ai_choice(
            "voice_answer", "embeddings", AIChoice(provider, "bge-m3", "gpu")
        )

        def answer(method, url, payload, headers):
            vectors = [
                {"index": i, "embedding": [1.0, 0.0]}
                for i in range(len(payload["input"]))
            ]
            return json.dumps({"data": vectors}).encode()

        http = FakeHttpClient(responder=answer)
        view = ProviderHub(http=http, config=config_repo).for_plugin("voice_answer")
        settings = VoiceAnswerSettings(semantic_check=True)
        checker = AnswerChecker(settings, embedder=view.embedder, llm=lambda: None)
        model = ModelAnswer("It pays off in the long run.", ("in the long run",))

        report = checker.first("it pays off over time", model)
        checker.meaning(report, "it pays off over time", model)

        _method, url, payload, headers = http.calls[-1]
        assert url == "http://gpu.example/v1/embeddings"
        assert payload["model"] == "bge-m3"
        assert headers["X-Omnia-Mode"] == "gpu"


class TestSettings:
    def test_the_card_fields_load_as_stored(self):
        settings = VoiceAnswerSettings.parse_obj(
            {"answer_fields": "Answer", "key_phrases_field": "Points"}
        )

        assert settings.dict()["answer_fields"] == "Answer"
        assert settings.dict()["key_phrases_field"] == "Points"

    def test_an_unknown_key_from_a_newer_build_survives(self):
        settings = VoiceAnswerSettings.parse_obj({"future_key": 1})
        assert settings.dict()["future_key"] == 1

    def test_generic_form_defaults_and_draws_the_card_fields(self):
        fields = {f.key: f for f in schema_from_model(VoiceAnswerSettings)}
        assert fields["grade_from_coverage"].default is False
        assert fields["semantic_check"].default is False
        assert fields["llm_feedback"].default is False
        assert "note_types" not in fields
        assert (fields["answer_fields"].kind, fields["key_phrases_field"].kind) == (
            "note_fields",
            "note_field",
        )


class TestHandsFreeWiring:
    """Auto mode: the card's audio is watched, Esc and a takeover reach the controller."""

    _AUDIO_HOOKS = (
        "reviewer_will_play_question_sounds",
        "av_player_will_play",
        "av_player_did_end_playing",
    )

    def test_manual_mode_watches_no_audio(self, env):
        env.enable()
        web = env.ctx.web

        assert web._assets["voice_answer"].question_js == ""
        assert ("voice_answer", "media_busy") not in web._router._handlers
        # The one side hook is the Bluetooth headset session's, which starts a session.
        assert [getattr(env.hooks, h).count() for h in self._AUDIO_HOOKS] == [1, 0, 0]

    def test_auto_mode_watches_the_cards_own_audio(self, env):
        env.enable(mode="auto")
        web = env.ctx.web

        assert "__omniaMediaWatch" in web._assets["voice_answer"].question_js
        assert '"voice_answer"' in web._assets["voice_answer"].question_js
        assert {("voice_answer", "media_busy"), ("voice_answer", "media_idle")} <= set(
            web._router._handlers
        )
        # The gate's three, and the Bluetooth headset session's side hook.
        assert [getattr(env.hooks, h).count() for h in self._AUDIO_HOOKS] == [2, 1, 1]

    def test_one_note_type_in_auto_mode_is_enough(self, env):
        env.enable(section=scoped_section({"mode": "auto"}))

        assert env.hooks.av_player_did_end_playing.count() == 1

    def test_disable_leaves_no_hook_behind(self, env):
        plugin = env.enable(mode="auto")

        plugin.on_disable(env.ctx)

        for hook in (
            *self._AUDIO_HOOKS,
            "reviewer_did_show_question",
            "reviewer_did_show_answer",
            "reviewer_will_end",
            "state_shortcuts_will_change",
        ):
            assert getattr(env.hooks, hook).count() == 0, hook
        assert not env.ctx.web._router._handlers

    def test_the_bar_button_shows_every_state_of_a_turn(self, env):
        from omnia.core.intelligence.speech.listening.turn import (
            SPEECH_STARTED,
            TURN_ENDED,
        )
        from tests.plugins.reviewing.voice_answer.voice_fakes import SETTLE_MS

        env.enable(mode="auto")
        env.bridge.defer = True
        states = []

        def look():
            spec = _record_spec(env)
            states.append((spec["state"], spec["label"]))

        env.hooks.reviewer_did_show_question.fire(env.bridge.card)
        look()
        env.bridge.fire_timers(SETTLE_MS)
        look()
        env.listener.ready()
        look()
        env.listener.emit(SPEECH_STARTED, 400)
        look()
        env.listener.emit(TURN_ENDED, 2000)
        look()
        env.bridge.run_deferred()
        look()

        assert states == [
            ("waiting", "Waiting…"),
            ("waiting", "Waiting…"),
            ("listening", "Listening…"),
            ("recording", "Recording…"),
            ("transcribing", "Transcribing…"),
            ("idle", "It will pay off"),
        ]

    def test_no_answer_is_shown_on_the_bar_button(self, env):
        from omnia.core.intelligence.speech.listening.turn import NO_SPEECH
        from tests.plugins.reviewing.voice_answer.voice_fakes import SETTLE_MS

        env.enable(mode="auto", listen_again=False)
        env.hooks.reviewer_did_show_question.fire(env.bridge.card)
        env.bridge.fire_timers(SETTLE_MS)

        env.listener.emit(NO_SPEECH, 6000)

        spec = _record_spec(env)
        assert (spec["state"], spec["label"]) == ("no_answer", "No answer")
        assert spec["name"].startswith("Nothing was heard, so the answer is empty.")

    def test_each_state_says_what_to_do_in_a_tip_above_the_bar(self, env):
        from tests.plugins.reviewing.voice_answer.voice_fakes import SETTLE_MS

        env.enable(mode="auto")
        env.hooks.reviewer_did_show_question.fire(env.bridge.card)
        waiting = _record_spec(env)["name"]
        env.bridge.fire_timers(SETTLE_MS)
        env.listener.ready()
        listening = _record_spec(env)["name"]

        assert "Ctrl+Shift+R: listen now. Esc: cancel." in waiting
        assert "Ctrl+Shift+R: stop now. Esc: cancel." in listening

    def test_esc_from_the_reviewer_cancels(self, env):
        plugin = env.enable(mode="auto")
        env.hooks.reviewer_did_show_question.fire(env.bridge.card)

        handled, result = env.ctx.web._router.dispatch(
            "omnia:voice_answer:cancel", env.reviewer
        )

        assert handled and result == {"ok": True}
        assert plugin._controller.phase == "idle"

    def test_esc_from_another_webview_is_refused(self, env):
        plugin = env.enable(mode="auto")
        env.hooks.reviewer_did_show_question.fire(env.bridge.card)

        _handled, result = env.ctx.web._router.dispatch(
            "omnia:voice_answer:cancel", object()
        )

        assert result == {"ok": False} and plugin._controller.phase == "waiting"

    def test_a_press_in_the_card_takes_over(self, env):
        plugin = env.enable(mode="auto")
        env.hooks.reviewer_did_show_question.fire(env.bridge.card)

        env.ctx.web._router.dispatch("omnia:voice_answer:interact", env.reviewer)

        assert plugin._controller.phase == "idle"

    def test_the_templates_audio_reaches_the_gate(self, env):
        plugin = env.enable(mode="auto")
        message = 'omnia:{"plugin": "voice_answer", "op": "media_busy", "data": {}}'

        env.ctx.web._router.dispatch(message, env.reviewer)

        assert plugin._gate.quiet is False

    def test_showing_the_answer_before_speaking_stands_down(self, env):
        from tests.plugins.reviewing.voice_answer.voice_fakes import SETTLE_MS

        plugin = env.enable(mode="auto")
        env.hooks.reviewer_did_show_question.fire(env.bridge.card)
        env.bridge.fire_timers(SETTLE_MS)

        env.hooks.reviewer_did_show_answer.fire(env.bridge.card)

        assert plugin._controller.phase == "idle"


class TestGradingPerNoteType:
    """A note type may grade by its own switch and marks (Note types / cards)."""

    _SECTION = {
        "note_type_overrides": {
            "42": {
                "name": "Speaking",
                "values": {
                    "grade_from_coverage": True,
                    "hard_from": 0.3,
                    "good_from": 0.5,
                },
            }
        }
    }

    def _speak(self, env, note_type_id):
        env.bridge.card.note_type = lambda: {"id": note_type_id}
        env.plugin._controller.toggle()
        env.plugin._controller.toggle()

    def test_that_note_type_grades_by_its_own_marks(self, env):
        env.enable(section=self._SECTION)
        self._speak(
            env, 42
        )  # "It will pay off": 1 of 2 key phrases, Good from 0.5 there

        assert env.ctx.ease.decide(env.bridge.card, 1, ease_max=4).final == 3

    def test_the_global_marks_grade_another_note_type(self, env):
        env.enable(section=self._SECTION, grade_from_coverage=True)
        self._speak(env, 7)  # 1 of 2 key phrases, below the global Good (0.8)

        assert env.ctx.ease.decide(env.bridge.card, 1, ease_max=4).final == 2

    def test_another_note_type_is_not_graded(self, env):
        env.enable(section=self._SECTION)
        self._speak(env, 7)

        assert env.ctx.ease.decide(env.bridge.card, 1, ease_max=4).final == 1


class TestGradingAnEmptyAnswer:
    def _say_nothing(self, env):
        from omnia.core.intelligence.speech.listening.turn import NO_SPEECH
        from omnia.plugins.reviewing.voice_answer.listening.input_fields import (
            LISTEN_AGAIN_TIMES,
        )
        from tests.plugins.reviewing.voice_answer.voice_fakes import SETTLE_MS

        env.hooks.reviewer_did_show_question.fire(env.bridge.card)
        env.bridge.fire_timers(SETTLE_MS)
        # Silent through every listen again (3 s apart, by default), then the empty answer.
        for _ in range(LISTEN_AGAIN_TIMES):
            env.listener.emit(NO_SPEECH, 6000)
            env.bridge.fire_timers(3000)
        env.listener.emit(NO_SPEECH, 6000)

    def test_with_coverage_grading_it_is_again(self, env):
        env.enable(mode="auto", grade_from_coverage=True)
        self._say_nothing(env)

        (status,) = env.ctx.ease.describe_all(env.bridge.card)
        assert status.state == "measured: Again"
        assert status.reason == "Nothing was said; this replaces the button you press."
        assert env.ctx.ease.decide(env.bridge.card, 3, ease_max=4).final == 1

    def test_nothing_said_is_measured_at_zero(self, env):
        plugin = env.enable(mode="auto", grade_from_coverage=True)
        self._say_nothing(env)

        measured = plugin._transform(env.bridge.card, 3, apply=False)
        assert (int(measured), measured.score) == (1, 0.0)

    def test_a_long_answer_without_key_phrases_is_not_graded(self, env):
        card = FakeCard(fields={"Back": _LONG_ANSWER})
        env.enable(mode="auto", grade_from_coverage=True, bridge=FakeBridge(card=card))
        self._say_nothing(env)

        assert env.ctx.ease.decide(card, 3, ease_max=4).steps == ()

    def test_a_short_answer_without_key_phrases_is_again(self, env):
        card = FakeCard(fields={"Back": "Training pays off in the long run."})
        env.enable(mode="auto", grade_from_coverage=True, bridge=FakeBridge(card=card))
        self._say_nothing(env)

        assert env.ctx.ease.decide(card, 3, ease_max=4).final == 1

    def test_without_coverage_grading_the_learner_grades(self, env):
        env.enable(mode="auto")
        self._say_nothing(env)

        assert env.ctx.ease.decide(env.bridge.card, 3, ease_max=4).steps == ()

    def test_a_typing_card_is_again_too(self, env):
        env.enable(mode="auto", grade_from_coverage=True, bridge=FakeBridge(box=True))
        self._say_nothing(env)

        assert env.ctx.ease.decide(env.bridge.card, 3, ease_max=4).final == 1


class TestPronunciationCheckWiring:
    """The check offered after a spoken answer: its button, its ops, its take, never a grade."""

    _OPS = (
        "pron_open",
        "pron_close",
        "pron_play",
        "pron_say",
        "pron_recheck",
        "pron_probe",
        "pron_retake",
        "pron_width",
        "pron_options",
        "pron_keys",
        "pron_rerun",
        "pron_fit_level",
        "pron_guide",
    )

    def _speak(self, env) -> None:
        env.plugin._controller.toggle()
        env.plugin._controller.toggle()

    def _takes(self, env) -> list:
        return sorted(env.tmp_path.glob("omnia-take-voice-*"))

    def test_enable_registers_its_ops(self, env):
        env.enable()
        for op in self._OPS:
            assert ("voice_answer", op) in env.ctx.web._router._handlers

    def test_a_spoken_answer_offers_the_check_on_the_answer_side(self, env):
        env.enable()
        self._speak(env)
        assert len(self._takes(env)) == 1
        js = env.ctx.web._dynamic["voice_answer"]["answer"](env.bridge.card)
        # Offered from the bottom bar's 🗣: no button on the card itself.
        assert "omnia-voice-panel" in js and "omnia-pron-open" not in js

    def test_a_typing_card_answered_by_voice_offers_it_too(self, env):
        bridge = FakeBridge(box=True)
        bridge.expected_typed = (
            "Training pays off"  # the field its box is checked against
        )
        env.enable(bridge=bridge)
        self._speak(env)
        js = env.ctx.web._dynamic["voice_answer"]["answer"](env.bridge.card)
        # The button, not the speaking card's panel (whose script fires "omnia:voice").
        assert "omnia-pron-open" not in js and len(self._takes(env)) == 1
        (pron,) = [s for s in env.ctx.bar.specs() if s["plugin"] == "voice_answer.pron"]
        assert pron["enabled"] is True

    def test_a_card_never_answered_by_voice_offers_nothing(self, env):
        env.enable()
        assert "omnia-pron" not in env.ctx.web._dynamic["voice_answer"]["answer"](
            FakeCard()
        )

    def test_the_take_is_let_go_one_question_later(self, env):
        env.enable()
        self._speak(env)
        env.hooks.reviewer_did_show_question.fire(FakeCard(8))
        assert len(self._takes(env)) == 1  # put aside, in case the answer is undone
        assert env.plugin._check.answer_js(FakeCard(8)) == ""
        env.hooks.reviewer_did_show_question.fire(FakeCard(9))
        assert self._takes(env) == []

    def test_undo_brings_the_check_back_to_its_card(self, env):
        env.enable()
        self._speak(env)
        env.hooks.reviewer_did_show_question.fire(FakeCard(8))
        env.hooks.state_did_undo.fire(object())
        env.hooks.reviewer_did_show_question.fire(FakeCard(7))
        # The take is back for the bar's 🗣, and it is card 7's.
        assert env.plugin._check._check is not None
        assert env.plugin._check._check.card_id == 7

    def test_a_question_after_undo_of_another_card_lets_the_take_go(self, env):
        env.enable()
        self._speak(env)
        env.hooks.reviewer_did_show_question.fire(FakeCard(8))
        env.hooks.state_did_undo.fire(object())
        env.hooks.reviewer_did_show_question.fire(FakeCard(9))
        assert self._takes(env) == []

    def test_a_take_that_heard_nothing_is_not_kept(self, env):
        env.enable()
        env.stt.text = "   "
        self._speak(env)
        assert self._takes(env) == []
        assert "omnia-pron" not in env.ctx.web._dynamic["voice_answer"]["answer"](
            env.bridge.card
        )

    def test_a_failed_transcription_keeps_no_take(self, env):
        env.enable()
        env.stt.error = RuntimeError("server down")
        self._speak(env)
        assert self._takes(env) == []

    def test_the_bar_button_is_dimmed_until_the_answer_of_a_card_with_a_take(self, env):
        env.enable()

        def pron() -> dict:
            (spec,) = [
                s for s in env.ctx.bar.specs() if s["plugin"] == "voice_answer.pron"
            ]
            return spec

        env.hooks.reviewer_did_show_question.fire(env.bridge.card)
        assert pron()["enabled"] is False and pron()["order"] == 15
        self._speak(env)
        env.ctx.web._dynamic["voice_answer"]["answer"](env.bridge.card)
        assert pron()["enabled"] is True
        assert pron()["click"] == "omnia:voice_answer:pron_toggle"
        assert pron()["name"] == "Pronunciation check (Ctrl+Shift+K)"
        env.hooks.reviewer_did_show_question.fire(FakeCard(8))
        assert pron()["enabled"] is False

    def test_the_bar_button_toggles_the_panel_from_the_bottom_bar(
        self, env, monkeypatch
    ):
        env.enable(bridge=FakeBridge(side="answer"))
        self._speak(env)
        monkeypatch.setattr(anki_compat, "is_reviewer_bottom_bar", lambda c: True)
        _handled, opened = env.ctx.web._router.dispatch(
            "omnia:voice_answer:pron_toggle", object()
        )
        assert opened == {"ok": True}
        drawn = [
            js for js in env.bridge.evals if "omniaPronunciationPanel(payload" in js
        ]
        # The first drawing brings the panel into view; the redraws after it do not.
        assert '"reveal": true' in drawn[0] and '"reveal": false' in drawn[-1]

    def test_disable_deletes_the_take(self, env):
        plugin = env.enable()
        self._speak(env)
        plugin.on_disable(env.ctx)
        assert self._takes(env) == []

    def test_open_runs_only_from_the_reviewer(self, env):
        env.enable(bridge=FakeBridge(side="answer"))
        self._speak(env)
        _handled, refused = env.ctx.web._router.dispatch(
            "omnia:voice_answer:pron_open", object()
        )
        assert refused == {"ok": False}
        _handled, opened = env.ctx.web._router.dispatch(
            "omnia:voice_answer:pron_open", env.reviewer
        )
        assert opened == {"ok": True}
        assert any("omnia-pron-panel" in js for js in env.bridge.evals)

    def test_a_dragged_width_is_stored_in_the_synced_section(self, env):
        env.enable(bridge=FakeBridge(side="answer"), check_panel_width=420)
        written: list = []
        env.ctx.config.update_section = lambda section, values: written.append(
            (section, values)
        )
        self._speak(env)
        env.ctx.web._router.dispatch(
            'omnia:{"plugin": "voice_answer", "op": "pron_width", "data": {"width": 512}}',
            env.reviewer,
        )
        assert written == [("voice_answer", {"check_panel_width": 512})]

    def test_a_pick_in_the_window_is_stored_in_the_synced_section(self, env):
        env.enable(bridge=FakeBridge(side="answer"))
        written: list = []
        env.ctx.config.update_section = lambda section, values: written.append(
            (section, values)
        )
        self._speak(env)
        env.ctx.web._router.dispatch(
            'omnia:{"plugin": "voice_answer", "op": "pron_options", '
            '"data": {"hint": false}}',
            env.reviewer,
        )
        assert written == [
            (
                "voice_answer",
                {
                    "check_hint": False,
                    "check_listens_to": "words",
                    "sounds_provider": "",
                    "sounds_model": "",
                    "sounds_mode": "",
                },
            )
        ]

    def test_the_width_is_off_the_form(self, env):
        plugin = env.enable()
        assert "check_panel_width" not in {f.key for f in plugin.config_schema()}

    def test_the_check_never_changes_the_grade(self, env):
        env.enable(grade_from_coverage=True, bridge=FakeBridge(side="answer"))
        self._speak(env)  # "It will pay off": 1 of 2 key phrases -> Hard
        env.ctx.web._router.dispatch("omnia:voice_answer:pron_open", env.reviewer)
        preview = env.ctx.ease.decide(env.bridge.card, 3, apply=False, ease_max=4)
        assert preview.final == 2
        # The grading transcription ran once, with no expected answer handed to it.
        (_audio, options), *_detailed = env.stt.calls
        assert options == {"mime": "audio/wav", "language": "en"}

    def test_the_take_s_fit_starts_on_the_card_s_level_and_a_pick_moves_it(self, env):
        env.enable(hint_strength="off", bridge=FakeBridge(side="answer"))
        self._speak(env)
        router = env.ctx.web._router
        router.dispatch("omnia:voice_answer:pron_open", env.reviewer)
        levels = env.plugin._check._check.levels
        assert levels is not None and levels.selected == "off"

        router.dispatch(
            'omnia:{"plugin": "voice_answer", "op": "pron_fit_level", '
            '"data": {"level": "full"}}',
            env.reviewer,
        )

        assert levels.selected == "full"

    def test_the_record_key_stops_a_new_take_in_the_panel(self, env):
        env.enable(bridge=FakeBridge(side="answer"))
        self._speak(env)
        router = env.ctx.web._router
        router.dispatch("omnia:voice_answer:pron_open", env.reviewer)
        router.dispatch("omnia:voice_answer:pron_retake", env.reviewer)
        assert env.plugin._check.retaking

        env.plugin._on_shortcut()

        assert not env.plugin._check.retaking
        assert env.plugin._controller.phase == "idle"


class TestSayingDoneWiring:
    """The answer side's "done": its hooks, the 🎤 on the back, and the check's pause."""

    @staticmethod
    def _show_back(env) -> None:
        env.hooks.reviewer_will_play_answer_sounds.fire(env.bridge.card, [])
        env.hooks.reviewer_did_show_answer.fire(env.bridge.card)

    def test_off_the_back_is_not_listened_to(self, env):
        env.enable(bridge=FakeBridge(side="answer"))
        self._show_back(env)
        env.bridge.fire_all_timers()

        assert env.plugin._done.phase == "idle" and env.listener.starts == 0
        # Only the Bluetooth headset session's own side hook.
        assert env.hooks.reviewer_will_play_answer_sounds.count() == 1

    def test_on_the_back_listens_and_done_answers_with_the_default_ease(self, env):
        env.enable(bridge=FakeBridge(side="answer"), done_enabled=True)
        env.stt.text = "done"
        self._show_back(env)
        env.bridge.fire_timers(_DONE_SETTLE_MS)
        assert env.plugin._done.phase == "listening"

        env.listener.emit(SPEECH_STARTED, 300)
        env.listener.emit(TURN_ENDED, 900)

        assert env.bridge.default_answers == 1
        # No answer kept: nothing for a grader, nothing for the Pronunciation check.
        assert env.plugin._controller.result_for(env.bridge.card) is None
        assert env.plugin._check._check is None

    def test_on_the_back_the_record_button_takes_a_done_in_manual(self, env):
        env.enable(
            bridge=FakeBridge(side="answer"), done_enabled=True, done_mode="manual"
        )
        env.stt.text = "Done."
        self._show_back(env)

        env.ctx.web._router.dispatch("omnia:voice_answer:toggle", env.reviewer)
        _handled, reply = env.ctx.web._router.dispatch(
            "omnia:voice_answer:toggle", env.reviewer
        )

        assert env.bridge.default_answers == 1 and reply["ok"]
        assert env.plugin._controller.result_for(env.bridge.card) is None

    def test_the_open_check_pauses_it_and_closing_listens_again(self, env):
        env.enable(bridge=FakeBridge(side="answer"), done_enabled=True)
        env.plugin._controller.toggle()  # a spoken answer, kept for the check
        env.plugin._controller.toggle()
        self._show_back(env)
        env.bridge.fire_timers(_DONE_SETTLE_MS)
        assert env.plugin._done.phase == "listening"

        env.ctx.web._router.dispatch("omnia:voice_answer:pron_open", env.reviewer)
        assert env.plugin._done.phase == "idle" and not env.listener.listening
        env.bridge.fire_timers(_DONE_SETTLE_MS)
        assert env.plugin._done.phase == "idle"

        env.ctx.web._router.dispatch("omnia:voice_answer:pron_close", env.reviewer)
        assert env.plugin._done.phase == "waiting"
        env.bridge.fire_timers(_DONE_SETTLE_MS)
        assert env.plugin._done.phase == "listening"

    def test_an_answered_card_drops_the_done(self, env):
        env.enable(bridge=FakeBridge(side="answer"), done_enabled=True)
        self._show_back(env)
        env.bridge.fire_timers(_DONE_SETTLE_MS)

        env.hooks.reviewer_did_answer_card.fire(object(), env.bridge.card, 3)

        assert env.plugin._done.phase == "idle" and not env.listener.listening

    def test_the_next_question_stops_the_backs_clip_before_its_own_audio(self, env):
        env.enable(
            bridge=FakeBridge(side="answer"),
            done_enabled=True,
            say_again_when_wrong=True,
        )
        env.plugin._controller.toggle()  # "It will pay off.": 1 of 2 key phrases, wrong
        env.plugin._controller.toggle()
        self._show_back(env)
        env.bridge.fire_timers(_DONE_SETTLE_MS)
        env.stt.text = "Something else."
        env.listener.emit(SPEECH_STARTED, 300)
        env.listener.emit(TURN_ENDED, 900)
        assert env.bridge.played  # "Not quite" plays before it listens again
        stops = env.bridge.stops

        # A card that was not answered (a bury, an undo) shows its question next.
        env.hooks.reviewer_will_play_question_sounds.fire(object(), [])

        assert env.bridge.stops == stops + 1 and env.plugin._done.phase == "idle"

    def test_disable_leaves_no_answer_side_hook(self, env):
        plugin = env.enable(bridge=FakeBridge(side="answer"), done_enabled=True)

        plugin.on_disable(env.ctx)

        assert env.hooks.reviewer_will_play_answer_sounds.count() == 0
        assert env.hooks.reviewer_did_answer_card.count() == 0
        assert plugin._done is None


class TestTheSpokenVerdictWiring:
    """TODO 42: the verdict goes in front of the answer side's sounds, through Anki's hook."""

    @staticmethod
    def _back(env) -> list:
        env.plugin._controller.toggle()  # "It will pay off": 1 of 2 key phrases
        env.plugin._controller.toggle()
        sounds = ["card.mp3"]
        env.hooks.reviewer_will_play_answer_sounds.fire(env.bridge.card, sounds)
        return sounds

    def test_off_nothing_is_added(self, env):
        env.enable()
        assert self._back(env) == ["card.mp3"]
        # Only the Bluetooth headset session's own side hook.
        assert env.hooks.reviewer_will_play_answer_sounds.count() == 1

    def test_on_a_wrong_answer_is_said_then_the_pause_then_the_card(
        self, env, monkeypatch
    ):
        monkeypatch.setattr(anki_compat, "sound_tag", lambda path: path)
        env.enable(say_verdict=True, verdict_pause_seconds=0.5)

        verdict, pause, card = self._back(env)

        assert verdict.endswith(".mp3") and verdict != "card.mp3"
        assert pause.endswith("silence-500ms.wav") and card == "card.mp3"

    def test_on_also_wires_the_restore_and_click_guard_hooks(self, env, monkeypatch):
        """TODO 44/45: the card's tags are restored, and a too-eager click is guarded."""
        monkeypatch.setattr(anki_compat, "sound_tag", lambda path: path)
        env.enable(say_verdict=True)

        assert env.hooks.reviewer_did_show_answer.count() >= 1
        assert env.hooks.av_player_did_end_playing.count() >= 1
        assert env.hooks.webview_did_receive_js_message.count() >= 1

    def test_the_answer_side_holds_the_templates_own_audio_meanwhile(
        self, env, monkeypatch
    ):
        """A template playing its own HTML5 audio waits for the verdict and its pause."""
        monkeypatch.setattr(anki_compat, "sound_tag", lambda path: path)
        plugin = env.enable(say_verdict=True)
        self._back(env)

        assert "window.__omniaMediaWatch.hold(" in plugin._answer_js(env.bridge.card)

    def test_without_the_verdict_nothing_is_held(self, env):
        plugin = env.enable()
        self._back(env)

        assert "__omniaMediaWatch.hold(" not in plugin._answer_js(env.bridge.card)

    def test_what_is_held_goes_before_the_next_question_is_drawn(
        self, env, monkeypatch
    ):
        """The answer side's held plays are dropped as the next question is about to show,
        never after: its own template's plays (a detached ``new Audio()`` too) are not.
        """
        monkeypatch.setattr(anki_compat, "sound_tag", lambda path: path)
        env.enable(say_verdict=True)
        self._back(env)
        cancel = "window.__omniaMediaWatch.cancel();"

        env.hooks.reviewer_will_play_question_sounds.fire(env.bridge.card, [])
        dropped = sum(cancel in js for js in env.evals)
        env.hooks.reviewer_did_show_question.fire(env.bridge.card)

        assert dropped == 1
        assert sum(cancel in js for js in env.evals) == 1

    def test_disable_takes_the_hook_away(self, env, monkeypatch):
        monkeypatch.setattr(anki_compat, "sound_tag", lambda path: path)
        plugin = env.enable(say_verdict=True)

        plugin.on_disable(env.ctx)

        assert env.hooks.reviewer_will_play_answer_sounds.count() == 0
        assert env.hooks.webview_did_receive_js_message.count() == 0
        assert env.hooks.av_player_did_end_playing.count() == 0


class TestSpeakingAloudWithTheItems:
    """TODO 58: the back speaks with Voice Answer's Sound model and follows its own clips."""

    _ON = {
        "done_enabled": True,
        "done_mode": "manual",
        "done_aloud": True,
        "done_aloud_result": True,
    }

    def test_the_back_says_the_result_with_the_verdicts_clips(self, env):
        plugin = env.enable(**self._ON)

        assert (
            plugin._done._speaker._clips is not None
            and plugin._done._speaker._aloud is not None
        )

    def test_its_own_clips_are_followed_even_in_manual(self, env):
        env.enable(**self._ON)

        # The gate's, and the one that lets the template's held audio go.
        assert env.hooks.av_player_did_end_playing.count() == 2
        assert env.hooks.av_player_will_play.count() == 1

    def test_off_nothing_more_is_followed(self, env):
        env.enable(done_enabled=True, done_mode="manual")

        assert env.hooks.av_player_did_end_playing.count() == 0

    def test_its_sound_model_is_its_own_preset(self, env):
        plugin = env.enable(**self._ON)

        hub = plugin._done._speaker._aloud._providers()
        assert hub is env.ctx.providers


class TestAMicrophoneThatSendsNoSound:
    """ADR-117: the notice offers another microphone, one click away; and the level check."""

    def test_the_notice_names_it_and_offers_the_computers_own(self, env, monkeypatch):
        from tests.gui.aqt_stubs import install_gui_stubs

        install_gui_stubs()
        from omnia.gui.reviewing.voice_answer import silent_notice

        shown: list = []

        class _Notice:
            def __init__(self, _parent=None) -> None:
                pass

            def show(self, device, instead, *, use, guide) -> None:
                shown.append((device, instead, use, guide))

        monkeypatch.setattr(silent_notice, "SilentMicrophoneNotice", _Notice)
        monkeypatch.setattr(
            "omnia.plugins.reviewing.voice_answer.reviewer.microphone.Microphones.names",
            staticmethod(lambda: ("BT Headset", "MacBook Air Microphone")),
        )
        plugin = env.enable(mode="auto")

        plugin._microphone.silent("BT Headset")
        env.bridge.fire_timers(0)

        ((device, instead, _use, _guide),) = shown
        assert (device, instead) == ("BT Headset", "MacBook Air Microphone")

    def test_use_switches_this_computers_microphone_for_the_next_take(self, env):
        plugin = env.enable(mode="auto")
        written: list = []
        env.ctx.config.update_section = lambda section, values: written.append(
            (section, values)
        )
        plugin._microphone.use("MacBook Air Microphone")

        assert written == [("voice_answer", {"microphone": "MacBook Air Microphone"})]
        assert plugin._microphone.name == "MacBook Air Microphone"
        assert env.bridge.tooltips[-1] == (
            "Voice Answer now listens with MacBook Air Microphone."
        )

    def test_the_microphones_button_opens_its_level_check(self, env, monkeypatch):
        from tests.gui.aqt_stubs import install_gui_stubs

        install_gui_stubs()
        from omnia.gui.reviewing.voice_answer import level_check

        opened: list = []

        class _Dialog:
            def __init__(self, microphone, parent=None) -> None:
                opened.append((microphone, parent))

            def open(self) -> None:
                opened.append("open")

        monkeypatch.setattr(level_check, "LevelCheckDialog", _Dialog)
        plugin = env.enable()

        plugin.field_action("microphone", "USB Mic", "settings")
        plugin.field_action("language", "en", "settings")

        assert opened == [("USB Mic", "settings"), "open"]

    def test_the_ai_modes_button_opens_the_model_downloads(self, env, monkeypatch):
        opened: list = []
        monkeypatch.setattr(
            ListeningModel,
            "open_downloads",
            staticmethod(lambda *args: opened.append(args)),
        )

        env.enable().field_action("vad_model", None, "settings", "repo")

        assert opened == [("repo", "settings")]


class TestTheBluetoothHeadsetWiring:
    """The Bluetooth headset setting (this computer's): Wait, the default, holds the audio that
    follows each take, through the take's own microphone closing; with no shared headset,
    nothing is held or wrapped."""

    @pytest.fixture
    def played(self, monkeypatch):
        """What Anki's player is asked to play, with the microphone and the speakers one
        headset whose profile cannot be read (the fixed wait)."""
        import aqt.sound

        from omnia.core.intelligence.speech.audio.headset import (
            AudioSettle,
            HeadsetProbe,
        )

        monkeypatch.setattr(
            HeadsetProbe, "shared", lambda _probe, _mic="": "AeroPhones X2"
        )
        monkeypatch.setattr(HeadsetProbe, "output", lambda _probe: None)
        # Time stands still: on a slow machine the wait was over before the clip was played.
        monkeypatch.setattr(
            AudioSettle,
            "__init__",
            partialmethod(AudioSettle.__init__, clock=lambda: 100.0),
        )
        monkeypatch.setattr(anki_compat, "sound_tag", lambda path: path)
        calls: list = []
        monkeypatch.setattr(
            aqt.sound.av_player, "play_tags", calls.append, raising=False
        )
        yield calls
        anki_compat.restore_audio_play(AudioSettle.OWNER)

    @staticmethod
    def _take(env) -> None:
        env.hooks.reviewer_will_play_question_sounds.fire(env.bridge.card, [])
        env.plugin._controller.toggle()  # recording
        env.plugin._controller.toggle()  # stopped: the microphone closes

    @staticmethod
    def _play(clips: list) -> None:
        import aqt.sound

        aqt.sound.av_player.play_tags(clips)

    def test_with_no_shared_headset_nothing_is_held_or_wrapped(
        self, env, played, monkeypatch
    ):
        from omnia.core.intelligence.speech.audio.headset import HeadsetProbe

        monkeypatch.setattr(HeadsetProbe, "shared", lambda _probe, _mic="": "")
        env.enable()

        self._take(env)
        self._play(["card.mp3"])

        assert played == [["card.mp3"]]
        assert env.hooks.av_player_will_play.count() == 0
        assert "voice_answer.headset" not in env.ctx.web._dynamic

    def test_wait_is_the_default_and_holds_the_next_audio_after_a_take(
        self, env, played
    ):
        env.enable()

        self._take(env)
        self._play(["card.mp3"])

        ((silence, card),) = played
        assert Path(silence).name.startswith("settle-") and card == "card.mp3"
        assert "voice_answer.headset" in env.ctx.web._dynamic
        # The player's hooks follow the silence, only now there is a shared headset.
        assert env.hooks.av_player_will_play.count() == 1

    def test_the_verdict_puts_the_silence_first_and_is_not_held_twice(
        self, env, played
    ):
        env.enable(bluetooth_headset="wait", say_verdict=True)
        self._take(env)
        sounds = ["card.mp3"]

        env.hooks.reviewer_will_play_answer_sounds.fire(env.bridge.card, sounds)
        self._play(sounds)

        silence, verdict, pause, card = played[0]
        assert Path(silence).name.startswith("settle-")
        assert verdict.endswith(".mp3") and pause.endswith(".wav")
        assert card == "card.mp3"

    def test_disable_lets_go_of_everything(self, env, played):
        plugin = env.enable(bluetooth_headset="wait")
        self._take(env)

        plugin.on_disable(env.ctx)
        self._play(["card.mp3"])

        assert played == [["card.mp3"]]
        assert env.hooks.reviewer_will_play_question_sounds.count() == 0
        assert env.hooks.reviewer_will_end.count() == 0
        assert env.hooks.av_player_will_play.count() == 0
        assert "voice_answer.headset" not in env.ctx.web._dynamic


class TestTypingTheItems:
    """TODO 78: the ⌨ switch, its key and the typing bar's ops, wired by the plugin."""

    def test_the_switch_key_is_bound_while_a_word_moves_on(self, env):
        plugin = env.enable(done_enabled=True)
        keys: list = []

        plugin._on_shortcuts("review", keys)

        assert ("Ctrl+Shift+V", plugin._on_answer_by_shortcut) in keys

    def test_the_key_switches_and_the_switch_is_stored_on_this_computer(self, env):
        plugin = env.enable(done_enabled=True)
        stored: list = []
        env.ctx.config.update_section = lambda section, values: stored.append(values)

        plugin._on_answer_by_shortcut()

        assert plugin._answer_by.keyboard() and stored == [
            {"done_answer_by": "keyboard"}
        ]
        assert env.bridge.tooltips[-1] == "Items on the back: typed now."

    def test_its_button_sits_after_the_microphone_on_the_back(self, env):
        env.enable(done_enabled=True)
        env.hooks.reviewer_did_show_question.fire(env.bridge.card)
        assert "voice_answer.answer_by" not in [
            s["plugin"] for s in env.ctx.bar.specs()
        ]

        env.hooks.reviewer_did_show_answer.fire(env.bridge.card)

        (spec,) = [
            s for s in env.ctx.bar.specs() if s["plugin"] == "voice_answer.answer_by"
        ]

        assert 10 < spec["order"] < 15 and spec["icon"] == "🎙"

    def test_the_bars_ops_are_routed(self, env):
        plugin = env.enable(done_enabled=True)
        stored: list = []
        env.ctx.config.update_section = lambda section, values: stored.append(values)

        env.ctx.web._router.dispatch(
            'omnia:{"plugin": "voice_answer", "op": "answer_by", "data": {}}',
            env.reviewer,
        )

        assert plugin._answer_by.keyboard

    def test_disabled_the_bar_is_taken_off_the_page(self, env):
        plugin = env.enable(done_enabled=True)

        plugin.on_disable(env.ctx)

        assert 'getElementById("omnia-typed")' in env.evals[-1]
