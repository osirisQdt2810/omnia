"""Memory Stages' relation cards: when one may be studied, and the sweep that keeps them in step.

Modules:

- ``gate``: When a word's relation cards (synonym, antonym, word family) may be studied.
- ``schedule``: When Memory Stages sweeps the collection, and what a sweep leaves for the next
  one.
- ``sweep``: Pure planning of a relation-card sweep: which cards to lock, release and hold back
  today.
- ``sweeper``: Anki glue for word mastery: read cards into the pure value objects, sweep, apply.
"""
