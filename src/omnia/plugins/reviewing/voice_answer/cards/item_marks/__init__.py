"""What "Hide" hides, marked in the card templates by Omnia itself (ADR-142), and folded there.

Modules:

- ``item_blocks``: The marked fields folded on the back while it asks for an item
  (:class:`ItemBlocks`, pure).
- ``keeper``: Keeps the marks in the templates of the note types that list items
  (:class:`ItemMarkKeeper`).
- ``plan``: The back each of those templates should have (:class:`MarkPlan`, pure).
"""
