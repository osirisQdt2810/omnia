"""The Omnia settings page: the feature list with its toggles, and each feature's config panel.

``dialog`` is the Qt glue (a :class:`~omnia.gui.web_dialog.WebDialog` and its ``pycmd`` ops);
``html`` builds the page from ``web/settings.*``; ``categories`` styles and orders the
category tiles; ``config_panel`` turns a plugin's declared fields into the panel's payload, and
``config_form`` is the Qt twin of one field, for the dialogs that stay native.

Nothing is re-exported here: ``dialog`` imports ``aqt`` at load, and the page builder, the
categories and the payload builder must import headless. Import each from its module.
"""
