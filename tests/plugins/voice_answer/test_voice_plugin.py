"""Voice Answer's wiring: seams on enable, nothing left on disable, shortcut, pycmd, grading."""

from __future__ import annotations

import logging
import types

import pytest
from voice_fakes import FakeBridge, FakeCard, FakeRecorder, FakeSTT

from omnia.core import anki_compat
from omnia.core.config.schema import schema_from_model
from omnia.core.registry import FEATURE_REGISTRY
from omnia.core.reviewer.ease_pipeline import EasePipeline, MeasuredEase
from omnia.core.reviewer.web_injector import WebInjector
from omnia.plugins.voice_answer import VoiceAnswerPlugin
from omnia.plugins.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.voice_answer.shortcut import ReviewerShortcut, normalise_shortcut


class _Providers:
    def __init__(self, stt: FakeSTT) -> None:
        self._stt = stt
        self.stt_calls: list[dict] = []

    def stt(self, *, provider: str = "", model: str = ""):
        self.stt_calls.append({"provider": provider, "model": model})
        return self._stt

    def llm(self):
        raise AssertionError("AI feedback is off in these tests")


@pytest.fixture
def env(monkeypatch, gui_hooks):
    """An enabled plugin over fakes; ``env.enable(**settings)`` builds it."""
    reviewer = object()
    evals: list[str] = []
    tooltips: list[str] = []
    monkeypatch.setattr(anki_compat, "MicRecorder", FakeRecorder)
    monkeypatch.setattr(
        anki_compat, "main_window", lambda: types.SimpleNamespace(reviewer=reviewer)
    )
    monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
    monkeypatch.setattr(
        anki_compat, "show_tooltip", lambda text, period_ms=None: tooltips.append(text)
    )
    monkeypatch.setattr(anki_compat, "shortcut_already_taken", lambda seq: [])

    space = types.SimpleNamespace(
        reviewer=reviewer, evals=evals, tooltips=tooltips, hooks=gui_hooks
    )

    def enable(bridge=None, **settings):
        plugin = VoiceAnswerPlugin()
        plugin.id = "voice_answer"
        plugin._bridge = bridge or FakeBridge()
        stt = FakeSTT()
        ctx = types.SimpleNamespace(
            plugin_id="voice_answer",
            settings=VoiceAnswerSettings(**settings),
            log=logging.getLogger("omnia.test"),
            ease=EasePipeline(),
            web=WebInjector(),
            providers=_Providers(stt),
        )
        plugin.on_enable(ctx)
        space.plugin, space.ctx, space.stt = plugin, ctx, stt
        space.bridge = plugin._bridge
        return plugin

    space.enable = enable
    return space


class TestRegistration:
    def test_registered_and_opt_in(self):
        import omnia.plugins  # noqa: F401 - runs every @register

        cls = FEATURE_REGISTRY["voice_answer"]
        assert cls is VoiceAnswerPlugin
        assert cls.enabled_by_default is False
        assert cls.config_model is VoiceAnswerSettings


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


class TestPycmd:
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

    def test_the_speech_provider_comes_from_the_settings(self, env):
        env.enable(local_model="tiny.en")
        env.plugin._controller.toggle()
        env.plugin._controller.toggle()
        assert env.ctx.providers.stt_calls == [
            {"provider": "faster_whisper", "model": "tiny.en"}
        ]


class TestShortcut:
    def test_added_to_the_reviewer_keys(self, env):
        plugin = env.enable()
        keys = [("e", object())]
        plugin._on_shortcuts("review", keys)
        assert keys[-1] == ("Ctrl+Shift+R", plugin._on_shortcut)
        keys[-1][1]()
        assert plugin._controller.phase == "recording"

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
        plugin = env.enable(shortcut="shift+v")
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

    def test_an_empty_shortcut_binds_nothing(self, env):
        plugin = env.enable(shortcut="  ")
        keys: list = []
        plugin._on_shortcuts("review", keys)
        assert keys == [] and env.tooltips == []

    @pytest.mark.parametrize(
        ("left", "right"),
        [("Ctrl+Shift+R", "shift+ctrl+r"), ("Ctrl++", "ctrl++"), ("F9", "f9")],
    )
    def test_normalised_sequences_compare_equal(self, left, right):
        assert normalise_shortcut(left) == normalise_shortcut(right)

    def test_qt_key_enums_in_ankis_list_never_match(self):
        assert not ReviewerShortcut("Ctrl+Shift+R").clashes_with([(16777220, None)])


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

    def test_full_coverage_is_good_never_easy(self, env):
        env.enable(grade_from_coverage=True)
        env.stt.text = "It will pay off in the long run."
        self._speak(env)
        assert env.ctx.ease.decide(env.bridge.card, 4, ease_max=4).final == 3

    def test_a_typed_answer_is_left_to_typing_accuracy(self, env):
        env.enable(grade_from_coverage=True, bridge=FakeBridge(box=True))
        self._speak(env)
        assert env.ctx.ease.decide(env.bridge.card, 3, ease_max=4).steps == ()

    def test_transformer_returns_a_measured_ease(self, env):
        plugin = env.enable(grade_from_coverage=True)
        self._speak(env)
        assert isinstance(
            plugin._transform(env.bridge.card, 3, apply=False), MeasuredEase
        )

    def test_describer_waits_then_reports(self, env):
        env.enable(grade_from_coverage=True)
        ease = env.ctx.ease
        (waiting,) = ease.describe_all(env.bridge.card)
        assert waiting.state == "waiting for a spoken answer"
        self._speak(env)
        (measured,) = ease.describe_all(env.bridge.card)
        assert measured.state == "measured: Hard"
        assert measured.reason.startswith("1/2 key phrases (50%)")

    def test_describer_is_silent_on_typing_cards_and_notes_without_answers(self, env):
        env.enable(grade_from_coverage=True, bridge=FakeBridge(box=True))
        assert env.ctx.ease.describe_all(env.bridge.card) == []
        env.bridge.box = False
        env.bridge.card = FakeCard(fields={"Front": "Hi"})
        assert env.ctx.ease.describe_all(env.bridge.card) == []


class TestSettings:
    def test_the_local_model_is_only_sent_to_the_local_engine(self):
        assert VoiceAnswerSettings().speech_request() == ("faster_whisper", "small.en")
        remote = VoiceAnswerSettings(speech_provider="openai", local_model="tiny")
        assert remote.speech_request() == ("openai", "")

    def test_a_note_type_override_wins_and_the_default_applies_elsewhere(self):
        settings = VoiceAnswerSettings(
            note_types={
                "IV": {"answer_fields": "Answer, Model", "key_phrases_field": ""}
            }
        )
        assert settings.fields_for("IV").answer == ("Answer", "Model")
        assert settings.fields_for("IV").key_phrases == ""
        assert settings.fields_for("Other").answer == ("Back", "Say")
        assert settings.fields_for("Other").key_phrases == "KeyPhrases"

    def test_an_unknown_key_from_a_newer_build_survives(self):
        settings = VoiceAnswerSettings.parse_obj({"future_key": 1})
        assert settings.dict()["future_key"] == 1

    def test_generic_form_has_dropdowns_and_skips_the_per_note_type_map(self):
        fields = {f.key: f for f in schema_from_model(VoiceAnswerSettings)}
        assert fields["speech_provider"].kind == "choice"
        assert "large-v3" in fields["local_model"].choices
        assert fields["grade_from_coverage"].default is False
        assert fields["semantic_check"].default is False
        assert fields["llm_feedback"].default is False
        assert "note_types" not in fields
