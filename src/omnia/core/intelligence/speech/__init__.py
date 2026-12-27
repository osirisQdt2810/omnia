"""Spoken audio, from the microphone to what was heard (a group of packages, no module).

- ``audio``: PCM and WAV, the microphone and its live stream (on the user-tool surface,
  ADR-078);
- ``listening``: one spoken turn, from voice activity to text (ADR-055);
- ``pronunciation``: what a speech model heard, word by word, against what was meant;
- ``recordings``: a sound that is there already: where in it somebody speaks, a stretch of it;
- ``word_sound``: the sound of a word or phrase, one media file for all of Omnia, found or made.

The ``__init__`` holds this docstring only: an import here would run on every import below it.
"""
