"""The free model review sources of the review chain (``gemini``, ``groq``, ``openrouter``).

- ``base``: :class:`ModelSource`, the shared chain entry each provider subclasses, and
  :class:`LlmSettings`.
- ``diff/``: the PR's files as numbered hunks, packed into requests (:class:`ChunkPlanner`).
- ``prompt``: :class:`ReviewPrompt`, the messages of one request, with the PR's context.
- ``chat``: :class:`ChatClient`, one OpenAI-compatible endpoint, and why a call failed.
- ``coverage``: :class:`ReviewCoverage`, which files the model entries reviewed, so the
  next entry reviews the rest.
- ``providers/``: the sources themselves, each with its parser.
"""
