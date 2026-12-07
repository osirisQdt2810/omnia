"""The agent's evaluation (ADR-070): the eval set's agent items, answered with tools.

Each item with a ``plan`` and ``truths`` is asked of the whole Assistant as the add-on wires it
(the guides, the sample guides, Omnia's code), with a synthetic collection shared
(:class:`~.memory_collection.MemoryCollection`) and the learner's cards readable:

* **scripted** (no ``--base-url``): :class:`~.scripted_agent.ScriptedAgent` calls the item's
  plan, then answers with the source lines that state its truths — what the tools bring back is
  what is measured, with no model's variance;
* **live** (``--base-url``): the endpoint's model decides which tools to call.

The table: the reply, its citations, the tools called, how many truths the answer states word
for word (a live model paraphrases: read its answers, printed after the table), the time, the
tokens (every model call added up). Nothing here touches Anki or a profile; no key is printed.
"""

from __future__ import annotations

import os
import tempfile
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from omnia.core.intelligence.assistant import (
    READY,
    AssistantService,
    Final,
    ModelPick,
    Step,
)
from omnia.core.intelligence.assistant.collection import (
    CollectionContext,
    CollectionIndex,
)
from omnia.core.intelligence.assistant.knowledge.retrieval import Tokenizer
from omnia.core.registry import get_registered
from scripts.evaluation.agent.memory_collection import MemoryCollection
from scripts.evaluation.agent.scripted_agent import ScriptedAgent
from scripts.evaluation.eval_set import EvalItem
from scripts.evaluation.harness import AssistantHarness, ProviderHub


@dataclass
class AgentRow:
    """One agent item, answered."""

    item: EvalItem
    kind: str
    citations: list[str] = field(default_factory=list)
    tools: list[str] = field(default_factory=list)
    truths: int = 0
    seconds: float = 0.0
    usage: Optional[dict[str, int]] = None
    answer: str = ""

    @property
    def stated_all(self) -> bool:
        """Whether the answer states every truth."""
        return self.truths == len(self.item.truths)


class AgentEval:
    """Asks the agent items and tabulates the results (see the module docstring)."""

    @staticmethod
    def items(groups: Sequence[str] = ()) -> list[EvalItem]:
        """The eval set's agent items (those with truths), of ``groups`` when given."""
        return [
            item
            for item in EvalItem.load_all()
            if item.truths and (not groups or item.group in groups)
        ]

    @classmethod
    def run(
        cls,
        items: Sequence[EvalItem],
        model_for: Callable[[EvalItem], Any],
        *,
        label: str = "scripted",
        local: bool = False,
    ) -> list[AgentRow]:
        """Each item answered by ``model_for(item)``."""
        hub = ProviderHub(None)
        service = AssistantHarness.service(
            hub, ModelPick("", local, READY, label, label), code=True
        )
        with tempfile.TemporaryDirectory() as scratch:
            repo = cls._repo(Path(scratch))
            return [
                cls._one(service, hub, model_for(item), item, repo) for item in items
            ]

    @staticmethod
    def _one(
        service: AssistantService,
        hub: ProviderHub,
        model: Any,
        item: EvalItem,
        repo: Any,
    ) -> AgentRow:
        hub.provider = model
        view = MemoryCollection()
        context = CollectionContext.create(
            lambda fn: fn(view),
            repo=repo,
            registry=get_registered(),
            include_cards=True,
            index=CollectionIndex(Tokenizer()),
        )
        started = time.perf_counter()
        tools: list[str] = []
        final = None
        for event in service.answer_stream(
            item.question, language=item.lang, collection=context
        ):
            if isinstance(event, Step) and event.tool:
                tools.append(event.tool)
            elif isinstance(event, Final):
                final = event.reply
        assert final is not None
        answer = final.markdown.casefold()
        return AgentRow(
            item=item,
            kind=final.kind.value,
            citations=[c.ref.kind for c in final.citations],
            tools=tools,
            truths=sum(truth.casefold() in answer for truth in item.truths),
            seconds=time.perf_counter() - started,
            usage=final.usage,
            answer=final.markdown,
        )

    @staticmethod
    def _repo(root: Path) -> Any:
        """A throwaway config: Typing Accuracy and Overdue Guard on, Memory Stages off."""
        from omnia.core.components.config.repository import ConfigRepository
        from omnia.core.components.config.storage.loader import TomlConfigLoader

        repo = ConfigRepository(TomlConfigLoader(root))
        for plugin_id in ("typed_accuracy", "overdue_guard", "auto_flip"):
            repo.set_enabled(plugin_id, True)
        return repo

    @staticmethod
    def scripted(item: EvalItem) -> ScriptedAgent:
        """The scripted model for ``item``: its plan, then its truths."""
        return ScriptedAgent(item.plan, item.truths)

    @staticmethod
    def live(base_url: str, model: str, key_env: str = "") -> Callable[[EvalItem], Any]:
        """The endpoint's provider, for every item (the key from ``key_env``, never printed)."""
        from omnia.core.intelligence.providers.llm import create_llm_provider
        from omnia.core.system.network.transport import RetryPolicy, UrllibHttpClient

        key = os.environ.get(key_env, "") if key_env else ""
        provider = create_llm_provider(
            {
                "provider": "openai_compatible",
                "base_url": base_url,
                "api_key": key or "none",
                "model": model,
            },
            UrllibHttpClient(timeout=300, retry=RetryPolicy(max_attempts=1)),
        )
        return lambda _item: provider

    @staticmethod
    def table(rows: Sequence[AgentRow], label: str) -> str:
        """The rows as Markdown, with the totals."""
        lines = [
            f"**{label}** — {len(rows)} agent items\n",
            "| Item | Lang | Reply | Tools | Cites | Truths (verbatim) | Time | Tokens in/out |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for row in rows:
            usage = row.usage or {}
            lines.append(
                f"| {row.item.id} | {row.item.lang} | {row.kind} | "
                f"{', '.join(row.tools) or '-'} | {', '.join(sorted(set(row.citations))) or '-'}"
                f" | {row.truths}/{len(row.item.truths)} | {row.seconds:.1f} s | "
                f"{usage.get('in', 0)}/{usage.get('out', 0)} |"
            )
        answered = sum(row.kind == "answer" for row in rows)
        stated = sum(row.stated_all for row in rows)
        lines.append(
            f"\nAnswered {answered}/{len(rows)}; every truth stated in {stated}/{len(rows)}."
        )
        return "\n".join(lines)
