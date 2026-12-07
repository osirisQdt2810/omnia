"""Memory Stages' stages: memory, formats, roles, grading, and the setup checks.

Modules:

- ``formats``: How a card is asked: the format its memory calls for, and the formats its
  templates can show.
- ``grading``: Pure grading of a score a card template reports (no Anki imports).
- ``memory``: How well a card, and its word, is remembered NOW — and what a card template is
  told about it.
- ``roles``: What each of a note type's card templates is for: core, truth or relation.
- ``setup_checks``: Pure checks of one note type's Memory Stages setup, run when the settings
  are saved.

Pure: no ``aqt``/``anki`` import.
"""
