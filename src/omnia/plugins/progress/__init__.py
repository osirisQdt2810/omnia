"""The Progress section's plugins: how far the learning has come (Cultivation)."""

from omnia.core.components.sections import Section, register_section


@register_section
class ProgressSection(Section):
    """The "Progress" section of the settings window."""

    group = "Progress"
