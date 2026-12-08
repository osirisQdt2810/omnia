"""Overdue Guard's detection: when a card counts as overdue, and its settings page's preview.

Modules:

- ``late_card``: How late a card is, read from Anki.
- ``preview``: What Overdue Guard does to one example card, step by step.
- ``rule``: Pure overdue-detection logic (no Anki imports — unit-testable).

Pure: no ``aqt``/``anki`` import (``late_card`` reaches Anki through ``anki_compat``, lazily).
"""
