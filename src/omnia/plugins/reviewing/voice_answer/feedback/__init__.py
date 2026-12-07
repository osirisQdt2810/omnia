"""What the learner is told about a take: the check tiers, the take's feedback, the pronunciation
check.

Modules:

- ``pronunciation``: The Pronunciation check: what the model heard in the last take, and why (no
  ``aqt`` import).
- ``recheck_choice``: Which model the Pronunciation check re-checks with: always an explicit one
  (pure).
- ``take``: What the 🎤 button and a tooltip tell the learner about a take
  (:class:`TakeFeedback`).
- ``tiers``: The answer check's slow tiers — meaning and AI feedback — merged into a result as
  they land.
"""
