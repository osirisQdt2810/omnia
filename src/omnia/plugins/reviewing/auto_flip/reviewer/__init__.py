"""Auto Flip in the reviewer: the pending step's timer and countdown, the audio wait, the controls,
and the runtime it offers other plugins (ADR-019).

Modules:

- ``audio_wait``: Arming once a side's audio has finished: its sounds, and its template's HTML5
  media.
- ``controls``: Auto Flip's reviewer controls: the Ctrl+J toggle, the two-stage Enter, the deck
  gear menu.
- ``countdown``: Thin loader/formatter for the auto-flip reviewer countdown overlay JS.
- ``runtime``: What Auto Flip offers other plugins while it runs (:class:`AutoFlipRuntime`,
  ADR-019).
- ``timer``: The one step Auto Flip has pending — a flip or a grade — and its countdown ring.
"""
