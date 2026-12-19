"""The microphone level check's words for what it found (ADR-117).

There is no Qt here to build the window with; what it says is checked where it is pure.
"""

from __future__ import annotations

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.core.intelligence.speech.listening import (  # noqa: E402
    SILENCE_DB,
    InputCheck,
)
from omnia.gui.reviewing.voice_answer.level_check import (  # noqa: E402
    LevelCheckDialog,
)


def _check(level: float, ms: int = 2000) -> InputCheck:
    check = InputCheck()
    for _ in range(ms // 20):
        check.feed(level, 20)
    return check


def test_only_zeros_say_the_microphone_sends_no_sound():
    text = LevelCheckDialog.verdict_text(_check(SILENCE_DB), "BT Headset")

    assert text.startswith("BT Headset sends no sound to this computer")
    assert "multipoint" in text


def test_a_faint_microphone_is_told_to_turn_up():
    assert "very quietly" in LevelCheckDialog.verdict_text(_check(-80.0), "USB")


def test_sound_says_how_loud():
    assert LevelCheckDialog.verdict_text(_check(-30.0, 100), "USB") == (
        "Sound arrives (loudest -30 dB)."
    )


def test_before_a_verdict_it_asks_for_a_word():
    assert LevelCheckDialog.verdict_text(_check(SILENCE_DB, 200), "USB") == (
        "Say something…"
    )
