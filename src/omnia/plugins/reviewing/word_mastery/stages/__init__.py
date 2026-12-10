"""Memory Stages' stages: memory, the answer forms, each template's setup, grading and checks.

Modules:

- ``forms``: How a card is asked on this showing (choice, cue, type), from its own S and R.
- ``grading``: Pure grading of a score a card template reports, and of a choice picked.
- ``legacy_entry``: A note-type entry in the shape before ADR-091, read as today's.
- ``memory``: How well a card is remembered NOW.
- ``setup_checks``: Pure checks of one note type's setup, run as the settings are changed.
- ``swap_choices``: The fields a card template's swap pickers offer, by side and kind.
- ``template_spec``: One note type's setup: shared thresholds and each card template's spec.

Pure: no ``aqt``/``anki`` import.
"""
