"""A feature view-model for the page tests, with defaults that say nothing in particular."""

from __future__ import annotations

from omnia.gui.settings.categories import feature_style
from omnia.gui.settings.page import FeatureModel


def feature(
    plugin_id: str,
    *,
    name: str = "Name",
    description: str = "Desc",
    tooltip: str = "",
    enabled: bool = False,
    active: bool = False,
    configurable: bool = False,
    usage: str = "",
    has_guide: bool = False,
    custom: bool = False,
    status_line: str = "",
    group: str = "Reviewing",
) -> FeatureModel:
    """A :class:`FeatureModel` for ``plugin_id``; ``active`` follows ``enabled`` unless given."""
    return FeatureModel(
        id=plugin_id,
        name=name,
        description=description,
        tooltip=tooltip,
        enabled=enabled,
        active=active,
        configurable=configurable,
        usage=usage,
        has_guide=has_guide,
        custom=custom,
        status_line=status_line,
        style=feature_style(plugin_id, group),
    )
