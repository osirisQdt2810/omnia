"""The ways one question is answered, streamed as events (driven by ``service``).

The flow (ADR-047, ADR-070): the question is redacted and judged by the scope guard (a refusal,
small talk or a setup state is a ``Final`` with no model call), a model is chosen, and the
answer is written one of two ways — by a tool-calling agent when the provider can call tools,
in one call otherwise — then audited against every source it was shown.

Modules:

- ``turn``: :class:`TurnRequest` and :class:`AnswerTurn`, what a way of answering needs
  and the ending every way shares.
- ``one_call``: :class:`WorkflowTurn`, the one-call answer over passages retrieved first.
- ``agentic``: :class:`AgentTurn`, the agent's answer: a small pack, read-only tools, the
  audit.
- ``draft_stream``: :class:`DraftStream`, what of a streaming answer may be shown yet.
- ``small_talk``: :class:`SmallTalk`, a friendly reply to "hi", "ok" or "cảm ơn".
- ``follow_up``: :class:`FollowUp`, how a question leans on the thread before it: its topics,
  its words, the passages the last answer cited, the history the prompt shows.
- ``prompting``: what the model is sent, and how its answer is read back.

Callers import from the module that defines what they need: the ways of answering import
``grounding``, which imports ``prompting`` from here, so this ``__init__`` imports nothing.

Pure: no ``aqt``/``anki``.
"""
