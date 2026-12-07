"""The target machine's side: one pull, and adding what arrived.

* :mod:`.job` — one pull, from the moment the button is pressed until it is over;
* :mod:`.apply` — adding a pulled package to THIS collection, with the settings that came with
  it.

Nothing is re-exported here: :mod:`.job` imports :mod:`.apply` lazily, on the Qt main thread
where it writes, and tests replace its functions there.
"""
