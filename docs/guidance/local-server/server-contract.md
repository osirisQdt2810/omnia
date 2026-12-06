# The server contract

What a model server has to do to work with Omnia. Stock OpenAI-compatible servers (vLLM,
Ollama, LM Studio, llama.cpp's server) already do the required part. The model `kind` is
Omnia's only addition. [omnia-infer](https://github.com/osirisQdt2810/omnia-infer) implements all
of it; this page matches its 0.5.0 release.

A server may start with no model at all: omnia-infer installed from Omnia does. It then lists no
model of that kind, answers a text or speech request with `501` (`not_configured`), and is given
its models through the setup API below.

`BASE` below is what the user types as **Base URL**, for example
`https://models.example.com/v1`.

## Authentication

Every request carries `Authorization: Bearer <token>`. Refuse a missing or wrong token with
`401` and this body:

```json
{"error": {"message": "invalid or missing API key", "type": "unauthorized"}}
```

Omnia shows `error.message` to the user, so write it as a sentence. A server that has no tokens
accepts any value, and its users type anything as the API key.

A server may give some tokens an **admin** scope: only those may change the server (its mode and
models, `PUT /setup` below). A valid token without it is refused with `403` and
`{"error": {"message": "…", "type": "forbidden"}}`; Omnia then shows the card's model rows
read-only and asks for an admin key. A `403` is not a wrong token: it must not count towards any
lockout of the address.

## Required

### `GET BASE/models`: what the model pickers offer

Omnia asks for this when a Keys card with a Base URL opens, after **Save**, and when the user
picks **Retry** in one of the card's model lists.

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
| `kind` | `"text"`, `"image"` or `"stt"` (speech recognition): the picker that offers it. When it is missing, as on stock servers, the model counts as text |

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

`model` is the model to answer with, never a hint. A server that does not serve it refuses the
request instead of answering with another speech model; omnia-infer (from 0.5.1) answers `404`
with `{"error": {"message": "…", "type": "model_not_served"}}`, its message naming the models it
serves, and Omnia shows that message. A reply whose `model` names another model than the one
sent is not shown: Omnia says the server isn't serving the model picked, and which one it serves.

### Lifecycle, at the server root (`BASE` without `/v1`)

For servers that start models on demand. Omnia calls `/settings` and `/stop` from the GPU row
of an endpoint's Keys card; the rest are for whoever runs the server, for example to warm a
model up before a study session.

| Request | Token | Answer |
|---|---|---|
| `GET /health` | not needed | `200 {"ok": true}`, and nothing else |
| `GET /status` | needed | `{"models": {…}, "devices": […], "time": "…"}`. Each entry of `models` is keyed by model id and holds `kind`, `engine`, `running`, `starting`, `device`, `idle_seconds` and `uptime_seconds` |
| `POST /warm` | needed | Optional body `{"kinds": ["text", "image"]}`, both by default. Answers `202 {"warming": [ids], "models": {…}}` at once, and starts those models in the background |
| `POST /stop` | needed | `200 {"stopped": true}` once every model is stopped. Omnia sends it for **■ Stop GPU now** |
| `GET /settings` | needed | `{"idle_timeout_minutes": 30, "default_idle_timeout_minutes": 30}`: how long an unused model keeps its GPU now, and the server's own default. Omnia reads it when the card opens, and gives up after 8 seconds |
| `PUT /settings` | needed | Body `{"idle_timeout_minutes": N}`, a whole number from 1 to 1440. Answers the same shape as `GET /settings`. Refuse anything else with `400 {"error": {"message": "…", "type": "bad_request"}}`; Omnia shows the message. Omnia sends it for **Apply** beside **Auto-stop after** |

A server that answers `404` to `/settings` or `/stop` has no remote control. Omnia then hides the
GPU row's buttons and says so, without treating it as an error.

### Models and mode, at the server root

For a server whose models Omnia may choose (omnia-infer 0.4 and later). Omnia draws each model row
of the card (a list beside **CPU | GPU**) from `GET /capabilities` and changes it through `/setup`.
A server that answers `404` to `/capabilities` keeps the card as it is. Reading needs any token; a
change needs an admin one. From 0.5 each model runs in a mode of its own: `selection.choices` names
each kind's `{"model", "mode", "runs_on", "viable"}` (speech a list of them), `selection.on_gpu` the
models that compute on a GPU, `PUT /setup` takes `{"model", "mode"}` per kind, `POST /stop` with
`{"device": "gpu"}` stops only the models on the GPU, and `PUT /settings` with `"device": "gpu"`
sets the GPU's own idle timeout (`GET /settings` adds `device_idle_timeout_minutes`). Omnia's GPU row
is usable only while `on_gpu` names a model.

| Request | Token | Answer |
|---|---|---|
| `GET /capabilities` | needed | `kinds` (`["text", "stt"]`); the machine's modes, `{"cpu"|"gpu": {"supported", "backend", "reason_code", "reason"}}`, where `reason_code` says why a mode cannot run (`no_gpu`, `driver_missing`, `driver_too_old`, `glibc_too_old`, `engine_unusable`, …) and is decided before anything is downloaded; `models[kind][mode]`, each `{"id", "size_mb", "needs_mib", "runs_on", "fits", "viable", "recommended", "default", "present"}`; `selection` (`{"mode", "text", "stt": [...]}`, and from 0.5 `choices` and `on_gpu`); `control`, for the token asking: `{"can_setup", "reason_code": "" | "not_admin" | "not_managed", "reason"}`; `mode_error` (`null`, or why the configured mode fell back to the CPU); `disk` (`{"free_mib"}`) |
| `GET /setup` | needed | `{"selection": {…}, "job": {"id", "state", "step", "name", "done", "total", "percent", "error", "error_code"}}`. `id` names the job, so Omnia knows the one it asked for when it ends. `state` is `idle`, `fetching`, `applying`, `loading`, `done`, `failed` or `cancelled`. While fetching, `step` is `engine`, `gpu_libs` (the CUDA libraries, on an NVIDIA GPU) or `model`; `percent` only grows, is `-1` while there is nothing to count, and stays at 99 until `done`. Omnia asks about once a second while a job runs |
| `PUT /setup` | admin | Body `{"mode"?: "cpu" | "gpu", "text"?: "<id>" | "", "stt"?: ["<id>"], "load"?: true}`, or from 0.5 `{"text"?: {"model", "mode"}, "image"?: {"model", "mode"}, "stt"?: [{"model", "mode"}], "load"?: true}`; what is left out is kept. Answers `202` and the `GET /setup` body, then downloads what is missing and loads it. Refusals: `400` (`bad_request`, `unsupported_mode`, `engine_unusable`, `unknown_model`, `wrong_kind`, `engine_missing`, `unavailable`), `403` (`forbidden`), `409` (`busy`, `not_managed`), `507` (`disk_full`, its message saying how much is needed and free). A job that fails later says why in `job.error_code`: `fetch_failed`, `disk_full`, `apply_failed`, `drain_timeout`, `load_failed`, `engine_unusable`, `cancelled` or `failed` |
| `DELETE /setup/job` | admin | Cancels the job's download; nothing changes. `409` (`no_job`, `too_late`) once there is none to cancel |

Omnia shows every refusal and every failed job by its code, with the server's message kept
(`disk_full` keeps the sizes).

## Errors and timing

| Answer | What Omnia does |
|---|---|
| `401` | Shows the message: the token is wrong |
| `429` with `Retry-After` | Waits (at most 8 seconds) and tries again |
| `503` with `Retry-After` | Tries `GET /models` again. A generation shows the message and is **not** sent again, since a 5xx may mean it already ran |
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
- **Run test** on the **Text** tab answers, and so does the **Image** tab if you serve images, and
  the **Speech recognition** playground if you serve speech.
- The same card with a wrong **API key** is refused with your server's message.
