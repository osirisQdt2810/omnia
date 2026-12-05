"""A component that is a section's library or service (:class:`SectionFacility`)."""

from __future__ import annotations

from omnia.core.plugin import Component


class SectionFacility(Component):
    """Always on, with no switch and no tab: something its section provides, not a choice.

    The Sample Library (the note types Omnia designs, and the host of the sample features) and
    Word Lookup (what the clippers talk to over loopback). A switch for one would only break
    something that depends on it, so the settings grid never shows one (ADR-040, ADR-063). Its
    section lists its id in :attr:`~omnia.core.sections.section.Section.facilities`.
    """
