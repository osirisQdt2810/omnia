from __future__ import annotations

from omnia.plugins.samples.sample.movie_listening.add_film.lines import SubtitleText

SRT = """1
00:00:01,000 --> 00:00:02,500
Hello there.

2
00:00:03,000 --> 00:00:04,000
Two
rows.
"""


class TestSubRip:
    def test_reads_times_and_joins_nothing(self):
        lines = SubtitleText.parse(SRT)

        assert [(one.start, one.end, one.text) for one in lines] == [
            (1.0, 2.5, "Hello there."),
            (3.0, 4.0, "Two\nrows."),
        ]

    def test_reads_a_file_with_no_blank_lines(self):
        lines = SubtitleText.parse(SRT.replace("\n\n", "\n"))

        assert [one.text for one in lines] == ["Hello there.", "Two\nrows."]

    def test_windows_line_ends_are_line_ends(self):
        assert len(SubtitleText.parse(SRT.replace("\n", "\r\n"))) == 2

    def test_lines_come_in_time_order_and_empty_spans_go(self):
        rows = [(5.0, 6.0, "b"), (1.0, 2.0, "a"), (3.0, 3.0, "none")]

        assert [one.text for one in SubtitleText.of_rows(rows)] == ["a", "b"]


class TestWebVtt:
    def test_reads_minutes_only_times_and_skips_the_header(self):
        text = "WEBVTT\n\nNOTE x\n\n00:01.000 --> 00:02.000 align:start\nHi.\n"

        (only,) = SubtitleText.parse(text)

        assert (only.start, only.end, only.text) == (1.0, 2.0, "Hi.")


class TestDecode:
    def test_a_byte_order_mark_is_not_text(self):
        assert SubtitleText.decode("\ufeff1".encode()) == "1"

    def test_utf16_and_old_windows_files_read(self):
        assert SubtitleText.decode("Xin chào".encode("utf-16")) == "Xin chào"
        assert SubtitleText.decode("café".encode("cp1252")).startswith("caf")

    def test_a_file_that_is_no_subtitle_has_no_lines(self, tmp_path):
        path = tmp_path / "x.srt"
        path.write_bytes(bytes(range(256)))

        assert SubtitleText.read(path) == []
