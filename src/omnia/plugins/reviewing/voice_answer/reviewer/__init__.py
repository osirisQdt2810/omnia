"""Voice Answer's reviewer glue: the reviewer operations, over anki_compat, the
microphone it listens with, and what is done when that is a Bluetooth headset.

Modules:

- ``bridge``: The reviewer operations Voice Answer needs, over
  :mod:`omnia.core.system.anki_compat` (glue).
- ``check_ops``: The Pronunciation check panel's ``pycmd`` ops, each acting only from the
  reviewer on screen (:class:`~.check_ops.CheckOps`, pure).
- ``headset``: What is done, over one review session, when the microphone and the speakers are
  one Bluetooth headset (:class:`~.headset.HeadsetSession`).
- ``listening_model``: The model a listen tells speech from noise with, and the panel's line
  when it did without (:class:`~.listening_model.ListeningModel`).
- ``microphone``: The microphone Voice Answer listens with on this computer, the notice when it
  sends no sound, and its level check (:class:`~.microphone.MicrophoneChoice`).
- ``reading``: Nothing is listened for while the learner reads something over the card, or the
  Pronunciation check on the back (:class:`~.reading.ReadingRest`, pure).
- ``typed_ops``: The ``pycmd`` ops of the items typed on the back, and of the switch between
  saying and typing them (:class:`~.typed_ops.TypedOps`, pure).
"""
