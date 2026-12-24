"""What a spoken answer is compared with, and what it earns.

Modules:

- ``answer_source``: Which fields a spoken answer is compared with, on any note type (pure).
- ``checker``: Runs the three tiers of the spoken-answer check in the order they can answer
  (pure).
- ``coverage``: Tier 1 of the spoken-answer check: key-phrase coverage, offline and model-free
  (pure).
- ``grading``: Grading a speaking card from its key-phrase coverage — only when the learner asks
  (pure).
- ``llm_feedback``: Tier 3 of the spoken-answer check: a language model's verdict (prompt +
  parse, pure).
- ``reference``: What a spoken answer is compared against: the model answer and its key phrases
  (pure).
- ``semantic``: Tier 2 of the spoken-answer check: similarity of MEANING, from sentence
  embeddings (pure).

Subpackages: ``judging`` (the one judgement of an answer, its verdict and its correctness, that
the spoken verdict and the grade both read), ``score`` (the spoken score's factors),
``strategies`` (the pluggable answer-matching strategies: was a short answer said, fluently or
after correcting itself, or guessed), ``tokens`` (the transcript cleaner and the word scorer
they share) and ``sounds`` (how alike two words sound, the sound half of that scorer).

Pure: no ``aqt``/``anki`` import.
"""
