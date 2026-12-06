"""The host command (:class:`GuideShotsCli`): check the lists, run a scratch Anki, report, publish.

    python -m scripts.dev.guide_shots                         # every list, EN+VI, light
    python -m scripts.dev.guide_shots --guides voice-answer   # one guide's list
    python -m scripts.dev.guide_shots --langs en --themes light --keep
    python -m scripts.dev.guide_shots --check                 # parse the lists only
    python -m scripts.dev.guide_shots --publish               # copy into docs/ when all pass
    python -m scripts.dev.guide_shots --lists scripts/dev/guide_shots/examples --guides sync

Runs on any Python (the dev venv); it starts Anki's OWN interpreter for the shooting, found at
the launcher build's usual place or in ``OMNIA_ANKI_PYTHON`` (``--anki-python`` wins).
Pictures land under ``build/guide-shots/`` at their repo paths; ``--publish`` copies the ones
that passed into ``docs/`` and never stages them.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path
from typing import Optional

from scripts import REPO_ROOT
from scripts.console import Utf8Console
from scripts.dev.guide_shots.isolated_anki import IsolatedAnki
from scripts.dev.guide_shots.job import RunJob, RunReport, ShotResult
from scripts.dev.guide_shots.shot_list import (
    LANGS,
    THEMES,
    ShotListError,
    ShotListLoader,
)

#: Where pictures are written before ``--publish`` copies them (git-ignored).
DEFAULT_OUT = REPO_ROOT / "build" / "guide-shots"


class GuideShotsCli:
    """Parses the command line and runs one job end to end."""

    def __init__(
        self, repo_root: Path = REPO_ROOT, loader: Optional[ShotListLoader] = None
    ) -> None:
        self._repo = repo_root
        self._loader = loader or ShotListLoader()

    def main(self, argv: Optional[Sequence[str]] = None) -> int:
        """Run the command; return its exit code (1 when any picture failed)."""
        Utf8Console.enable()
        args = self._parser().parse_args(argv)
        if args.lists:
            self._loader = ShotListLoader(Path(args.lists))
        try:
            lists = self._loader.load_many(args.guides or [])
        except ShotListError as exc:
            print(f"shot list error: {exc}")
            return 1
        print(f"{len(lists)} list(s), {sum(len(s.shots) for s in lists)} shot(s): OK")
        if args.check:
            return 0
        python = Path(args.anki_python or IsolatedAnki.default_python())
        if not python.is_file():
            print(f"Anki's interpreter is not at {python}: pass --anki-python")
            return 1
        report = self._shoot(args, [s.guide for s in lists], python)
        self.print_report(report)
        if args.publish and not report.fatal:
            self.publish(report, Path(args.out))
        return 1 if report.fatal or report.failed else 0

    def _shoot(
        self, args: argparse.Namespace, guides: list[str], python: Path
    ) -> RunReport:
        scratch = Path(tempfile.mkdtemp(prefix="omnia-guide-shots-"))
        anki = IsolatedAnki(scratch, python, repo_root=self._repo, cdp_port=args.cdp)
        out = Path(args.out).resolve()
        job = RunJob(
            guides=tuple(guides),
            langs=tuple(args.langs),
            themes=tuple(args.themes),
            out=str(out),
            report=str(scratch / "report.json"),
            lists=str(Path(args.lists).resolve()) if args.lists else "",
        )
        try:
            anki.prepare()
            print(f"shooting in a scratch Anki at {scratch} …")
            code = anki.run(job, timeout_s=args.timeout)
            report_path = Path(job.report)
            if not report_path.is_file():
                return RunReport(
                    fatal=f"Anki exited ({code}) without a report; see {anki.log}"
                )
            return RunReport.read(report_path)
        except subprocess.TimeoutExpired:
            return RunReport(
                fatal=f"Anki was still running after {args.timeout} s; see {anki.log}"
            )
        finally:
            if args.keep:
                print(f"kept the scratch Anki at {scratch}")
            else:
                shutil.rmtree(scratch, ignore_errors=True)

    @staticmethod
    def print_report(report: RunReport) -> None:
        """A table of every picture: size, pixels, and why it failed."""
        for result in report.results:
            status = "FAIL" if result.error else "ok  "
            size = f"{result.size / 1000:7.1f} KB" if result.size else " " * 10
            pixels = f"{result.width}x{result.height}" if result.width else ""
            print(f"{status} {size} {pixels:>9}  {result.path}")
            if result.error:
                print("       " + result.error.replace("\n", "\n       "))
        if report.fatal:
            print("the run stopped:\n" + report.fatal)
        total = sum(result.size for result in report.results)
        print(
            f"{len(report.results)} picture(s), {len(report.failed)} failed, "
            f"{total / 1_000_000:.2f} MB"
        )

    def publish(self, report: RunReport, out: Path) -> list[ShotResult]:
        """Copy every picture that passed into ``docs/`` at its path; never ``git add``."""
        copied = [result for result in report.results if not result.error]
        for result in copied:
            target = self._repo / result.path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(out / result.path, target)
        print(f"published {len(copied)} picture(s) into docs/")
        return copied

    @staticmethod
    def _parser() -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(
            prog="python -m scripts.dev.guide_shots",
            description="Screenshots for the user guides, from a scratch Anki.",
        )
        parser.add_argument(
            "--guides", nargs="*", help="guides to shoot (default: all)"
        )
        parser.add_argument("--langs", nargs="+", choices=LANGS, default=list(LANGS))
        # Light by default: the guides publish light pictures only (dark ones, for every guide,
        # would not fit the 15 MB budget); the in-app guide draws a ``.dark`` sibling where one
        # is published.
        parser.add_argument("--themes", nargs="+", choices=THEMES, default=[THEMES[0]])
        parser.add_argument("--out", default=str(DEFAULT_OUT), help="output folder")
        parser.add_argument("--publish", action="store_true", help="copy into docs/")
        parser.add_argument("--check", action="store_true", help="only parse the lists")
        parser.add_argument(
            "--lists", help="read the shot lists from this folder (default: lists/)"
        )
        parser.add_argument("--anki-python", help="Anki's own interpreter")
        parser.add_argument("--timeout", type=float, default=1800, help="seconds")
        parser.add_argument("--keep", action="store_true", help="keep the scratch Anki")
        parser.add_argument(
            "--cdp", type=int, help="Chrome DevTools port, to debug a list"
        )
        return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    """``python -m scripts.dev.guide_shots``."""
    return GuideShotsCli().main(argv)


if __name__ == "__main__":
    sys.exit(main())
