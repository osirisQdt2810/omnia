"""Voice Answer's reviewer glue: the reviewer operations, over anki_compat, its keys, and the
microphone it listens with.

Modules:

- ``bridge``: The reviewer operations Voice Answer needs, over
  :mod:`omnia.core.system.anki_compat` (glue).
- ``check_ops``: The Pronunciation check panel's ``pycmd`` ops, each acting only from the
  reviewer on screen (:class:`~.check_ops.CheckOps`, pure).
- ``keys``: Voice Answer's keys in the reviewer: record, and the Pronunciation check (glue).
- ``microphone``: The microphone Voice Answer listens with on this computer, the notice when it
  sends no sound, and its level check (:class:`~.microphone.MicrophoneChoice`).
- ``shortcut``: Whether the record shortcut is free among the reviewer's own keys (pure).
"""
