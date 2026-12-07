"""The Grading section's plugins: how an answer turns into an ease.

Typing Accuracy and Overdue Guard are features; ``settings`` holds the section's own settings,
the tabs of the Grading settings window.
"""

from omnia.core.components.sections import Section, register_section


@register_section
class GradingSection(Section):
    """The "Grading" section of the settings window."""

    group = "Grading"
    settings = ("display_interval", "grading_status")
