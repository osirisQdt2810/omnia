"""Python the learner wrote, run on this computer: checked, then executed as its own module.

``guard`` reads a source without running it and refuses an import outside an allowlist or a
call that builds code from a string (:class:`CodeGuard`); ``module`` executes a checked source
as a fresh module of its own (:class:`UserModule`). Smart Notes' user tools and Memory Stages'
custom item rules are both compiled this way, each with its own allowlist.

A speed bump, not a sandbox: the code runs inside Anki's own interpreter with the add-on's
access. What makes that acceptable is how the code arrives (written or reviewed by the learner,
kept in ``user_files``, never synced), which each caller states.

Pure: no ``aqt``/``anki`` imports.
"""

from omnia.core.system.user_code.guard import CodeGuard, UserCodeError
from omnia.core.system.user_code.module import UserModule

__all__ = ["CodeGuard", "UserCodeError", "UserModule"]
