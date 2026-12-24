"""One spoken answer, from the key press to the text typed into the card.

Modules:

- ``audio_gate``: When the side on screen has finished playing its own audio (glue over
  Anki's signals).
- ``card_reader``: What the card on screen expects of a spoken answer (:class:`CardReader`; no
  ``aqt`` import).
- ``controller``: Record → transcribe → deliver, for the card on screen (no ``aqt`` import; see
  the bridge).
- ``hands_free``: Hands-free answers (Auto mode): the controller, listening and ending a turn on
  its own.
- ``input_fields``: The settings of what is listened to: this computer's microphone (stored per
  machine) and the noise handling (pure).
- ``spoken_typing``: What a spoken answer is typed into a card's ``{{type:}}`` box as (pure).
- ``voice_result``: What one spoken answer produced, for the card it was spoken on
  (:class:`VoiceResult`).

Subpackages: ``recognition`` (the prompt the speech model is sent, its retry and scope, and
the Recognition settings), ``candidate_sources`` (what the Acoustic check weighs against what
was heard: the whole answers, missed key phrases, aligned stretches), ``answer_side`` (what the
answer side does by voice: moving on by itself when right, saying the answer again when wrong,
or saying "done"; its settings, each card's plan, what a listen there waits to hear, and the
fields "Hide" hides, marked in the card templates), ``moving_on`` (the answer side's listener,
acting on them), ``items_aloud`` (what the back says aloud about the items that move on: the
prompt asking for one, and a right item's own sound) and ``lent`` (one answer heard and scored
for a feature that asks a card's question itself, through the core ``SpokenAnswers`` seam,
ADR-124).
"""
