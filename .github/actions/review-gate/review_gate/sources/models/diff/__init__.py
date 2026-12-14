"""The PR's diff as review requests.

- ``patch``: :class:`FilePatch`, one changed file (skipped with a reason, or parsed into
  :class:`Hunk` with new-file line numbers).
- ``chunks``: :class:`ChunkPlanner`, the hunks packed into :class:`ReviewChunk` requests that
  fit one provider's budget.
"""
