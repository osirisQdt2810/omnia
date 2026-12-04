"""The source machine's side: being pulled from.

* :mod:`.session` — the one sharing session per profile, and its lifecycle;
* :mod:`.collect` — reading THIS collection into the inventory a peer is served;
* :mod:`.export` — packing what the target asked for.

Nothing is re-exported here: callers bind these modules as objects (``session.start``,
``collect.inventory_reader``) and import :mod:`.export` lazily, because it reaches Anki and the
profile hook restores a session before anything else is ready.
"""
