"""A component that is a setting of its section (:class:`SectionSetting`)."""

from __future__ import annotations

from typing import ClassVar

from omnia.core.plugin import Component


class SectionSetting(Component):
    """Always on, with no card: its settings are a tab of its section's settings window.

    Applies to every note type, like any feature, but is not one to choose: Display Interval
    and Grading Status explain the grading rather than change it. Its section lists its id in
    :attr:`~omnia.core.sections.section.Section.settings` (ADR-041, ADR-063).
    """

    # For a setting that USED to be a card with a switch: the bool field of its
    # ``config_model`` that took the switch's place (Grading Status' ``show_label``). Until that
    # field is stored, it starts from the old stored ``enabled`` flag, so whoever had switched
    # it off finds it off still; with no stored flag the model's own default applies. The old
    # flag is only ever read: a device still running a build with the switch keeps reading and
    # writing it (ADR-010, ADR-035).
    switch_setting: ClassVar[str] = ""
