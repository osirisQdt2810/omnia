"""The PR's files at the head (:class:`HeadFiles`), each read once per run."""

from __future__ import annotations

from typing import Protocol

from review_gate.pull_request import ApiError


class FileApi(Protocol):
    """Reads one file at one commit; ``None`` when it does not exist there."""

    def file_text(self, path: str, ref: str) -> str | None: ...


class HeadFiles:
    """The text of files at one head; an unreadable file is ``None`` (a warning)."""

    def __init__(self, api: FileApi, head: str) -> None:
        self._api = api
        self._head = head
        self._texts: dict[str, str | None] = {}
        #: Paths whose read failed (an API error): unknown, never "gone".
        self._unreadable: set[str] = set()

    def text(self, path: str) -> str | None:
        """``path`` at the head; ``None`` when it is missing or cannot be read."""
        if path not in self._texts:
            try:
                self._texts[path] = self._api.file_text(path, self._head)
            except ApiError as error:
                print(
                    f"::warning::could not read {self.command_text(path)}: "
                    f"{self.command_text(str(error))}"
                )
                self._texts[path] = None
                self._unreadable.add(path)
        return self._texts[path]

    @staticmethod
    def command_text(text: str) -> str:
        """``text`` made safe inside a workflow command (``::warning::``): ``%``, CR and LF
        escaped, so a file name cannot end the line and start a command of its own."""
        return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")

    def gone(self, path: str) -> bool:
        """Whether ``path`` no longer exists at the head (an unreadable file is not)."""
        return bool(path) and self.text(path) is None and path not in self._unreadable

    def window(self, path: str, line: int, around: int) -> list[tuple[int, str]]:
        """``(number, text)`` of the lines of ``path`` within ``around`` of ``line``; none for
        a finding with no line (``0``): there is no place to look around."""
        if line < 1:
            return []
        text = self.text(path)
        if not text:
            return []
        lines = text.splitlines()
        start = max(line - around, 1)
        end = min(line + around, len(lines))
        return [(n, lines[n - 1]) for n in range(start, end + 1)]
