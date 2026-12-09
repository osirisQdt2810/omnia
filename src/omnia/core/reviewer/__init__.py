"""Reviewer seams: the single ``_answerCard`` ease pipeline (with its score adjusters), the
web-asset injector, ``window.omniaCard`` (:mod:`.card_facts`, installed with the injector), and
where reviewer widgets sit (Anki's bottom bar in :mod:`.bottom_bar`, a card template's slot in
:mod:`.placement`, with the corners).

Modules:

- ``card_facts``: ``window.omniaCard``, the neutral facts of the card on screen for templates.
- ``ease_pipeline``: the one ``_answerCard`` wrap, its ordered transformers, describers and
  score adjusters.
- ``media_watch``: what the reviewer's media players are doing.
- ``side``: which side of the card the reviewer shows.
- ``web_injector``: JS/CSS injection into the reviewer and the ``pycmd`` router.
"""
