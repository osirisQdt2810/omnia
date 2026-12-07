"""A sample as ONE readable document: ``samples/<id>/sample.md``.

A sample used to be a manifest, a ``note_type.json`` holding every card template and the whole
stylesheet as escaped JSON strings, and a ``tools/`` folder. A reviewer reading a template
change read one very long line of ``\\n``-escaped HTML. The document gathers everything a person
reads and edits into one Markdown file, each part as itself::

    # <the manifest's title>

    ## Manifest

    ```json manifest
    { what the sample is: id, title, version, guides, roles, recommendations... }
    ```

    ## Note type                        (optional; with Card templates and Styling)

    ```json note-type
    { "name": ..., "fields": [...], "sort_field": ... }
    ```

    ## Card templates

    ### <card template name>           (one per template, in Anki's card order)

    ```html front
    ...
    ```

    ```html back
    ...
    ```

    ## Styling

    ```css
    ...
    ```

    ## Tools                            (optional)

    ### <tool slug>                     (sorted)

    ```python
    ...
    ```

Large DATA stays beside it as its own file: ``smart_notes.json`` (named by the manifest) and the
study guides.

The document is GENERATED (by the exporter) and read STRICTLY:

* Outside a fenced block a line is blank, a ``#``/``##``/``###`` heading or a fence opener.
  Prose is an error naming its line, never skipped: the next export rewrites the file, so a
  note someone typed between two blocks would vanish without a word.
* The sections come in the fixed order above. ``## Note type`` brings ``## Card templates``
  and ``## Styling`` with it; ``## Tools`` is optional.
* A fence opener is three or more backticks followed by exactly the info string the section
  expects; the body runs to the first line that is exactly the same backticks. The writer
  uses one backtick more than the longest run inside the body (at least three), so no body
  line can end the block early — here, or in a Markdown viewer.
* A body is written as it is, line for line: one ending in a newline shows a blank last line
  before its closing fence. That is what makes ``parse(render(doc)) == doc`` and
  ``render(parse(text)) == text`` hold to the byte, so re-exporting an unchanged note type
  leaves ``git diff`` empty.
* The writer refuses what it cannot write back faithfully: a carriage return in a body (an
  editor or a checkout would turn it into a newline), a template name a heading cannot carry,
  a template key beyond ``name``/``front``/``back``, a tool name that is not a tool slug, and a
  manifest holding a key a section carries (:attr:`SampleDocument.DERIVED_KEYS`).

The ``json`` blocks are the stdlib's ``json`` with key order kept, so a manifest key a newer
Omnia added (ADR-010) and the raw ``word_mastery`` block (ADR-027) pass through untouched.

Pure logic — no ``aqt``/``anki`` — so the format unit-tests headless.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, ClassVar, Optional

from omnia.plugins.samples.sample_library.install.smart_notes_entry import TOOL_SLUG_RE

DOCUMENT_FILE = "sample.md"

_HEADING_RE = re.compile(r"^(#{1,3}) (.*)$")
_FENCE_RE = re.compile(r"^(`{3,})(.*)$")
_BACKTICK_RUN_RE = re.compile(r"`+")

# The section headings (level 2), in the order they appear.
_MANIFEST = "Manifest"
_NOTE_TYPE = "Note type"
_TEMPLATES = "Card templates"
_STYLING = "Styling"
_TOOLS = "Tools"
# The info string of each section's fenced blocks.
_MANIFEST_INFO = "json manifest"
_NOTE_TYPE_INFO = "json note-type"
_FRONT_INFO = "html front"
_BACK_INFO = "html back"
_CSS_INFO = "css"
_TOOL_INFO = "python"
#: The keys of one card template: all of them, and nothing else (each is a heading or a block).
_TEMPLATE_KEYS = frozenset({"name", "front", "back"})
#: The note type keys its own sections carry; the ``json note-type`` block holds every other.
_SECTION_KEYS = ("templates", "css")
#: What the H1 says when the manifest has no usable title (the H1 is never read back).
_UNTITLED = "Sample"


class SampleDocumentError(ValueError):
    """A sample document cannot be read or written (the message names the line or the part)."""


@dataclass(frozen=True)
class FencedBlock:
    """One fenced block of the document.

    Attributes:
        info: The info string after the opening backticks (``json manifest``, ``css``…).
        body: The text between the fences, exactly; "" for an empty block.
        line: The 1-based line of the opening fence in the text it was read from; 0 for a
            block built to be written.
    """

    info: str
    body: str
    line: int = 0

    @staticmethod
    def fence_for(body: str) -> str:
        """The backticks that fence ``body``: one more than its longest run, at least three."""
        longest = max((len(run) for run in _BACKTICK_RUN_RE.findall(body)), default=0)
        return "`" * max(3, longest + 1)

    @classmethod
    def of_json(cls, info: str, data: Mapping[str, Any]) -> FencedBlock:
        """A block holding ``data`` as two-space indented JSON, keys in their order."""
        return cls(info, json.dumps(data, ensure_ascii=False, indent=2))

    def render(self) -> str:
        """The block's text, fences included (no trailing newline).

        Raises:
            SampleDocumentError: The body holds a carriage return.
        """
        if "\r" in self.body:
            raise SampleDocumentError(
                f"the {self.info!r} block holds a carriage return, which would not survive "
                "an editor or a checkout; use plain newlines"
            )
        fence = self.fence_for(self.body)
        return f"{fence}{self.info}\n{self.body}\n{fence}"

    def json_object(self) -> dict[str, Any]:
        """The body parsed as a JSON object (``Any``: JSON values of any type).

        Raises:
            SampleDocumentError: The body is not valid JSON, or not an object.
        """
        try:
            data = json.loads(self.body)
        except json.JSONDecodeError as exc:
            raise SampleDocumentError(
                f"line {self.line + exc.lineno}: the {self.info!r} block is not valid "
                f"JSON: {exc.msg}"
            ) from exc
        if not isinstance(data, dict):
            raise SampleDocumentError(
                f"line {self.line}: the {self.info!r} block must hold a JSON object"
            )
        return data


class _DocumentReader:
    """A cursor over a document's lines, reading its parts in order.

    Every line outside a fenced block passes through :meth:`_peek`, which is what refuses
    prose: a part is either consumed by :meth:`heading`/:meth:`block` or an error.
    """

    def __init__(self, text: str) -> None:
        lines = text.replace("\r\n", "\n").split("\n")
        if lines[-1] == "":
            lines.pop()  # the newline that ends the last line
        self._lines = lines
        self._index = 0

    def peek_heading(self, level: int) -> Optional[str]:
        """The next part's text when it is a heading of ``level`` (not consumed), else None."""
        line = self._peek()
        match = _HEADING_RE.match(line) if line is not None else None
        return match[2] if match and len(match[1]) == level else None

    def heading(self, level: int, title: Optional[str] = None) -> str:
        """Consume the next part, which must be a heading of ``level`` (reading ``title``).

        Returns:
            The heading's text.
        """
        found = self.peek_heading(level)
        if found is None or (title is not None and found != title):
            raise self.error(f"expected '{'#' * level} {title or '<name>'}'")
        self._index += 1
        return found

    def block(self, info: str) -> FencedBlock:
        """Consume the next part, which must be a fenced block opened with ``info``."""
        line = self._peek()
        match = _FENCE_RE.match(line) if line is not None else None
        if match is None or match[2] != info:
            raise self.error(f"expected a block opened with '```{info}'")
        opener = self._index
        try:
            closer = self._lines.index(match[1], opener + 1)
        except ValueError:
            raise self.error(f"the {info!r} block is never closed") from None
        self._index = closer + 1
        body = "\n".join(self._lines[opener + 1 : closer])
        return FencedBlock(info, body, line=opener + 1)

    def end(self) -> None:
        """Require that nothing but blank lines is left."""
        if self._peek() is not None:
            raise self.error(
                "expected the end of the document (the sections are Manifest, Note type, "
                "Card templates, Styling, Tools, in that order)"
            )

    def error(self, message: str) -> SampleDocumentError:
        """``message`` at the current line (or at the end of the document)."""
        if self._index < len(self._lines):
            return SampleDocumentError(
                f"line {self._index + 1}: {message}, found {self._lines[self._index]!r}"
            )
        return SampleDocumentError(f"{message}, found the end of the document")

    def _peek(self) -> Optional[str]:
        """The next non-blank line (not consumed); None at the end.

        Raises:
            SampleDocumentError: That line is prose — neither a heading nor a fence opener.
        """
        while self._index < len(self._lines) and not self._lines[self._index].strip():
            self._index += 1
        if self._index == len(self._lines):
            return None
        line = self._lines[self._index]
        if not (_HEADING_RE.match(line) or _FENCE_RE.match(line)):
            raise self.error(
                "only headings and fenced blocks may stand outside a block"
            )
        return line


@dataclass(frozen=True)
class SampleDocument:
    """What ``sample.md`` holds, as raw JSON-shaped data (``Any``: JSON values).

    Attributes:
        manifest: The ``json manifest`` block: what the sample is. Never holds
            :attr:`DERIVED_KEYS`.
        note_type: The note type in its full raw shape — the ``json note-type`` block plus
            ``templates`` (``[{"name", "front", "back"}]``, in card order) and ``css`` — or None
            for a sample with nothing to install.
        tools: ``{slug: source}`` of the user tools the sample ships.
    """

    #: Manifest keys the document's sections carry (``note_type`` its Note type sections,
    #: ``tools`` its Tools section), so the manifest block must not repeat them.
    DERIVED_KEYS: ClassVar[tuple[str, ...]] = ("note_type", "tools")

    manifest: dict[str, Any]
    note_type: Optional[dict[str, Any]] = None
    tools: dict[str, str] = field(default_factory=dict)

    @classmethod
    def parse(cls, text: str) -> SampleDocument:
        """Read a document's text.

        Raises:
            SampleDocumentError: The text is not a sample document (the message names the line).
        """
        reader = _DocumentReader(text)
        reader.heading(1)
        reader.heading(2, _MANIFEST)
        block = reader.block(_MANIFEST_INFO)
        manifest = block.json_object()
        derived = [key for key in cls.DERIVED_KEYS if key in manifest]
        if derived:
            raise SampleDocumentError(
                f"line {block.line}: the manifest must not hold {derived}; the document's "
                "own sections carry them"
            )
        note_type = (
            _read_note_type(reader) if reader.peek_heading(2) == _NOTE_TYPE else None
        )
        tools = _read_tools(reader) if reader.peek_heading(2) == _TOOLS else {}
        reader.end()
        return cls(manifest=manifest, note_type=note_type, tools=tools)

    @classmethod
    def read(cls, path: Path) -> SampleDocument:
        """Read the document at ``path``.

        Raises:
            SampleDocumentError: It cannot be read, or is not a sample document.
        """
        try:
            text = path.read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise SampleDocumentError(f"cannot read {path.name}: {exc}") from exc
        return cls.parse(text)

    def render(self) -> str:
        """The document's text, ending in a newline.

        Raises:
            SampleDocumentError: Something in it cannot be written back faithfully (see the
                module docstring).
        """
        derived = [key for key in self.DERIVED_KEYS if key in self.manifest]
        if derived:
            raise SampleDocumentError(
                f"the manifest must not hold {derived}; the document's own sections carry them"
            )
        parts = [
            f"# {self._title()}",
            f"## {_MANIFEST}",
            FencedBlock.of_json(_MANIFEST_INFO, self.manifest).render(),
        ]
        if self.note_type is not None:
            parts += _note_type_parts(self.note_type)
        if self.tools:
            parts.append(f"## {_TOOLS}")
            for slug in sorted(self.tools):
                if not TOOL_SLUG_RE.match(slug):
                    raise SampleDocumentError(f"{slug!r} is not a usable tool name")
                parts += [
                    f"### {slug}",
                    FencedBlock(_TOOL_INFO, self.tools[slug]).render(),
                ]
        return "\n\n".join(parts) + "\n"

    def write(self, path: Path) -> bool:
        """Write the document to ``path``, with ``\\n`` line ends on every platform.

        Returns:
            False when ``path`` already held exactly this text (nothing is written).

        Raises:
            SampleDocumentError: See :meth:`render`; nothing is written then.
        """
        data = self.render().encode("utf-8")
        if path.is_file() and path.read_bytes() == data:
            return False
        path.write_bytes(data)
        return True

    def manifest_data(self) -> dict[str, Any]:
        """The manifest as the catalog validates it: the block plus ``tools``.

        ``tools`` lists the Tools section's slugs. ``note_type`` is not added: whether the
        sample installs a note type is whether :attr:`note_type` is set.
        """
        return {**self.manifest, "tools": list(self.tools)}

    def _title(self) -> str:
        """The H1: the manifest's title on one line (never read back)."""
        title = self.manifest.get("title")
        label = " ".join(title.split()) if isinstance(title, str) else ""
        return label or _UNTITLED


def _read_note_type(reader: _DocumentReader) -> dict[str, Any]:
    """The Note type, Card templates and Styling sections, as one raw note type."""
    reader.heading(2, _NOTE_TYPE)
    block = reader.block(_NOTE_TYPE_INFO)
    shape = block.json_object()
    carried = [key for key in _SECTION_KEYS if key in shape]
    if carried:
        raise SampleDocumentError(
            f"line {block.line}: the note type block must not hold {carried}; the "
            "Card templates and Styling sections carry them"
        )
    reader.heading(2, _TEMPLATES)
    templates = []
    while reader.peek_heading(3) is not None:
        name = reader.heading(3)
        front = reader.block(_FRONT_INFO).body
        back = reader.block(_BACK_INFO).body
        templates.append({"name": name, "front": front, "back": back})
    reader.heading(2, _STYLING)
    return {**shape, "templates": templates, "css": reader.block(_CSS_INFO).body}


def _read_tools(reader: _DocumentReader) -> dict[str, str]:
    """The Tools section: ``{slug: source}``."""
    reader.heading(2, _TOOLS)
    tools: dict[str, str] = {}
    while (slug := reader.peek_heading(3)) is not None:
        if slug in tools:
            raise reader.error(f"the tool {slug!r} appears twice")
        reader.heading(3)
        tools[slug] = reader.block(_TOOL_INFO).body
    return tools


def _note_type_parts(note_type: Mapping[str, Any]) -> list[str]:
    """The Note type, Card templates and Styling sections of ``note_type``."""
    templates = note_type.get("templates")
    css = note_type.get("css")
    if not isinstance(templates, list) or not isinstance(css, str):
        raise SampleDocumentError(
            "the note type needs a 'templates' list and a 'css' string"
        )
    shape = {k: v for k, v in note_type.items() if k not in _SECTION_KEYS}
    parts = [
        f"## {_NOTE_TYPE}",
        FencedBlock.of_json(_NOTE_TYPE_INFO, shape).render(),
        f"## {_TEMPLATES}",
    ]
    for template in templates:
        name, front, back = _template_parts(template)
        parts += [
            f"### {name}",
            FencedBlock(_FRONT_INFO, front).render(),
            FencedBlock(_BACK_INFO, back).render(),
        ]
    parts += [f"## {_STYLING}", FencedBlock(_CSS_INFO, css).render()]
    return parts


def _template_parts(template: Any) -> tuple[str, str, str]:
    """``(name, front, back)`` of one template, refusing what a heading cannot carry."""
    if not isinstance(template, Mapping):
        raise SampleDocumentError(f"a card template must be an object: {template!r}")
    if set(template) != _TEMPLATE_KEYS or not all(
        isinstance(template[key], str) for key in _TEMPLATE_KEYS
    ):
        raise SampleDocumentError(
            "a card template must hold exactly a 'name', a 'front' and a 'back' string, "
            f"not {sorted(template)}"
        )
    name = template["name"]
    if not name.strip() or name != name.strip() or "\n" in name or "\r" in name:
        raise SampleDocumentError(
            f"the card template name {name!r} cannot be a heading (blank, padded or "
            "on several lines)"
        )
    return name, template["front"], template["back"]
