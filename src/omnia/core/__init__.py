"""Omnia core — the shared seams every feature plugin sits on.

This package is feature-agnostic: it must never import from ``omnia.plugins``. See
``.claude/CLAUDE.md`` (the four shared seams) and ``.claude/CONVENTIONS.md`` Part 2.

The root holds the plugin framework and nothing else:

- ``registry``: ``COMPONENT_REGISTRY`` and ``@register``, one id namespace (ADR-063);
- ``plugin``: the component contract (:class:`Component`, :class:`FeaturePlugin`) and the
  :class:`PluginContext` each component is handed;
- ``manager``: :class:`PluginManager`, the enable/disable lifecycle.

Everything else sits in one of six groups (ADR-077), each named for what its code is about:

- ``components``: what every component is built with: sections, services, config, logs;
- ``language``: the words Omnia reads and shows: i18n, note text, guides;
- ``system``: Anki and the machine underneath: Anki shims, concurrency, network, native runtimes;
- ``intelligence``: models and what Omnia builds on them: providers, the Assistant, speech;
- ``reviewer``: the reviewer seams: the ease pipeline, the web injector, the bottom bar;
- ``sync``: pulling part of one machine's Omnia setup onto another (ADR-020).
"""
