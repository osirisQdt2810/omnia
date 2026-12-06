"""Tests for ``GuideShotsCli``: the parts that run without an Anki.

Shooting itself needs Anki's interpreter and is checked by running the command (the PR shows
its output); what is pinned here is what decides whether to shoot, what is printed, and what
``--publish`` copies.
"""

from __future__ import annotations

import json

from scripts.dev.guide_shots.cli import GuideShotsCli
from scripts.dev.guide_shots.job import RunReport, ShotResult
from scripts.dev.guide_shots.shot_list import ShotListLoader

_LIST = {
    "guide": "auto-flip",
    "shots": [{"id": "01-pane", "surface": "settings", "pane": "auto_flip"}],
}


def _cli(tmp_path, data=None):
    lists = tmp_path / "lists"
    lists.mkdir()
    (lists / "auto-flip.json").write_text(json.dumps(data or _LIST), encoding="utf-8")
    return GuideShotsCli(repo_root=tmp_path, loader=ShotListLoader(lists))


class TestCheck:
    def test_valid_lists_pass_without_an_anki(self, tmp_path, capsys):
        assert _cli(tmp_path).main(["--check"]) == 0
        assert "1 list(s), 1 shot(s): OK" in capsys.readouterr().out

    def test_lists_may_come_from_another_folder(self, tmp_path, capsys):
        other = tmp_path / "other"
        other.mkdir()
        two = {**_LIST, "shots": [*_LIST["shots"], {**_LIST["shots"][0], "id": "02-a"}]}
        (other / "auto-flip.json").write_text(json.dumps(two), encoding="utf-8")

        assert _cli(tmp_path).main(["--check", "--lists", str(other)]) == 0
        assert "1 list(s), 2 shot(s): OK" in capsys.readouterr().out

    def test_a_broken_list_fails_with_its_reason(self, tmp_path, capsys):
        broken = {**_LIST, "shots": [{"id": "01-pane", "surface": "settings"}]}

        assert _cli(tmp_path, broken).main(["--check"]) == 1
        assert "names its pane" in capsys.readouterr().out

    def test_an_unknown_guide_fails(self, tmp_path, capsys):
        assert _cli(tmp_path).main(["--check", "--guides", "voice-answer"]) == 1
        assert "no shot list" in capsys.readouterr().out


class TestWithoutAnki:
    def test_a_missing_interpreter_stops_before_anything_is_made(
        self, tmp_path, capsys
    ):
        code = _cli(tmp_path).main(["--anki-python", str(tmp_path / "nope")])

        assert code == 1
        assert "--anki-python" in capsys.readouterr().out
        assert not (tmp_path / "build").exists()


class TestTheReport:
    def test_each_picture_is_one_line_and_failures_say_why(self, capsys):
        GuideShotsCli.print_report(
            RunReport(
                results=[
                    ShotResult("g", "docs/a.png", 12_300, 960, 700),
                    ShotResult("g", "docs/b.png", error="TimeoutError()"),
                ]
            )
        )
        out = capsys.readouterr().out

        assert "ok      12.3 KB   960x700  docs/a.png" in out
        assert "FAIL" in out and "TimeoutError()" in out
        assert "2 picture(s), 1 failed, 0.01 MB" in out

    def test_a_fatal_stop_is_printed(self, capsys):
        GuideShotsCli.print_report(RunReport(fatal="Traceback: boom"))

        assert "the run stopped:\nTraceback: boom" in capsys.readouterr().out


class TestPublish:
    def test_only_passing_pictures_are_copied_to_their_paths(self, tmp_path):
        out = tmp_path / "out"
        for name in ("01-a.png", "02-b.png"):
            path = out / "docs" / "guidance" / "g" / "images" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(name.encode())
        report = RunReport(
            results=[
                ShotResult("g", "docs/guidance/g/images/01-a.png", 1, 1, 1),
                ShotResult(
                    "g", "docs/guidance/g/images/02-b.png", 1, 1, 1, "over budget"
                ),
            ]
        )

        GuideShotsCli(repo_root=tmp_path).publish(report, out)

        images = tmp_path / "docs" / "guidance" / "g" / "images"
        assert (images / "01-a.png").read_bytes() == b"01-a.png"
        assert not (images / "02-b.png").exists()


class TestTheDefaults:
    def test_pictures_are_taken_light_unless_dark_is_asked_for(self):
        parser = GuideShotsCli._parser()

        assert parser.parse_args([]).themes == ["light"]
        assert parser.parse_args(["--themes", "light", "dark"]).themes == [
            "light",
            "dark",
        ]
