"""The Assistant wired as the add-on wires it, and a model endpoint to measure it against."""

from __future__ import annotations

import argparse
import os
from collections.abc import Iterator
from typing import Any, Optional

import omnia.plugins  # noqa: F401  (runs every @register: the facts and the lexicon)
from omnia.core.intelligence.assistant import READY, AssistantService, ModelPick
from omnia.core.intelligence.assistant.answering.prompting import ContextBudget
from omnia.core.registry import get_registered


class RecordingProvider:
    """An LLM provider that keeps what the model wrote (for the support measure)."""

    def __init__(self, inner: Any) -> None:
        self.inner = inner
        self.raw = ""

    def stream_text(self, parts: Any, **kwargs: Any) -> Iterator[Any]:
        self.raw = ""
        for piece in self.inner.stream_text(parts, **kwargs):
            self.raw += piece.text
            yield piece


class ProviderHub:
    """The provider hub the Assistant asks for its LLM, always answering ``provider``."""

    def __init__(self, provider: Any) -> None:
        self.provider = provider

    def llm(self, **_kwargs: Any) -> Any:
        return self.provider


class AssistantHarness:
    """Builds the Assistant over the shipped guides, optionally against a model endpoint."""

    @staticmethod
    def service(
        hub: Any = None, pick: Optional[ModelPick] = None, *, code: bool = False
    ) -> AssistantService:
        """The Assistant as the add-on wires it, over the shipped guides and sample guides
        (and Omnia's own code with ``code``: the agent's ``search_code`` reads it)."""
        from omnia.plugins.samples.sample_library.catalog import SampleCatalog
        from omnia.plugins.samples.sample_library.publishing.guide_shelf import (
            SampleGuideShelf,
        )

        shelf = SampleGuideShelf(lambda: SampleCatalog(SampleCatalog.default_root()))

        class _Chooser:
            def pick(self) -> ModelPick:
                return pick or ModelPick("", False, READY)

        service = AssistantService.create(
            registry=get_registered(),
            lookup=lambda name: shelf if name == SampleGuideShelf.CAPABILITY else None,
            chooser=_Chooser(),  # type: ignore[arg-type]
            hub=lambda: hub,
            code=AssistantService.shipped_code()[:1] if code else (),
        )
        service.knowledge.ensure_built()
        return service

    @staticmethod
    def endpoint(args: argparse.Namespace) -> tuple[RecordingProvider, str, bool]:
        """The recording provider for ``--base-url``, its label, and whether it is local."""
        from omnia.core.intelligence.providers.llm import create_llm_provider
        from omnia.core.system.network.transport import RetryPolicy, UrllibHttpClient

        key = os.environ.get(args.api_key_env, "") if args.api_key_env else ""
        config = {
            "provider": "openai_compatible",
            "base_url": args.base_url,
            "api_key": key or "none",
            "model": args.model,
        }
        recorder = RecordingProvider(
            create_llm_provider(
                config,
                UrllibHttpClient(timeout=300, retry=RetryPolicy(max_attempts=1)),
            )
        )
        local = ContextBudget.is_local(config)
        label = args.label or f"{args.model} ({'local' if local else 'cloud'})"
        return recorder, label, local

    @classmethod
    def service_at(
        cls, args: argparse.Namespace
    ) -> tuple[AssistantService, RecordingProvider, str]:
        """The Assistant answering through ``--base-url``, its recorder, and the table label."""
        recorder, label, local = cls.endpoint(args)
        service = cls.service(
            ProviderHub(recorder), ModelPick("", local, READY, label, args.model)
        )
        return service, recorder, label
