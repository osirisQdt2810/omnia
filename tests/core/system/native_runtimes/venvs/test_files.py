"""Tests for a runtime's server log: rotation per start and the masked tail "Show log" reads."""

from __future__ import annotations

from pathlib import Path
from unittest import mock

from omnia.core.system.native_runtimes.venvs.files import MASK, RuntimeLog


def _log(tmp_path: Path, text: str | None = None) -> RuntimeLog:
    log = RuntimeLog(tmp_path / "logs" / "gateway.log")
    if text is not None:
        log.path.parent.mkdir(parents=True, exist_ok=True)
        log.path.write_text(text, encoding="utf-8")
    return log


class TestTail:
    def test_no_log_yet_reads_as_empty(self, tmp_path):
        assert _log(tmp_path).tail() == ""

    def test_only_the_last_lines_are_returned(self, tmp_path):
        log = _log(tmp_path, "".join(f"line {n}\n" for n in range(500)))

        tail = log.tail(3)

        assert tail == "line 497\nline 498\nline 499"

    def test_every_secret_is_masked(self, tmp_path):
        log = _log(
            tmp_path,
            "auth with sk-abc123 ok\nheader: Bearer sk-abc123\nother key xyz\n",
        )

        tail = log.tail(secrets=("sk-abc123", "xyz", ""))

        assert "sk-abc123" not in tail
        assert "xyz" not in tail
        assert tail.count(MASK) == 3

    def test_a_secret_containing_another_is_masked_whole(self, tmp_path):
        log = _log(tmp_path, "token=abcdef\n")

        assert log.tail(secrets=("abc", "abcdef")) == f"token={MASK}"

    def test_a_huge_log_is_read_from_its_end_only(self, tmp_path):
        log = _log(tmp_path, "x" * 200_000 + "\nthe last line\n")

        assert log.tail(5) == "the last line"

    def test_a_secret_cut_by_the_read_window_never_shows(self, tmp_path):
        # The window starts mid-line; that partial first line is dropped, so a partial key
        # in it cannot slip past the mask.
        secret = "sk-" + "s" * 40
        log = _log(tmp_path, secret + "y" * (64 * 1024 - 10) + "\nend\n")

        tail = log.tail(secrets=(secret,))

        assert tail == "end"

    def test_undecodable_bytes_do_not_break_the_tail(self, tmp_path):
        log = _log(tmp_path)
        log.path.parent.mkdir(parents=True)
        log.path.write_bytes(b"ok\n\xff\xfe broken\n")

        assert log.tail().startswith("ok\n")


class TestRotate:
    def test_the_previous_run_is_kept_as_dot_one(self, tmp_path):
        log = _log(tmp_path, "run 1\n")

        log.rotate()

        assert not log.path.exists()
        assert log.path.with_name("gateway.log.1").read_text() == "run 1\n"

    def test_only_one_previous_run_is_kept(self, tmp_path):
        log = _log(tmp_path, "run 1\n")
        log.rotate()
        log.path.write_text("run 2\n")

        log.rotate()

        assert log.path.with_name("gateway.log.1").read_text() == "run 2\n"
        assert not log.path.with_name("gateway.log.2").exists()

    def test_rotate_creates_the_folder(self, tmp_path):
        log = _log(tmp_path)

        log.rotate()

        assert log.path.parent.is_dir()

    def test_a_log_that_cannot_be_renamed_is_appended_to(self, tmp_path):
        """Windows refuses to rename a file an orphaned server still holds open."""
        log = _log(tmp_path, "held open\n")

        with mock.patch("os.replace", side_effect=PermissionError("in use")):
            log.rotate()

        assert log.path.read_text() == "held open\n"
