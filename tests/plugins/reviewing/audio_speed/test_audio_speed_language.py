"""Audio Speed's tooltips and shortcuts read in the interface language."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.plugins.reviewing.audio_speed.playback.rates import (
    ANSWER,
    BOTH,
    QUESTION,
    SideSpeeds,
    SpeedBounds,
    SpeedController,
    describe,
)


def _speeds(question: float, answer: float) -> SideSpeeds:
    bounds = SpeedBounds(minimum=0.5, maximum=3.0, step=0.1)
    return SideSpeeds(
        SpeedController(question, bounds), SpeedController(answer, bounds)
    )


class TestDescribeInVietnamese:
    def setup_method(self):
        i18n.set_language("vi")

    def test_each_shape(self):
        assert describe(_speeds(1.5, 1.5), BOTH) == "Tốc độ âm thanh 1.5×"
        assert (
            describe(_speeds(1.5, 2.0), BOTH)
            == "Tốc độ âm thanh — mặt trước 1.5×, mặt sau 2×"
        )
        assert (
            describe(_speeds(1.5, 1.0), QUESTION) == "Tốc độ âm thanh 1.5× (mặt trước)"
        )
        assert describe(_speeds(1.5, 2.0), ANSWER) == "Tốc độ âm thanh 2× (mặt sau)"

    def test_an_unknown_side_reads_as_the_front(self):
        assert (
            describe(_speeds(1.4, 2.0), "sideways")
            == "Tốc độ âm thanh 1.4× (mặt trước)"
        )


class TestTheShortcuts:
    def test_their_names_are_pairs(self, monkeypatch):
        from omnia.core.system import anki_compat
        from omnia.plugins.reviewing.audio_speed import AudioSpeedPlugin
        from omnia.plugins.reviewing.audio_speed.config import AudioSpeedSettings

        labels: list[str] = []
        monkeypatch.setattr(
            anki_compat,
            "add_tools_menu_action",
            lambda label, *_a, **_k: labels.append(label),
        )
        monkeypatch.setattr(anki_compat, "shortcut_already_taken", lambda *_a, **_k: [])
        monkeypatch.setattr(anki_compat, "set_mpv_speed", lambda _rate: True)
        monkeypatch.setattr(anki_compat, "reviewer_eval", lambda _js: None)
        i18n.set_language("vi")

        ctx = type("Ctx", (), {"settings": AudioSpeedSettings(), "web": None})()
        AudioSpeedPlugin().on_enable(ctx)

        # Pairs, not resolved strings: another add-on's clash message names them.
        shown = [i18n.tr(label) for label in labels]
        assert shown[0] == "Omnia · Âm thanh: tăng tốc"
        assert "Omnia · Âm thanh: giảm tốc (mặt sau)" in shown
