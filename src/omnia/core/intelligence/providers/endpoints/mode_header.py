"""``ModeHeader``: the header an endpoint request names its mode in (omnia-infer 0.8).

A model on an omnia-infer endpoint may be installed for the CPU, the GPU or both (ADR-067), and
one model may run in both at once. The request's body names only the model (``model`` stays the
bare id, so the endpoint is still OpenAI-compatible); where to run it travels in the
``X-Omnia-Mode`` header, whose name is the vendored client's own constant (``MODE_HEADER``,
shared by both ends). Every endpoint provider adds it from here: the OpenAI-compatible text and
image provider and speech recognition through their ``_headers()``, the omnia-infer voices and
sentence embedding through ``InferClient(mode=...)``. A choice that names no mode sends none,
and the server takes the mode the model runs in now, else the GPU, else the CPU.

Pure: no ``aqt``/``anki``; the vendored client is imported only when a mode is said.
"""

from __future__ import annotations

from omnia.core.intelligence.providers.presets import MODEL_MODES


class ModeHeader:
    """The ``X-Omnia-Mode`` header of one request."""

    @staticmethod
    def of(mode: str) -> dict[str, str]:
        """``{"X-Omnia-Mode": mode}`` for ``cpu``/``gpu``; ``{}`` for anything else."""
        if mode not in MODEL_MODES:
            return {}
        from omnia.core.intelligence.providers.infer.contract import MODE_HEADER

        return {MODE_HEADER: mode}
