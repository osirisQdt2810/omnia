"""Answer Grading's scoring: a typed answer's accuracy, and a choice's or quiz's share right.

Modules:

- ``comparison``: Pure typing-accuracy logic: the markup turned into a ratio, a band, an ease.
- ``choice``: Pure: a choice or a quiz event turned into a score and an ease (the Choice bands).
- ``given``: Pure: one answer graded for a feature that asks its card in steps.

Pure: no ``aqt``/``anki`` import.
"""
