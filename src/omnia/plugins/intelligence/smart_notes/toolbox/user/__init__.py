"""User-authored tools: real Python :class:`Tool` subclasses that live on THIS device only.

A user describes a transform once ("from the audio filename, take the extension"), an LLM
writes a complete ``Tool`` subclass, and from then on the tool runs deterministically from the
same picker as ``ai``/``cloze``/``cloze_audio`` — with **no LLM call at run time**, which is the
entire point: a transform that needs no model should never cost tokens.

Everything here is the machinery around that: the on-disk home (:class:`UserToolStore`), the
loader that imports each file so its ``@register_tool("user:<slug>")`` runs
(:class:`UserToolLoader`), the review gate the authoring dialog cannot save past
(:class:`ReviewGate`) and the harness the dialog's test box runs a candidate through
(:class:`UserToolTester`). Pure logic — no ``aqt``/``anki`` imports, so all of it unit-tests
headless.

* :mod:`.naming` — the ``user:`` namespace, slugs, and :class:`UserToolError`;
* :mod:`.source` — one tool as a file: its code and the prompt that wrote it;
* :mod:`.guard` — :class:`ImportGuard` and :func:`risky_operations`, read from the source;
* :mod:`.store` — :class:`UserToolStore`, ``user_files/tools/``;
* :mod:`.loader` — :class:`UserToolLoader`, which registers each file's tool;
* :mod:`.tester` — the Try-it harness: the form's inputs, :class:`UserToolTester` and
  :class:`ReviewGate`;
* :mod:`.media_sample` — the media a trial run uses, staged outside the collection.

:mod:`omnia.plugins.intelligence.smart_notes.engine.tools` re-exports what callers use from here.

Executing code the user did not type — the honest version
--------------------------------------------------------

**What a user tool can reach: everything this add-on can.** The file is compiled and executed
inside Anki's own interpreter, in-process, on the same thread the rest of generation runs on.
Nothing here is a sandbox and nothing here pretends to be one: a user tool could read the
collection, touch the filesystem, open a socket, or read the API keys in ``user_files``. It
runs at exactly the add-on's trust level, because that is the only level Python offers without
a real isolation boundary (a separate process with dropped privileges), which this feature does
not have.

**Why that is acceptable for THIS path.** The code only ever arrives one way, and every step of
that way is a control:

* The user wrote the description that produced it, so its purpose is theirs.
* The authoring dialog shows the **complete, unedited source** — not a summary, not a diff.
* Save is refused until the user has actually **run** the tool once and seen its output
  (:class:`ReviewGate`); "generate and save" is not a reachable state.
* The result is a plain ``.py`` file in ``user_files/tools/`` — on that machine, in a directory
  the user can open, read, edit and delete with any editor.
* ``user_files/`` is Anki's preserved-on-update convention and is **NOT synced by AnkiWeb**, so
  approving code on one computer cannot execute it on another. A field chain persists only the
  tool NAME, so a device lacking the file resolves the entry to ``unknown_tool`` and the chain
  falls through — the same graceful degradation an uninstalled builtin already gets.

**What would NOT be acceptable, and is deliberately absent.** Generating and saving without the
review + test gate. Importing a tool from a URL, a shared deck, or any other user's machine.
Putting the SOURCE in the synced collection blob (the design this replaced, and the reason it
was replaced: one approval would then execute on every device the collection reaches). Running
a user tool's code at any time other than the import that registers it and the pipeline turn it
was configured for.

**A user tool now runs concurrently with itself, and nothing can stop it misbehaving.** With
bounded concurrency, up to ``max_concurrent_generations`` invocations of the same tool run at
once, for different notes. The engine protects the tool's inputs (a frozen read-only field map,
a fresh instance per resolve) and can protect nothing about its side effects — and the allowlist
deliberately permits ``subprocess``, ``shutil``, ``tempfile`` and ``os``, so side effects are
exactly what these tools have. A tool written against the old sequential engine that names a
scratch file after the field rather than the note will race itself and put one note's audio in
another note's field, with no error anywhere. The contract is stated in :class:`Tool`'s
docstring and in the authoring system prompt (rule 8b); a user who hand-edits a tool file is
the one case nothing enforces it for, which is why it is stated here too. Someone hitting this
can set ``max_concurrent_generations`` to 1.

**The import allowlist is a speed bump, not a boundary.** :class:`ImportGuard` refuses a module
whose ``import`` statements reach outside a small allowlist, and flags a handful of builtin
calls (``open``, ``eval``, ``__import__``, …). That catches the realistic failure here — a
generated tool that reaches for ``os.path`` or ``urllib.request`` because the model ignored its
instructions — and it makes the source the user reads match what the tool actually does. It
stops nobody who is trying: ``__import__("os")`` spelled through ``getattr`` on a module the
allowlist permits defeats it in one line. Treat it as a lint, never as a security control.

Modules:

- ``guard``: What a user tool's source may import and call, and what it reaches for, read
  without running it.
- ``loader``: Loading the user's tool files so each one registers ``user:<slug>`` — one at a
  time, safely.
- ``naming``: What a user tool is called: the ``user:`` namespace, slugs, and the error this
  package raises.
- ``source``: One user tool as it lives on disk: its slug, its Python, and the prompt that wrote
  it.
- ``store``: ``user_files/tools/``: the on-disk home of every user-authored tool.
- ``tester``: the Try-it harness: :class:`UserToolTester` and :class:`ReviewGate`.
- ``media_sample``: the media a trial run uses, staged outside the collection.
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.toolbox.user.guard import (
    ImportGuard,
    risky_operations,
)
from omnia.plugins.intelligence.smart_notes.toolbox.user.loader import (
    UserToolLoad,
    UserToolLoader,
)
from omnia.plugins.intelligence.smart_notes.toolbox.user.media_sample import (
    MediaSampleStage,
    image_data_uri,
    media_family,
    media_reference,
)
from omnia.plugins.intelligence.smart_notes.toolbox.user.naming import (
    SLUG_RE,
    USER_TOOL_PREFIX,
    UserToolError,
    failure_reason,
    is_user_tool,
    slugify,
    user_tool_name,
    validate_slug,
)
from omnia.plugins.intelligence.smart_notes.toolbox.user.source import (
    UserToolSource,
    source_fingerprint,
)
from omnia.plugins.intelligence.smart_notes.toolbox.user.store import UserToolStore
from omnia.plugins.intelligence.smart_notes.toolbox.user.tester import (
    GENERATION_KINDS,
    SAMPLE_FIELD,
    ReviewGate,
    ToolInput,
    ToolTestResult,
    UserToolTester,
    declared_inputs,
)

__all__ = [
    "GENERATION_KINDS",
    "SAMPLE_FIELD",
    "SLUG_RE",
    "USER_TOOL_PREFIX",
    "ImportGuard",
    "MediaSampleStage",
    "ReviewGate",
    "ToolInput",
    "ToolTestResult",
    "UserToolError",
    "UserToolLoad",
    "UserToolLoader",
    "UserToolSource",
    "UserToolStore",
    "UserToolTester",
    "declared_inputs",
    "failure_reason",
    "image_data_uri",
    "is_user_tool",
    "media_family",
    "media_reference",
    "risky_operations",
    "slugify",
    "source_fingerprint",
    "user_tool_name",
    "validate_slug",
]
