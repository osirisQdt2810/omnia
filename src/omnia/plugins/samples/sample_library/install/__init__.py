"""Installing a sample: the plan, the collection write, the tools, and the install record.

Headless-testable: the collection half runs against a fake repository.

Modules:

- ``coordinator``: The sample library as the dialog sees it: one object owning the catalog and
  every writer (:class:`SampleLibrary`).
- ``installer``: Installing a sample's note type and Smart Notes entry into the open collection,
  planned, then applied as ONE undo step.
- ``ledger``: What the library remembers, and what it hands to other features — both through
  config.
- ``note_type``: A note type as a sample carries it: fields in order, card templates, CSS, the
  sort field (pure).
- ``retired_fields``: The fields a later version renamed or removed, and which note's content
  moves where before they go (pure).
- ``smart_notes_entry``: Merging a sample's Smart Notes entry into ``omnia:smart_notes`` as raw
  JSON (pure).
- ``tools``: Copying a sample's user tools into ``user_files/tools/`` without clobbering the
  user's.

Docstring only: the catalog reads ``note_type`` and ``smart_notes_entry`` while ``coordinator``
reads the catalog, so this package imports none of its modules (each is imported by its path).
"""
