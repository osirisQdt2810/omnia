"""A category's settings window: the settings that are not features, one tab each (ADR-041).

A plugin marked ``settings_section`` is always on and has no card; its settings are a tab of the
window its category's "Settings" button opens (Grading: Grading Status and Display Interval).
``sections`` decides from the registry which categories have one and what its tabs hold (pure);
``html`` builds the page, which draws each tab with the settings page's own form
(``gui/settings/web``); ``dialog`` is the Qt glue and its ``pycmd`` ops.

Nothing is re-exported: ``dialog`` imports ``aqt`` at load. Import from each module.
"""
