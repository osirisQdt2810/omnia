"""omnia-infer: self-hosted models behind one lazy, token-guarded, OpenAI-compatible gateway,
built for the Omnia Anki add-on and usable by any client.

The way of a request, one folder per station; an import goes down this list only
(``tests/architecture/test_layers.py``):

    bootstrap/    the commands, and what each process is made of
    gateway/      the front door: who may ask, how much; sends the request, streams the answer
    coordinator/  what runs where: queues, devices, loading, unloading
    agent/        one machine's hands: starts, watches and stops engine processes
    router/       which running copy of a model is the best one for a request; sends nothing
    library/      which models exist, and which are installed
    engines/      one folder per engine: what the gateway knows of it, and its worker/, which runs
                  inside the engine's own environment
    core/         what all of them stand on; core/contracts/ is what the boxes say to each other
    client/       the API contract and an HTTP client, stdlib only: imports nothing of the rest
    cli.py, __main__.py  the ``omnia-infer`` command (``python -m omnia_infer``)
    envs.py       the environment knobs (``envs.NAME``, read lazily), stdlib only: every folder may
                  import it

See CONTRIBUTING.md ("Code layout") for the whole tree. This file imports nothing: it is copied
into every engine environment, and Omnia vendors it with ``client/``.
"""

__version__ = "1.9.0"
