"""Controllers for the AI settings window.

Each takes the shared :class:`~omnia.gui.ai_settings.context.AiSettingsContext` and exposes an
``ops() -> {op_name: handler}`` map the dialog assembles into its ``pycmd`` handler dict.

- ``account``: :class:`AccountController`, the Usage and Keys tabs and the playground.
- ``defaults``: :class:`DefaultsController`, Omnia's default models and the Auto-detect voices.
- ``endpoints``: :class:`EndpointController`, the learner's own endpoints.
- ``endpoint_setup``: :class:`EndpointSetupController`, setting up a self-hosted endpoint.
- ``native_runtime``: :class:`NativeRuntimeController`, the local engines.
- ``omnia_infer``: :class:`OmniaInferController`, the managed omnia-infer runtime.
- ``speech_test``: :class:`SpeechTestController`, the speech-recognition playground.
"""

from __future__ import annotations

from omnia.gui.ai_settings.controllers.account import AccountController
from omnia.gui.ai_settings.controllers.defaults import DefaultsController
from omnia.gui.ai_settings.controllers.endpoint_setup import EndpointSetupController
from omnia.gui.ai_settings.controllers.endpoints import EndpointController
from omnia.gui.ai_settings.controllers.native_runtime import NativeRuntimeController
from omnia.gui.ai_settings.controllers.omnia_infer import OmniaInferController
from omnia.gui.ai_settings.controllers.speech_test import SpeechTestController

__all__ = [
    "AccountController",
    "DefaultsController",
    "EndpointController",
    "EndpointSetupController",
    "NativeRuntimeController",
    "OmniaInferController",
    "SpeechTestController",
]
