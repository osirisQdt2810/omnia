"""How a batch of independent work units is RUN — sequentially, or on a bounded pool — and how
far a long-running job has got.

The first two modules are split by what they are allowed to import rather than by what they do:

* :mod:`omnia.core.system.concurrency.dispatch` — the :class:`~omnia.core.system.concurrency.dispatch.Dispatch`
  protocol and the sequential implementation. Pure stdlib, no threads, no ``aqt``/``anki``, so a
  plugin's pure-logic layer can depend on the seam without depending on concurrency at all.
* :mod:`omnia.core.system.concurrency.pool` — the threaded implementation and the
  :func:`~omnia.core.system.concurrency.pool.pooled_dispatch` context manager that pairs a pool with
  the provider limiter. Imports ``concurrent.futures``.
* :mod:`omnia.core.system.concurrency.progress` — a background job's progress as data
  (:class:`~omnia.core.system.concurrency.progress.JobTracker`), published under
  ``progress_service("<plugin_id>")`` for whoever draws it. Pure, no threads of its own.

Nothing is re-exported here on purpose: importing this package must not drag
``concurrent.futures`` into a module that only wanted the protocol.
"""

from __future__ import annotations
