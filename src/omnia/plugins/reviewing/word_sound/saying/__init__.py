"""The ``say`` op: a card asks for a word's sound and hears where it is.

- ``request``: what the card asks for, checked (:class:`~.request.SayRequest`);
- ``sayer``: answers the op, and tells the card once a missing sound is made
  (:class:`~.sayer.WordSayer`);
- ``bridge``: what it needs of Anki (:class:`~.bridge.CardBridge`).
"""

from omnia.plugins.reviewing.word_sound.saying.bridge import CardBridge
from omnia.plugins.reviewing.word_sound.saying.request import SayRequest
from omnia.plugins.reviewing.word_sound.saying.sayer import WordSayer

__all__ = ["CardBridge", "SayRequest", "WordSayer"]
