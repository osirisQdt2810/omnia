# omnia-infer (local)

## How to use

Runs AI models on this computer — text, speech recognition, voices, sentence embedding, text in
pictures — with no cloud account and no paid key.

You install it, add it in **🔑 Keys** as an [endpoint](../glossary/README.md#endpoint), download the models you will use on that card,
and use it like any other [provider](../glossary/README.md#provider). **Local models** is the catalog of what this computer can run;
**🔑 Keys** is the one place models are downloaded and removed.

1. **Install it.** *AI settings* → **[Local models](../glossary/README.md#local-models)**. Before it is installed, the page is one
   card, **Run AI models on this computer**: press **Install omnia-infer**.
   - About 200 MB. No model is downloaded yet.
   - The row that appears shows each step; **Cancel** stops the install and removes what it
     downloaded.

   ![Local models: the Run AI models on this computer card, with Install omnia-infer](images/o01-install.png)

2. **Read the catalog.** Once it runs, **Models** lists every model this computer can run,
   one kind at a time: pick a tab, **Text**, **Image**, **Speech**, **Voices**,
   **Sentence embedding**, **Text in pictures** or **Voice activity** (only kinds this computer can run have a tab). It opens on **Text**.
   - The first lines say what this computer is (its cores, memory and GPU) and the disk used by
     runtimes and model [weights](../glossary/README.md#weights).
   - Each model shows its size, its licence and language, a badge per mode (**CPU ✓**, **GPU ✓**,
     outlined in green where it is installed) and its state: **Installed (CPU, GPU)**, or **Not
     installed** with where to download it.
   - Sizes of one model share one card: **Qwen3 Instruct** has **1.7B** and **4B**, **Whisper** has
     **tiny** to **large-v3-turbo**. Click a size (or use the arrow keys) to see its size, its
     licence, its badges and its state. The card opens on the size loaded now (else one already
     installed, else the recommended size, else the smallest).
   - The catalog has no buttons: models are downloaded and removed on the endpoint's card in
     **🔑 Keys** (step 5).
   - A greyed badge is a mode this computer cannot run the model in: point at its ⓘ for why (too
     slow, not enough memory…). A model greyed in every mode cannot run here at all.

   ![Models: the catalog, a model's sizes, its badges and its state](images/o03-models.png)

3. **Copy its address and key.** The [omnia-infer](../glossary/README.md#omnia-infer) row above the list says **Running**, with its
   **Address** and **[API key](../glossary/README.md#api-key)** (press **Show** to see the key). Each has **Copy**.
   - The row says **Add it in 🔑 Keys as an endpoint to use it**: nothing is added for you.

   ![omnia-infer (local), Running: its Address, its API key, the line about 🔑 Keys and its buttons](images/o02-running.png)

4. **Add it in 🔑 Keys.** Type a name under the cards, such as `omnia-infer (local)`, and press
   **Add endpoint**. On its card, paste the **Address** as **Base URL** and the **API key** as
   **API key**, then **Save**.
   - The card then says **This is this computer's omnia-infer**.
   - Adding endpoints is the same for any server: see [Self-hosted models](../local-server/README.md).
5. **Download its models.** On that card, each model row (**Text model**, **Image model**,
   **Speech model**, **Sound model**, **Sentence embedding model**, **Text-in-pictures model**, **Voice-activity model**) is a model
   list with    **CPU | GPU** beside it. Open a list: it holds every model the endpoint can run in that mode,
   a model's sizes together under its family's name, smallest first. Each has ONE button.
   - An installed model says **Installed · 2.5 GB** (and **Loaded now** while it is in memory),
     with **🗑 Remove**. Pick it, then **Save**: the row uses it.
   - A model not installed yet says **⬇ Download · 1.6 GB**, with **⬇ Download**. The size is all
     it takes: its runtime (when this mode does not have it yet) and its weights; the **ⓘ** beside
     it gives the parts, such as **Runtime faster_whisper 120 MB + weights 1.5 GB**, or **Runtime
     faster_whisper already installed · weights 1.5 GB**.
   - Press **⬇ Download**: one bar under the row fills while the runtime is set up and then the
     weights arrive, with **Cancel**. Once it is installed, the row uses it. On an omnia-infer on
     another machine, Omnia asks you first when the runtime must be installed there, naming the
     server, the mode and the sizes.
   - The **Speech model** list also holds the **wav2vec2 sound recogniser** (marked **Sounds model ·
     for the Pronunciation check**). It hears sounds, not words: download or remove it here, but it
     is never the row's speech model. Once installed, the Pronunciation check's **Sounds** mode
     lists it.
   - A text model says how fast it answers on that server: **about 31 tokens/s here**, or
     **measured 31 tokens/s here** once the server has measured itself. A model too slow there
     says **too slow here** with its speed.
   - While a model downloads, only its own row waits; the other rows stay usable, and **Cancel**
     gives the row back at once.
   - Pressing the other mode keeps the row's model when it is installed there; otherwise the
     row shows an installed model of that mode, the same family first.
   - The line above the GPU row says what is **Installed** (each with its modes) and what is
     **loaded now**. An installed model loads when a request first needs it and stops after it
     sits idle.
6. **Use it.** On **Text** (or **Speech**, **Sound**), pick your endpoint as
   **Provider**, then its model, and **Save**. Or pick it for one feature in that feature's
   **Model** row. Every picker lists only the models installed on the endpoint.
7. **Try it.** Press **Run test**. The first answer after a while takes longer: the model loads
   first.

### Read the text in a picture

A model can read the words in a photo, a screenshot or a scanned page. [Smart Notes](../smart-notes/README.md#read-the-text-in-a-picture)
uses it to fill a field with the words on a picture.

1. **Download it.** On the card in **🔑 Keys**, open **Text-in-pictures model** and press
   **⬇ Download** on **PP-OCRv6**.
2. **Try it.** Under the row, pick the language of the text, press **Try it on a picture…** and
   choose a PNG or JPEG picture, or a PDF (its first page is read). The text appears below.

| omnia-infer runs on | What reads | Languages |
|---|---|---|
| A Mac | macOS's own text recognition. You still install the model once; its files are the fallback | English, Vietnamese |
| Windows or Linux | The model itself, on the CPU | English |

### Tell speech from noise

**Silero VAD** (2 MB, on the CPU) knows speech from any other sound. Voice Answer listens with it when
**How noise is handled** is on **AI**.

1. **Download it.** On the card in **🔑 Keys**, open **Voice-activity model**, press **⬇ Download** on
   **Silero VAD**, pick it and **Save**. It needs omnia-infer 1.7 or newer.
2. **Turn it on** in Voice Answer: see
   [Tell speech from noise with AI](../voice-answer/README.md#tell-speech-from-noise-with-ai).

### Run a model on the GPU

1. **Press GPU** on the model's row of the card in **🔑 Keys**. A disabled **GPU** says why this
   computer cannot (point at it).
2. **Download the model there** if it says **⬇ Download** (its size includes the GPU runtime the
   first time; on an NVIDIA GPU also its libraries, once), then pick it and **Save**.
   - The other rows keep their mode: text on the GPU and speech on the CPU run side by side.
   - One model may be installed for both modes: a feature that picks it on the CPU and another
     on the GPU each get theirs.
   - On the **GPU** row, **■ Stop GPU now** works only while a model is loaded on the GPU, and the
     row says which (**On GPU now: …**); otherwise the button is blurred and the row says **GPU
     idle — nothing loaded**. It stops only the GPU's models. **Auto-stop after** can be changed
     at any time with a key that can download and remove models, or on this computer's own
     omnia-infer.

### Free disk space

In **🔑 Keys**, press **CPU** or **GPU** on the model's row, open its list, and press **🗑 Remove**
at the right of the installed model (not its name). It removes the model from that mode only, and
its question says what is freed:

- **Frees 2.6 GB: the model 2.5 GB + its runtime 120 MB (no other installed model uses it).**
- **Frees 2.5 GB. The GPU runtime stays: Whisper base · GPU still uses it.** The runtime is shared
  by every model on it.
- **Its files stay: the CPU still uses them. Nothing is freed on disk.** The model is still
  installed for the other mode; removing it there frees its files too.

When the model leaves its last mode, the question also lists every place that uses it, with what
each falls back to (**Omnia's default**, or **(not set)**). Agree, and it is removed; those places
fall back, and the card says so. A mode whose files and runtime are both still used elsewhere
cannot be removed on its own: the card says which models use them.

## Watch out

- **One Download does everything.** A model is [installed](../glossary/README.md#installed-model) for a mode when its runtime (what it needs to
  run, [prepared](../glossary/README.md#prepare) once and shared) and its [weights](../glossary/README.md#weights) are there: **⬇ Download** sets up whichever is
  missing. **Local models** only shows the result.
- **A model is installed per mode.** Downloading it for GPU does not install it for CPU, and
  removing it from one mode keeps the other.
- **The first use is slow.** An installed model loads when a request first needs it, and stops
  after it sits idle: the next request waits while it loads again.
- **One key per card; the server decides what it may do.** The card says so under its rows:
  **This key can download and remove models**, or **This key can use installed models only**.
  The second lists what is installed there, with no **⬇ Download** and no **🗑 Remove**: its
  admin installs and removes models.
- **It starts with Anki.** It starts in the background when Anki opens and stops when Anki closes.
  **Stop** keeps it stopped until you press **Restart** (or **Start omnia-infer** on the catalog).
- **Only this computer can reach it,** and every request needs its key.
- **Other programs can use it** with the **Address** and **[API key](../glossary/README.md#api-key)** shown.
- **New key replaces the old one.** Your [endpoints](../glossary/README.md#endpoint) in **🔑 Keys** that used the old key get the new
  one; another program needs it pasted again.
- **Downloaded model weights are kept in the add-on's `user_files/models` folder,** so Omnia
  updates and **Update** keep them.
- **Uninstall removes it,** with its runtimes. The downloaded weights stay in `user_files/models`:
  delete that folder to free their space. Its key is kept for the next install, and your endpoint
  stays in **🔑 Keys**. Install again later and the endpoint made with that key is pointed at its
  new **Address** by itself.
- **Coming from an earlier version?** Models you picked before are installed: they are listed as
  **Installed**, and nothing downloads twice.
- **An omnia-infer on another machine** is an endpoint you add. With a key that can download and
  remove models, its card downloads models there too (their runtime included, after you
  confirm); otherwise its operator installs them. See [Self-hosted models](../local-server/README.md).
- **A speed is the server's own,** for its machine: the same model can be fast on one server and
  slow on another. It says **measured** once the server has tried a model of that kind itself.
- **On a Mac, Qwen3 4B on GPU may move to a faster engine** after an **Update**: it serves several
  answers at once, but its first answer after a start takes about 25 seconds instead of 5, and
  its row offers **⬇ Download** for GPU again (about 520 MB, plus 2.3 GB for the model). Download
  it once to keep using the model on GPU.

## When something looks wrong

| You see | What to do |
|---|---|
| The install stops with an error | The row names the step and the reason. Check that you are online with about 1 GB free, then **Install** again. |
| The row says **Failed** | **Show log** says why. On Windows, an antivirus may block it: allow it, then **Restart**. |
| **Models** says "Start [omnia-infer](../glossary/README.md#omnia-infer) to see what this computer can run" | Press **Start omnia-infer**. The catalog shown meanwhile is the last one, greyed. |
| **Models** says "omnia-infer could not read this computer" | Press **Try again**; **Show log** says why. Only CPU badges show until it can. |
| A Download fails | The line under the row says why (a full disk says how much it needs). Free some space, then press **⬇ Download** again. |
| The row says **Cancelling…** | Cancel was pressed: it can take half a minute. |
| The row says "This omnia-infer is older than this Omnia needs: press Update" | Press **Update**. Your downloaded models are kept. |
| A card list is empty, or a model is missing from it | This key may only use the server: ask its operator to install it. A model with no build for the mode shows under the other mode only (Moonshine runs on the CPU only). |
| **⬇ Download** asked "Download … to …?" | The model's runtime is not on that server yet. **OK** installs it there, then downloads the model; **Cancel** sends nothing. |
| A model says no speed | The server is older, or does not know its GPU: it says one once it has measured itself. |
| "…'s runtime is not on this computer yet" | Press its **⬇ Download** again: it sets up the runtime first. |
| **🗑 Remove** says it cannot be removed on its own | Its files and its runtime are both still used by the models it names: remove it from the other mode first, or keep it. |
| A feature says no text (or speech) model is set up | Add it in **🔑 Keys** if you have not, then download one on its card's model row, pick it and **Save**. |
| "This endpoint has not installed …" | That model was removed, or never installed: install it on the endpoint's card, or pick another model. |
| "This server does not read this language in pictures" | Only an omnia-infer on a Mac reads Vietnamese: pick **English**, or use one on a Mac. |
| "This server cannot read text in pictures" | It is older than 1.6: press **Update** on **Local models**, or ask whoever runs that server. |
| The words read from a picture are wrong | Use a sharper, straight picture (a scan at 300 dots per inch); crop a page of several columns to one column. |
| "The model is still loading" | Its first use after a while: it keeps loading. Try again in a moment. |
| The card says "omnia-infer is not running yet" | Press **Try again**. If you pressed **Stop**, press **Restart** first. |
| A download fails or stops | The line under its row says why. Nothing changed: press **⬇ Download** again. |
| The **GPU** row is blurred | No model of the card runs on the GPU: there is nothing to stop. |
| Another program stopped working after **New key** | Give it the new key. |

## Where

- *AI settings* → **[Local models](../glossary/README.md#local-models)** → **omnia-infer (local)**: **Install**, its **Address** and
  **[API key](../glossary/README.md#api-key)** with **Copy**, **Restart**, **Stop**, **New key**, **Show log**, **Uninstall**.
- *AI settings* → **Local models** → **Models**: the catalog (read only), its kind tabs and each
  card's sizes.
- *AI settings* → **🔑 Keys** → the [endpoint](../glossary/README.md#endpoint) you added for it → its model rows, each with
  **CPU | GPU**: **⬇ Download** a model, **🗑 Remove** an installed one, pick one and **Save**.
