"""Auto Flip's Anki glue: the pending step's timer, the audio wait, and the reviewer controls.

- ``flip_timer``: :class:`FlipTimer`, the one pending flip or grade, its countdown ring, the
  Enter cancel and the hold.
- ``audio_wait``: :class:`AudioWait`, arming only once a side's sounds and its template's HTML5
  media have finished.
- ``controls``: :class:`FlipControls`, the Ctrl+J Tools action, the Enter-key wrap and the deck
  gear menu.
"""
