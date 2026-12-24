"""The answer side's listener: moving on from the back of a card by voice (no ``aqt`` import).

Modules:

- ``item_blocks``: the note's item fields folded on the back while it waits for an item
  (:class:`~.item_blocks.ItemBlocks`, pure).
- ``item_match``: which item a take said, by the card's own Answer match and Acoustic check
  (:class:`~.item_match.ItemMatch`, pure).
- ``listener``: the back's flow (:class:`~.listener.BackListener`): waiting for its audio,
  what it says and listens for in turn, and what a judged take leads to.
- ``overlap``: whether a listen may run over the back's own audio, and may start now
  (:class:`~.overlap.AudioOverlap`).
- ``reader``: what one card's back does and what its takes listen for
  (:class:`~.reader.BackReader`).
- ``speaker``: the back's own clips and Auto Flip's hold while an item is said
  (:class:`~.speaker.BackSpeaker`).
- ``take``: one take opened, ended and transcribed (:class:`~.take.BackTake`).
"""

from omnia.plugins.reviewing.voice_answer.listening.moving_on.listener import (
    MEDIA_GRACE_MS,
    BackListener,
)
from omnia.plugins.reviewing.voice_answer.listening.moving_on.take import (
    STOP_WATCHDOG_MS,
)

__all__ = ["MEDIA_GRACE_MS", "STOP_WATCHDOG_MS", "BackListener"]
