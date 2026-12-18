"""The answer panel: Memory Stages asks the question itself, for any note type.

Modules:

- ``answer``: The panel at review time: what to draw on the card on screen, and a pick.
- ``builder``: Pure: what the panel asks, from the card's plan of this showing.
- ``ops``: The panel wired into the web injector: drawn on the question, its ops answered.
- ``pick``: Pure: :class:`ChoicePick`, an option clicked, right or wrong, and its time.
- ``pools``: Where a choice's wrong options come from (other notes' answers or items).
- ``preview``: The settings page's preview: a card in Anki's previewer, asked by a forced plan.
- ``rounds``: What a showing's round does beyond its panel: accepted answers, the item's
  sound, the ladder, a Level-2 miss's grade.
"""
