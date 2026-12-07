"""Shrink-only allowlists for the layout rules while the package restructure lands.

Each rule of the package layout (CONVENTIONS, "Package structure") is checked by its own test
module. While the restructure moves the tree one group at a time, the offenders a rule still
finds are listed here under the rule's id. A listed offender may stay until its move lands; an
offender not listed fails, and so does a listed one that is gone, so each list only shrinks.
The restructure ends with every list empty and this module deleted.
"""

from __future__ import annotations

from collections.abc import Iterable

#: ``{rule id: offenders still allowed}``.
RATCHET: dict[str, frozenset[str]] = {
    "R15": frozenset(
        {
            "omnia.gui.intelligence.settings.controllers",
        }
    ),
}


def check(rule: str, offenders: Iterable[str]) -> None:
    """Fail on an offender ``rule`` does not allow yet, and on an allowance no longer needed."""
    found = set(offenders)
    allowed = RATCHET.get(rule, frozenset())
    new = sorted(found - allowed)
    stale = sorted(allowed - found)
    assert new == [], f"{rule}: fix these (the ratchet only shrinks): {new}"
    assert stale == [], f"{rule}: drop these from layout_ratchet.RATCHET: {stale}"
