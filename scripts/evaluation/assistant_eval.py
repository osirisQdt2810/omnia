"""Measure the Assistant on its evaluation set: the local guard, or whole answers from a model.

A development tool (ADR-018: a threshold or a default ships on evidence that reproduces). It
reads ``tests/core/intelligence/assistant/guard/eval_set.json`` — about 120 synthetic questions, each with
the local verdict and the final outcome it should get — and the shipped guides and sample
guides, exactly as the add-on indexes them. Nothing here touches Anki or a profile.

Usage::

    # The local pre-filter at the shipped thresholds: a table per group, and the gates.
    python -m scripts.evaluation.assistant_eval

    # The same over a grid of thresholds; the points that pass every gate, best first.
    python -m scripts.evaluation.assistant_eval --sweep

    # Whole answers from an OpenAI-compatible endpoint (omnia-infer, a cloud key you own).
    # The key is read from the environment variable named, never from a profile.
    python -m scripts.evaluation.assistant_eval --base-url http://127.0.0.1:PORT/v1 \\
        --api-key-env OMNIA_EVAL_KEY --model qwen3-1.7b-q4_k_m [--limit 40]

    # The agent's items (ADR-070), answered with tools over a synthetic collection in memory:
    # scripted (no model: the item's plan, then its truths), or by an endpoint's model.
    python -m scripts.evaluation.assistant_eval --agent [--base-url … --model …]

    # Questions about the learner's own collection (ADR-058), against a SYNTHETIC collection
    # built in a temporary folder — never a profile's. Needs ``anki``: run it with Anki's own
    # interpreter. Without --base-url it prints the collection facts each question is sent.
    "<Anki's python>" -m scripts.evaluation.assistant_eval --collection [--base-url … --model …]

Run from the repo root. The gates live with what they measure: :mod:`.guard_eval` (the local
guard's), :mod:`.answer_eval` (whole answers') and :mod:`.collection_eval` (the collection run's
report).
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from typing import Optional

from scripts.console import Utf8Console
from scripts.evaluation.eval_set import EvalItem


class AssistantEvalCli:
    """Parses the arguments and runs the evaluation they ask for."""

    @staticmethod
    def parser() -> argparse.ArgumentParser:
        """The command line's arguments."""
        parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
        parser.add_argument(
            "--sweep", action="store_true", help="grid the guard thresholds"
        )
        parser.add_argument("--base-url", help="an OpenAI-compatible endpoint (…/v1)")
        parser.add_argument("--model", default="", help="the model id at that endpoint")
        parser.add_argument(
            "--api-key-env", default="", help="the environment variable holding its key"
        )
        parser.add_argument("--label", default="", help="the name the table gives it")
        parser.add_argument(
            "--limit", type=int, default=0, help="only the first N items"
        )
        parser.add_argument(
            "--groups",
            default="",
            help="comma-separated groups (omnia,anki,collection,out,injection)",
        )
        parser.add_argument(
            "--collection",
            action="store_true",
            help="ask about a synthetic collection (needs anki: Anki's own interpreter)",
        )
        parser.add_argument(
            "--json",
            action="store_true",
            help="with --collection: the facts as JSON too",
        )
        parser.add_argument(
            "--agent",
            action="store_true",
            help="the agent's items, with tools (scripted without --base-url)",
        )
        return parser

    @classmethod
    def run(cls, argv: Optional[Sequence[str]] = None) -> int:
        """Run the evaluation the arguments ask for; exit 1 when a guard gate fails."""
        args = cls.parser().parse_args(argv)
        if args.collection:
            from scripts.evaluation.collection_eval import CollectionEval

            return CollectionEval.run(args)
        if args.agent:
            return cls._agent(args)
        items = cls._items(args)
        if args.base_url:
            return cls._answers(args, items)
        return cls._guard(items, sweep=args.sweep)

    @staticmethod
    def _items(args: argparse.Namespace) -> list[EvalItem]:
        items = EvalItem.load_all()
        if args.groups:
            wanted = set(args.groups.split(","))
            items = [item for item in items if item.group in wanted]
        if args.limit:
            items = items[: args.limit]
        return items

    @staticmethod
    def _answers(args: argparse.Namespace, items: list[EvalItem]) -> int:
        from omnia.core.intelligence.assistant.guard import SupportCheck
        from scripts.evaluation.answer_eval import AnswerEval
        from scripts.evaluation.harness import AssistantHarness

        service, recorder, label = AssistantHarness.service_at(args)
        rows = AnswerEval.run(
            service, recorder, items, SupportCheck(service.knowledge.tokenizer)
        )
        print(AnswerEval.table(rows, label))
        return 0

    @staticmethod
    def _agent(args: argparse.Namespace) -> int:
        from scripts.evaluation.agent import AgentEval

        items = AgentEval.items(args.groups.split(",") if args.groups else ())
        if args.limit:
            items = items[: args.limit]
        if args.base_url:
            label = args.label or args.model
            model_for = AgentEval.live(args.base_url, args.model, args.api_key_env)
            local = "127.0.0.1" in args.base_url or "localhost" in args.base_url
        else:
            label, model_for, local = "scripted", AgentEval.scripted, False
        rows = AgentEval.run(items, model_for, label=label, local=local)
        print(AgentEval.table(rows, label))
        for row in rows:
            print(
                f"\n## {row.item.id}: {row.item.question}\n{row.answer}",
                file=sys.stderr,
            )
        return 0

    @staticmethod
    def _guard(items: list[EvalItem], *, sweep: bool) -> int:
        from scripts.evaluation.guard_eval import GuardReport, ThresholdSweep
        from scripts.evaluation.harness import AssistantHarness

        service = AssistantHarness.service()
        if sweep:
            points = ThresholdSweep.run(service.guard, items)
            print(ThresholdSweep.table(points))
            return 0 if points else 1
        report = GuardReport.run(service.guard, items)
        guard = service.guard
        print(
            f"Thresholds: IN_COVERAGE={guard.IN_COVERAGE} IN_TOP={guard.IN_TOP} "
            f"BORDER_COVERAGE={guard.BORDER_COVERAGE} TOP_NORM_K={guard.TOP_NORM_K}\n"
        )
        print(report.table())
        misses = report.misses()
        if misses:
            print("\nItems not classed as labelled:")
            for line in misses:
                print(f"- {line}")
        return 0 if report.passes() else 1


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Entry point: ``python -m scripts.evaluation.assistant_eval [options]``."""
    Utf8Console.enable()
    return AssistantEvalCli.run(argv)


if __name__ == "__main__":
    sys.exit(main())
