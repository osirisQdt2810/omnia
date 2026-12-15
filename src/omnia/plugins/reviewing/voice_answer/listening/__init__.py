"""One spoken answer, from the key press to the text typed into the card.

Modules:

- ``audio_gate``: When the question on screen has finished playing its own audio (glue over
  Anki's signals).
- ``controller``: Record → transcribe → deliver, for the card on screen (no ``aqt`` import; see
  the bridge).
- ``hands_free``: Hands-free answers (Auto mode): the controller, listening and ending a turn on
  its own.
- ``spoken_typing``: What a spoken answer is typed into a card's ``{{type:}}`` box as (pure).
- ``voice_result``: What one spoken answer produced, for the card it was spoken on
  (:class:`VoiceResult`).

Subpackage: ``recognition`` (the prompt the speech model is sent, its retry and scope, and
the Recognition settings).
"""
