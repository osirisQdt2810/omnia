"""Every note's parts of a note type, for the choices (:class:`PartPool`)."""

from __future__ import annotations

from omnia.plugins.samples.sample.interview_speaking.step_through.config import (
    StepThroughNoteType,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.reviewer.pool import (
    PartPool,
)

ROWS = [
    (1, {"Parts": "A one. || A two.", "Topic": " caching "}),
    (2, {"Parts": "", "Answer": "Too short to step."}),
    (3, {"Parts": "C one. || C two.", "Format": "cloze"}),
]


class TestPartPool:
    def test_only_stepped_notes_with_their_group_read_once(self):
        reads = []

        def read(note_type, fields):
            reads.append((note_type, tuple(fields)))
            return ROWS

        pool = PartPool(read)
        entry = StepThroughNoteType(enabled=True)

        notes = pool.notes("Interview Speaking", entry)
        again = pool.notes("Interview Speaking", entry)

        assert [(n.note_id, n.group, n.parts) for n in notes] == [
            (1, "caching", ("A one.", "A two."))
        ]
        assert notes is again and len(reads) == 1
        assert reads[0][1] == ("Parts", "Answer", "Topic", "Format")

    def test_forget_reads_again(self):
        reads = []
        pool = PartPool(lambda *_a: reads.append(1) or ROWS)
        entry = StepThroughNoteType(enabled=True)
        pool.notes("X", entry)
        pool.forget()
        pool.notes("X", entry)

        assert len(reads) == 2
