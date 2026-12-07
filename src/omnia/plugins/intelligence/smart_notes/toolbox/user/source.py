"""One user tool as it lives on disk: its slug, its Python, and the prompt that wrote it.

The prompt travels in the file, as a one-line JSON header comment, so a tool is one
self-contained file the user can copy, read or delete.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from omnia.core.components.logs import get_logger
from omnia.plugins.intelligence.smart_notes.toolbox.user.naming import user_tool_name

logger = get_logger("smart_notes")


#: The one-line JSON header a saved tool carries, holding the authoring prompt so "Regenerate"
#: can re-run it. A comment (not a docstring) so it survives however the module body is edited,
#: and so reading it never means executing the file.
_HEADER_PREFIX = "# omnia-user-tool: "


def source_fingerprint(code: str) -> str:
    """Return a short stable digest of ``code`` (what :class:`ReviewGate` remembers)."""
    return hashlib.sha256(code.encode("utf-8", "replace")).hexdigest()


@dataclass(frozen=True)
class UserToolSource:
    """One user tool as it exists on disk: its slug, its Python, and the prompt that wrote it.

    The prompt travels IN the file (a one-line JSON header comment) rather than in config: a
    tool is a single self-contained artefact the user can copy, read, or delete with an editor,
    and nothing about it reaches the synced collection.
    """

    slug: str
    code: str
    prompt: str = ""

    @property
    def name(self) -> str:
        """The registry name this tool registers under (``user:<slug>``)."""
        return user_tool_name(self.slug)

    def render(self) -> str:
        """Return the file text: the metadata header, then the code (header-free).

        Re-rendering an already-saved tool must not stack headers, so any leading header line
        in :attr:`code` is dropped first.
        """
        header = _HEADER_PREFIX + json.dumps(
            {"prompt": self.prompt}, ensure_ascii=False
        )
        return f"{header}\n{_strip_header(self.code).lstrip()}"

    @classmethod
    def parse(cls, slug: str, text: str) -> UserToolSource:
        """Build a source object from a file's text, reading its header when it has one.

        A file with no (or a malformed) header is still a valid tool — it simply has no stored
        prompt, so "Regenerate from prompt" asks the user for one. Hand-written files are
        first-class here for exactly that reason.

        Args:
            slug: The tool's slug (from the file name).
            text: The file's full text.

        Returns:
            The parsed source.
        """
        return cls(
            slug=slug, code=_strip_header(text).lstrip(), prompt=_parse_header(text)
        )


def _strip_header(text: str) -> str:
    """Return ``text`` without its leading metadata header line, if it has one."""
    if text.startswith(_HEADER_PREFIX):
        _, _, rest = text.partition("\n")
        return rest
    return text


def _parse_header(text: str) -> str:
    """Return the authoring prompt stored in ``text``'s header ("" when absent/malformed)."""
    if not text.startswith(_HEADER_PREFIX):
        return ""
    line = text.split("\n", 1)[0][len(_HEADER_PREFIX) :]
    try:
        data = json.loads(line)
    except ValueError:
        # A hand-edited header is not a reason to refuse the tool — it only costs the prompt.
        logger.warning("smart_notes: ignoring an unreadable user-tool header")
        return ""
    return str(data.get("prompt", "")) if isinstance(data, dict) else ""
