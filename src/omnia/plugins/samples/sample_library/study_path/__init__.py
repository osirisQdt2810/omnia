"""Study Path's engine: what opens when, across the note types of a bundle (ADR-107).

A bundle sample (Interview Prep) gives each member note type, and each card template of it, a
ROLE: Learning Quiz cards **learn** a topic, Interview Speaking's cards **practice** it, its Mock
card is the **mock** interview. Topics are tag paths (``topic::llm-serving::rag-basics``). A
practice note opens once every topic it is tagged with is learned (enough of that topic's learn
cards secure); a mock card once its topics are practiced. Waiting cards are suspended and
marked (custom data ``omsp``), released in teaching order under a daily cap per role.

The feature that runs it is ``features/study_path`` (a sample feature, ADR-040); this package
is what it runs, by what the code does:

- ``topics``: tag paths and the per-topic tallies (pure);
- ``rules``: secure bars, roles, the gate and the release plan (pure);
- ``sweep``: reading the collection, writing a plan as one undo step, and when sweeps run;
- ``report``: what the Study path map, its drawer and the unlock toast show (pure);
- ``decks``: Organise decks: where each card belongs, and the move.
"""
