"""Okapi BM25, checked against values computed by hand."""

from __future__ import annotations

import math

import pytest

from omnia.core.intelligence.assistant.knowledge.retrieval import Bm25Index


def _idf(n: int, df: int) -> float:
    return math.log(1 + (n - df + 0.5) / (df + 0.5))


class TestScores:
    def test_scores_match_the_formula(self):
        index = Bm25Index([["a", "b"], ["b", "c", "c"]])
        k1, b, avg = Bm25Index.K1, Bm25Index.B, 2.5

        def part(term: str, tf: int, length: int, df: int) -> float:
            norm = k1 * (1 - b + b * length / avg)
            return _idf(2, df) * tf * (k1 + 1) / (tf + norm)

        scores = dict(index.scores(["b", "c"]))

        assert scores[0] == pytest.approx(part("b", 1, 2, 2))
        assert scores[1] == pytest.approx(part("b", 1, 3, 2) + part("c", 2, 3, 1))

    def test_best_first_and_only_documents_that_match(self):
        index = Bm25Index([["x"], ["flip", "flip"], ["flip"]])

        ranked = index.scores(["flip"])

        assert [doc for doc, _score in ranked] == [1, 2]

    def test_a_weight_scales_its_terms_part_of_the_score(self):
        index = Bm25Index([["a", "b"], ["b", "c", "c"]])
        b_part = dict(index.scores(["b"]))
        c_part = dict(index.scores(["c"]))

        scores = dict(index.scores(["b", "c"], {"c": 0.5}))

        assert scores[0] == pytest.approx(b_part[0])
        assert scores[1] == pytest.approx(b_part[1] + 0.5 * c_part[1])

    def test_a_repeated_query_term_counts_once(self):
        index = Bm25Index([["a"], ["b"]])

        assert index.scores(["a", "a"]) == index.scores(["a"])

    def test_an_unknown_term_weighs_the_most(self):
        index = Bm25Index([["a"], ["a", "b"]])

        assert index.idf("zzz") == index.max_idf > index.idf("b") > index.idf("a")
        assert not index.has("zzz") and index.has("a")

    def test_an_empty_index_scores_nothing(self):
        index = Bm25Index([])

        assert index.scores(["a"]) == [] and index.max_idf == 0.0
