"""The omnia-infer runtime's declaration: its pinned release, how it serves, and its token name.

omnia-infer is the maintainer's own OpenAI-compatible gateway (``3rdparty/omnia-infer``), installed
as an ADR-005 venv runtime and run in its managed mode (ADR-049): everything it fetches — the
llama.cpp builds, the models it is asked for, its token store and logs — lives under ``{home}``,
inside the venv, so uninstalling frees it all (ADR-029).

The release is pinned by URL AND digest: pip refuses an archive whose SHA-256 differs from the
``#sha256=`` fragment, so a re-tagged or tampered release cannot be installed under this name.
GitHub's source archives are byte-stable in practice but not by promise; a hash mismatch means
re-downloading and re-pinning, never dropping the digest. The ``3rdparty/omnia-infer`` submodule
points at the same tag, for reading the contract this code is written against.
"""

from __future__ import annotations

from omnia.core.language.i18n import Text
from omnia.core.system.native_runtimes.venvs import VenvSpec

#: The omnia-infer release this build drives (renamed from omnia-llm in 0.4.0; 0.4.1 checks a
#: Linux C library before any download and says ``glibc_too_old`` / ``engine_unusable`` instead
#: of falling back to another backend; 0.4.2 reports a setup job's percent without going
#: backwards; 0.5.0 runs each model in a mode of its own — ``selection.choices``,
#: ``selection.on_gpu``, ``PUT /setup`` per kind, ``POST /stop {"device"}`` — ADR-067; 0.5.1
#: refuses a ``model`` it does not serve with ``404 model_not_served`` instead of answering with
#: another model of the kind). **0.6.0** (ADR-071 to -076) moves every model-running algorithm
#: into omnia-infer itself, behind an explicit typed ``/admin`` + ``/v1`` API (one gateway
#: process; engines run in their own per-engine environments it owns, D3). The install is split
#: in two (D4): Local models **prepares** an engine's environment, and picking a model on its
#: endpoint in Keys fetches its weights. The 0.5 extras are gone — an engine's own requirements
#: install into its own env, never the gateway's — so ``PACKAGE`` below carries no ``[stt]``
#: (or any other extra) anymore. **0.6.1** fixes two proxy bugs found against a real server
#: (forwarded headers, case-insensitive multipart) and reports a model's real mode in
#: ``/v1/models``; no contract change. **0.6.2** fixes unpacking the standalone CPython build on
#: interpreters affected by gh-107845 (notably 3.10.12 and 3.11.4); no contract change either.
#: **0.6.3** records a lock's own package index (so an engine's install carries its PyTorch index
#: instead of assuming the default one) and drops machine-specific paths from a lock's header;
#: no contract change. **0.6.4** launches a vLLM-served model through its environment's own
#: Python rather than the console script; no contract change. **0.7.0** ships the client inside
#: the package (``omnia_infer.client``; Omnia vendors only it), answers ``/health`` with
#: ``{"status", "version"}``, and drops 0.5's aliases. Its CLI contract (0.7's ``cli.py``):
#: ``init --home H [--llamacpp-binary]`` (a home with no model; an older home is upgraded),
#: ``token adopt <name> --stdin [--admin]``, ``serve --home H
#: --exit-with-stdin``; every failure prints ``{"event": "error", "code", "message"}``.
#: **0.7.1** fixes an unknown ``model`` on any ``/v1/*`` route answering a bare 500: it is
#: now the same ``404 model_not_served`` every other refusal of that model already uses.
#: No contract change; the vendored client is unchanged between 0.7.0 and 0.7.1.
#: **0.7.2** never starts a model on a GPU another user's process holds (``[devices] exclusive``)
#: and makes vLLM's memory margin configurable; the client only gains two defaulted fields on
#: ``GpuInfo`` (``eligible``, ``eligibility``), so nothing Omnia sends or reads changes.
#: **0.7.3** names each model's ``family`` and ``size_label`` in ``/admin/models`` (two
#: defaulted fields on ``LibraryModel``): Local models → Models draws a family as one card
#: with a size control. An older server's models read as families of their own. **0.7.4** names
#: the sentence-embedding model "MiniLM". **0.7.5** makes a model's runtime its ENGINE's: every
#: size of a family on one engine is prepared (and removed) together, which the Models page's
#: family card acts on once per mode; and ``serve --models-dir`` keeps downloaded weights outside
#: the home (the add-on's ``user_files/models``). The client gains no field. **0.7.6** reads
#: weights as present once their pinned files are on disk. **0.8.0** drops the selection: there
#: is no ``/admin/selection`` and no served model any more. Every model whose weights are
#: installed for a mode, on a prepared environment, is usable; a request loads it on demand
#: (unloaded when idle or when room is needed), naming its mode in the ``X-Omnia-Mode`` header
#: while the body's ``model`` stays the bare id. An admin key downloads a model's weights with
#: ``POST /admin/models/{id}/fetch`` and removes them with ``DELETE ?part=weights``; any key
#: lists ``/admin/models`` (a use-only key sees what is installed, ``can_manage`` false), and
#: a model not installed in the mode asked for is ``404 model_not_installed``. **0.8.1** holds the
#: home with an OS file lock, so a lock left by a gateway that died never blocks a new one.
#: **0.8.2** reports each text model's context window (``context_tokens``) in ``/v1/models``.
#: **0.8.3** lets a server set each text model's window, parallel slots and KV-cache type
#: (``[context."<id>"]``), and placement counts the KV cache. **0.8.4** starts a model on the
#: managed llama.cpp build where the install unpacked it (and installs it on Windows). **0.9.0**
#: adds ``/metrics``, request ids and ``bench``; **0.10.0** admits up to each engine's own slots
#: (llama.cpp ``-np``, vLLM ``--max-num-seqs``), counts vLLM's real share of its card when
#: placing, and may run more than one replica of a model on a server with several GPUs.
#: **0.10.1** shows a replica's command line to an admin token only and answers an unhandled
#: error with its request id. **0.11.0** places and starts models through a node-agent
#: interface (in-process for now) and reads each engine's own load gauges; nothing changes on
#: the wire. **0.12.0** spreads requests over a model's replicas by prompt-prefix and session
#: affinity (only when several replicas may run), with a saturation detector in shadow mode.
#: **0.13.0** can run one agent process per GPU (``serve --agents per-gpu``, opt-in) that moves
#: a dead agent's models elsewhere; plain ``serve`` and the wire are unchanged. **0.13.1**
#: never routes to a replica whose waiting room is full while another has room. **0.14.0**
#: lets a gateway place models on other machines' agents (``[nodes]``, opt-in); without it
#: ``serve`` and the wire are unchanged. **0.15.0** routes from a published route table (and
#: adds the admin ``/admin/routes``); every routing decision and the wire are unchanged.
#: **0.16.0** adds tenancy (``[tenants]``, opt-in: fair turns, per-tenant limits answered
#: ``429 rate_limited``, the admin ``/admin/tenants``); without it ``serve`` is unchanged.
#: **0.17.0** adds cache-aware routing for a vLLM model with several replicas
#: (``[engines.vllm] kv_events``, opt-in); without it every route and the wire are unchanged.
#: **0.18.0** adds multi-process gateway workers (``[gateway] workers``, opt-in); the default
#: of one worker serves exactly as 0.17 did.
#: **0.19.0** lets the router tokenize prompts itself for cache-aware routing (opt-in: the
#: server-only ``[kv]`` extra with ``kv_events``); without it routes and the wire are unchanged.
#: **0.20.0** runs every Whisper model on Apple silicon's GPU in GPU mode (mlx-whisper); the
#: model ids, ``/v1`` and the vendored client are unchanged.
#: **1.0.0** freezes HTTP ``/v1``, the client, the CLI and the config keys (additive changes only
#: until a 2.0) and adds rolling upgrades (gateway-worker recycle, agent drain); a desktop
#: ``serve`` and the wire are unchanged.
#: **1.1.0** gives each text model a per-machine speed (estimated, then measured after a
#: prepare), runs Qwen3 4B on a Mac's GPU on vllm-metal, ships one kit per platform, and on a
#: server adds the Go gateway worker and the Rust KV keys; the client gains only the optional
#: ``speed`` field.
#: **1.1.1** sizes vllm-metal's KV cache with headroom (a 32768-token window failed to start)
#: and serves a shorter window where one is beyond the machine's memory; the client is unchanged.
#: **1.1.2** ships fused decode kernels for Qwen3 4B's MLX engine on a Mac (about 1.05x its
#: decode rate); the client is unchanged.
#: **1.1.3** ignores, with one warning at start, a ``[context]`` key the selected engine does not
#: use (a llama.cpp table kept after a Mac's GPU text moved to MLX stopped the gateway); the
#: client's ``ServerStatus`` gains ``warnings``, the lines ``GET /admin/status`` reports.
#: **1.2.0** adds Parakeet, Distil-Whisper, Moonshine and a sounds recogniser on a Mac; the
#: client gains ``capabilities`` on model rows and the transcription's phoneme fields
#: (``reference_text`` in, ``phonemes``/``reference_phonemes``/``phoneme_inventory`` out).
#: **1.3.0** scores candidate transcripts against a clip (``POST /v1/audio/score``, the
#: ``score`` capability) and lists a word's sound-alikes (``GET /v1/audio/neighbours``); the
#: client gains ``score`` and ``neighbours`` (Voice Answer's Bias recognition, ADR-113).
#: **1.4.0** lets the sounds recogniser score candidates by their phonemes (the ``score``
#: capability on ``wav2vec2-phonemes-large``); the client's scores gain ``phonemes``, ``heard``
#: and ``phoneme_inventory`` (Voice Answer's sounds Scoring model, ADR-118).
#: **1.5.0** transcribes live (``WebSocket /v1/audio/stream``, the ``stream`` capability with
#: ``stream_languages``, ``language_unsupported``); the client gains ``stream_transcription``,
#: ``TranscriptStream`` and a stdlib WebSocket (the Assistant's live transcription, ADR-120).
#: **1.5.1** gives a word with an apostrophe its phonemes when the dictionary lists it without
#: one ("D'oh" as "doh", "what's" as "what"), so a sounds score no longer floors it; the client
#: is unchanged.
#: **1.6.0** reads the text off a page (``POST /v1/ocr``, the ``ocr`` model kind, served by
#: ``pp-ocrv6-small``; Apple's Vision on a Mac); the client gains ``ocr`` and ``OcrPage``
#: (``OcrBlock``, ``OcrLine``, ``OcrWord``) and ``ApiPaths.OCR``.
#: **1.7.0** follows where a live recording is speech (``WebSocket /v1/audio/activity``, the
#: ``vad`` model kind, served by ``silero-vad`` on a CPU); the client gains ``stream_activity``,
#: ``ActivityStream`` and ``ApiPaths.AUDIO_ACTIVITY``.
#: **1.7.1** ends a model with the server that started it, knows its own processes on a shared
#: card, keeps softly spoken words, and lets Piper speak again; the client is unchanged.
#: **1.7.2** passes on an engine's refusal of an embeddings or image call (it was a 200 with nothing in
#: it), and a server that stood still for a moment loses no node; the client is unchanged.
#: **1.8.0** speaks Vietnamese again (``vieneu-tts-v3-turbo``, 25 voices, on a CPU), fetches Piper's
#: Vietnamese voice, and names no file of the server in an answer; the client is unchanged.
#: **1.9.0** serves TinyASR (``tinyasr-en-es-it-pt``), a small speech model for a CPU; the client is
#: unchanged.
VERSION = "1.9.0"
_ARCHIVE = f"https://github.com/osirisQdt2810/omnia-infer/archive/v{VERSION}.zip"
_SHA256 = "5418c90a7eef9a37cb26fcc6450e4ac6d38ae890af409b71923e4df05d5825e7"
#: The pip requirement: the tagged source archive, checked against its digest by pip itself.
#: One package, no extra and no separate client distribution (0.7 carries its client inside):
#: an engine's requirements install into its own environment, built by omnia-infer itself
#: (D3), never the gateway's.
PACKAGE = f"omnia-infer @ {_ARCHIVE}#sha256={_SHA256}"

#: The name of the one token Omnia adopts into omnia-infer's store (a persisted name, ADR-010).
TOKEN_NAME = "omnia"

#: The runtime's registered name: the venv folder, the ``runtime`` value on its endpoint, the
#: waker's key and the ``[omnia_infer]`` section in ``machine.toml`` (persisted, ADR-010).
NAME = "omnia_infer"
#: The same four names under omnia-llm 0.3 (ADR-010): read and migrated, never written again.
LEGACY_NAME = "omnia_llm"

SPEC = VenvSpec(
    name=NAME,
    section="llm",
    label=Text("omnia-infer (local)", "omnia-infer (chạy trên máy)"),
    pip_packages=(PACKAGE,),
    mode="server",
    # omnia-infer declares requires-python >= 3.10.
    min_python=(3, 10),
    size_hint=Text(
        "~200 MB; a model is downloaded when you install one in 🔑 Keys",
        "~200 MB; model chỉ được tải khi bạn cài nó trong 🔑 Key",
    ),
    server_argv=(
        "{python}",
        "-m",
        "omnia_infer",
        "serve",
        "--home",
        "{home}",
        # No model or mode: every installed model is usable, and a request loads it when it
        # first names it.
        "--host",
        "{host}",
        "--port",
        "{port}",
        # Downloaded weights live in the add-on's user_files/models (``OmniaInferRuntime``
        # fills it): outside the runtime's own folder, so an Update or an uninstall of the
        # runtime keeps them, and AnkiWeb updates never touch user_files.
        "--models-dir",
        "{models}",
        # Ends the gateway, its engines first, when Anki's end of the stdin pipe closes —
        # however Anki ended. The pipe is the one `SubprocessRunner.popen` holds open.
        "--exit-with-stdin",
    ),
    log_name="gateway.log",
)
