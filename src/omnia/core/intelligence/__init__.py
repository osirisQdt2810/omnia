"""Models and what Omnia builds on them (a group of packages, no module of its own).

- ``providers``: the LLM, TTS and STT interface, its vendors, and the hub that builds them from
  config (ADR-014);
- ``assistant``: the Omnia Assistant and the tool-calling agent it runs (ADR-047, ADR-070);
- ``speech``: spoken audio, from the microphone to what was heard;
- ``answers``: a model's answers remembered, so the same question is not asked twice.

Mirrors ``plugins/intelligence`` and ``gui/intelligence``. The ``__init__`` holds this docstring
only: an import here would run on every import below it.
"""
