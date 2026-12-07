"""A category's settings: the settings that are not features, one tab each (ADR-041).

A section setting (``core/components/sections.SectionSetting``) is always on and has no row of its own;
its settings are a tab of its category's settings pane, opened from the gear at the category's
heading (Grading: Grading Status and Display Interval). ``sections`` decides from the declared
sections which categories have one and what its tabs hold. The pane itself is the settings
page's (``gui/settings/page``), and its ops are the settings dialog's.

Pure: ``sections`` imports nothing from ``aqt``/``anki``.
"""

from omnia.gui.settings.category_settings.sections import CategorySettings

__all__ = ["CategorySettings"]
