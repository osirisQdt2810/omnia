"""The ways one question is answered, streamed as events (driven by ``service``).

The flow (ADR-047, ADR-070): the question is redacted and judged by the scope guard (a refusal,
small talk or a setup state is a ``Final`` with no model call), a model is chosen, a follow-up
is rewritten as a standalone search query (or read as a directive that answers the previous
question again, ADR-137), and the answer is written one of two ways — by a
tool-calling agent when the provider can call tools, in one call otherwise, each sent the
conversation's earlier turns as chat messages — then audited against every source it was shown.

Modules:

- ``answerer``: :class:`TurnRequest` and :class:`AnswerTurn`, what a way of answering needs
  and the ending every way shares.
- ``one_call``: :class:`WorkflowTurn`, the one-call answer over passages retrieved first (a
  subpackage: each way of answering is one).
- ``agentic``: :class:`AgentTurn`, the agent's answer: a small pack, read-only tools, the
  audit (a subpackage).
- ``draft_stream``: :class:`DraftStream`, what of a streaming answer may be shown yet.
- ``small_talk``: :class:`SmallTalk`, a friendly reply to "hi", "ok" or "cảm ơn".
- ``query_rewriter``: :class:`QueryRewriter`, a follow-up rewritten as a standalone search query
  by the model that answers, before retrieval.
- ``directives``: :class:`DirectiveReader`, a follow-up directive ("answer in Vietnamese",
  "shorter") that re-answers the previous question, and :class:`LanguageRequest`, the language
  a message asks its answer in (a subpackage, ADR-137).
- ``quick_asks``: :class:`QuickAsk`, a question the learner keeps to ask about the card on
  screen, and :class:`QuickAskBook`, their list (a subpackage, ADR-146).
- ``model_chat``: :class:`ModelChat`, a chat of messages (no tools) asked of any provider: the
  one-call answer and the rewrite.
- ``talk``: :class:`TalkPartner`, a conversation about a card in the language it teaches, which a
  feature opens (a subpackage).
- ``prompting``: what the model is sent, and how its answer is read back.

Callers import from the module that defines what they need: the ways of answering import
``grounding``, which imports ``prompting`` from here, so this ``__init__`` imports nothing.

Pure: no ``aqt``/``anki``.
"""
