"""Tier 2 of the spoken-answer check: similarity of MEANING, from sentence embeddings (pure).

Optional and off by default, because it needs a Sentence embedding model ("MiniLM") served by
an endpoint (omnia-infer, or another one with embeddings): Voice Answer's own choice, chosen
under the setting, else Omnia's default.
What it adds over Tier 1 is paraphrase: "over time" for "in the long run", "it pays for itself"
for "pay off". Two numbers come out of one embedding call:

* the similarity of the whole spoken answer to the model answer (shown, never graded);
* for each key phrase of two or more words, its best similarity to any stretch of the
  transcript — at or above ``threshold`` a phrase Tier 1 missed is counted as covered "by
  meaning", and any phrase is marked ``meant`` (the spoken score gives it full credit:
  "delivered in time"). A single-word key phrase never earns paraphrase credit: a sentence
  embedding has no shorter stretch to compare it with than the whole phrase, so a wrong but
  similarly-spelled word ("hackstar" for "hacksaw") can score a high cosine from shared
  sub-word tokens alone, with no paraphrase involved to credit.

The embedder is injected (:class:`omnia.core.intelligence.providers.base.Embedder`, handed out by
the provider hub), so this module never calls the endpoint itself and tests pass a fake. Omnia's
English MiniLM (all-MiniLM-L6-v2) reads English only, so with it the check runs for English
answers only; a multilingual model (:func:`reads_every_language`, e.g.
paraphrase-multilingual-MiniLM-L12-v2, a CPU-friendly MiniLM of 50+ languages) lifts that.
"""

from __future__ import annotations

import math
import re
from collections.abc import Sequence
from dataclasses import replace

from omnia.core.intelligence.providers.base import Embedder
from omnia.plugins.reviewing.voice_answer.matching.coverage import CoverageReport
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer

_SENTENCES = re.compile(r"(?<=[.!?;])\s+")
#: Sentence-embedding models that read many languages, by what their id says: the multilingual
#: MiniLM / mpnet / E5 families ("paraphrase-multilingual-MiniLM-L12-v2", "multilingual-e5-small"),
#: LaBSE and BGE-M3. Any other id (Omnia's English MiniLM among them) reads English only.
_MULTILINGUAL = re.compile(r"multilingual|labse|bge-m3", re.IGNORECASE)
#: A transcript is often one long run-on sentence; it is also compared in windows of this many
#: words (overlapping by half), so a phrase is matched against a stretch its own length.
_WINDOW = 8


def reads_every_language(model: str) -> bool:
    """Whether the sentence-embedding ``model`` (its id) reads languages beyond English."""
    return bool(_MULTILINGUAL.search(model or ""))


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    """Cosine similarity of two vectors (``0.0`` when either is all zeros)."""
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


def transcript_chunks(transcript: str) -> list[str]:
    """The stretches of ``transcript`` a phrase is compared against: sentences + windows."""
    text = transcript.strip()
    if not text:
        return []
    chunks = [s.strip() for s in _SENTENCES.split(text) if s.strip()]
    words = text.split()
    step = max(1, _WINDOW // 2)
    for start in range(0, max(1, len(words) - _WINDOW + step), step):
        window = " ".join(words[start : start + _WINDOW])
        if window and window not in chunks:
            chunks.append(window)
    return chunks


class SemanticSimilarity:
    """Tier 2: meaning similarity between a spoken answer and the model answer.

    Args:
        embedder: The vector source (the local speech sidecar in production).
        threshold: Similarity at which a missed key phrase counts as paraphrased.
    """

    def __init__(self, embedder: Embedder, threshold: float = 0.6) -> None:
        self._embedder = embedder
        self._threshold = threshold

    def extend(
        self, report: CoverageReport, transcript: str, answer: ModelAnswer
    ) -> CoverageReport:
        """Return ``report`` with the similarity filled in and paraphrased phrases accepted.

        Raises:
            ProviderError: If the embedder fails (the caller keeps the Tier 1 report).
        """
        chunks = transcript_chunks(transcript)
        if not chunks:
            return report
        # Every phrase, covered or not: one said in other words ("delivered in time") earns
        # full credit in the spoken score, though its words already covered it. A one-word
        # phrase is skipped: there is no shorter paraphrase of a single word, and a wrong word
        # that merely looks similar ("hackstar" for "hacksaw") would otherwise earn credit
        # from sub-word spelling overlap, not from meaning.
        phrases = [p.phrase for p in report.phrases if len(p.phrase.split()) > 1]
        texts = [transcript, *chunks, *phrases]
        if answer.text:
            texts.append(answer.text)
        vectors = self._embedder.embed(texts)
        whole, chunk_vectors = vectors[0], vectors[1 : 1 + len(chunks)]
        accepted: dict[str, float] = {}
        for index, phrase in enumerate(phrases):
            vector = vectors[1 + len(chunks) + index]
            best = max(cosine(vector, chunk) for chunk in chunk_vectors)
            if best >= self._threshold:
                accepted[phrase] = best
        similarity = cosine(whole, vectors[-1]) if answer.text else None
        # ``replace`` keeps the rest (the matching verdict the spoken score reads).
        return replace(
            report.with_paraphrases(accepted),
            similarity=None if similarity is None else max(0.0, similarity),
        )
