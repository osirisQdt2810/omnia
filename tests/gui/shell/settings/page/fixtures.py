"""View-models for the page tests, with defaults that say nothing in particular."""

from __future__ import annotations

from omnia.gui.shell.settings.categories import feature_style
from omnia.gui.shell.settings.page import (
    FeatureModel,
    SampleAction,
    SampleModel,
    SectionTab,
)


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
    embedded: bool = False,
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
        embedded=embedded,
        status_line=status_line,
        style=feature_style(plugin_id, group),
    )


def section_tab(
    plugin_id: str, *, name: str = "Tab", has_guide: bool = False
) -> SectionTab:
    """A settings tab (a plugin that is a setting) of the Grading category."""
    return SectionTab(
        id=plugin_id,
        name=name,
        description="Tab desc",
        style=feature_style(plugin_id, "Grading"),
        has_guide=has_guide,
    )


def sample(
    sample_id: str,
    *,
    title: str = "Sample",
    status: str = "Not installed",
    tone: str = "indigo",
    has_guide: bool = True,
    hidden: bool = False,
    action: SampleAction | None = None,
    summary: str = "Summary.",
    news: str = "",
) -> SampleModel:
    """A sample as the Samples category lists it."""
    return SampleModel(
        id=sample_id,
        title=title,
        summary=summary,
        status=status,
        tone=tone,
        has_guide=has_guide,
        hidden=hidden,
        action=action,
        news=news,
    )


def sample_feature(feature_id: str = "thread_view", *, name: str = "Conversation View"):
    """A sample feature, as a tab of the Features pane."""
    return SectionTab(
        id=feature_id,
        name=name,
        description="Feature desc",
        style=feature_style(feature_id, "Samples & study"),
        has_guide=True,
    )
