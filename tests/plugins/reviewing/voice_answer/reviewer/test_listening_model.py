"""The AI mode's model, asked for per listen, and the panel's line when it could not be used."""

from __future__ import annotations

import sys
from types import SimpleNamespace

from omnia.core.intelligence.speech.listening.endpointing import NoiseHandling
from omnia.core.language.i18n import set_language
from omnia.plugins.reviewing.voice_answer.reviewer.listening_model import ListeningModel


def _model(asked: list) -> ListeningModel:
    hub = SimpleNamespace(
        speech_detector=lambda *pick: asked.append(pick) or "detector"
    )
    return ListeningModel(lambda: hub)


def test_a_listen_gets_the_model_its_settings_name():
    asked: list = []
    noise = NoiseHandling(vad_provider="custom:box", vad_model="m", vad_mode="cpu")

    assert _model(asked).detector(noise) == "detector"
    assert asked == [("custom:box", "m", "cpu")]


def test_why_it_did_without_is_said_once():
    set_language("en")
    model = _model([])
    model.fell_back("the server is off")

    assert "Robust: the server is off." in model.take_note()
    assert model.take_note() == ""


def test_the_next_listen_does_not_repeat_it():
    model = _model([])
    model.fell_back("the server is off")

    model.detector(NoiseHandling())

    assert model.take_note() == ""


def test_download_opens_the_endpoint_cards(monkeypatch):
    opened: list = []
    # Stood in for: the window itself needs Anki.
    window = SimpleNamespace(
        open_ai_settings=lambda repo, parent, *, tab: opened.append((repo, parent, tab))
    )
    monkeypatch.setitem(sys.modules, "omnia.gui.intelligence.settings.dialog", window)

    ListeningModel.open_downloads("repo", "window")

    assert opened == [("repo", "window", "keys")]
