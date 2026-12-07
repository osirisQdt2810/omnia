"""Which of Omnia's features and samples a question names, and where their guides and code are.

A learner who names three features ("Typing Accuracy and Overdue Guard but not Memory Stages")
wants an answer from each of them. Ranking alone does not promise that: one long guide that
mentions all three outranks the three guides that explain them, and a budget of a few passages
then holds only that one (ADR-069). The names tell retrieval which guides and which code must
be there, whatever they score.

A name counts the way the scope lexicon counts it: a one-word name as that word, a longer one
only as its adjacent pairs ("memory+stage"), so "memory" alone is not Memory Stages. A feature
is named by its name or its id ("word_mastery" reads "word mastery"), a sample by its title.
Words are compared folded, so a name typed without its accents or capitals still counts.

Pure: stdlib only.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from itertools import pairwise

from omnia.core.intelligence.assistant.knowledge.retrieval.tokenizer import Tokenizer


@dataclass(frozen=True)
class Topic:
    """One feature or sample a question may name.

    Attributes:
        names: The phrases that name it (its name, its id, a sample's title).
        guide: Its guide's key: a guide folder (``typed-accuracy``) or a sample's id.
        code: Where its code lives under the package (``plugins/grading/typed_accuracy``), or
            ``""`` for none (a sample's guide).
    """

    names: tuple[str, ...]
    guide: str = ""
    code: str = ""


@dataclass(frozen=True)
class Topics:
    """What one question names, in the order it names them.

    Attributes:
        guides: The guide keys of what it names.
        code: The code locations of what it names.
    """

    guides: tuple[str, ...] = ()
    code: tuple[str, ...] = ()


class TopicResolver:
    """Finds the topics a question names (see the module docstring).

    Args:
        tokenizer: Cuts names and questions the same way.
        topics: Everything that can be named.
    """

    def __init__(self, tokenizer: Tokenizer, topics: Iterable[Topic]) -> None:
        self._tokenizer = tokenizer
        self._topics = [
            (topic, [self._terms(name) for name in topic.names if name])
            for topic in topics
        ]

    @classmethod
    def create(
        cls,
        tokenizer: Tokenizer,
        *,
        features: Mapping[str, type],
        samples: Mapping[str, str],
    ) -> TopicResolver:
        """The resolver over the registry's features and the samples' titles.

        Args:
            tokenizer: Cuts names and questions the same way.
            features: The registered plugins by id; a class's ``name`` and ``guide`` name its
                topic, its module where its code is.
            samples: Each sample's title, by its id.
        """
        topics = [
            Topic(
                names=(str(getattr(plugin, "name", "") or ""), plugin_id),
                guide=str(getattr(plugin, "guide", "") or ""),
                code=_code_of(plugin),
            )
            for plugin_id, plugin in sorted(features.items())
        ]
        topics += [
            Topic(names=(title,), guide=key) for key, title in sorted(samples.items())
        ]
        return cls(tokenizer, topics)

    def named(self, question: str) -> Topics:
        """The topics ``question`` names, in the order it first names them."""
        words = self._tokenizer.folded_words(question)
        present = {*words, *(f"{a}{Tokenizer.PAIR}{b}" for a, b in pairwise(words))}
        found: list[tuple[int, Topic]] = []
        for topic, phrases in self._topics:
            at = [self._first(words, terms) for terms in phrases if terms <= present]
            if at:
                found.append((min(at), topic))
        found.sort(key=lambda item: item[0])
        guides: list[str] = []
        code: list[str] = []
        for _at, topic in found:
            if topic.guide and topic.guide not in guides:
                guides.append(topic.guide)
            if topic.code and topic.code not in code:
                code.append(topic.code)
        return Topics(tuple(guides), tuple(code))

    def _terms(self, phrase: str) -> frozenset[str]:
        words = self._tokenizer.folded_words(phrase)
        if len(words) == 1:
            return frozenset(words)
        return frozenset(f"{a}{Tokenizer.PAIR}{b}" for a, b in pairwise(words))

    @staticmethod
    def _first(words: list[str], terms: frozenset[str]) -> int:
        """Where in ``words`` a phrase's first word stands (its order in the question)."""
        heads = {term.split(Tokenizer.PAIR, 1)[0] for term in terms}
        return next((i for i, word in enumerate(words) if word in heads), len(words))


def _code_of(plugin: type) -> str:
    """Where a plugin's code is under the package: its module's folder, ``omnia.`` dropped."""
    module = str(getattr(plugin, "__module__", "") or "")
    parts = module.split(".")
    if len(parts) < 2 or parts[0] != "omnia":
        return ""
    return "/".join(parts[1:])
