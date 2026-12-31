"""Why the loopback service could not do what a clipper asked, one error per HTTP answer."""

from __future__ import annotations


class PhraseCheckUnavailableError(RuntimeError):
    """Phrase Check is not running, so a phrase cannot be corrected.

    Distinct from a check that FAILED: this one is answered by switching a feature on, and the
    two reaching the clipper as one message is how a user ends up looking for a setting that was
    never the problem.
    """


class CheckFailedError(RuntimeError):
    """A phrase that could not be corrected, carrying the reason as a user-facing sentence."""


class TranslateUnavailableError(RuntimeError):
    """Translate is not running, so a selection cannot be translated: a feature to switch on."""


class TranslateFailedError(RuntimeError):
    """A selection that could not be translated, carrying the reason as a user-facing sentence."""


class RegenerationUnavailableError(RuntimeError):
    """Nothing can regenerate right now — smart_notes is off, or this build has no seam.

    Answered as ``503``: the client should tell the user the feature is unavailable and try
    again later, not that they did something wrong.
    """


class RegenerationDisabledError(RuntimeError):
    """smart_notes is there, but the user switched clipper regeneration off.

    Answered as ``409``, carrying the message the clipper shows verbatim — it names the option
    to turn back on, which no client should have to guess at.
    """
