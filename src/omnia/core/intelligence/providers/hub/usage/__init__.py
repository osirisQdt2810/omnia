"""Self-tracked provider usage: swappable stores + recorders + recording provider wrappers.

Pure module — no Anki imports at top level. The add-on tracks LLM/TTS usage itself (calls +
rough in/out character counts and exact token counts per provider+model, and voice for sound) so the Account dialog
can show what is being used without depending on any provider's billing API.

The persisted aggregate is a ``{f"{kind}|{provider}|{model}": row}`` dict, where each row holds
``{kind, provider, model, calls, in_chars, out_chars, in_tokens, out_tokens, last_used_ts}``;
``provider`` is the configured id (``custom:<label>``). A sound row also has its ``voice``, which
ends its key. It is a small bounded map (one row per combination), so it lives behind a
:class:`UsageStore` as plain JSON-able data: the default :class:`CollectionUsageStore` keeps it in
the SYNCED collection config (``col.set_config`` under ``omnia:usage``), so usage rides along with
AnkiWeb sync and aggregates across a user's devices; :class:`JsonUsageStore` keeps it in a
device-local JSON file (the ``json`` backend). :func:`recorder._fold_call` is the single row-default + increment helper both recorders share.

Two recorders write the aggregate: :class:`JsonUsageRecorder` folds each call straight into its
:class:`UsageStore` under a lock (a synchronous read-modify-write, bg-thread-safe with the
file-backed store), while :class:`BufferedUsageRecorder` folds each call into a thread-safe
in-memory aggregate and flushes it to its store on the Qt main thread (coalesced), so a store
that isn't safe to touch off-thread — the collection (``col.set_config``) — is only written on
the main thread. The
:class:`RecordingLLMProvider` / :class:`RecordingTTSProvider` decorate a real provider so every
generation records a row; recording is best-effort and never raises into the call. A
process-wide default recorder is set once at bootstrap (a :class:`NullUsageRecorder` until then).

- ``store``: :class:`UsageStore` and its two homes.
- ``recorder``: the recorders and the process-wide default one.
- ``recording``: the provider decorators that record each call.
- ``sound_source``: :class:`SoundSource`, what a sound call is counted under.
- ``old_rows``: :class:`OldRows`, how a row an older build stored is read.

Callers import from this package. A test that patches something the package uses internally
patches the defining submodule.
"""

from omnia.core.intelligence.providers.hub.usage.old_rows import (
    CLASS_LABELS,
    OldRows,
    UsageKey,
)
from omnia.core.intelligence.providers.hub.usage.recorder import (
    BufferedUsageRecorder,
    JsonUsageRecorder,
    NullUsageRecorder,
    UsageRecorder,
    default_recorder,
    flush_default_recorder,
    set_default_recorder,
)
from omnia.core.intelligence.providers.hub.usage.recording import (
    RecordingLLMProvider,
    RecordingTTSProvider,
)
from omnia.core.intelligence.providers.hub.usage.sound_source import SoundSource
from omnia.core.intelligence.providers.hub.usage.store import (
    CollectionUsageStore,
    JsonUsageStore,
    UsageStore,
)

__all__ = [
    "CLASS_LABELS",
    "BufferedUsageRecorder",
    "CollectionUsageStore",
    "JsonUsageRecorder",
    "JsonUsageStore",
    "NullUsageRecorder",
    "OldRows",
    "RecordingLLMProvider",
    "RecordingTTSProvider",
    "SoundSource",
    "UsageKey",
    "UsageRecorder",
    "UsageStore",
    "default_recorder",
    "flush_default_recorder",
    "set_default_recorder",
]
