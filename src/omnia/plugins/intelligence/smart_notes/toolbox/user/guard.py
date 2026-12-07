"""What a user tool's source may import and call, and what it reaches for, read without running it.

:class:`ImportGuard` refuses a module outside the allowlist when the tool loads;
:func:`risky_operations` names what an allowed tool can do, for the review screen. Both read
the source with ``ast`` and execute nothing.
"""

from __future__ import annotations

import ast

from omnia.core.language.i18n import Text, tr
from omnia.plugins.intelligence.smart_notes.toolbox.user.naming import UserToolError


class ImportGuard:
    """Refuses a user-tool module that reaches outside an allowlist of imports.

    A **speed bump, not a sandbox** — and since the allowlist now includes ``os``,
    ``subprocess`` and the filesystem, it is worth being exact about what that means.

    A user tool is arbitrary Python that runs in Anki's own process. Anki add-ons already have
    unrestricted Python, and this dialog has always said so ("Everything here runs with the
    same access as the add-on itself"), so the guard was never the thing standing between a
    tool and the machine — the mandatory read-and-run review is. Keeping the list narrow while
    the surrounding reality was wide bought no safety and cost the feature its point: a
    transform that CONVERTS rather than rewrites cannot be written without touching a file, so
    the model produced tools that renamed a string and looked like they worked.

    What the guard still buys, and why it is kept:

    * **the source you read is the source that runs.** An import outside the list is refused at
      load, so a tool cannot quietly grow a capability between the review and the next run;
    * **the review can be informed.** :func:`risky_operations` reads the same module and names
      what it reaches for, so the dialog can show "this writes files and runs programs" above
      the code instead of leaving the reader to spot it.

    What it does NOT buy: containment. A tool that imports ``subprocess`` can do whatever the
    user running Anki can do. That is the user's decision, taken deliberately, and the reason
    nothing is saved until the code has been read and test-run.
    """

    #: Dotted prefixes a user tool may import. ``"urllib.parse"`` is listed in full: importing
    #: it does NOT make ``urllib.request`` available, so the narrower entry is the honest one.
    ALLOWED_MODULES: frozenset[str] = frozenset(
        {
            "__future__",
            "base64",
            "collections",
            "dataclasses",
            "datetime",
            "decimal",
            "difflib",
            "functools",
            "html",
            "itertools",
            "json",
            "math",
            "re",
            "string",
            "textwrap",
            "typing",
            "unicodedata",
            "urllib.parse",
            # --- Files, processes and the media a tool may need to touch --------------------
            # Opened deliberately (see the class docstring). A transform that CONVERTS rather
            # than rewrites — pull the audio out of a video, resize a picture — has to reach
            # the file the note refers to, and everything short of that produced tools that
            # renamed a string and pretended.
            "io",
            "os",
            "pathlib",
            "shutil",
            "subprocess",
            "tempfile",
            "wave",
            "hashlib",
            "mimetypes",
            "uuid",
            # The media folder's location and the audio runtime, so a tool does not have to
            # guess either.
            "omnia.core.intelligence.speech.audio",
            "omnia.core.system.native_runtimes.audio_codec",
            "pydantic",
            "omnia.core.components.config.base",
            "omnia.core.language.notes",
            "omnia.core.language.notes.text",
            "omnia.plugins.intelligence.smart_notes.config",
            # The whole ENGINE package: the Tool contract, the outcome types, the result
            # dataclass and the pure helpers a tool defaults its params from
            # (``rules.rule_source_fields``). Everything under it is pure logic by the repo's
            # coupling rule — no ``aqt``/``anki`` — which is exactly the line being drawn here.
            "omnia.plugins.intelligence.smart_notes.engine",
            # The tools themselves (``ai``, ``cloze``, ``cloze_audio``) and the user-tool
            # machinery: under the engine before ADR-078, so a tool could import them there.
            "omnia.plugins.intelligence.smart_notes.toolbox",
        }
    )

    #: Builtins that build and run code from a string. These stay REFUSED even now that the
    #: filesystem is allowed, and for a different reason: they defeat the one guarantee the
    #: guard still makes — that the source the user read is the source that runs. ``open`` is
    #: deliberately not here any more; a tool that converts a file has to open it, and the
    #: review is told so by :func:`risky_operations`.
    FLAGGED_CALLS: frozenset[str] = frozenset(
        {
            "__import__",
            "breakpoint",
            "compile",
            "eval",
            "exec",
            "globals",
            "input",
        }
    )

    def check(self, code: str) -> None:
        """Parse ``code`` and raise when it imports or calls something out of bounds.

        Args:
            code: The module source.

        Raises:
            UserToolError: On a syntax error (reported with its line), a disallowed import, or
                a flagged builtin call.
        """
        try:
            tree = ast.parse(code)
        except SyntaxError as exc:
            raise UserToolError(
                Text(
                    "the tool has a syntax error on line {line}: {error}",
                    "công cụ có lỗi cú pháp ở dòng {line}: {error}",
                ).format(line=exc.lineno, error=exc.msg)
            ) from exc
        for node in ast.walk(tree):
            self._check_node(node)

    def _check_node(self, node: ast.AST) -> None:
        """Raise when one AST node is a disallowed import or a flagged builtin call."""
        if isinstance(node, ast.Import):
            for alias in node.names:
                self._check_module(alias.name)
        elif isinstance(node, ast.ImportFrom):
            # A relative import (level > 0) has no package to resolve against here.
            if node.level:
                raise UserToolError(
                    Text(
                        "a user tool may not use a relative import",
                        "công cụ của người dùng không được dùng import tương đối",
                    )
                )
            self._check_module(node.module or "")
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in self.FLAGGED_CALLS
        ):
            raise UserToolError(
                Text(
                    "a user tool may not call {call}() — it transforms the note's fields and "
                    "nothing else",
                    "công cụ của người dùng không được gọi {call}() — nó chỉ biến đổi field "
                    "của note, không làm gì khác",
                ).format(call=node.func.id)
            )

    def _check_module(self, module: str) -> None:
        """Raise unless ``module`` is (or is inside) an allowed module."""
        parts = module.split(".")
        prefixes = {".".join(parts[: index + 1]) for index in range(len(parts))}
        if not prefixes & self.ALLOWED_MODULES:
            raise UserToolError(
                Text(
                    "a user tool may not import {module} — allowed: {allowed}",
                    "công cụ của người dùng không được import {module} — được phép: "
                    "{allowed}",
                ).format(
                    module=repr(module), allowed=", ".join(sorted(self.ALLOWED_MODULES))
                )
            )


#: What a tool reaching for one of these modules is actually able to do, in the reader's terms.
#: The point is not to scare — it is that "this tool writes files and runs programs" belongs
#: ABOVE the code, not buried on line 40 of it, now that the import guard permits both.
_RISK_BY_MODULE: dict[str, str] = {
    "subprocess": Text(
        "runs other programs on your computer",
        "chạy chương trình khác trên máy tính của bạn",
    ),
    # `os.system` and `os.popen` run programs, so this must say so — the model is told
    # "pathlib, subprocess and the rest are available", which makes os.system(f"ffmpeg …") a
    # likely generation, and a reviewer who has learned that "runs other programs" is how that
    # reads would otherwise conclude this tool does not.
    "os": Text(
        "reads and changes files and folders, and can run other programs",
        "đọc và sửa tệp, thư mục, và có thể chạy chương trình khác",
    ),
    "shutil": Text("copies, moves and deletes files", "sao chép, di chuyển và xóa tệp"),
    "pathlib": Text("reads and writes files", "đọc và ghi tệp"),
    "io": Text("reads and writes files", "đọc và ghi tệp"),
    "tempfile": Text("creates temporary files", "tạo tệp tạm"),
    "wave": Text("reads and writes audio files", "đọc và ghi tệp âm thanh"),
    "omnia.core.system.native_runtimes.audio_codec": Text(
        "decodes and re-encodes audio (runs the audio runtime)",
        "giải mã và mã hóa lại âm thanh (chạy runtime âm thanh)",
    ),
}


#: What a bare ``open()`` means, kept beside the module map because it is the SAME sentence.
#: ``open`` is a builtin — no import to walk — and it is precisely the call this guard stopped
#: refusing, on the grounds that the review would be told instead. A walk that looked only at
#: imports missed it, so a tool doing `open(dir + "/" + name, "wb")` with no imports at all
#: raised no banner, and an absent banner affirmatively says "this only reshapes text".
_OPEN_RISK = Text("reads and writes files", "đọc và ghi tệp")


def risky_operations(code: str) -> list[str]:
    """Return plain-language descriptions of what ``code`` reaches for, for the review screen.

    The import allowlist stopped being the safety boundary the moment it had to permit ``os``
    and ``subprocess`` (see :class:`ImportGuard`); the mandatory read-and-run review is. A
    review is only worth something if the reader knows what to look for, and "spot the
    subprocess import in forty lines of generated Python" is not a fair ask — especially when
    the Python was written by a model and is being read once.

    Deliberately import-based rather than clever: a tool that hides its intent defeats a
    heuristic anyway, and the case that matters here is the honest tool whose reach the reader
    simply did not notice.

    Known limit worth stating: a tool using ``ctx.audio`` — which the authoring prompt actively
    recommends — needs no import, so nothing is reported for it. That is the intended reading
    (the audio runtime is Omnia's own managed process, not the tool reaching out), but it does
    mean the ``audio_codec`` entry only fires on a direct import of the module.

    Args:
        code: The module source.

    Returns:
        Unique descriptions in a stable order, in the interface language; empty when the tool
        only transforms text.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []  # the guard reports this properly; nothing to describe
    found: list[str] = []

    def note(risk: str) -> None:
        if risk and risk not in found:
            found.append(risk)

    def note_module(name: str) -> None:
        """Match a dotted import against the map by longest prefix.

        Both directions matter: ``import os`` is the bare key, while
        ``from omnia.core.system.native_runtimes.audio_codec.transcoder import ...`` has to find
        the ``audio_codec`` entry. Keying only on the first segment would file every ``omnia.*`` import under
        ``omnia``; keying only on the full name misses the submodule.
        """
        parts = (name or "").split(".")
        for size in range(len(parts), 0, -1):
            risk = _RISK_BY_MODULE.get(".".join(parts[:size]))
            if risk:
                note(risk)
                return

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                note_module(alias.name)
        elif isinstance(node, ast.ImportFrom):
            note_module(node.module or "")
        # The builtin needs no import, so the import walk above cannot see it — and it is the
        # one call this guard stopped refusing.
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "open"
        ):
            note(_OPEN_RISK)
    return [tr(risk) for risk in found]
