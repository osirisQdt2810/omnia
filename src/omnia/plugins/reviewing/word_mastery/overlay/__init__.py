"""The answer panel: Memory Stages asks the question itself, for any note type.

Modules:

- ``answer``: The panel at review time: what to draw on the card on screen, and a pick.
- ``builder``: Pure: what the panel asks, from the card's plan of this showing.
- ``ops``: The panel wired into the web injector: drawn on the question, its ops answered.
- ``pick``: Pure: :class:`ChoicePick`, an option clicked, right or wrong, and its time.
- ``preview``: The settings page's preview: a card in Anki's previewer, asked by a forced plan.
"""
