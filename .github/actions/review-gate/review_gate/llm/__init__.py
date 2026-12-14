"""The free model review sources of the review chain (``gemini``, ``groq``, ``openrouter``).

- ``diff``: the PR's files as numbered hunks, packed into requests (:class:`ChunkPlanner`).
- ``prompt``: :class:`ReviewPrompt`, the messages of one request, with the PR's context.
- ``chat``: :class:`ChatClient`, one OpenAI-compatible endpoint, and why a call failed.
- ``findings``: :class:`FindingParser`, an answer validated into :class:`LlmFinding`.
- ``review``: :class:`LlmReview`, the ONE PR review posted per head, and finding it again.
- ``coverage``: :class:`ReviewCoverage`, which files the model entries reviewed, so the
  next entry reviews the rest.
- ``thread``: :class:`LlmThread`, a posted finding read back (blocking while open, or debt).
- ``adjudication``: :class:`ResolutionAudit`, a resolved Critical/Major thread cleared only
  by a fix to its lines or an independent model's "invalid" verdict.
- ``source``: :class:`LlmReviewSource`, the shared chain entry each provider subclasses.
- ``providers``: the sources themselves, each with its parser.
"""
