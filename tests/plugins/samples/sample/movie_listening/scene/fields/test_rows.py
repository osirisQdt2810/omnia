"""A field cut into rows and parts, whatever the editor made of it (pure)."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.movie_listening.scene.fields import FieldRows


class TestRows:
    @pytest.mark.parametrize(
        "field",
        [
            "a &amp; b<br>c",
            "<div>a &amp; b</div><div>c</div>",
            "a&nbsp;&amp;&nbsp;b<br><br>  <b>c</b> ",
        ],
    )
    def test_every_way_the_editor_breaks_a_line(self, field):
        assert FieldRows.read(field) == ["a & b", "c"]

    def test_what_is_written_reads_back(self):
        rows = ["<b> is text", "Tom & I"]

        assert FieldRows.read(FieldRows.write(rows)) == rows

    def test_a_part_keeps_to_one_line_and_has_no_bar(self):
        assert FieldRows.join(["a | b", "c\nd"]) == "a b | c d"
