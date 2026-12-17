"""Say "done" on the answer side to move on: a key press by voice, never a grade (ADR-106).

Modules:

- ``fields``: the ``done_*`` settings (the Mode row's "On the answer" view), declared once
  (pure).
- ``idle``: when listening has heard no speech for too long (:class:`~.idle.IdleWatch`,
  pure).
- ``listener``: the answer side's listener (:class:`~.listener.DoneListener`; no ``aqt``
  import).
- ``setup``: how one card listens for "done", from the settings it reads
  (:class:`~.setup.DoneSetup`, pure).
- ``word``: whether a take said "done" (:class:`~.word.DoneWord`, pure).

The settings model imports ``fields``, so the listener (which reads the settings model) is
imported from its module, never re-exported here.
"""

from omnia.plugins.reviewing.voice_answer.listening.done.idle import IdleWatch
from omnia.plugins.reviewing.voice_answer.listening.done.setup import DoneSetup
from omnia.plugins.reviewing.voice_answer.listening.done.word import DoneWord

__all__ = ["DoneSetup", "DoneWord", "IdleWatch"]
