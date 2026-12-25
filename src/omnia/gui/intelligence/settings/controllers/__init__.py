"""Controllers for the AI settings window.

Each takes the shared :class:`~omnia.gui.intelligence.settings.context.AiSettingsContext` and exposes an
``ops() -> {op_name: handler}`` map the dialog assembles into its ``pycmd`` handler dict.

- ``account``: :class:`AccountController`, the Usage and Keys tabs and the playground.
- ``defaults``: :class:`DefaultsController`, Omnia's default models and the Auto-detect voices.
- ``endpoints``: :class:`EndpointController`, the learner's own endpoints.
- ``model_library``: :class:`ModelLibraryController`, Local models → Models (a read-only catalog).
- ``native_runtime``: :class:`NativeRuntimeController`, Omnia's other runtimes (the audio codec).
- ``omnia_infer``: :class:`OmniaInferController`, the managed omnia-infer runtime.
- ``picture_test``: :class:`PictureTestController`, an endpoint's Text-in-pictures model tried
  on a picture.
- ``installs``: :class:`ModelDownloadController` and :class:`ModelRemovalController`, the
  models an endpoint card installs and removes.
- ``speech``: :class:`SpeechTestController`, the speech-recognition playground.
"""

from __future__ import annotations

from omnia.gui.intelligence.settings.controllers.account import AccountController
from omnia.gui.intelligence.settings.controllers.defaults import DefaultsController
from omnia.gui.intelligence.settings.controllers.endpoints import EndpointController
from omnia.gui.intelligence.settings.controllers.installs import (
    ModelDownloadController,
    ModelRemovalController,
)
from omnia.gui.intelligence.settings.controllers.model_library import (
    ModelLibraryController,
)
from omnia.gui.intelligence.settings.controllers.native_runtime import (
    NativeRuntimeController,
)
from omnia.gui.intelligence.settings.controllers.omnia_infer import OmniaInferController
from omnia.gui.intelligence.settings.controllers.picture_test import (
    PictureTestController,
)
from omnia.gui.intelligence.settings.controllers.speech import SpeechTestController

__all__ = [
    "AccountController",
    "DefaultsController",
    "EndpointController",
    "ModelDownloadController",
    "ModelLibraryController",
    "ModelRemovalController",
    "NativeRuntimeController",
    "OmniaInferController",
    "PictureTestController",
    "SpeechTestController",
]
