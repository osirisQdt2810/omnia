"""A recording that is there already: where in it somebody speaks, and a stretch of it.

Pure: no ``aqt``/``anki``. For work on whole sounds (a film, a lesson's track); one spoken turn at
the microphone is ``listening``'s.

- ``speech_map``: :class:`SpeechMap`, where in a sound somebody may be speaking.
- ``spoken_word``: :class:`SpokenWord`, a word heard, with its times.
- ``wav_file``: :class:`WavFile`, a WAV on disk read a stretch at a time.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.recordings.speech_map import SpeechMap
from omnia.core.intelligence.speech.recordings.spoken_word import SpokenWord
from omnia.core.intelligence.speech.recordings.wav_file import WavFile

__all__ = ["SpeechMap", "SpokenWord", "WavFile"]
