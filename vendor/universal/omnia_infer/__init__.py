"""omnia-infer: self-hosted models behind one lazy, token-guarded, OpenAI-compatible gateway,
built for the Omnia Anki add-on and usable by any client.

The layers, lowest first; a layer imports only itself and the layers below it
(``tests/architecture/test_layers.py``):

    core/                L0 · infrastructure: the registry, the error base, the home, processes
    devices/             L1 · where a model can run: this machine, its devices, what it allows
    inference/bench/     L1 · measuring an OpenAI-compatible endpoint; imports only core and
                         client
    inference/engines/   L2 · what an engine is (``@register_engine``)
    inference/catalog/   L2 · what may be downloaded, and what this server offers
    inference/agents/    L2 · the node-agent seam: NodeAgent, the in-process LocalAgent, the agent
                         protocol v1; coordinator/ and host/, its two sides, apart (this host's
                         agents and other machines' nodes alike)
    inference/install/   L3 · preparing an engine's env and fetching weights
    inference/serving/   L3 · running models (install and serving never import each other);
                         routing/ chooses a replica per request over the route table
                         (``omnia.routing.v1``), pure (stdlib, core, client), and never names
                         the coordinator (L15); quota/ is the gateway's side of tenants'
                         quotas (``omnia.quota.v1``) and replicas/fairness.py fair admission,
                         both pure (L16), apart from the coordinator's ledger (L15)
    server/services/     L4 · the application layer
    server/api/          L5 · HTTP only
    server/bootstrap/    L6 · how the process starts: the Container, the runner, the commands
    cli.py, __main__.py  L7 · the ``omnia-infer`` command (``python -m omnia_infer``)
    envs.py              the environment knobs (``envs.NAME``, read lazily; 1.1), stdlib only,
                         outside the chain: every layer may import it
    workers/             ENGINE-SIDE: the engines' own processes, outside the chain
    client/              the API contract and an HTTP client, stdlib only, outside the chain:
                         every layer may import it, it imports nothing of the gateway
    envs.py              environment knobs read lazily (``envs.NAME``), stdlib only, outside
                         the chain: every layer may import it

See CONTRIBUTING.md ("Code layout") for the whole tree. This file imports nothing: it is copied
into every engine environment, and Omnia vendors it with ``client/``.
"""

__version__ = "1.5.0"
