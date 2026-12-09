"""Memory Stages' unlock chains: when a gated card may be studied, and the sweep that keeps them.

Modules:

- ``chain``: Which card of a note waits for which (:class:`~.chain.UnlockChain`).
- ``gate``: When a gated card may be studied, from its prerequisite card's memory.
- ``schedule``: When Memory Stages sweeps the collection, and what a sweep leaves for the next
  one.
- ``sweep``: Pure planning of a sweep: which cards to lock, release and hold back today.
- ``sweeper``: Anki glue: read cards into the pure value objects, sweep, apply.
"""
