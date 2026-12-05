"""Controllers for the AI settings window.

Each takes the shared :class:`~omnia.gui.ai_settings.context.AiSettingsContext` and exposes an
``ops() -> {op_name: handler}`` map the dialog assembles into its ``pycmd`` handler dict.
"""

from __future__ import annotations

from omnia.gui.ai_settings.controllers.account import AccountController
from omnia.gui.ai_settings.controllers.endpoint_setup import EndpointSetupController
from omnia.gui.ai_settings.controllers.native_runtime import NativeRuntimeController
from omnia.gui.ai_settings.controllers.omnia_infer import OmniaInferController
from omnia.gui.ai_settings.controllers.presets import FeaturePresetController
from omnia.gui.ai_settings.controllers.speech_test import SpeechTestController

__all__ = [
    "AccountController",
    "EndpointSetupController",
    "FeaturePresetController",
    "NativeRuntimeController",
    "OmniaInferController",
    "SpeechTestController",
]
