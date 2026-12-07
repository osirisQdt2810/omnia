"""The manifest's version, the shapes its values must have, and the readers every part uses."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

#: Bumped when a manifest gains something an older Omnia could not simply ignore. A HIGHER one
#: is refused (the sample is left out) rather than half-understood.
MANIFEST_VERSION = 1


#: A sample id is a folder name and a key in the synced install record: lowercase letters,
#: digits and inner dashes keep it safe as both on every platform.
SAMPLE_ID_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")


_VERSION_RE = re.compile(r"^\d+(?:\.\d+){0,3}$")


#: A guide's language: a two-letter ISO 639-1 code (``en``, ``vi``).
LANGUAGE_RE = re.compile(r"^[a-z]{2}$")


#: A sample feature's id: snake_case, as a plugin id is, since it names a config section too.
FEATURE_ID_RE = re.compile(r"^[a-z][a-z0-9_]{0,62}$")


#: The language a guide is shown in when the reader's choice has no version of its own.
DEFAULT_LANGUAGE = "en"


class ManifestError(ValueError):
    """A sample folder is not a usable sample (the message names what is wrong)."""


def parse_version(text: str) -> tuple[int, ...]:
    """``"1.2.0"`` → ``(1, 2, 0)``, comparable; trailing zeros do not make a version newer.

    Raises:
        ManifestError: ``text`` is not dotted digits.
    """
    if not _VERSION_RE.match(text or ""):
        raise ManifestError(f"version {text!r} must look like 1.0.0")
    parts = [int(p) for p in text.split(".")]
    while len(parts) > 1 and parts[-1] == 0:
        parts.pop()
    return tuple(parts)


# --- helpers -----------------------------------------------------------------------------
def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ManifestError(f"cannot read {path.name}: {exc}") from exc
    except ValueError as exc:
        raise ManifestError(f"{path.name} is not valid JSON: {exc}") from exc


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ManifestError(f"cannot read {path.name}: {exc}") from exc


def inside(directory: Path, name: str) -> Path:
    """``directory / name``, refusing a name that leaves the sample folder."""
    path = (directory / name).resolve()
    if directory.resolve() not in path.parents:
        raise ManifestError(f"{name!r} is outside the sample folder")
    return path


def string_value(data: Mapping[str, Any], key: str, *, required: bool = True) -> str:
    value = data.get(key, "")
    if not isinstance(value, str) or (required and not value.strip()):
        raise ManifestError(f"{key!r} must be a non-empty string")
    return value


def name_list(data: Mapping[str, Any], key: str) -> tuple[str, ...]:
    value = data.get(key, [])
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise ManifestError(f"{key!r} must be a list of names")
    return tuple(value)
