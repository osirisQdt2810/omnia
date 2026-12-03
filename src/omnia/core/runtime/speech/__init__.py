"""The ``speech`` native runtime: local speech recognition and sentence vectors (ADR-005).

``sidecar.py`` is the add-on side (the runtime spec, starting the server, the embedder client);
``server/speech_server.py`` runs inside the managed venv, alone in its folder so nothing beside
it can shadow the packages it imports there.
"""
