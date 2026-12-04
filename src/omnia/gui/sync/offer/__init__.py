"""The picker: what the other machine has, and what to take from it.

* :mod:`.dialog` — :class:`~.dialog.OfferDialog`, the picker window, and the pull it starts;
* :mod:`.html` — the picker's markup, built from the pure deck tree; its page assets are in
  ``web/``.

Nothing is re-exported here: the dialog is a Qt window, and importing this package must not
build Qt for a caller that only wants the markup.
"""
