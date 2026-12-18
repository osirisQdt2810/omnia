"""Prompt placeholder interpolation for smart-notes field rules.

Pure logic — no Anki imports. A field's prompt template references the note's other fields as
``{{FieldName}}`` placeholders; this module extracts those references and substitutes their
values, while deliberately leaving Anki cloze deletions (``{{c1::...}}``) untouched.
"""

from __future__ import annotations

import re
from collections.abc import Mapping

from omnia.core.intelligence.providers.llm.provider import PromptParts
from omnia.core.language.i18n import Text
from omnia.plugins.intelligence.smart_notes.generation.records.gen_status import (
    is_status_field,
)
from omnia.plugins.intelligence.smart_notes.generation.records.provenance import unstamp

# {{FieldName}} placeholders, but NOT Anki cloze deletions ({{c1::...}}).
_FIELD_RE = re.compile(r"\{\{(?!c\d+::)([^{}]+?)\}\}")


# A whole cloze deletion ({{c1::...}}) — NOT a field ref, mirroring _FIELD_RE's lookahead.
_CLOZE_MARKER_RE = re.compile(r"\{\{c\d+::.*?\}\}", re.DOTALL)

# A placeholder with nothing but whitespace between its braces ({{}} / {{ }}).
_EMPTY_RE = re.compile(r"\{\{\s*\}\}")

# Any brace-free placeholder, empty ones included — what is left after these go is malformed.
_PLACEHOLDER_RE = re.compile(r"\{\{[^{}]*\}\}")


def extract_field_refs(prompt: str) -> list[str]:
    """Return the field names referenced as ``{{Field}}`` in ``prompt``."""
    return [match.group(1).strip() for match in _FIELD_RE.finditer(prompt)]


def rename_field_refs(prompt: str, renames: Mapping[str, str]) -> str:
    """Rewrite ``{{Old}}`` placeholders to ``{{New}}`` per ``renames``, leaving the rest alone.

    Lives beside :func:`extract_field_refs` so both read the SAME placeholder definition: a
    rename that used its own regex would eventually disagree about what counts as a reference
    and silently rewrite an Anki cloze deletion (``{{c1::…}}``) or miss a spaced ``{{ Field }}``.

    A prompt is one of the places a field name is written down — the others being the rule's
    own name, ``base_field``, ``depends_on``, ``node_positions`` and a tool's params. Renaming
    a field without rewriting its prompts leaves references pointing at a field that no longer
    exists, which reads as "generation quietly stopped using my sentence".

    Args:
        prompt: The prompt template.
        renames: ``{old field name: new field name}``. Names not present are left as they are.

    Returns:
        The prompt with its field references rewritten (whitespace inside the braces is
        normalised away for a ref that IS renamed, and preserved for one that is not).
    """
    if not prompt or not renames:
        return prompt

    def _swap(match: re.Match[str]) -> str:
        name = match.group(1).strip()
        new = renames.get(name)
        return match.group(0) if new is None else "{{" + new + "}}"

    return _FIELD_RE.sub(_swap, prompt)


#: The one sentence for an opener with no closer.
_UNCLOSED = Text(
    "Unclosed '{{' — every '{{' needs a matching '}}'.",
    "'{{' chưa đóng — mỗi '{{' cần một '}}' đi cùng.",
)


def validate_brace_syntax(prompt: str) -> list[str]:
    """Return human-readable errors for malformed ``{{Field}}`` placeholders in ``prompt``.

    Decided from the placeholders, not by counting braces. Every cloze deletion
    (``{{c1::...}}`` — not a field ref, mirroring :data:`_FIELD_RE`'s lookahead) and every
    brace-free ``{{...}}`` is taken out; what remains reports:

    * an empty placeholder (``{{}}`` / ``{{ }}`` — braces with no field name);
    * an unclosed ``{{`` (one left over: ``{{Word``, ``{{Word}``, the first of ``{{Wo{{rd}}``).

    A stray ``}}`` is NOT an error: a prompt may show the model literal JSON, whose nested
    objects end in ``}}`` (``...]}}``), and rendering leaves those braces alone. The editor's
    page script (``promptRefIssues`` in ``gui/intelligence/smart_notes/web/04-modal.js``) applies the same
    rule, so the two never disagree about whether a prompt can be saved.

    Args:
        prompt: The prompt template to validate.

    Returns:
        A list of error messages (empty when the placeholders are well-formed).
    """
    errors: list[str] = []
    rest = _CLOZE_MARKER_RE.sub("", prompt)
    if _EMPTY_RE.search(rest):
        errors.append(
            Text(
                "Empty placeholder '{{}}' — name the field inside the braces.",
                "Chỗ trống '{{}}' rỗng — hãy ghi tên field vào trong dấu ngoặc.",
            )
        )
    if "{{" in _PLACEHOLDER_RE.sub("", rest):
        errors.append(_UNCLOSED)
    return errors


def interpolate(prompt: str, fields: dict[str, str]) -> str:
    """Substitute ``{{Field}}`` placeholders in ``prompt`` with values from ``fields``.

    Each substituted value is unstamped on the way in. A field Omnia generated carries a
    provenance mark (``<!--omnia:9f2b1c-->``), and the callers read note fields RAW — they have
    to, because the skip logic asks whose work a field is and needs the mark to answer. So the
    mark is stripped here instead, at the one boundary where a stored value becomes something a
    model reads. Stamping at the write keeps the comment out of a chained tool's prompt within a
    single run, but says nothing about the NEXT run, which loads the stamped value from the note.

    A ``{{Omnia (gen status)}}`` reference reads as empty: that field is Omnia's record of how
    the last run went, and feeding it to a model would make the content depend on the bookkeeping.
    """
    return _FIELD_RE.sub(lambda m: _value(m.group(1).strip(), fields), prompt)


def _value(name: str, fields: dict[str, str]) -> str:
    """The value a ``{{name}}`` placeholder becomes (see :func:`interpolate`)."""
    if is_status_field(name):
        return ""
    return unstamp(str(fields.get(name, "")))


def split_prompt(prompt: str, fields: dict[str, str]) -> PromptParts:
    """Interpolate ``prompt``, split at its FIRST ``{{ref}}``: literal head, then the rest.

    Lossless — ``prefix + suffix`` is byte-for-byte what :func:`interpolate` returns — so this
    cannot change a single generation's output. All it does is stop the template's leading
    instructions from being buried behind a substituted value, which is the whole of what a
    provider prefix cache needs: every note of a note type then sends the same head.

    Deliberately conservative. Restructuring the prompt into "instructions with the refs left
    uninterpolated" plus a values block would maximise the cacheable prefix, but it changes the
    string the model sees, and therefore the output, for every existing user on every field. A
    template that LEADS with ``{{Word}}`` gets an empty prefix and no benefit; that is the
    accepted cost of never touching what the model reads.

    Args:
        prompt: The prompt template.
        fields: The note's field values.

    Returns:
        The interpolated prompt, split into its cacheable head and the rest.
    """
    match = _FIELD_RE.search(prompt)
    if match is None:
        # No refs at all: the whole prompt is literal, so all of it is cacheable and there is
        # nothing to interpolate.
        return PromptParts(prompt, "")
    head = prompt[: match.start()]
    return PromptParts(head, interpolate(prompt[match.start() :], fields))
