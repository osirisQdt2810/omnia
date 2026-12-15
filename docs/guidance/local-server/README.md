# Self-hosted models

## How to use

Use models on a machine you run instead of a paid service.

- To Omnia, such a server is an [endpoint](../glossary/README.md#endpoint): an address, a key, and the models it has.
- The easiest one is [omnia-infer](../glossary/README.md#omnia-infer) on this computer: see [omnia-infer](../ai-settings/omnia-infer.md).
  Its downloaded model [weights](../glossary/README.md#weights) are kept in the add-on's `user_files/models` folder.
- Any server that speaks the OpenAI API works too: Ollama, LM Studio, llama.cpp's server, vLLM.

You connect to a server someone gave you an address and a key for.

1. **Add an endpoint.** *AI settings* → **🔑 Keys** → type a name under the cards → **Add endpoint**.

   ![🔑 Keys: a name typed beside Add endpoint](images/01-add.png)

2. **Fill in its card.** **Base URL** is the address, ending in `/v1` (such as
   `http://<server>:8000/v1`). **[API key](../glossary/README.md#api-key)** is the key. Press **Save**.
   - **Text model**, **Image model**, **Speech model**, **Sound model** and **Sentence
     embedding model** then list the models the server has.
   - On an omnia-infer, each list holds the models [installed](../glossary/README.md#installed-model) on it for one mode, with
     **CPU | GPU** beside it and each model's size. If the server lets your key download models,
     it also lists the models you can install there, each with **⬇ Download** and its size.
   - Leave a list on **(not set)** when the server has no model of that kind.
   - A server without keys takes anything as **API key**.
   - If it is this computer's omnia-infer (its address from **[Local models](../glossary/README.md#local-models)**), the card says
     **This is this computer's omnia-infer**.

   ![The endpoint's card: Base URL, API key and its model lists](images/02-card.png)

3. **Use it.** On **Text**, pick your endpoint as **[Provider](../glossary/README.md#provider)** (by its own name — your own endpoints
   come first in the list), then its **Model**, and **Save**. Or give it to one feature only: its
   **Model** row → your endpoint.
4. **Try it.** Press **Run test**. The first answer can take a minute or two while the model starts.

### Install or remove an omnia-infer server's models

1. **Check what your key may do.** A card has one key, its **API key**, and the server decides
   what that key may do. The card says it under the rows: **This key can download and remove
   models**, or **This key can use installed models only**. For the second, ask whoever runs the
   server for a key that may, paste it as **API key**, and press **Save**.
2. **Install: pick a model marked ⬇ Download, then Save.** Press **CPU** or **GPU** on the row,
   then pick its model. Nothing is sent until you press **Save**: the card says **Not saved yet**
   and what Save will download. After **Save**, the server downloads the model; the card shows the
   progress under the rows, with **Cancel**. Once installed, the model is in every list that
   uses it.
   - Each row keeps its own mode: text on the GPU, speech on the CPU, say.
   - The lists hold only what the server's operator prepared on it: Omnia never prepares a model
     on another machine. A missing model is the operator's to prepare.
   - A model loads when a request first needs it, so its first answer is slow; the server unloads
     it again after a while unused.
   - The **GPU** row frees the GPU (**■ Stop GPU now**) or sets **Auto-stop after** N minutes. It is
     blurred while nothing is loaded on the GPU.
3. **Remove: press 🗑 on the model's row in the opened list.** Omnia asks first, naming each place
   that uses the model and what it becomes (Omnia's default, or nothing). The model is removed for
   CPU and GPU, and the card says how much it freed.

   With a key that can use installed models only, the lists show only what is installed on the
   server, with no **⬇ Download** and no 🗑.

   ![The endpoint's card: each model row with CPU or GPU, the installed models, and a download in progress](images/05-model-rows.png)

### Which speech models to install

On an omnia-infer 1.2 or newer, a Mac with Apple Silicon can run more speech models. What works
best, measured on a 16 GB Mac:

| For | Install | Why |
|---|---|---|
| Voice Answer (short answers) | `whisper-small.en` on the **GPU** | it hears a single word best once Omnia tells it the expected answer, in under half a second |
| Answers in whole sentences, or in a European language | `parakeet-tdt-0.6b-v3` on the **CPU** | every sentence right, and very fast; it does not use the expected answer |
| The Pronunciation check's **Sounds** mode | `wav2vec2-phonemes-large` on the **CPU** | it hears sounds instead of words; pick it as **Sounds model** in Voice Answer |
| A Mac with 8 GB | `distil-whisper-small.en` on the **CPU** | less than 1 GB |

All of them fit beside each other on a 16 GB Mac. Only the Whisper models (and
`distil-whisper-small.en`) use the expected answer: Omnia sends it to those and to no other.

## Watch out

- **The key is the access.** Keep it to yourself; each person should get their own.
- **A key that can download and remove models changes the server for everyone.** Reach such a
  server through Tailscale or an SSH tunnel, never a public address.
- **The endpoint is per computer; choices sync.** Add the [endpoint](../glossary/README.md#endpoint) on each computer that uses it.
- **The old Self-hosted card is now an endpoint** called **Self-hosted**, with the same address, key
  and models.
- **A server set up from a hand-written config shows its models read-only.** They change in that file.
- **Omnia needs omnia-infer 0.8 or newer.** An older server says so on its card and is not used.

## When something looks wrong

| You see | What to do |
|---|---|
| *invalid or missing API key* (401) | The key is wrong or was revoked. Ask for a new one. |
| *too many wrong tokens* (429) | Too many wrong keys came from your address. Wait 15 minutes. |
| *no device has … free* (503) | Every GPU on the server is busy. Try again later. |
| The first answer takes a minute or two | The model was starting. The next answers are fast. |
| The model lists say they could not load the list | Check **Base URL** and **[API key](../glossary/README.md#api-key)**, press **Save**, or open the list again (each time it opens, it asks afresh). |
| An image [field](../glossary/README.md#field) fails but text works | The server has no image model. Pick one under **Image model**, or use another [provider](../glossary/README.md#provider). |
| *no text model is set up on this server yet* (501) | On an [omnia-infer](../glossary/README.md#omnia-infer), install one on the card's **Text model** row (with a key that can download models) and **Save**, or ask whoever runs it. |
| "This endpoint has not installed …" | The model was removed from the server. Pick another, or install it again on the card. |
| "… is not [prepared](../glossary/README.md#prepare) on this server: its operator prepares models on the server" | Ask whoever runs the server to prepare that model, or pick one its list offers. |
| "Nothing prepared on this server yet" | Its operator has prepared no model yet. Ask them to. |
| "This server's omnia-infer is too old: Omnia needs omnia-infer 0.8 or newer" | Ask whoever runs it to update omnia-infer. |
| The card says **This key can use installed models only** | The server lets your key use its models but not change them. See *Install or remove an omnia-infer server's models*. |
| The card says **Nothing installed yet** | No model is installed on the server. Install one per row (with a key that can download models), or ask its admin to. |

## Where

- *AI settings* → **🔑 Keys** → **Add endpoint**.
- Run [omnia-infer](../glossary/README.md#omnia-infer) on a server: [Mac](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/apple.md),
  [Windows](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/windows.md),
  [NVIDIA](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/nvidia.md),
  [AMD](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/rocm.md),
  [CPU](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/cpu.md).
- Change or add a server's models: [omnia-infer's models guide](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/models.md).
- Build your own server: [the server contract](server-contract.md).
