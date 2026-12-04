"""The Sync panel: an Omnia-level dialog, not a plugin's.

It belongs to no feature plugin — the settings grid reaches it through an action tile rather
than a category — so it lives here beside the settings page rather than under ``plugins/``.

The panel itself is :mod:`.dialog` and :mod:`.html` (with ``web/sync.*``). The rest is split by
side of the pull:

* :mod:`.offer` — the picker: what the other machine has, and what to take from it;
* :mod:`.sharing` — the source machine's side: the sharing session, the inventory it serves and
  the package it packs;
* :mod:`.pull` — the target machine's side: one pull in flight, and adding what arrived.
"""
