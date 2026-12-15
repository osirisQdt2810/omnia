"""One spoken answer, from the key press to the text typed into the card.

Modules:

- ``audio_gate``: When the question on screen has finished playing its own audio (glue over
  Anki's signals).
- ``controller``: Record → transcribe → deliver, for the card on screen (no ``aqt`` import; see
  the bridge).
- ``hands_free``: Hands-free answers (Auto mode): the controller, listening and ending a turn on
  its own.
- ``recognition_fields``: The Recognition section of Voice Answer's settings: its fields,
  declared once (pure).
- ``recognition_hint``: The prompt that biases speech recognition toward a card's expected
  answer (pure).
- ``spoken_typing``: What a spoken answer is typed into a card's ``{{type:}}`` box as (pure).
- ``voice_result``: What one spoken answer produced, for the card it was spoken on
  (:class:`VoiceResult`).
"""
