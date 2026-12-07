"""A read-only tool of the Assistant's agent: what it reads becomes cited sources (ADR-070).

Every Assistant tool reads (a guide, the code, the learner's decks, templates or notes) and
answers with ``<source>`` blocks entered in the question's
:class:`~..answering.prompting.SourceLedger`, and a last line naming their markers: the model
cites them ``[S7]`` like the prompt's own sources, and the audit checks each paragraph
against what it cites. A tool never writes: :attr:`Tool.read_only` is True for all of them, and
the agent's registry refuses any other.

What the learner sees while one runs is :attr:`AssistantTool.progress`, an EN/VI pair with the
tool's arguments in it ("Searching your notes for resilient…").

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, ClassVar

from omnia.core.intelligence.assistant.agent import Tool, ToolResult
from omnia.core.intelligence.assistant.answering.prompting.source_ledger import (
    SourceLedger,
)
from omnia.core.intelligence.assistant.knowledge.passage import Passage
from omnia.core.language.i18n import Text

#: The longest argument value a step line repeats.
_LABEL_CHARS = 40


class AssistantTool(Tool):
    """The Assistant's tools' shared shape (see the module docstring).

    Args:
        ledger: The question's sources, which this tool's results join.
    """

    #: What the step line says while it runs; ``{placeholders}`` are its arguments.
    progress: ClassVar[Text] = Text("Looking it up…", "Đang tra cứu…")

    def __init__(self, ledger: SourceLedger) -> None:
        self._ledger = ledger

    def label(self, arguments: Mapping[str, Any]) -> Text:
        """:attr:`progress` with the arguments in it (each cut short)."""
        values = {
            key: " ".join(str(value).split())[:_LABEL_CHARS]
            for key, value in arguments.items()
        }
        try:
            return self.progress.format(**values)
        except (KeyError, IndexError, ValueError):
            # An argument the model left out that the words name: say it without them.
            return Text("Looking it up…", "Đang tra cứu…")

    def cite(
        self, passages: Sequence[Passage], *, head: str = "", cut: int = 0
    ) -> ToolResult:
        """A result made of ``passages``, each entered in the ledger as a source.

        Args:
            passages: What was read.
            head: A line before them (how many were found, of how many).
            cut: How much of each the model is shown (the ledger's default when 0).
        """
        blocks = [self._ledger.block(passage, cut=cut) for passage in passages]
        markers = tuple(
            self._ledger.marker_of(passage.id) or "" for passage in passages
        )
        parts = ([head] if head else []) + blocks
        tail = ""
        if markers:
            # Said under the sources, where a small model reads it last: without it
            # qwen3-4b answered from tool results with no marker, and the audit kept
            # nothing. Kept as `tail` too, so a cut that fits a long observation to the
            # policy's size never takes it (ADR-070): the agent cuts the sources above it
            # instead. Nothing was found to cite: no trailer rather than an empty one.
            cite = "Cite what you use from these as " + ", ".join(
                f"[{m}]" for m in markers
            )
            tail = ("\n" if parts else "") + cite + "."
        content = "\n".join(parts) + tail
        return ToolResult(content=content, sources=markers, tail=tail)
