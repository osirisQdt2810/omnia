"""Cultivation's settings across builds: the keys of the retired DSA track (ADR-010).

Older builds stored a feed path and a ``[cultivation.dsa]`` tuning table. This build no longer
reads them, but a device still running an older build does, and the section is synced. So the
keys must load without error and survive every save, untouched — the saves of the controls on
Cultivation's page too, which write the same keys the settings form wrote.
"""

from __future__ import annotations

import types
from datetime import date

import omnia.plugins  # noqa: F401 — registers cultivation so feature_settings finds its model
from omnia.core.components.config import ConfigLoader, ConfigRepository
from omnia.plugins.progress.cultivation import CultivationPlugin
from omnia.plugins.progress.cultivation.config import CultivationSettings

#: What an older build wrote for its DSA track.
OLD_DSA_KEYS = {
    "dsa_feed_path": "~/elsewhere/dsa_feed.json",
    "dsa": {
        "initial_rating": 1720.0,
        "decay_half_life_days": 60.0,
        "level_thresholds": [0, 1200, 1400, 1600, 1900, 2100, 2400, 2600, 3000],
    },
}


def _stored(config_dir) -> ConfigRepository:
    """A config dir whose ``[cultivation]`` section an older build wrote."""
    ConfigRepository(ConfigLoader(config_dir)).update_section(
        "cultivation", {"start_date": "2026-11-01", **OLD_DSA_KEYS}
    )
    return ConfigRepository(ConfigLoader(config_dir))


class TestAnOlderBuildsDsaKeys:
    def test_the_section_still_loads(self, config_dir):
        settings = _stored(config_dir).feature_settings("cultivation")

        assert isinstance(settings, CultivationSettings)
        assert settings.start() == date(2026, 11, 1)
        assert settings.anki.ladder().locate(1500).label == "A2"

    def test_they_survive_a_save(self, config_dir):
        repo = _stored(config_dir)

        # "Start over" and the settings form both write only their own keys.
        repo.update_section("cultivation", {"start_date": "2026-12-05"})

        raw = ConfigRepository(ConfigLoader(config_dir)).raw_section("cultivation")
        assert raw["start_date"] == "2026-12-05"
        assert {key: raw[key] for key in OLD_DSA_KEYS} == OLD_DSA_KEYS

    def test_they_survive_the_models_round_trip(self):
        settings = CultivationSettings.parse_obj(
            {"start_date": "2026-11-01", **OLD_DSA_KEYS}
        )

        dumped = settings.dict()
        assert {key: dumped[key] for key in OLD_DSA_KEYS} == OLD_DSA_KEYS


class TestThePagesControls:
    """The start day and the suspended cards are set on Cultivation's page, each to its key."""

    @staticmethod
    def _plugin(repo: ConfigRepository) -> CultivationPlugin:
        plugin = CultivationPlugin()
        plugin._ctx = types.SimpleNamespace(config=repo)
        return plugin

    def test_a_start_day_is_written_to_its_key_and_read_back(self, config_dir):
        plugin = self._plugin(_stored(config_dir))

        plugin.count_from(date(2026, 10, 15))

        raw = ConfigRepository(ConfigLoader(config_dir)).raw_section("cultivation")
        assert raw["start_date"] == "2026-10-15"
        assert {key: raw[key] for key in OLD_DSA_KEYS} == OLD_DSA_KEYS
        assert plugin.settings.start() == date(2026, 10, 15)

    def test_the_suspended_cards_are_written_to_their_key_and_read_back(
        self, config_dir
    ):
        plugin = self._plugin(_stored(config_dir))

        plugin.count_suspended(False)

        raw = ConfigRepository(ConfigLoader(config_dir)).raw_section("cultivation")
        assert raw["include_suspended"] is False and raw["start_date"] == "2026-11-01"
        assert {key: raw[key] for key in OLD_DSA_KEYS} == OLD_DSA_KEYS
        assert plugin.settings.include_suspended is False
