"""What the learner is told about a take: the check tiers, the take's feedback, the pronunciation
check, and the spoken practice Voice Answer lends another feature.

Modules:

- ``check_options``: Where the Pronunciation check window's own picks (the shared
  ``CheckOptions``) are remembered: Voice Answer's settings (pure).
- ``practice``: :class:`SpokenPractice`, Voice Answer's microphone, speech model and key-phrase
  check lent to another feature's spoken practice (published while on).
- ``pronunciation``: The Pronunciation check: what the model heard in the last take, and why (no
  ``aqt`` import).
- ``recheck_choice``: Which model the Pronunciation check re-checks with: always an explicit one
  (pure).
- ``recheck_picker``: What the Pronunciation check's model pickers offer, and where the re-check
  starts (no ``aqt`` import).
- ``take``: What the 🎤 button and a tooltip tell the learner about a take
  (:class:`TakeFeedback`).
- ``tiers``: The answer check's slow tiers — meaning and AI feedback — merged into a result as
  they land.

Subpackages: ``fit`` (the Pronunciation check's Fit to the answer) and ``verdict`` (the verdict
said out loud when the answer shows).
"""
