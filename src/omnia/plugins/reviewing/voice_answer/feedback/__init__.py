"""What the learner is told about a take: the check tiers, the take's feedback, the pronunciation
check.

Modules:

- ``pronunciation``: The Pronunciation check: what the model heard in the last take, and why (no
  ``aqt`` import).
- ``recheck_choice``: Which model the Pronunciation check re-checks with: always an explicit one
  (pure).
- ``recheck_picker``: What the Pronunciation check's re-check picker offers, and where it starts
  (no ``aqt`` import).
- ``sounds_fields``: The Pronunciation check's Sounds settings: how it listens and which sounds
  model hears the take (pure).
- ``take``: What the 🎤 button and a tooltip tell the learner about a take
  (:class:`TakeFeedback`).
- ``tiers``: The answer check's slow tiers — meaning and AI feedback — merged into a result as
  they land.
"""
