"""The picker: what the other machine has, and what to take from it.

* :mod:`.page` — :class:`~.page.OfferPage`, the picker, shown in the Sync pane in place of the
  pairing page, and the pull it starts;
* :mod:`.document` — the picker's markup, built from the pure deck tree; its page assets are in
  ``web/``.

Nothing is re-exported here: the page reaches Qt when it draws, and importing this package must
not do that for a caller that only wants the markup.
"""
