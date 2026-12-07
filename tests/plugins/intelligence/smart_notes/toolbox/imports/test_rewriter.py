"""A user tool's legacy imports move to the new paths, and nothing else in it changes."""

from __future__ import annotations

import pytest

from omnia.plugins.intelligence.smart_notes.toolbox.imports.rewriter import (
    ImportRewriter,
)

PATHS = {
    "omnia.old.audio": "omnia.new.speech.audio",
    "omnia.old.audio.codec": "omnia.new.runtimes.codec",
    "omnia.old.notes": "omnia.new.intelligence.notes",
}
RENAMED = {
    ("omnia.old.audio", "Sidecar"): ("omnia.new.runtimes.codec", "CodecRuntime"),
    ("omnia.old.audio.codec", "Sidecar"): ("omnia.new.runtimes.codec", "CodecRuntime"),
}


@pytest.fixture()
def rewriter() -> ImportRewriter:
    return ImportRewriter(PATHS, RENAMED)


class TestImportStatements:
    def test_a_from_import_moves_its_module(self, rewriter):
        source = "from omnia.old.notes.text import strip_html\n\nx = strip_html('a')\n"

        result = rewriter.rewrite(source)

        assert result.text == (
            "from omnia.new.intelligence.notes.text import strip_html\n\n"
            "x = strip_html('a')\n"
        )
        assert result.moved == ("omnia.old.notes.text",)

    def test_the_longest_legacy_path_wins(self, rewriter):
        source = "from omnia.old.audio.codec import decode\n"

        assert rewriter.rewrite(source).text == (
            "from omnia.new.runtimes.codec import decode\n"
        )

    def test_a_renamed_name_keeps_its_old_local_name(self, rewriter):
        source = "from omnia.old.audio.codec import Sidecar\n\nSidecar()\n"

        assert rewriter.rewrite(source).text == (
            "from omnia.new.runtimes.codec import CodecRuntime as Sidecar\n\nSidecar()\n"
        )

    def test_a_statement_mixing_targets_is_split_at_its_indent(self, rewriter):
        source = (
            "def run():\n"
            "    from omnia.old.audio import Sidecar, WavClip as Clip  # used below\n"
            "    return Sidecar, Clip\n"
        )

        assert rewriter.rewrite(source).text == (
            "def run():\n"
            "    from omnia.new.runtimes.codec import CodecRuntime as Sidecar\n"
            "    from omnia.new.speech.audio import WavClip as Clip  # used below\n"
            "    return Sidecar, Clip\n"
        )

    def test_a_submodule_imported_by_name_moves_on_its_own(self, rewriter):
        source = "from omnia.old import notes\n"

        assert rewriter.rewrite(source).text == (
            "from omnia.new.intelligence import notes\n"
        )

    def test_a_renamed_name_moves_when_a_dotted_chain_spells_it(self, rewriter):
        source = "import omnia.old.audio\n\nomnia.old.audio.Sidecar()\n"

        assert rewriter.rewrite(source).text == (
            "import omnia.new.speech.audio\n\nomnia.new.runtimes.codec.CodecRuntime()\n"
        )

    def test_a_plain_import_and_its_dotted_uses_move_together(self, rewriter):
        source = (
            "import omnia.old.audio.wav\n" "clip = omnia.old.audio.wav.WavClip(b'')\n"
        )

        assert rewriter.rewrite(source).text == (
            "import omnia.new.speech.audio.wav\n"
            "clip = omnia.new.speech.audio.wav.WavClip(b'')\n"
        )

    def test_an_aliased_import_keeps_its_alias(self, rewriter):
        source = "import omnia.old.notes as notes\n"

        assert rewriter.rewrite(source).text == (
            "import omnia.new.intelligence.notes as notes\n"
        )

    def test_a_multi_line_statement_is_rewritten_whole(self, rewriter):
        source = "from omnia.old.notes.text import (\n    strip_html,\n    plain,\n)\n"

        assert rewriter.rewrite(source).text == (
            "from omnia.new.intelligence.notes.text import strip_html, plain\n"
        )

    def test_a_long_joined_line_re_wraps_parenthesised(self, rewriter):
        source = (
            "from omnia.old.notes.text import (\n"
            "    strip_html,\n"
            "    plain,\n"
            "    normalize_whitespace,\n"
            "    escape_html_entities,\n"
            ")\n"
        )

        assert rewriter.rewrite(source).text == (
            "from omnia.new.intelligence.notes.text import (\n"
            "    strip_html,\n"
            "    plain,\n"
            "    normalize_whitespace,\n"
            "    escape_html_entities,\n"
            ")\n"
        )

    def test_text_after_non_ascii_keeps_its_place(self, rewriter):
        source = "x = 'é'; from omnia.old.notes import text\n"

        assert rewriter.rewrite(source).text == (
            "x = 'é'; from omnia.new.intelligence.notes import text\n"
        )


class TestWhatIsLeftAlone:
    def test_a_tool_with_no_legacy_import_is_unchanged(self, rewriter):
        source = (
            "# omnia-user-tool: {}\nimport re\nfrom omnia.new.speech.audio import x\n"
        )

        result = rewriter.rewrite(source)

        assert result.text == source
        assert not result.changed

    def test_a_tool_that_does_not_parse_is_unchanged_and_says_why(self, rewriter):
        source = "from omnia.old.notes import (\n"

        result = rewriter.rewrite(source)

        assert result.text == source
        assert result.error.startswith("line ")

    def test_strings_and_comments_naming_an_old_path_stay(self, rewriter):
        source = "# omnia.old.notes moved\nNOTE = 'omnia.old.notes'\n"

        assert rewriter.rewrite(source).text == source


class TestIdempotence:
    def test_rewriting_twice_changes_nothing_more(self, rewriter):
        source = (
            "import omnia.old.audio\n"
            "from omnia.old.audio.codec import Sidecar\n"
            "from omnia.old import notes\n"
            "y = omnia.old.audio.wav\n"
        )
        once = rewriter.rewrite(source).text

        assert rewriter.rewrite(once).text == once
        assert not rewriter.rewrite(once).changed
