"""The sound of a word or phrase: one media file for all of Omnia, found or made.

- ``name``: the file's name, ``_omnia_tts_<text>.mp3`` (:class:`~.name.WordSoundName`);
- ``voice``: what a text is spoken with, by the caller's sound choice (:class:`~.voice.Voice`);
- ``making``: a clip spoken off the main thread, once however many ask for it
  (:class:`~.making.ClipMaking`);
- ``maker``: finds a word's sound, or makes it (:class:`~.maker.WordSounds`).

Pure: no ``aqt``/``anki`` imports (the provider hub and the media folder are handed in).
"""

from omnia.core.intelligence.speech.word_sound.maker import WordSounds
from omnia.core.intelligence.speech.word_sound.making import ClipMaking, Then
from omnia.core.intelligence.speech.word_sound.name import WordSoundName
from omnia.core.intelligence.speech.word_sound.voice import Voice

__all__ = ["ClipMaking", "Then", "Voice", "WordSoundName", "WordSounds"]
