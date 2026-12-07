"""``sample.md``: one sample as one readable document, read strictly and written byte-exact.

The property that matters is the round trip: the exporter regenerates the document, so
``render(parse(text)) == text`` must hold to the byte (or every refresh is a noisy diff), and
``parse(render(doc)) == doc`` must hold for every body a template or tool can contain — HTML
with Markdown-looking lines, backtick fences, a missing or doubled final newline, an empty
body. The reader refuses rather than guesses, naming the line, because a line it skipped would
be lost on the next export.
"""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample_library.catalog.document import (
    DOCUMENT_FILE,
    FencedBlock,
    SampleDocument,
    SampleDocumentError,
)

_AWKWARD_BODIES = [
    "",
    "\n",
    "no final newline",
    "two final newlines\n\n",
    "\nleading newline",
    "# a heading inside\n## Tools\n### x",
    "```css\nlooks like a fence\n```",
    "a `code` span and ``two`` and ````four````",
    "````",
    "   \n\t\nwhitespace lines\n   ",
    "Tiếng Việt — “quotes” ≈ ≠ 🙂",
]


def _note_type(**overrides):
    note_type = {
        "name": "Vocab",
        "fields": ["Word", "Meaning"],
        "templates": [
            {"name": "Recognise", "front": "{{Word}}", "back": "{{Meaning}}\n"},
            {"name": "Recall", "front": "{{Meaning}}", "back": "{{Word}}"},
        ],
        "css": ".card { color: red; }\n",
        "sort_field": "Word",
    }
    note_type.update(overrides)
    return note_type


def _document(**overrides):
    values = {
        "manifest": {"manifest_version": 1, "id": "vocab", "title": "Vocab"},
        "note_type": _note_type(),
        "tools": {"say-it": "SAY = 1\n", "a-first": "A = 1\n"},
    }
    values.update(overrides)
    return SampleDocument(**values)


def _text(*lines: str) -> str:
    return "\n".join(lines) + "\n"


_MINIMAL = _text("# Vocab", "", "## Manifest", "", "```json manifest", "{}", "```")


class TestFence:
    @pytest.mark.parametrize(
        ("body", "fence"),
        [
            ("plain", "```"),
            ("one ` tick", "```"),
            ("two `` ticks", "```"),
            ("```css", "````"),
            ("a\n`````\nb", "``````"),
        ],
    )
    def test_the_fence_is_longer_than_any_run_in_the_body(self, body, fence):
        assert FencedBlock.fence_for(body) == fence

    def test_a_block_writes_its_body_line_for_line(self):
        assert FencedBlock("css", "a\n").render() == "```css\na\n\n```"
        assert FencedBlock("css", "").render() == "```css\n\n```"


class TestRoundTrip:
    def test_a_full_document_reads_back_as_written(self):
        document = _document()

        text = document.render()

        assert SampleDocument.parse(text) == document
        assert SampleDocument.parse(text).render() == text

    @pytest.mark.parametrize("body", _AWKWARD_BODIES)
    def test_every_body_survives_in_every_kind_of_block(self, body):
        templates = [{"name": "Card", "front": body, "back": body}]
        document = _document(
            manifest={"id": "vocab", "summary": body},
            note_type=_note_type(templates=templates, css=body),
            tools={"tool": body},
        )

        text = document.render()

        assert SampleDocument.parse(text) == document
        assert SampleDocument.parse(text).render() == text

    def test_the_sections_come_in_their_fixed_order(self):
        headings = [
            line for line in _document().render().split("\n") if line.startswith("#")
        ]

        assert headings == [
            "# Vocab",
            "## Manifest",
            "## Note type",
            "## Card templates",
            "### Recognise",
            "### Recall",
            "## Styling",
            "## Tools",
            "### a-first",  # tools are sorted
            "### say-it",
        ]

    def test_templates_and_css_are_written_as_themselves_not_as_json(self):
        text = _document().render()

        assert "```html front\n{{Word}}\n```" in text
        assert "```html back\n{{Meaning}}\n\n```" in text
        assert "```css\n.card { color: red; }\n\n```" in text
        assert '"templates"' not in text and '"css"' not in text

    def test_json_keeps_key_order_unknown_keys_and_real_unicode(self):
        manifest = {"zeta": 1, "id": "vocab", "title": "Từ vựng", "newer_key": [1]}
        note_type = _note_type(added_by_a_newer_omnia={"x": True})

        document = SampleDocument.parse(
            _document(manifest=manifest, note_type=note_type).render()
        )

        assert list(document.manifest) == ["zeta", "id", "title", "newer_key"]
        assert document.note_type["added_by_a_newer_omnia"] == {"x": True}
        assert "Từ vựng" in _document(manifest=manifest).render()

    def test_a_sample_without_a_note_type_or_tools(self):
        document = _document(note_type=None, tools={})

        text = document.render()

        assert text == _text(
            "# Vocab",
            "",
            "## Manifest",
            "",
            "```json manifest",
            "{",
            '  "manifest_version": 1,',
            '  "id": "vocab",',
            '  "title": "Vocab"',
            "}",
            "```",
        )
        assert SampleDocument.parse(text) == document

    def test_tools_without_a_note_type_still_read_back(self):
        document = _document(note_type=None)

        assert SampleDocument.parse(document.render()) == document

    def test_the_title_is_the_manifests_on_one_line(self):
        manifest = {"id": "vocab", "title": "Two\nlines  here"}

        assert _document(manifest=manifest).render().startswith("# Two lines here\n")
        assert _document(manifest={"id": "x"}).render().startswith("# Sample\n")

    def test_the_title_is_not_read_back(self):
        renamed = _document().render().replace("# Vocab", "# Anything", 1)

        assert SampleDocument.parse(renamed) == _document()


class TestManifestData:
    def test_tools_are_derived_from_the_tools_section(self):
        data = _document().manifest_data()

        assert sorted(data["tools"]) == ["a-first", "say-it"]
        assert "note_type" not in data
        assert data["id"] == "vocab"

    def test_a_sample_without_tools_lists_none(self):
        assert _document(tools={}).manifest_data()["tools"] == []


class TestParseErrors:
    """Each refusal names the line, so the catalog's log line says where to look."""

    @pytest.mark.parametrize(
        ("text", "message"),
        [
            ("", "expected '# <name>', found the end of the document"),
            ("Some prose\n", "line 1: only headings and fenced blocks"),
            (_text("# T", "## Tools"), "line 2: expected '## Manifest'"),
            (_text("# T", "## Manifest", "```json"), "line 3: expected a block"),
            (
                _text("# T", "## Manifest", "```json manifest", "{}"),
                "line 3: the 'json manifest' block is never closed",
            ),
            (
                _text("# T", "## Manifest", "````json manifest", "{}", "```"),
                "line 3: the 'json manifest' block is never closed",
            ),
            (
                _text("# T", "## Manifest", "```json manifest", "{", "nope", "```"),
                "line 5: the 'json manifest' block is not valid JSON",
            ),
            (
                _text("# T", "## Manifest", "```json manifest", "[]", "```"),
                "line 3: the 'json manifest' block must hold a JSON object",
            ),
            (
                _text("# T", "## Manifest", "```json manifest", '{"tools": []}', "```"),
                "line 3: the manifest must not hold ['tools']",
            ),
            (_MINIMAL + "\nA note.\n", "line 9: only headings and fenced blocks"),
            (_MINIMAL + "#### Deep\n", "line 8: only headings and fenced blocks"),
            (_MINIMAL + "## Card templates\n", "line 8: expected the end"),
            (
                _MINIMAL + _text("## Tools", "### a", "```python", "", "```", "### a"),
                "line 13: the tool 'a' appears twice",
            ),
            (
                _MINIMAL + _text("## Tools", "### a", "```html front", "", "```"),
                "line 10: expected a block opened with '```python'",
            ),
            (
                _MINIMAL + _text("## Note type", "```json note-type", '{"css": ""}'),
                "the 'json note-type' block is never closed",
            ),
            (
                _MINIMAL
                + _text("## Note type", "```json note-type", '{"css": ""}', "```"),
                "line 9: the note type block must not hold ['css']",
            ),
            (
                _MINIMAL + _text("## Note type", "```json note-type", "{}", "```"),
                "expected '## Card templates', found the end of the document",
            ),
            (
                _MINIMAL
                + _text(
                    "## Note type",
                    "```json note-type",
                    "{}",
                    "```",
                    "## Card templates",
                    "### Card",
                    "```html back",
                    "```",
                ),
                "line 14: expected a block opened with '```html front'",
            ),
        ],
    )
    def test_a_malformed_document_is_refused_with_its_line(self, text, message):
        with pytest.raises(SampleDocumentError) as raised:
            SampleDocument.parse(text)

        assert message in str(raised.value)

    def test_windows_line_ends_read_as_plain_newlines(self):
        text = _document().render()

        assert SampleDocument.parse(text.replace("\n", "\r\n")) == _document()


class TestRenderRefusals:
    """The writer refuses what it could not read back exactly."""

    @pytest.mark.parametrize(
        ("overrides", "message"),
        [
            ({"tools": {"t": "a\r\nb"}}, "carriage return"),
            ({"note_type": _note_type(css="a\rb")}, "carriage return"),
            ({"manifest": {"id": "x", "tools": []}}, "must not hold ['tools']"),
            ({"manifest": {"note_type": "n.json"}}, "must not hold ['note_type']"),
            ({"tools": {"Not A Slug": ""}}, "not a usable tool name"),
            ({"note_type": _note_type(css=None)}, "'css' string"),
            ({"note_type": {"name": "N", "css": ""}}, "'templates' list"),
        ],
    )
    def test_what_cannot_round_trip_is_refused(self, overrides, message):
        with pytest.raises(SampleDocumentError, match=message.replace("[", r"\[")):
            _document(**overrides).render()

    @pytest.mark.parametrize("name", ["", " Card", "Card ", "Two\nlines", "a\rb"])
    def test_a_template_name_a_heading_cannot_carry_is_refused(self, name):
        templates = [{"name": name, "front": "", "back": ""}]

        with pytest.raises(SampleDocumentError, match="cannot be a heading"):
            _document(note_type=_note_type(templates=templates)).render()

    @pytest.mark.parametrize(
        "template",
        [
            {"name": "Card", "front": "", "back": "", "ord": 0},
            {"name": "Card", "front": ""},
            {"name": "Card", "front": "", "back": 3},
        ],
    )
    def test_a_template_with_other_keys_is_refused(self, template):
        with pytest.raises(SampleDocumentError, match="exactly a 'name'"):
            _document(note_type=_note_type(templates=[template])).render()


class TestReadWrite:
    def test_write_reports_whether_it_changed_the_file(self, tmp_path):
        path = tmp_path / DOCUMENT_FILE

        assert _document().write(path) is True
        assert _document().write(path) is False
        assert _document(tools={}).write(path) is True

    def test_the_file_has_plain_newlines_on_every_platform(self, tmp_path):
        path = tmp_path / DOCUMENT_FILE
        _document().write(path)

        assert b"\r" not in path.read_bytes()
        assert path.read_bytes() == _document().render().encode("utf-8")

    def test_a_file_checked_out_with_windows_line_ends_reads_the_same(self, tmp_path):
        path = tmp_path / DOCUMENT_FILE
        path.write_bytes(_document().render().replace("\n", "\r\n").encode("utf-8"))

        assert SampleDocument.read(path) == _document()

    def test_an_unreadable_file_is_a_document_error(self, tmp_path):
        with pytest.raises(SampleDocumentError, match="cannot read"):
            SampleDocument.read(tmp_path / "absent.md")
        (tmp_path / "bad.md").write_bytes(b"\xff\xfe")
        with pytest.raises(SampleDocumentError, match="cannot read"):
            SampleDocument.read(tmp_path / "bad.md")
