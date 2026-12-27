"""The talk about the scene on screen.

- ``subject``: :class:`ChatSubject`, what the partner is told of a scene, and its buttons (pure).
- ``aloud``: :class:`ReplyVoice`, its answers read aloud.
- ``desk``: :class:`ChatDesk`, the page's ops: the Assistant's panel opened on the talk, by name.
"""

from __future__ import annotations

from omnia.plugins.samples.sample.movie_listening.chat.talk.aloud import ReplyVoice
from omnia.plugins.samples.sample.movie_listening.chat.talk.desk import ChatDesk
from omnia.plugins.samples.sample.movie_listening.chat.talk.subject import ChatSubject

__all__ = ["ChatDesk", "ChatSubject", "ReplyVoice"]
