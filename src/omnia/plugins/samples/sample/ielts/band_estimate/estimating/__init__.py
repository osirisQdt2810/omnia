"""Estimating IELTS bands from what the learner wrote or said (pure; ADR-145).

- ``criteria``: The criteria of a skill, and which of them a text can be judged on.
- ``answer``: The learner's answer with its task, its word count, and when it is refused.
- ``prompt``: The request sent to the text model.
- ``reply``: The model's reply read, checked and rounded.

Pure: no ``aqt``/``anki`` import, and no provider: the caller sends the request.
"""
