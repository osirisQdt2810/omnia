"""One feature's settings form: what the page draws for it, its live preview, and its undo.

- ``config_panel``: a plugin's declared fields and stored values turned into the panel's
  payload (and the values a save writes back).
- ``previews``: the features with a live preview, and the stylesheet and script that draw them.
- ``undo``: the settings page's undo stack.

Nothing is re-exported here: import each from its module (they import headless).
"""
