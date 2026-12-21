"""Which control a settings field is drawn with: a list of item sources."""

from __future__ import annotations

from omnia.core.components.config.fields import ConfigField
from omnia.gui.shell.settings.form.kinds import CONTROLS, control_for


class TestItemSources:
    def test_it_is_drawn_by_its_own_control(self):
        field = ConfigField("k", "K", "item_sources", rules_folder="rules")

        assert control_for(field) == "item_sources"
        assert "item_sources" in CONTROLS
