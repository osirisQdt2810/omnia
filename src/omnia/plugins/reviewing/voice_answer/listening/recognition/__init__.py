"""What the speech model is told before it hears an answer, and the settings that decide it.

Modules:

- ``fields``: The Recognition section of Voice Answer's settings: its fields, declared once
  (pure).
- ``hint``: The prompt that biases speech recognition toward a card's expected answer, its
  retry and its scope (:class:`RecognitionHint`, pure).

Pure: no ``aqt``/``anki`` import.
"""
