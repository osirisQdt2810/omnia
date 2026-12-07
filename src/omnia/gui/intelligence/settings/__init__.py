"""The AI settings window: an Omnia-level dialog, not a plugin's.

Provider choice, keys, usage, the playground and the native runtimes are shared by every AI
feature (Smart Notes, Phrase Check, and the speech features to come), so they live in one
window reached from the AI category of the settings page. It is not a FeaturePlugin: there is
nothing to switch on, and it must work with every AI feature switched off.

Modules:

- ``catalog_inputs``: What a live settings context contributes to the provider catalog.
- ``context``: The shared service context handed to every AI settings controller.
- ``dialog``: The AI settings as a window of its own, for the callers that still open it as one.
- ``document``: Pure builders for the AI settings window: its page, and the native-runtime
  decisions.
- ``page``: The AI settings page: provider choice, keys, usage, the playground and native
  runtimes.
"""
