# Self-hosted models

Omnia can write and illustrate your cards, and recognise speech, with models running on a machine
you control (a GPU server, or your own Mac or PC) instead of a paid API. To Omnia, such a server is
one more endpoint: an address, a token, and the models it lists.

## How it works

```mermaid
flowchart LR
  A["Omnia in Anki"] -- "prompt + token, over HTTPS" --> S["Model server"]
  S -- "starts it on first use" --> T["Text model"]
  S --> I["Image model"]
```

1. When a field is generated, Omnia sends its prompt, built from your note, to the server
   together with your token.
2. The server turns away any request without a valid token before a model is touched.
3. If the model is not running, the server starts it. That first answer takes a minute or two;
   the ones after it are quick.
4. After a stretch with no requests (30 minutes by default) the server stops the model and gives
   its GPU or memory back.

## The easy way: omnia-infer on this computer

Omnia can install a ready-made server, omnia-infer, on the computer that runs Anki, start it, give
it a key and add its endpoint for you: **AI settings → Native runtimes → omnia-infer (local) →
Install**. The install downloads no model: you pick its text and speech models, and CPU or GPU, on
its card in **🔑 Keys** (**Models & mode**), and only what you pick is downloaded. It needs no cloud
account, and stops when Anki closes. See [AI settings](../ai-settings/README.md) for its buttons.

The rest of this page is about a server you run yourself, on this computer or another one.

## Connect Omnia to a server

You need two things from whoever runs the server: its **address**, ending in `/v1`, and a
**token**.

1. *Tools → Omnia* → the ⚙ button at the left of **AI** in the sidebar (**AI settings**) → **🔑 Keys** (see
   [AI settings](../ai-settings/README.md)).
2. Type a name for the endpoint (for example `my-gpu-box`) and press **Add endpoint**.
3. On its card, fill in **Base URL** (the address) and **API key** (the token).
4. The **Text model**, **Image model** and **Speech model** lists fill in with the models the
   server lists (if they say they could not load the list, check the address and token, then pick
   **Retry** in a list); pick one for each. Leave a list on **(not set)** if the server has no
   model of that kind. Press **Save**.
5. Open the **Text** tab next to **🔑 Keys** (or **Image**), set **Default model** to your
   endpoint and its model, type a prompt under **Test playground** and press **Run test**. An
   answer means it works.

Every field left on *(inherit)* now uses the endpoint. To use it for some fields only, pick it
in those rows of the Fields table instead.

The token is what grants access, so keep it to yourself. If someone else needs access, they
should get their own token, which can then be revoked without affecting yours.

### Free the GPU, or keep a model longer

Below the model boxes, the **GPU** row talks to the server itself:

- **■ Stop GPU now** stops every model running on the server at once and gives its GPU back,
  for example when you have finished studying and want the GPU for something else. The next
  request starts the model again, which takes a minute or two.
- **Auto-stop after [N] min** sets how long an unused model keeps the GPU before the server
  stops it (the server's default is usually 30 minutes; at most a day). Type the minutes and press
  **Apply**. The card shows the value in force each time it opens.

These need a server that supports them; omnia-infer does. With any other server the row says it
does not support remote GPU control, and everything else on the card works as before.

### Choose an omnia-infer server's models and mode

An omnia-infer server also says what its machine can run. Its card shows **Models & mode**: CPU and
GPU (GPU greyed out, with the reason, where it cannot run), and a **Text model** and a **Speech
model** list for the mode, recommended models first, each with its size and whether it is
downloaded.

- With the server's ordinary token, the line is for reading only and says "This key cannot change
  the server; paste an admin key".
- To change the server from Omnia, ask whoever runs it for an **admin token**, paste it into
  **Admin key (optional)** on the card and press **Save**. A pick then makes the server download
  and load the model, with the progress and **Cancel** shown on the card; the card's model boxes
  follow.
- An admin token can change what everyone using the server gets. Keep it private, and reach the
  server through Tailscale or an SSH tunnel rather than a public address.
- A server started from a config file written by hand shows its models read-only: "This server
  runs a hand-written config"; they are changed in that file.
- An omnia-infer older than 0.4 shows the line for reading only.

## Coming from the single Self-hosted card

Earlier versions had one built-in card for this, **Self-hosted / OpenAI-compatible**. It is
gone: every server is now an endpoint you add by name, and you can add as many as you need.

If you had filled that card in, there is nothing to do. The first time the new version starts,
the card becomes an endpoint called **Self-hosted** (**Self-hosted 2** if you already had one by
that name) with the same address, token and models. If the card was your default model, the
endpoint now is, and fields that used the card use the endpoint. Each computer converts its own
card, because the address and token are kept on that computer.

Converting rewrites `providers.toml` without its comments. Omnia first keeps the file as it was,
as `providers.toml.pre-022` in the config folder's `.secrets`. Copy back the notes you want from
it; putting the whole old file back means entering the endpoint's token again.

A card that was never filled in is simply gone. A field that still names it tells you to add an
endpoint: add one as above, then pick it for that field or as the default model.

## Run your own server

[omnia-infer](https://github.com/osirisQdt2810/omnia-infer) is a ready-made server for Omnia. Pick
the guide for the machine it will run on:

| Machine | Guide | What you get |
|---|---|---|
| This computer, installed from Omnia | [AI settings](../ai-settings/README.md) | The text and speech models you pick, on the CPU or the GPU |
| Mac with Apple Silicon | [Mac](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/apple.md) | A small text model |
| Linux with an NVIDIA GPU | [NVIDIA](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/nvidia.md) | A text model and an image model sharing one 24 GB GPU |
| Linux with an AMD GPU | [AMD](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/rocm.md) | Preview, not yet tried on AMD hardware |
| Any computer | [CPU](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/cpu.md) | A small text model |

Each guide ends with the Base URL, token and model names to enter above.

Any server that speaks the OpenAI API works too, for example Ollama, LM Studio, llama.cpp's own
server or vLLM. Use its address ending in `/v1`; if it does not use tokens, type anything as the
API key. Its card's model lists fill in with its models in the same way.

## Develop and integrate

To change models, or to work on the server itself, run it on the computer you develop on:

1. Start omnia-infer there (the Mac and CPU guides take a few minutes).
2. Add an endpoint for it in Omnia as above, with its local address, for example
   `http://127.0.0.1:8731/v1` for the Mac setup.
3. After each change, restart omnia-infer, then press **Save** on its card (its model lists ask
   the server again) and **Run test** in Omnia.

Omnia needs no change, no restart and no new code for any of this: it only knows the address,
the token and the model names.

- **Change or add models:** [omnia-infer's models guide](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/models.md).
  A model you add shows up in the card's model lists under the name you gave it.
- **Build your own server:** [the server contract](server-contract.md) lists every request Omnia
  makes and what it expects back.

## When it fails

| You see | What it means |
|---|---|
| *invalid or missing API key* (401) | The token is wrong or was revoked; ask for a new one |
| *too many wrong tokens* (429) | Too many wrong tokens came from your address; wait 15 minutes |
| *no device has … free* (503) | Every GPU on the server is busy right now; try again later |
| The first answer takes a minute or two | The model was not running and is starting; the next answers are fast |
| The card's model lists say they could not load the list | Check the Base URL and the token, press **Save**, or pick **Retry** in a list |
| An image field fails but text works | The endpoint has no image model: pick one under **Image model**, or use another provider for images |
| *no text model is set up on this server yet* (501) | The server has no model of that kind chosen. On an omnia-infer, pick one under **Models & mode** (with an admin key), or ask whoever runs it |
| **Models & mode** says "paste an admin key" | The token may use the server but not change it; see "Choose an omnia-infer server's models and mode" |
