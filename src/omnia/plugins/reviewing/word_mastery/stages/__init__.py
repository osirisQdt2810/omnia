"""Memory Stages' stages: memory, the levels and forms, each template's setup, and its checks.

Subpackages: ``forms`` (choice, cue, type: which a card template allows, and the thresholds),
``levels`` (Level 1 asks the card's own answer, Level 2 the note's other answers).

Modules:

- ``legacy_entry``: A note-type entry in the shape before ADR-091, read as today's.
- ``memory``: How well a card is remembered NOW.
- ``plan``: What one showing does: its level's round, the forms it tries, its swaps.
- ``render_trial``: Each swap pair rendered on a few notes, for the setup check.
- ``setup_checks``: Pure checks of one note type's setup, run as the settings are changed.
- ``swap_choices``: The fields a card template's swap pickers offer, by side and kind.
- ``template_spec``: One note type's setup: shared thresholds and each card template's spec.

Pure: no ``aqt``/``anki`` import.
"""
