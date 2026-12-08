# Self-hosted models

## How to use

Use models on a machine you run instead of a paid service.

- To Omnia, such a server is an [endpoint](../glossary/README.md#endpoint): an address, a key, and the models it serves.
- The easiest one is [omnia-infer](../glossary/README.md#omnia-infer) on this computer: see [omnia-infer](../ai-settings/omnia-infer.md).
  Its downloaded model [weights](../glossary/README.md#weights) are kept in the add-on's `user_files/models` folder.
- Any server that speaks the OpenAI API works too: Ollama, LM Studio, llama.cpp's server, vLLM.

You connect to a server someone gave you an address and a key for.

1. **Add an endpoint.** *AI settings* → **🔑 Keys** → type a name under the cards → **Add endpoint**.

   ![🔑 Keys: a name typed beside Add endpoint](images/01-add.png)

2. **Fill in its card.** **Base URL** is the address, ending in `/v1` (such as
   `http://<server>:8000/v1`). **[API key](../glossary/README.md#api-key)** is the key. Press **Save**.
   - **Text model**, **Image model**, **Speech model**, **Sound model** and **Sentence
     embedding model** then list what the server serves.
   - On an omnia-infer, each list holds the models its operator [prepared](../glossary/README.md#prepare) for one mode, with
     **CPU | GPU** beside it; each says **Ready** or what picking it downloads.
   - Leave a list on **(not set)** when the server has no model of that kind.
   - A server without keys takes anything as **API key**.
   - If it is this computer's omnia-infer (its address from **[Native runtimes](../glossary/README.md#native-runtimes)**), the card says
     **This is this computer's omnia-infer**.

   ![The endpoint's card: Base URL, API key and its model lists](images/02-card.png)

3. **Use it.** On **Text**, pick your endpoint as **[Provider](../glossary/README.md#provider)** (by its own name — your own endpoints
   come first in the list), then its **Model**, and **Save**. Or give it to one feature only: its
   **Model** row → your endpoint.
4. **Try it.** Press **Run test**. The first answer can take a minute or two while the model starts.

### Change an omnia-infer server's models

1. **Get an admin key** from whoever runs the server. If your **API key** is one already, skip to
   step 3.
2. **Paste it** into **Admin key (optional)** on the card, and press **Save**.
3. **Pick on each model row, then Save.** Press **CPU** or **GPU** on the row, then pick its model.
   Nothing is sent until you press **Save**: the card says **Not saved yet** and what Save will
   download. After **Save**, the server downloads the missing weights, then loads the model; the
   card shows the progress under the rows, with **Cancel**.
   - Each row keeps its own mode: text on the GPU, speech on the CPU, say.
   - The lists hold only what the server's operator prepared on it: Omnia never prepares a model
     on another machine. A missing model is the operator's to prepare.
   - Without an admin key, a row offers only what the server serves, and the card says
     "paste an admin key to choose its models".
   - The **GPU** row frees the GPU (**■ Stop GPU now**) or sets **Auto-stop after** N minutes. It is
     blurred while no model of the card runs on the GPU.

   ![The endpoint's card: each model row with CPU or GPU, what it serves, and a download in progress](images/05-model-rows.png)

## Watch out

- **The key is the access.** Keep it to yourself; each person should get their own.
- **An admin key changes the server for everyone.** Reach such a server through Tailscale or an SSH
  tunnel, never a public address.
- **The endpoint is per computer; choices sync.** Add the [endpoint](../glossary/README.md#endpoint) on each computer that uses it.
- **The old Self-hosted card is now an endpoint** called **Self-hosted**, with the same address, key
  and models.
- **A server set up from a hand-written config shows its models read-only.** They change in that file.
- **Omnia needs omnia-infer 0.7 or newer.** An older server says so on its card and is not used.

## When something looks wrong

| You see | What to do |
|---|---|
| *invalid or missing API key* (401) | The key is wrong or was revoked. Ask for a new one. |
| *too many wrong tokens* (429) | Too many wrong keys came from your address. Wait 15 minutes. |
| *no device has … free* (503) | Every GPU on the server is busy. Try again later. |
| The first answer takes a minute or two | The model was starting. The next answers are fast. |
| The model lists say they could not load the list | Check **Base URL** and **[API key](../glossary/README.md#api-key)**, press **Save**, or open the list again (each time it opens, it asks afresh). |
| An image [field](../glossary/README.md#field) fails but text works | The server has no image model. Pick one under **Image model**, or use another [provider](../glossary/README.md#provider). |
| *no text model is set up on this server yet* (501) | On an [omnia-infer](../glossary/README.md#omnia-infer), pick one on the card's **Text model** row (admin key) and **Save**, or ask whoever runs it. |
| "… is not [prepared](../glossary/README.md#prepare) on this server: its operator prepares models on the server" | Ask whoever runs the server to prepare that model, or pick one its list offers. |
| "Nothing prepared on this server yet" | Its operator has prepared no model yet. Ask them to. |
| "This server's omnia-infer is too old: Omnia needs omnia-infer 0.7 or newer" | Ask whoever runs it to update omnia-infer. |
| The card says "paste an admin key to choose its models" | Your key may use the server but not change it. See *Change an omnia-infer server's models*. |
| Every row reads **(none)** and the card says **No model chosen yet** | The server serves no model yet. Pick one per row (admin key), then **Save**. |

## Where

- *AI settings* → **🔑 Keys** → **Add endpoint**.
- Run [omnia-infer](../glossary/README.md#omnia-infer) on a server: [Mac](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/apple.md),
  [Windows](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/windows.md),
  [NVIDIA](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/nvidia.md),
  [AMD](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/rocm.md),
  [CPU](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/cpu.md).
- Change or add a server's models: [omnia-infer's models guide](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/models.md).
- Build your own server: [the server contract](server-contract.md).
