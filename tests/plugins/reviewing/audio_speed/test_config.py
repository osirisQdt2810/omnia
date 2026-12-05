"""Audio Speed's settings form: its groups and the step's own grid."""

from __future__ import annotations

from itertools import groupby

from omnia.gui.settings.form.config_panel import panel_payload
from omnia.plugins.reviewing.audio_speed import AudioSpeedPlugin
from omnia.plugins.reviewing.audio_speed.config import AudioSpeedSettings


def _rows() -> dict[str, dict]:
    plugin = AudioSpeedPlugin()
    payload = panel_payload(
        plugin_id=plugin.id,
        name=plugin.name,
        fields=plugin.config_schema(),
        values=AudioSpeedSettings().dict(),
    )
    return {row["key"]: row for row in payload["fields"]}


class TestTheForm:
    def test_the_fields_are_grouped_in_order(self):
        groups = [
            (name, len(list(rows)))
            for name, rows in groupby(row["section"] for row in _rows().values())
        ]

        assert groups == [("Speed", 5), ("Behaviour", 2), ("Shortcuts", 7)]

    def test_the_step_moves_in_twentieths_so_its_own_minimum_is_reachable(self):
        # 0.05 and 0.15 were off the tenths grid: the slider could not set either.
        row = _rows()["step"]

        assert (row["control"], row["step"], row["min"]) == ("slider", 0.05, 0.05)
