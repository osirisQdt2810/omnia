"""The learner's own Python rules: kept on this computer, compiled, and checked before a save.

``store`` keeps each source in a ``user_files`` folder (:class:`CodeStore`); ``loader``
compiles one with Omnia's user-code machinery into its one class (:class:`CodeLoader`);
``validator`` checks a source before it is saved (:class:`CodeValidator`); ``deadline`` stops
a rule that runs too long (:class:`Deadline`).

Pure: no ``aqt``/``anki`` imports anywhere in this package.
"""

from omnia.core.language.notes.items.custom_rules.deadline import (
    Deadline,
    RuleTimeoutError,
)
from omnia.core.language.notes.items.custom_rules.loader import (
    CodeLoader,
    RuleGuard,
)
from omnia.core.language.notes.items.custom_rules.store import (
    ANSWER,
    ITEMS,
    CodeStore,
)
from omnia.core.language.notes.items.custom_rules.validator import (
    CodeReport,
    CodeValidator,
)

__all__ = [
    "ANSWER",
    "ITEMS",
    "CodeLoader",
    "CodeReport",
    "CodeStore",
    "CodeValidator",
    "Deadline",
    "RuleGuard",
    "RuleTimeoutError",
]
