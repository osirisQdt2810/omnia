"""The Omnia settings page: the feature list with its toggles, and each feature's config panel.

``dialog`` is the Qt glue (a :class:`~omnia.gui.shell.kit.web_dialog.WebDialog` and its ``pycmd`` ops);
``html`` builds the page from ``web/settings.*``; ``categories`` styles and orders the
category tiles; ``form`` is one feature's settings form (the panel payload, the live
previews, undo); ``page`` the page's parts, ``controls`` the form's richer controls,
``category_settings`` a category's settings tabs, and ``controllers`` the dialog's op handlers
grouped by responsibility.

Nothing is re-exported here: ``dialog`` imports ``aqt`` at load, and the page builder, the
categories and the payload builder must import headless. Import each from its module.
"""
