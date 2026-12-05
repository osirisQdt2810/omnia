"""Memory Stages' relation rules: when a word's relation cards may be studied, and the sweep.

- ``relation_gate``: whether a relation card may be studied yet, from its word's strength.
- ``sweep``: which relation cards to lock, release and hold back today.

Pure: no ``aqt``/``anki`` import. ``word_mastery.domain`` re-exports what callers use.
"""
