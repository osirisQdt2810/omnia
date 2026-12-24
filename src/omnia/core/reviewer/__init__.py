"""Reviewer seams: the single ``_answerCard`` ease pipeline (with its help penalties), the
answers given on a card as core events, the web-asset injector, ``window.omniaCard``
(:mod:`.card_facts`) and Anki's replay handed to a template's ``window.omniaReplay``
(:mod:`.template_replay`), both installed with the injector, and where reviewer widgets sit (Anki's
bottom bar in :mod:`.bottom_bar`, a card template's slot in :mod:`.placement`, with the
corners). A card is answered by voice through :mod:`.voice_input` (a spoken answer to what the
card declared) and :mod:`.spoken_answer` (one answer heard and scored for a feature that asks
the card itself, ADR-124).

Modules:

- ``answer_events``: answers given on the card on screen (a choice, a template's quiz) as
  events a grader subscribes to, the reserved ``omnia:answer:quiz`` op, and who asks a card's
  question itself.
- ``card_facts``: ``window.omniaCard``, the neutral facts of the card on screen for templates.
- ``ease_pipeline``: the one ``_answerCard`` wrap, its graders and rules in the learner's
  order, describers and help penalties.
- ``keys``: a feature's own keys in the reviewer, bound only when free.
- ``media_watch``: what the reviewer's media players are doing.
- ``reading_pause``: the learner reads something over the card, so what acts on the card by
  itself waits (``PluginContext.reading``).
- ``side``: which side of the card the reviewer shows.
- ``template_replay``: Anki's replay calls a template's ``window.omniaReplay`` when the side
  has no av tags (ADR-102).
- ``web_injector``: JS/CSS injection into the reviewer and the ``pycmd`` router.
"""
