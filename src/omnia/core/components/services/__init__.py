"""A process-wide registry of capabilities one plugin publishes for another to consume.

Why this seam exists
--------------------
A feature the user has switched OFF must be **un-callable**, and an ``import`` cannot express
that: it binds the module for the life of the process, so a consumer holding another plugin's
object keeps a working handle long after ``on_disable`` ran. That would make Omnia's product
rule — "turning Smart Notes off leaves search working but makes generation unavailable" — a
promise the code has no way to keep. :class:`~omnia.core.plugin.PluginContext` deliberately
carries no handle to sibling plugins for the same reason, which leaves "is the provider alive
right now?" with no answer at all.

So the provider *publishes* an object while it is enabled and *withdraws* it when it is
disabled, and the consumer asks by NAME. A ``None`` from :func:`lookup` is the whole answer:
nobody is offering that capability at this moment. Names are plain strings (by convention
``"<plugin>.<capability>"``), so neither side imports the other — which is also what keeps the
``core`` → ``plugins`` coupling rule intact: this module knows nothing about who registers what,
or what any of it does.

The map and its operations live in ``registry``; callers import :func:`provide`,
:func:`revoke` and :func:`lookup` from this package, and :func:`provided` for every service
published under a name prefix (contributions a consumer cannot name, ADR-089).
``card_holds`` builds one convention on that: :class:`CardHolds`, the marks every component that
suspends cards declares, so none unsuspends a card another still holds (ADR-107).
``taken_cards`` another: :class:`TakenCards`, the card templates a component asks itself, whose
own settings in another feature are then refused with the reason (ADR-124).
"""

from omnia.core.components.services.card_holds import CardHolds, HoldMark
from omnia.core.components.services.registry import lookup, provide, provided, revoke
from omnia.core.components.services.taken_cards import TakenCard, TakenCards

__all__ = [
    "CardHolds",
    "HoldMark",
    "TakenCard",
    "TakenCards",
    "lookup",
    "provide",
    "provided",
    "revoke",
]
