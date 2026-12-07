"""The Sync pane: an Omnia-level page, not a plugin's.

It belongs to no feature plugin — the settings window opens it from the Sync button on Omnia's
own row of its sidebar, and draws it in a pane (``gui/shell/kit/embedded``) — so it lives here beside the
settings page rather than under ``plugins/``.

The pairing page itself is :mod:`.page` and :mod:`.document` (with ``web/page.*``). The rest is
split by side of the pull:

* :mod:`.offer` — the picker: what the other machine has, and what to take from it;
* :mod:`.sharing` — the source machine's side: the sharing session, the inventory it serves and
  the package it packs;
* :mod:`.pull` — the target machine's side: one pull in flight, and adding what arrived.
"""
