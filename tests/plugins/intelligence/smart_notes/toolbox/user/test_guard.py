"""Tests for the import guard and what the review screen is told a tool reaches for."""

from __future__ import annotations

import pytest

from omnia.plugins.intelligence.smart_notes.engine.tools import (
    ImportGuard,
    UserToolError,
    risky_operations,
)


class TestImportGuard:
    """The speed bump: it keeps the source the user reads honest about what it does."""

    def test_string_work_is_allowed(self):
        ImportGuard().check("import re\nimport json\n")

    def test_the_tools_seam_is_allowed(self):
        ImportGuard().check(
            "from omnia.plugins.intelligence.smart_notes.engine.tools import Tool, register_tool\n"
        )

    def test_the_filesystem_and_processes_are_allowed_now(self):
        """Opened deliberately (see ImportGuard's docstring).

        A transform that CONVERTS rather than rewrites — pull the audio out of a video, resize
        a picture — cannot be written without touching a file. Refusing these made the tool
        author produce code that renamed a string and looked like it worked, which is worse
        than either allowing it or refusing the request outright.

        The guard is a speed bump, not a sandbox; an Anki add-on already has unrestricted
        Python and this dialog always said so. What still holds the line is the mandatory
        read-and-run review, now told what the tool reaches for (see risky_operations).
        """
        for module in (
            "os",
            "subprocess",
            "pathlib",
            "shutil",
            "io",
            "tempfile",
            "wave",
        ):
            ImportGuard().check(f"import {module}\n")

    def test_a_network_module_is_not(self):
        with pytest.raises(UserToolError, match=r"urllib\.request"):
            ImportGuard().check("from urllib.request import urlopen\n")

    def test_a_module_outside_the_allowlist_lists_what_is_allowed(self):
        """ADR-078: no old-path policy of any kind — the same refusal every module gets."""
        with pytest.raises(UserToolError, match="allowed:"):
            ImportGuard().check("import omnia.core.audio\n")

    def test_urllib_parse_is_allowed_but_not_its_siblings(self):
        ImportGuard().check("from urllib.parse import quote\n")
        with pytest.raises(UserToolError):
            ImportGuard().check("import urllib.request\n")

    def test_a_relative_import_is_refused(self):
        with pytest.raises(UserToolError, match="relative import"):
            ImportGuard().check("from . import sibling\n")

    def test_opening_a_file_is_allowed_now(self):
        # A tool that converts a file has to open it. The reader is told, rather than the tool
        # being stopped — see test_the_filesystem_and_processes_are_allowed_now.
        ImportGuard().check("def run():\n    return open('clip.mp4', 'rb').read()\n")

    def test_building_code_from_a_string_is_still_refused(self):
        # These stay out for a DIFFERENT reason than the filesystem ever was: they defeat the
        # one guarantee the guard still makes — that the source the user read is the source
        # that runs. Widening the imports does not widen this.
        for call in ("eval", "exec", "compile", "__import__"):
            with pytest.raises(UserToolError):
                ImportGuard().check(f"x = {call}('1')\n")

    def test_dunder_import_is_flagged(self):
        with pytest.raises(UserToolError, match="__import__"):
            ImportGuard().check("m = __import__('os')\n")

    def test_a_syntax_error_names_its_line(self):
        with pytest.raises(UserToolError, match="line 2"):
            ImportGuard().check("x = 1\ndef (:\n")


class TestRiskyOperations:
    """What the review screen is told a tool reaches for.

    The import allowlist stopped being the safety boundary the moment it had to permit ``os``
    and ``subprocess``; the mandatory read-and-run review is. A review is only worth something
    if the reader knows what to look for, and "spot the subprocess import in forty lines of
    generated Python" is not a fair ask when the Python was written by a model and is read
    once.
    """

    def test_a_text_only_tool_reports_nothing(self):
        assert risky_operations("import re\nfrom typing import ClassVar\n") == []

    def test_files_and_processes_are_named_in_plain_language(self):
        found = risky_operations("from pathlib import Path\nimport subprocess\n")

        assert "reads and writes files" in found
        assert "runs other programs on your computer" in found

    def test_each_risk_is_named_once(self):
        found = risky_operations("import os\nimport shutil\nfrom pathlib import Path\n")

        assert len(found) == len(set(found))

    def test_a_bare_open_is_named_even_with_no_imports(self):
        """The one call this guard STOPPED refusing, and the walk could not see.

        `open` is a builtin, so an import walk misses it entirely. A tool doing
        `open(folder + "/" + name, "wb")` with no imports at all raised no banner — and since
        the banner appearing is the signal, its absence affirmatively told the reader "this
        only reshapes text" while the tool truncated a file on disk. Dropping `open` from
        FLAGGED_CALLS was justified by "the review is told instead", so this is that promise.
        """
        assert risky_operations("def r():\n    return open('c.mp4','rb').read()\n") == [
            "reads and writes files"
        ]
        assert risky_operations("def r():\n    open('o.mp3','wb').write(b'x')\n") == [
            "reads and writes files"
        ]

    def test_a_dotted_import_matches_by_longest_prefix(self):
        # Both directions: `import os.path` must find the `os` entry, and
        # `from ...audio_codec.transcoder import ...` must find the `audio_codec` entry rather
        # than filing every omnia import under a bare first segment.
        assert risky_operations("import os.path\n") == [
            "reads and changes files and folders, and can run other programs"
        ]
        assert (
            "audio"
            in risky_operations(
                "from omnia.core.system.native_runtimes.audio_codec.transcoder import AudioCodecRuntime\n"
            )[0]
        )
        # …and an omnia helper that touches nothing still reports nothing.
        assert (
            risky_operations(
                "from omnia.core.language.notes.text import strip_markup\n"
            )
            == []
        )

    def test_a_syntax_error_is_left_to_the_guard(self):
        # ImportGuard reports it properly, with the line; this must not raise on the way.
        assert risky_operations("def (") == []
