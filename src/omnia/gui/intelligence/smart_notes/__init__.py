"""Smart Notes' GUI: its page (in its pane, or as a window of its own), the custom-prompt
palette, and the per-note-type config page's assets.

Modules:

- ``page``: :class:`SmartNotesPage`, the per-note-type table drawn in its pane.
- ``dialog``: :class:`SmartNotesDialog`, the same page as a window of its own.
- ``prompt``: :class:`CustomPromptDialog`, the one-off custom-prompt palette.
- ``context``: :class:`SmartNotesContext`, what every controller shares.
- ``document``: the page, built from ``web/``.
- ``payload``: the page's payload and the field rows it carries.
- ``dependency_graph``: the dependency graph's payload.

``controllers`` holds the page's op handlers, grouped by responsibility.

Nothing is re-exported here: the page and the dialogs import ``aqt`` at load. Import each from
its module.
"""
