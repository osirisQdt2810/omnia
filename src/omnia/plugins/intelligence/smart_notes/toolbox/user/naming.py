"""What a user tool is called: the ``user:`` namespace, slugs, and the error this package raises.

A builtin tool is a bare slug (``"cloze"``); a user tool is ``user:<slug>``, so one can never
shadow the other. The slug is also the tool's file name, which is why it is kept to lowercase
letters, digits and inner dashes.
"""

from __future__ import annotations

import re

from omnia.core.language.i18n import Text, text_of
from omnia.plugins.intelligence.smart_notes.engine.tools.base import ToolError

#: The namespace every user-authored tool lives in. A builtin is a bare slug (``"cloze"``), so
#: a user tool can never shadow one however it is named or hand-edited.
USER_TOOL_PREFIX = "user:"


#: What a slug may be. Kept to lowercase/digits/dashes so it is also a safe FILE name — the
#: store resolves ``<slug>.py`` inside its directory, and this is what makes that resolution
#: incapable of escaping it (no dots, no separators, no ``..``).
SLUG_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,38}[a-z0-9])?$")


class UserToolError(ToolError):
    """A user tool could not be read, checked, compiled, or registered.

    A :class:`~omnia.plugins.intelligence.smart_notes.engine.tools.base.ToolError` (hence a
    :class:`~omnia.core.intelligence.providers.errors.ProviderError`), so the dialog prints its message
    verbatim the way it already prints a provider failure — these messages are written FOR the
    user ("this tool imports 'os', which user tools may not use").
    """


def user_tool_name(slug: str) -> str:
    """Return the registry name for ``slug`` (``"extract-ext"`` → ``"user:extract-ext"``)."""
    return f"{USER_TOOL_PREFIX}{slug}"


def is_user_tool(name: str) -> bool:
    """Return whether ``name`` is in the user namespace (rather than a builtin's bare slug)."""
    return name.startswith(USER_TOOL_PREFIX)


def slugify(text: str) -> str:
    """Turn a human name ("Extract extension") into a slug ("extract-extension").

    Best-effort and lossy on purpose: anything outside ``[a-z0-9]`` becomes a dash, runs
    collapse, and the result is trimmed to the 40 characters :func:`validate_slug` allows. The
    caller still validates — an all-punctuation name yields ``""``, which is rejected there
    with a message rather than silently turned into a file called ``-.py``.

    Args:
        text: The name the user typed.

    Returns:
        The slug, or ``""`` when ``text`` carries no usable characters.
    """
    lowered = re.sub(r"[^a-z0-9]+", "-", text.strip().lower())
    return lowered.strip("-")[:40].strip("-")


def validate_slug(slug: str) -> str:
    """Return ``slug`` unchanged, or raise when it is not a legal tool slug.

    Args:
        slug: The candidate slug.

    Returns:
        The validated slug.

    Raises:
        UserToolError: When it is empty or contains anything but ``a-z``, ``0-9`` and inner
            dashes — which is also what keeps it a safe file name.
    """
    if not SLUG_RE.match(slug or ""):
        raise UserToolError(
            Text(
                "{slug} is not a usable tool name — use lowercase letters, digits and dashes "
                "(1-40 characters)",
                "{slug} không dùng được làm tên công cụ — hãy dùng chữ thường, chữ số và "
                "dấu gạch ngang (1-40 ký tự)",
            ).format(slug=repr(slug))
        )
    return slug


def failure_reason(exc: Exception) -> str:
    """A one-line reason for a failure, still a pair (its message, else its type)."""
    return text_of(exc) or exc.__class__.__name__
