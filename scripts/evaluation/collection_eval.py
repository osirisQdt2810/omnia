"""Questions about the learner's own collection (ADR-058), against a SYNTHETIC collection.

:class:`SyntheticCollection` builds one in a temporary folder — never a profile's; it needs
``anki``, so run this with Anki's own interpreter. :class:`CollectionEval` reports, per question,
the reply's kind, whether it cites the collection (``[C]``), the facts it was sent (characters)
and the time it took; without ``--base-url`` it prints the facts each question is sent.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from omnia.core.registry import get_registered
from scripts.evaluation.harness import AssistantHarness


class SyntheticCollection:
    """A throwaway Anki collection, Omnia config and grading order (never a profile's).

    Decks "Longman Picture" (with "Unit 1") and "Spanish Verbs" (its own preset: 10 new a
    day, steps 1m 10m 1h); a "Longman Picture" note type whose "Spell" template asks to type
    the answer; FSRS on; Typing Accuracy, Overdue Guard and Auto Flip on, Auto Flip switched
    off for Spanish Verbs by a per-deck row.
    """

    WORDS = (
        "cat",
        "dog",
        "bird",
        "fish",
        "tree",
        "house",
        "car",
        "book",
        "cup",
        "door",
    )

    @classmethod
    def build(cls, root: Path) -> tuple[Any, Any, Any]:
        """The collection, the config repository and the grader order, created under ``root``."""
        col = cls._collection(root)
        spanish = col.decks.id("Spanish Verbs")
        return col, cls._config(root, spanish), cls._grader_order()

    @classmethod
    def _collection(cls, root: Path) -> Any:
        from anki.collection import Collection

        col = Collection(str(root / "collection.anki2"))
        model = col.models.copy(
            col.models.by_name("Basic (type in the answer)"), add=False
        )
        model["name"] = "Longman Picture"
        model["tmpls"][0]["name"] = "Spell"
        recognise = col.models.new_template("Recognise")
        recognise["qfmt"] = "{{Front}}"
        recognise["afmt"] = "{{FrontSide}}<hr id=answer>{{Back}}"
        col.models.add_template(model, recognise)
        col.models.add_dict(model)
        picture = col.models.by_name("Longman Picture")
        longman = col.decks.id("Longman Picture")
        unit = col.decks.id("Longman Picture::Unit 1")
        spanish = col.decks.id("Spanish Verbs")
        for index in range(30):
            note = col.new_note(picture)
            note["Front"], note["Back"] = (
                f"{cls.WORDS[index % 10]} {index}",
                f"meaning {index}",
            )
            col.add_note(note, unit if index < 10 else longman)
        basic = col.models.by_name("Basic")
        for index in range(20):
            note = col.new_note(basic)
            note["Front"], note["Back"] = f"hablar {index}", f"to speak {index}"
            col.add_note(note, spanish)
        due = col.find_cards(f"did:{longman} card:Spell")[:12]
        col.sched.set_due_date(due, "0")
        col.sched.suspend_cards(col.find_cards(f"did:{longman} card:Recognise")[:2])
        conf = col.decks.add_config_returning_id("Spanish")
        preset = col.decks.get_config(conf)
        preset["new"]["perDay"], preset["new"]["delays"] = 10, [1.0, 10.0, 60.0]
        col.decks.update_config(preset)
        deck = col.decks.get(spanish)
        deck["conf"] = conf
        col.decks.save(deck)
        col.set_config("fsrs", True)
        col.decks.select(longman)
        return col

    @staticmethod
    def _config(root: Path, spanish: int) -> Any:
        from omnia.core.components.config.repository import ConfigRepository
        from omnia.core.components.config.storage.loader import TomlConfigLoader

        (root / "config").mkdir()
        repo = ConfigRepository(TomlConfigLoader(root / "config"))
        for plugin_id in ("typed_accuracy", "overdue_guard", "auto_flip"):
            repo.set_enabled(plugin_id, True)
        repo.update_section(
            "auto_flip", {"per_deck": {str(spanish): {"enabled": False}}}
        )
        return repo

    @staticmethod
    def _grader_order() -> Any:
        from omnia.core.reviewer.ease_pipeline import EasePipeline

        pipeline = EasePipeline()
        pipeline.add_transformer("typed_accuracy", lambda _card, ease: ease, 100)
        pipeline.add_transformer(
            "overdue_guard", lambda _card, ease: ease, 200, yields_to_measured=True
        )
        return pipeline.grader_order


class CollectionEval:
    """The collection questions over a synthetic collection, with or without a model."""

    QUESTIONS = (
        (
            "en",
            "When I study my Longman Picture deck with Typing Accuracy and Overdue Guard both "
            "on, what happens?",
        ),
        ("en", "How many cards are due in my Longman Picture deck today?"),
        ("en", "What learning steps does my Spanish Verbs deck use?"),
        ("en", "Does Auto Flip work on my Spanish Verbs deck?"),
        ("en", "Which card template of my Longman Picture note type asks me to type?"),
        (
            "en",
            "Is FSRS on, and what desired retention does my Longman Picture deck use?",
        ),
        ("vi", "Deck Longman Picture của tôi có bao nhiêu thẻ đến hạn hôm nay?"),
        (
            "vi",
            "Bật Typing Accuracy và Overdue Guard thì deck Longman Picture của tôi được "
            "chấm điểm thế nào?",
        ),
    )

    @classmethod
    def run(cls, args: argparse.Namespace) -> int:
        """Print the facts (no ``--base-url``) or the answers; always exit 0."""
        from omnia.core.intelligence.assistant.collection import (
            AnkiCollectionView,
            CollectionContext,
        )

        with tempfile.TemporaryDirectory() as scratch:
            col, repo, graders = SyntheticCollection.build(Path(scratch))
            try:

                def context() -> CollectionContext:
                    return CollectionContext.create(
                        lambda fn: fn(AnkiCollectionView(col)),
                        repo=repo,
                        registry=get_registered(),
                        graders=graders,
                    )

                if not args.base_url:
                    cls._print_facts(context, as_json=args.json)
                else:
                    cls._print_answers(context, args)
            finally:
                col.close()
        return 0

    @classmethod
    def _print_facts(cls, context: Any, *, as_json: bool) -> None:
        for _lang, question in cls.QUESTIONS:
            snapshot = context().snapshot(question)
            print(f"## {question}\n")
            print((snapshot.text() if snapshot else "(none)") + "\n")
            if as_json and snapshot is not None:
                print(json.dumps(snapshot.to_dict(), indent=1) + "\n")

    @classmethod
    def _print_answers(cls, context: Any, args: argparse.Namespace) -> None:
        from omnia.core.intelligence.assistant import Final

        service, _recorder, label = AssistantHarness.service_at(args)
        print(f"**{label}** — {len(cls.QUESTIONS)} collection questions\n")
        print("| # | Lang | Reply | Cites C | Facts sent | Time |")
        print("|---|---|---|---|---|---|")
        for number, (lang, question) in enumerate(cls.QUESTIONS, 1):
            started = time.perf_counter()
            final = None
            for event in service.answer_stream(
                question, language=lang, collection=context()
            ):
                if isinstance(event, Final):
                    final = event.reply
            assert final is not None
            cites = any(c.marker == "C" for c in final.citations)
            print(
                f"| {number} | {lang} | {final.kind.value} | {'yes' if cites else 'no'}"
                f" | {len(final.collection)} chars | "
                f"{time.perf_counter() - started:.1f} s |"
            )
            print(f"Q{number}: {question}\n{final.markdown}\n", file=sys.stderr)
