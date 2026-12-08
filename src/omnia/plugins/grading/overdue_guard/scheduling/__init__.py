"""Overdue Guard's scheduling: how long a late card answered Hard may wait.

Modules:

- ``hard_cap``: The cap on a late Hard's interval (pure arithmetic).
- ``rescheduler``: Applies the cap after the answer is recorded, through Anki's Set Due Date.

Pure: no ``aqt``/``anki`` import (Anki is reached through ``anki_compat``, lazily).
"""

from omnia.plugins.grading.overdue_guard.scheduling.hard_cap import HardCap
from omnia.plugins.grading.overdue_guard.scheduling.rescheduler import HardRescheduler

__all__ = ["HardCap", "HardRescheduler"]
