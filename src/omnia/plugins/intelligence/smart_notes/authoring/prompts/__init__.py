"""One prompt class per authoring task: the message sent, and the reply read back. Pure.

- ``field_inference``: :class:`AutoSmartPrompt`, a type + prompt + dependencies per field; and
  :func:`apply_auto_smart` / :func:`candidate_fields`, its suggestions applied to a config.
- ``improve``: :class:`ImprovePrompt`, rough prompts rewritten (one field, or many at once).
- ``dependency_kinds``: :class:`DependencyKindsPrompt`, each reference labelled hard or soft.
- ``pinned``: :class:`PinnedRewritePrompt`, the base of the two rewrites checked against a
  pinned dependency set;
- ``edge_change``: :class:`EdgeChangePrompt`, one edge change applied to a prompt.
- ``popover``: :class:`PopoverPrompt`, the in-popover improve.

A new authoring task is a new class here; :class:`~omnia.plugins.intelligence.smart_notes.authoring.author.PromptAuthor`
composes them with an LLM.
"""

from omnia.plugins.intelligence.smart_notes.authoring.prompts.dependency_kinds import (
    DependencyKindsPrompt,
)
from omnia.plugins.intelligence.smart_notes.authoring.prompts.edge_change import (
    EdgeChangePrompt,
)
from omnia.plugins.intelligence.smart_notes.authoring.prompts.field_inference import (
    AutoSmartPrompt,
    apply_auto_smart,
    candidate_fields,
    existing_deps,
)
from omnia.plugins.intelligence.smart_notes.authoring.prompts.improve import (
    ImprovePrompt,
)
from omnia.plugins.intelligence.smart_notes.authoring.prompts.pinned import (
    PinnedRewritePrompt,
)
from omnia.plugins.intelligence.smart_notes.authoring.prompts.popover import (
    PopoverPrompt,
)

__all__ = [
    "AutoSmartPrompt",
    "DependencyKindsPrompt",
    "EdgeChangePrompt",
    "ImprovePrompt",
    "PinnedRewritePrompt",
    "PopoverPrompt",
    "apply_auto_smart",
    "candidate_fields",
    "existing_deps",
]
