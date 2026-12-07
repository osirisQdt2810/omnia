"""Google Gemini as an LLM provider: AI Studio and Vertex AI, and their shared tool wire.

- ``api``: :class:`GeminiProvider`, Gemini through the AI Studio API key;
- ``vertex``: :class:`GeminiVertexProvider`, Gemini through Vertex AI (a service account);
- ``tool_wire``: chat with tools on Gemini's wire (function calling).

Each provider registers itself when its module is imported (``providers/llm/__init__``
imports them in order).
"""
