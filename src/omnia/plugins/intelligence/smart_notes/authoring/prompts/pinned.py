"""The base of the rewrites that must keep a pinned dependency set (:class:`PinnedRewritePrompt`)."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import FieldDep


class PinnedRewritePrompt:
    """A rewrite whose result is checked against an intended dependency set.

    The edge-change rewrite and the in-popover improve both send a message naming the fields the
    rewrite must reference, and :class:`~omnia.plugins.intelligence.smart_notes.authoring.author.PromptAuthor`
    then verifies the reply derives that set (:meth:`synthetic_prompt` is how the intended set is
    expressed). Subclasses build the message.
    """

    @staticmethod
    def deps_listing(deps: list[FieldDep]) -> str:
        """Render the KEEP-these-deps block for an edge-change / pinned rewrite message."""
        if not deps:
            return "(none)"
        return ", ".join(f"{{{{{dep.field}}}}} ({dep.kind})" for dep in deps)

    @staticmethod
    def synthetic_prompt(deps: list[FieldDep]) -> str:
        """A prompt of ``{{Field}}`` refs for each dep, so the intended edge set derives exactly it.

        The guard rail derives the INTENDED :class:`NodeEdgeSet` from this synthetic prompt UNIONed
        with ``deps``; referencing every dep's field guarantees the intended ref set is precisely the
        deps' fields, while ``deps`` overrides each edge's kind (so a soft dep yields a soft edge).
        """
        return " ".join(f"{{{{{dep.field}}}}}" for dep in deps)
