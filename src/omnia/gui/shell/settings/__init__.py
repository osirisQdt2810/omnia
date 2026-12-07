"""The Omnia settings window: the feature list with its toggles, and each feature's config panel.

Modules:

- ``dialog``: the Qt glue (a :class:`~omnia.gui.shell.kit.web_dialog.WebDialog` and its ``pycmd``
  ops).
- ``document``: the page, built from ``web/page.*``.
- ``categories``: how the category tiles are styled and ordered.
- ``category_tabs``: a category's settings tabs (pure).

``page`` holds the page's parts, ``form`` one feature's settings form (the panel payload, the
live previews, undo, the pickers and the richer controls), and ``ops`` the dialog's op handlers
grouped by responsibility.

Nothing is re-exported here: ``dialog`` imports ``aqt`` at load, and the page builder, the
categories and the payload builder must import headless. Import each from its module.
"""
