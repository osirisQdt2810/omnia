"""The sample features more than one sample uses.

A sample never depends on another one (ADR-108): what two of them declare lives here, and
imports neither. Which note types a feature is on, and with which settings, is each sample's manifest.

- ``study_path``: opens practice, then the Mock card, once their topics are learned (ADR-107);
- ``conversation_view``: the whole conversation around a card (id ``thread_view``, ADR-040);
- ``step_through``: a long answer asked part by part on the front, graded from its parts;
- ``lesson_walk``: Idea by Idea, a card asked in steps (an IELTS lesson's ideas, a film scene's
  lines), each timed and heard as a card is (ADR-152);
- ``teacher_note``: Teacher's Note, a text model's ticks and advice on an answer in the learner's
  own words, which a lesson card shows (IELTS Speaking now; Writing and Interview Prep next).
"""
