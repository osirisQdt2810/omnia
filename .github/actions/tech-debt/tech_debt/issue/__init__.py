"""The "Tech debt" issue: its items in one comment per merged PR, its body an index.

- ``entry``: :class:`DebtEntry`, one checklist line read back (id, ticked, file, PR).
- ``comment``: :class:`DebtComment`, one PR's items as one issue comment (split at GitHub's
  size limit).
- ``index``: :class:`DebtIndex`, the issue body: the open count, a link per comment, the rules.
- ``ledger``: :class:`DebtLedger`, every item across the comments: migrate the old body
  checklist, add (with recurrences), tick fixed, tick obsolete.

Pure: stdlib only, no I/O.
"""

from tech_debt.issue.comment import DebtComment
from tech_debt.issue.entry import DebtEntry
from tech_debt.issue.index import DebtIndex
from tech_debt.issue.ledger import DebtLedger

__all__ = ["DebtComment", "DebtEntry", "DebtIndex", "DebtLedger"]
