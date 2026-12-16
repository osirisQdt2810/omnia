"""What the speech model is told before it hears an answer, and the settings that decide it.

Modules:

- ``fields``: Voice Answer's recognition settings (under Listening & recognition), declared
  once (pure).
- ``hint``: The prompt that biases speech recognition toward a card's expected answer, and its
  retry (:class:`RecognitionHint`, pure).

Pure: no ``aqt``/``anki`` import.
"""
