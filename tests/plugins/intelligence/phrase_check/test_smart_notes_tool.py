"""The "Use as a Smart Notes tool" switch: the tool is published while it is on, and only then.

Smart Notes finds the tool by name under its prefix (``services.provided``), so these check the
publishing side; ``tests/plugins/intelligence/smart_notes/engine/tools/test_contributed.py``
checks Smart Notes reading it.
"""

from __future__ import annotations

import types

import pytest

from omnia.core.components import services
from omnia.plugins.intelligence.phrase_check import PhraseCheckPlugin
from omnia.plugins.intelligence.phrase_check.config import PhraseCheckSettings
from omnia.plugins.intelligence.phrase_check.fixing import TOOL_SERVICE


def _ctx(**settings):
    config = types.SimpleNamespace(
        feature_settings=lambda plugin_id: PhraseCheckSettings(**settings)
    )
    return types.SimpleNamespace(config=config)


@pytest.fixture(autouse=True)
def _clean():
    yield
    services.revoke(TOOL_SERVICE)


class TestTheSwitch:
    def test_off_by_default_nothing_is_offered(self):
        plugin = PhraseCheckPlugin()
        plugin.on_enable(_ctx())

        assert services.lookup(TOOL_SERVICE) is None
        plugin.on_disable(None)

    def test_on_the_tool_is_offered_and_switching_off_withdraws_it(self):
        plugin = PhraseCheckPlugin()
        plugin.on_enable(_ctx(smart_notes_tool=True))

        tool = services.lookup(TOOL_SERVICE)
        assert tool is not None and tool.name == "phrase_fix"

        plugin.on_disable(None)
        assert services.lookup(TOOL_SERVICE) is None

    def test_the_tool_prefills_from_the_rules_as_stored_now(self):
        plugin = PhraseCheckPlugin()
        rules = [{"note_type": "Basic", "source_field": "Front", "dest_field": "Fixed"}]
        plugin.on_enable(_ctx(smart_notes_tool=True, rules=rules))

        prefill = services.lookup(TOOL_SERVICE).prefill()

        assert prefill["Basic"][0]["params"]["source_field"] == "Front"
        plugin.on_disable(None)

    def test_the_switch_is_a_row_of_the_form_and_the_rules_are_not(self):
        keys = [field.key for field in PhraseCheckPlugin().config_schema()]

        assert "smart_notes_tool" in keys
        assert "rules" not in keys
