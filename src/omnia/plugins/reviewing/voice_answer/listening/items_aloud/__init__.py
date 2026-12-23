"""Speaking aloud with the items that move on from the back of a card (TODO 58).

Under "Say a word to move on", a note type's "Speak aloud with the items" asks for an item
aloud once on a back, before it listens ("Say a synonym, or an antonym, or done, to move
on"), and says the result of a take: "Correct" then the item's own sound before the card moves
on, or "Incorrect".
The back's listener (:mod:`..moving_on`) plays what this package says, in turn.

Modules:

- ``wording``: the words asking for an item, from the fields' names
  (:class:`~.wording.ItemPrompt`).
- ``item_sound``: an item's own sound, ``_omnia_tts_<item>.mp3`` in the media folder
  (:class:`~.item_sound.ItemSound`).
- ``setup``: what one card's back says, from its settings, as a run of steps
  (:class:`~.setup.AloudSetup`).
- ``clips``: the prompt and the items' sounds, found or made off the main thread
  (:class:`~.clips.AloudClips`).
- ``fields``: its settings, "Speak aloud with the items" and the rows under it, declared once.

Pure: no ``aqt``/``anki`` imports (the provider hub and the media folder are handed in).
"""

from omnia.plugins.reviewing.voice_answer.listening.items_aloud.clips import AloudClips
from omnia.plugins.reviewing.voice_answer.listening.items_aloud.item_sound import (
    ItemSound,
)
from omnia.plugins.reviewing.voice_answer.listening.items_aloud.setup import (
    AloudSetup,
    Step,
)
from omnia.plugins.reviewing.voice_answer.listening.items_aloud.wording import (
    ItemPrompt,
)

__all__ = ["AloudClips", "AloudSetup", "ItemPrompt", "ItemSound", "Step"]
