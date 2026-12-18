"""TOML read, atomic write and merge, shared by both backends (stateless, no cross-backend coupling).

TOML is read with the stdlib ``tomllib`` (Python 3.11+) and written with ``tomli_w``.
"""

from __future__ import annotations

import contextlib
import os
import shutil
import stat
import tempfile
import time
from pathlib import Path
from typing import Any

try:  # stdlib on the add-on's Python 3.13; tomli is the fallback for <3.11
    import tomllib  # noqa: TID251 - guarded below for Python 3.10
except ModuleNotFoundError:  # pragma: no cover
    import tomli as tomllib  # type: ignore[no-redef]


def read_toml(path: Path) -> dict[str, Any]:
    """Return the parsed contents of the TOML file at ``path`` (``{}`` if absent)."""
    if not path.exists():
        return {}
    with open(path, "rb") as handle:
        return tomllib.load(handle)


def write_toml(path: Path, data: dict[str, Any]) -> None:
    """Serialise ``data`` to the TOML file at ``path`` (creating parents as needed).

    All or nothing. Writing in place truncated the file first, so a crash, a full disk or a
    value tomli_w refuses left a torn providers.toml, and the next start raised
    ``TOMLDecodeError`` before any of the add-on loaded. The TOML is now serialised in memory,
    written to a temporary file beside ``path`` — ``os.replace`` is atomic only within one
    filesystem — flushed to disk, and moved over ``path``. The old file's permission bits are
    kept, so a file the user narrowed is not widened by a rewrite.
    """
    import tomli_w

    payload = tomli_w.dumps(data).encode("utf-8")
    # A link the user made keeps pointing where it did: the file it names is the one replaced.
    path = Path(path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp = tempfile.mkstemp(
        dir=path.parent, prefix=f".{path.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(handle, "wb") as file:
            file.write(payload)
            file.flush()
            os.fsync(file.fileno())
        if path.exists():
            shutil.copymode(path, temp)
        _replace(temp, path)
    except BaseException:
        # copymode may have made the temp read-only, which Windows will not unlink.
        with contextlib.suppress(OSError):
            os.chmod(temp, stat.S_IREAD | stat.S_IWRITE)
        with contextlib.suppress(OSError):
            os.unlink(temp)
        raise


#: ``os.replace`` needs delete access on Windows, and an antivirus scan or the search indexer
#: holding either file for a moment refuses it with PermissionError where an in-place write
#: would have gone through. Retried briefly there; one attempt elsewhere.
_REPLACE_ATTEMPTS = 5 if os.name == "nt" else 1


def _replace(source: str, target: Path) -> None:
    for attempt in range(_REPLACE_ATTEMPTS):
        try:
            os.replace(source, target)
            return
        except PermissionError:
            if attempt == _REPLACE_ATTEMPTS - 1:
                raise
            time.sleep(0.1 * (attempt + 1))


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Recursively merge ``override`` onto ``base`` (override wins; ``base`` untouched)."""
    result = dict(base)
    for key, value in override.items():
        existing = result.get(key)
        if isinstance(existing, dict) and isinstance(value, dict):
            result[key] = deep_merge(existing, value)
        else:
            result[key] = value
    return result
