"""Grading Status' settings form: where the label sits only matters while it is shown."""

from __future__ import annotations

from omnia.gui.settings.form.config_panel import panel_payload
from omnia.plugins.grading.settings.grading_status import GradingStatusSetting


class TestTheForm:
    def test_position_and_icon_only_depend_on_showing_the_label(self):
        plugin = GradingStatusSetting()
        payload = panel_payload(
            plugin_id=plugin.id,
            name=plugin.name,
            fields=plugin.config_schema(),
            values={},
        )

        assert {row["key"]: row.get("requires", "") for row in payload["fields"]} == {
            "show_label": "",
            "position": "show_label",
            "compact": "show_label",
        }
