"""A second provider judging a finding: resolved ones audited, new hosted-bot ones confirmed.

Resolving a thread is not a fix: the PR's own author (or the agent working for them) can
resolve every blocker with a "not a defect" reply. A resolved Critical/Major model finding is
cleared only when a later commit changed the lines it flagged, or an independent model (a
different provider from the one that raised it) says it is not a defect.

- ``lines``: :class:`FlaggedLines`, whether a compare's diff touched the flagged lines.
- ``verdict``: :class:`Adjudication`, one adjudicator's verdict, posted as a thread reply and
  read back from it (the cache per thread and head).
- ``adjudicator``: :class:`Adjudicator`, asks the chain's other model providers in turn.
- ``audit``: :class:`ResolutionAudit`, the rule: fixed, adjudicated invalid, or still blocking.
- ``confirm``: :class:`Confirmer` and :class:`CrossCheck`, a Critical/Major finding confirmed
  by a second provider before it blocks.
"""
