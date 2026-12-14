"""The reviewers of the review chain, one class each, registered by id (``REVIEW_CHAIN``).

::

    ReviewSource (ABC)            review() = fetch -> parse -> normalise -> conclude (final)
    ├── HostedBotSource (ABC)     the bot reviews and posts itself; we trigger it and READ
    │   ├── CubicSource           hosted/cubic/
    │   ├── CodeRabbitSource      hosted/coderabbit/
    │   └── ClaudeSource          hosted/claude.py (the Claude review jobs decide)
    ├── ModelSource (ABC)         we call a model API and post the review (models/)
    │   └── OpenRouterSource, GroqSource, GeminiSource
    └── OffSource                 off.py

- ``base``: :class:`ReviewSource`, the template method, and :class:`SourceContext`, what a
  run hands every source.
- ``registry``: :data:`REGISTRY`; ``@register`` on a class makes its ``NAME`` a chain id.

Adding a reviewer: one module under this package with a ``@register`` subclass; its id in the
repo's ``REVIEW_CHAIN``. Nothing else changes (the registry discovers the package's modules).
"""
