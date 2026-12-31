# The server contract

What a model server has to do to work with Omnia. Stock OpenAI-compatible servers (vLLM,
Ollama, LM Studio, llama.cpp's server) already do the required part. The model `kind` is
Omnia's only addition. [omnia-infer](https://github.com/osirisQdt2810/omnia-infer) implements all
of it, and its whole API is described by its own OpenAPI
document (`GET /openapi.json` on a running server, `docs/openapi.json` in its repository).

A server may start with no model at all: [omnia-infer](../glossary/README.md#omnia-infer) installed from Omnia does. It then lists no
model of that kind, answers a text or speech request with `501` (`not_configured`), and gets its
models [installed](../glossary/README.md#installed-model) through the `/admin` API below.

`BASE` below is what the user types as **Base URL**, for example
`https://models.example.com/v1`.

## Authentication

Every request carries `Authorization: Bearer <token>`. Refuse a missing or wrong token with
`401` and this body:

```json
{"error": {"message": "invalid or missing API key", "type": "unauthorized"}}
```

Omnia shows `error.message` to the user, so write it as a sentence. A server that has no tokens
accepts any value, and its users type anything as the [API key](../glossary/README.md#api-key).

A server may give some tokens an **admin** scope: only those may change the server (install and
remove its models, below). A valid token without it is refused with `403` and
`{"error": {"message": "…", "type": "forbidden"}}`; Omnia then shows the card's model rows
read-only and says the key can use installed models only. A card has one key: the server alone
says what it may do. A `403` is not a wrong token: it must not count towards any lockout of the
address.

## Required

### `GET BASE/models`: what the model pickers offer

Omnia asks for this when a Keys card with a Base URL opens, after **Save**, and each time the
user opens one of the card's model lists.

```json
{"object": "list", "data": [
  {"id": "qwen2.5-14b-instruct-awq", "object": "model", "kind": "text"},
  {"id": "sdxl-turbo", "object": "model", "kind": "image"},
  {"id": "whisper-small.en", "object": "model", "kind": "stt"}
]}
```

| Field | Meaning |
|---|---|
| `id` | The name Omnia shows, and sends back as `model` |
| `kind` | `"text"`, `"image"`, `"stt"` (speech recognition) or `"translate"` (a model made only for translation): the picker that offers it. When it is missing, as on stock servers, the model counts as text |

Answer from your configuration. This request must **not** start or load a model: the load when
a card opens gives up after 8 seconds and the others after 30, so it has to be quick.

### `POST BASE/chat/completions`: text fields

Omnia sends:

```json
{"model": "qwen2.5-14b-instruct-awq",
 "messages": [{"role": "system", "content": "…"}, {"role": "user", "content": "…"}],
 "temperature": 0.7,
 "max_tokens": 512,
 "response_format": {"type": "json_schema", "json_schema": {"name": "…", "schema": {}}}}
```

The `system` message, `max_tokens` and `response_format` may be absent. `response_format` is
sent only for structured tasks such as ✨ Auto-prompt; follow it, or at least answer with valid
JSON text. Omnia reads:

```json
{"choices": [{"message": {"content": "the answer"}}],
 "usage": {"prompt_tokens": 55, "completion_tokens": 7}}
```

`usage` is optional. When it is there, it feeds the Usage table.

## Optional

### Streamed answers: `"stream": true` on `POST BASE/chat/completions`

The Assistant shows its answer as it is written. It sends the same request as a text field with
two more keys:

```json
{"model": "…", "messages": […], "temperature": 0.3, "max_tokens": 700,
 "stream": true, "stream_options": {"include_usage": true}}
```

and the header `Accept: text/event-stream`. Answer with server-sent events, one
`chat.completion.chunk` per `data:` line, events separated by a blank line, and `data: [DONE]` at
the end:

```text
data: {"choices": [{"delta": {"content": "Auto Flip "}}]}

data: {"choices": [{"delta": {"content": "shows the answer"}}]}

data: {"choices": [], "usage": {"prompt_tokens": 900, "completion_tokens": 42}}

data: [DONE]
```

- The usage chunk is optional; when it is there, it feeds the Usage table once per answer.
- Lines that start with `:` are keep-alive comments and are skipped, as are `event:` and `id:`
  lines.
- An error that happens after the answer has started goes in a chunk as
  `{"error": {"message": "…"}}`; the Assistant shows it instead of the half-written answer.
- A server that does not stream at all may answer with the ordinary JSON reply above: the answer
  then appears all at once.
- A server that rejects `stream_options` with a `400` is asked once more without it.
- When the Assistant's Stop is pressed, the connection is closed: stop generating then.

### `POST BASE/images/generations`: image fields

Omnia sends:

```json
{"model": "sdxl-turbo", "prompt": "…", "size": "1024x1024", "response_format": "b64_json"}
```

and reads:

```json
{"data": [{"b64_json": "<base64 PNG or JPEG>"}]}
```

A server without this endpoint should list no image models.

### `POST BASE/audio/transcriptions`: speech recognition

The OpenAI upload (`multipart/form-data`): `file` (the recording, WAV in practice), `model`,
`response_format`, and optionally `language`. A server with no speech model set up answers `501`
with `{"error": {"message": "…", "type": "not_configured"}}`; a body it will not take, `413`. For a plain transcript Omnia sends
`response_format=json` and reads:

```json
{"text": "capital B.", "language": "en", "confidence": 0.958}
```

Only `text` is required; `confidence` (0 to 1) is shown when present. For word data (the speech
playground, Voice Answer's Pronunciation check) Omnia sends `response_format=verbose_json` with
`timestamp_granularities[]=word` and reads `words`:

```json
{"text": "capital B.", "words": [{"word": "capital", "start": 0.0, "end": 0.42, "probability": 0.97}]}
```

`probability` is optional. A server that refuses `verbose_json` with a `400` is asked again with
`json`, and its words are shown without timing.

`model` is the model to answer with, never a hint. A server that does not have it refuses the
request instead of answering with another speech model; [omnia-infer](../glossary/README.md#omnia-infer) answers `404`
with `{"error": {"message": "…", "type": "model_not_installed"}}`, and Omnia says the model is not
installed on that endpoint. A reply whose `model` names another model than the one sent is not
shown: Omnia says which model the server answered with instead of the one picked.

### The mode of a request: the `X-Omnia-Mode` header

An omnia-infer endpoint runs a model on the CPU or the GPU. Omnia sends the mode picked with the
model as the header `X-Omnia-Mode: cpu` or `X-Omnia-Mode: gpu` on every inference request (text,
image, speech recognition, sound, sentence embedding, text in pictures); the body's `model` stays the model's own id.
A request without the header runs where the server chooses. A plain OpenAI-compatible server
ignores the header.

A model is loaded when a request first needs it. While it loads, omnia-infer answers `503`
(`model_not_ready`) with `Retry-After`, and Omnia says the model is still loading.

### Models, modes and the GPU, at the server root (`BASE` without `/v1`)

For a server whose models Omnia may install: omnia-infer 0.8 and later. Omnia draws each model
row of an endpoint's card (a list beside **CPU | GPU**) from these routes, installs a model through
its `fetch` route and removes one with `DELETE`. Reading needs any token; a change needs an admin
one. Omnia reads `GET /health` first: a server that does not answer it as an omnia-infer is a plain
OpenAI-compatible server, and its card keeps its plain lists, with no mode. An omnia-infer older
than 0.8 (its `/health` names an older version, or none) is said to be too old, and none of its
`/admin` routes is asked.

A model is **[prepared](../glossary/README.md#prepare)** on a server before it can be installed there: its runtime (the environment
it needs) is installed for a mode. Preparing is the operator's: on a learner's own computer,
Omnia's **[Local models](../glossary/README.md#local-models)**; on any other server, its operator, with omnia-infer's own command line.
Omnia never prepares a model on a remote server, and installing never prepares one. Installing
downloads the model's [weights](../glossary/README.md#weights) for a mode; a request naming it in
that mode then loads it.

| Request | Token | Answer |
|---|---|---|
| `GET /health` | not needed | `200 {"status": "ok", "version": "0.8.0"}`: the server's own version |
| `GET /admin/machine` | needed | The machine: `os`, `arch`, `cpu`, `ram_mib`, `gpus`, and `mode_support`, `{"cpu"|"gpu": {"supported", "reason_code", "reason"}}`. Omnia shows its own words for each `reason_code` (`no_gpu`, `driver_missing`, `driver_too_old`, `glibc_too_old`, …), never the server's sentence |
| `GET /admin/models` | needed | `{"models": [...], "disk": {...}, "can_manage"}`: each model's `id`, `kind`, `name`, `size_mib`, `installed_mib` and `modes`, per mode `{"supported", "installed", "loaded", "weights_mib", …}`. `can_manage` says whether the token asking may install and remove. Omnia lists a model in a mode when it is `installed` there, with its size; for a token that may install, it also lists each `supported` one not installed, marked **⬇ Download** and its size |
| `POST /admin/models/{id}/fetch` | admin | Body `{"mode": "cpu"}` or `{"mode": "gpu"}`. Answers `202` and a job (`{"id", "kind": "fetch", "state", "percent", …}`) that downloads the model's weights for that mode. Refused before anything changes with `409 model_not_prepared` (Omnia says where it is prepared: **Local models** on this computer, the operator elsewhere) |
| `DELETE /admin/models/{id}?part=weights` | admin | Removes the model's weights for every mode, unloading it first. Answers `202` and a job (`"kind": "remove"`) whose `freed_mib` says what it freed |
| `GET /admin/jobs`, `GET /admin/jobs/{id}` | needed | The jobs, each `{"id", "kind", "target", "state", "percent", "message", "error_code"}`; `kind` is `prepare`, `fetch` or `remove`, and `state` is `queued`, `running`, `done`, `failed` or `cancelled`. Omnia asks about once a second while one runs |
| `DELETE /admin/jobs/{id}` | admin | Cancels the job |
| `GET /admin/settings`, `PUT /admin/settings` | needed | `{"idle": {"minutes", "by_device": {"gpu": N}}, "queue": {…}}`: how long an unused model stays loaded, from 1 to 1440 minutes. Omnia sets the GPU's own one for **Apply** beside **Auto-stop after** |
| `POST /admin/stop` | needed | Body `{"device": "gpu"}` stops only the models on the GPU (`null`: every one). Omnia sends it for **■ Stop GPU now** |

Omnia shows every refusal and every failed job by its code (`disk_full` keeps the server's sizes),
and never by an engine's name.

## Errors and timing

| Answer | What Omnia does |
|---|---|
| `401` | Shows the message: the token is wrong |
| `429` with `Retry-After` | Waits (at most 8 seconds) and tries again |
| `503` with `Retry-After` | Tries `GET /models` again. A generation shows the message and is **not** sent again, since a 5xx may mean it already ran (for `model_not_ready`: the model is still loading) |
| Any other `4xx` or `5xx` with `{"error": {"message": "…"}}` | Shows the message |

Omnia waits **60 seconds** for an answer, and makes up to **3 attempts** when a request times
out or the connection drops. If your model takes longer than that to start, keep the request
(or the next attempt) waiting until the model is ready rather than failing it. A model that
starts in 90 seconds is then answered on the second attempt.

Put a server that is not on `localhost` behind HTTPS, and give every user a token.

## Checking your server

Add an endpoint for it in Omnia ([how](README.md)), then:

- The card's model lists offer your models, each in the right list: text models under **Text model**,
  image models under **Image model**, speech models under **Speech model**.
- **Run test** on the **Text** tab answers, and so does the **Image** tab if you have an image
  model, and the **Speech** playground if you have a speech model.
- The same card with a wrong **[API key](../glossary/README.md#api-key)** is refused with your server's message.
