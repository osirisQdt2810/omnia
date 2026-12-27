"""``scripts.dev.sample_blocks``: the blocks samples share, written once and copied."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts.dev.sample_blocks import SampleBlocks

_SVG = "<svg xmlns='http://www.w3.org/2000/svg'>\n  <path fill='#fff'\n    width='50%'/>\n</svg>\n"


@pytest.fixture
def samples(tmp_path: Path) -> Path:
    """A folder of two samples carrying blocks, and the shared sources."""
    shared = tmp_path / "shared" / "lesson"
    for source in SampleBlocks.SOURCES.values():
        file = tmp_path / "shared" / source
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(f"new {source}\n", encoding="utf-8")
    for folder, *_ in SampleBlocks.PICTURES.values():
        (tmp_path / "shared" / folder).mkdir(parents=True, exist_ok=True)
    for folder, fonts, _says in SampleBlocks.FONTS.values():
        (tmp_path / "shared" / folder).mkdir(parents=True, exist_ok=True)
        for _family, _weight, name in fonts:
            (tmp_path / "shared" / folder / name).write_bytes(b"wOF2")
    (shared / "scenes" / "city.svg").write_text(_SVG, encoding="utf-8")
    (shared / "places" / "desk.svg").write_text(_SVG, encoding="utf-8")
    for name, body in {
        "one": "before\n/* lesson-core:begin */\nold\n/* lesson-core:end */\nafter\n",
        "two": "/* lesson-scenes:begin */\n/* lesson-scenes:end */\n",
    }.items():
        (tmp_path / name).mkdir()
        (tmp_path / name / "sample.md").write_text(body, encoding="utf-8")
    return tmp_path


class TestSampleBlocks:
    def test_it_says_which_copies_are_out_of_date_then_writes_them(self, samples):
        blocks = SampleBlocks(samples)

        assert blocks.stale() == ["one: lesson-core", "two: lesson-scenes"]
        assert [path.parent.name for path in blocks.write()] == ["one", "two"]
        assert blocks.stale() == [] and blocks.write() == []

    def test_only_what_is_between_the_markers_changes(self, samples):
        SampleBlocks(samples).write()

        assert (samples / "one" / "sample.md").read_text(encoding="utf-8") == (
            "before\n/* lesson-core:begin */\nnew lesson/lesson.js\n"
            "/* lesson-core:end */\nafter\n"
        )

    def test_a_scene_becomes_a_rule_for_its_topic(self, samples):
        rule = SampleBlocks(samples).blocks()["lesson-scenes"].splitlines()[-1]

        assert rule.startswith(
            '[data-topic~="city" i] .lc-scene { background-image: url("'
        )
        assert "%3Csvg xmlns='http://www.w3.org/2000/svg'%3E%3Cpath" in rule
        assert "fill='%23fff' width='50%25'" in rule and rule.count('"') == 4

    def test_a_place_becomes_a_rule_of_its_own(self, samples):
        rule = SampleBlocks(samples).blocks()["lesson-places"].splitlines()[-1]

        assert rule.startswith(
            '.lc-at-desk { background-image: url("data:image/svg+xml,'
        )

    def test_a_font_is_drawn_in_with_its_licence(self, samples):
        says, *rules = SampleBlocks(samples).blocks()["notebook-fonts"].split("*/\n")

        assert "SIL Open Font License" in says
        assert 'src: url(data:font/woff2;base64,d09GMg==) format("woff2")' in rules[0]

    def test_a_copy_with_no_end_marker_is_an_error_not_up_to_date(self, samples):
        document = samples / "one" / "sample.md"
        document.write_text("/* lesson-core:begin */\nold\n", encoding="utf-8")

        with pytest.raises(ValueError, match="lesson-core:end"):
            SampleBlocks(samples).stale()
