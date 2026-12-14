# omnia-infer (local)

## How to use

Runs AI models on this computer — text, speech recognition, voices, sentence embedding — with no
cloud account and no paid key.

You install it, [prepare](../glossary/README.md#prepare) the models you will use, add it in **🔑 Keys** as an [endpoint](../glossary/README.md#endpoint), install its
models on that card, and use it like any other [provider](../glossary/README.md#provider).

1. **Install it.** *AI settings* → **[Local models](../glossary/README.md#local-models)**. Before it is installed, the page is one
   card, **Run AI models on this computer**: press **Install omnia-infer**.
   - About 200 MB. No model is downloaded yet.
   - The row that appears shows each step; **Cancel** stops the install and removes what it
     downloaded.

   ![Local models: the Run AI models on this computer card, with Install omnia-infer](images/o01-install.png)

2. **Read the model list.** Once it runs, **Models** lists every model this computer can run,
   one kind at a time: pick a tab, **Text**, **Image**, **Speech**, **Voices** or
   **Sentence embedding** (only kinds this computer can run have a tab). It opens on **Text**.
   - The first lines say what this computer is (its cores, memory and GPU) and the disk used by
     runtimes and model [weights](../glossary/README.md#weights).
   - Each model shows its size, its licence and language, and a chip per mode: **CPU ✓**, **GPU ✓**.
   - Sizes of one model share one card: **Qwen3 Instruct** has **1.7B** and **4B**, **Whisper** has
     **tiny** to **large-v3-turbo**. Click a size (or use the arrow keys) to see its size, its
     licence and its chips. The card opens on the size loaded now (else one already installed,
     else the recommended size, else the smallest).
   - This page manages runtimes only. The models themselves are installed and removed on the
     endpoint's card in **🔑 Keys** (step 6).
   - A greyed chip is a mode this computer cannot run the model in: point at its ⓘ for why (too
     slow, not enough memory…). A model greyed in every mode cannot run here at all.
3. **Prepare a model.** On its card, press **Prepare for GPU · 870 MB** (or CPU). The button says
   what it downloads now: the runtime the model needs, not the model itself.
   - The runtime is shared: preparing it once prepares every size on the card for that mode, and
     any other model that runs on the same runtime. Then install any size in **🔑 Keys**.
   - **▾** beside it offers the other mode, or both.
   - The card shows **Preparing the runtime · 42%** with **Cancel**. When it is done it reads
     **Ready · GPU (runtime 45 MB)**, whichever size is shown.
   - If it fails, the card says why, with **Retry** and **Show log**.

   ![Models: a prepared model, one preparing with Cancel, and Prepare on a third](images/o03-models.png)

4. **Copy its address and key.** The [omnia-infer](../glossary/README.md#omnia-infer) row above the list says **Running**, with its
   **Address** and **[API key](../glossary/README.md#api-key)** (press **Show** to see the key). Each has **Copy**.
   - The row says **Add it in 🔑 Keys as an endpoint to use it**: nothing is added for you.

   ![omnia-infer (local), Running: its Address, its API key, the line about 🔑 Keys and its buttons](images/o02-running.png)

5. **Add it in 🔑 Keys.** Type a name under the cards, such as `omnia-infer (local)`, and press
   **Add endpoint**. On its card, paste the **Address** as **Base URL** and the **API key** as
   **API key**, then **Save**.
   - The card then says **This is this computer's omnia-infer**.
   - Adding endpoints is the same for any server: see [Self-hosted models](../local-server/README.md).
6. **Install its models.** On that card, each model row (**Text model**, **Image model**,
   **Speech model**, **Sound model**, **Sentence embedding model**) is a model list with
   **CPU | GPU** beside it. Open a list: it holds every model the endpoint can run in that mode,
   a model's sizes together under its name, smallest first.
   - An installed model says **Installed · 2.5 GB** (and **Loaded now** while it is in memory).
     Pick it, then **Save**: the row uses it.
   - A model not installed yet says **⬇ Download · 1.1 GB**. Pick it: the card says **Not saved
     yet** and what it downloads. Press **Save**: it downloads with its percent and **Cancel**,
     and once it is installed the row uses it.
   - A model whose runtime is not prepared yet says **⬇ Prepare + Download · 150 MB + 1.1 GB**
     (only with a key that can download and remove models). Pick it and **Save**: the server
     prepares the runtime first, then downloads the model, with its percent and **Cancel**. On
     an omnia-infer on another machine, Omnia asks you first, naming the server, the mode and
     both sizes; **Cancel** there keeps your pick unsaved.
   - A text model says how fast it answers on that server: **about 31 tokens/s here**, or
     **measured 31 tokens/s here** once the server has measured itself (it does after a mode is
     prepared and a model downloaded). A model too slow there says **too slow here** with its
     speed.
   - Nothing downloads before **Save**: until then you can pick another model or press the other
     mode freely. While a model downloads, only its own row waits; the other rows stay usable,
     and **Cancel** gives the row back at once.
   - Pressing the other mode keeps the row's model when it is installed there; otherwise the
     row shows an installed model of that mode, the same family first.
   - Opening a list reads the server again, so a model you just prepared under **Models** is
     there.
   - The line above the GPU row says what is **Installed** (each with its modes) and what is
     **loaded now**. An installed model loads when a request first needs it and stops after it
     sits idle.
7. **Use it.** On **Text** (or **Speech**, **Sound**), pick your endpoint as
   **Provider**, then its model, and **Save**. Or pick it for one feature in that feature's
   **Model** row. Every picker lists only the models installed on the endpoint.
8. **Try it.** Press **Run test**. The first answer after a while takes longer: the model loads
   first.

### Run a model on the GPU

1. **Prepare it for GPU** on **Local models** (its **▾** offers GPU when CPU is the main one).
   A greyed **GPU** chip says why this computer cannot. On an NVIDIA GPU the first GPU runtime also
   downloads the GPU libraries, once.
2. **Press GPU** on the model's row of the card in **🔑 Keys**, pick the model (install it there
   first if it says **⬇ Download**), and **Save**.
   - The other rows keep their mode: text on the GPU and speech on the CPU run side by side.
   - One model may be installed for both modes: a feature that picks it on the CPU and another
     on the GPU each get theirs.
   - On the **GPU** row, **■ Stop GPU now** works only while a model is loaded on the GPU, and the
     row says which (**On GPU now: …**); otherwise the button is blurred and the row says **GPU
     idle — nothing loaded**. It stops only the GPU's models. **Auto-stop after** can be changed
     at any time with a key that can download and remove models, or on this computer's own
     omnia-infer.

### Free disk space

- **Remove a model:** in **🔑 Keys**, open the model list of its row on the endpoint's card. An
  installed model has a **🗑 Remove** at the right of its row: press it (not the model's name).
  The question says how much it frees and every place that uses it, with what each falls back to
  (**Omnia's default**, or **(not set)**). Agree, and it is removed; those places fall back, and
  the card says so.
- **Remove a runtime:** on a model's card under **Models**, **Remove runtime** offers **Remove the
  GPU runtime** (or CPU): every size on the card, and every other model that uses the same runtime,
  needs preparing again.

## Watch out

- **Prepare here, install in 🔑 Keys.** [Preparing](../glossary/README.md#prepare) sets up what a model needs to run; the model itself is
  [installed](../glossary/README.md#installed-model) (its [weights](../glossary/README.md#weights) downloaded) when you pick it with **⬇ Download** on the card and
  **Save**. A model you did not prepare shows **⬇ Prepare + Download** on the card instead:
  **Save** prepares it, then downloads it.
- **Removing a model removes it for CPU and GPU.** Its weights are the same files for both.
- **The first use is slow.** An installed model loads when a request first needs it, and stops
  after it sits idle: the next request waits while it loads again.
- **One key per card; the server decides what it may do.** The card says so under its rows:
  **This key can download and remove models**, or **This key can use installed models only**.
  The second lists what is installed there, with no **⬇ Download** and no **🗑**: its admin
  installs and removes models.
- **It starts with Anki.** It starts in the background when Anki opens and stops when Anki closes.
  **Stop** keeps it stopped until you press **Restart** (or **Start omnia-infer** on the list).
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
  remove models, its card can also prepare models there, after you confirm; otherwise its
  operator prepares them. See [Self-hosted models](../local-server/README.md).
- **A speed is the server's own,** for its machine: the same model can be fast on one server and
  slow on another. It says **measured** once the server has tried a model of that kind itself.
- **On a Mac, Qwen3 4B on GPU may move to a faster engine** after an **Update**: it serves several
  answers at once, but its first answer after a start takes about 25 seconds instead of 5, and
  its card asks you to **Prepare** for GPU again (about 520 MB, plus 2.3 GB for the model). Prepare
  it once to keep using the model on GPU.

## When something looks wrong

| You see | What to do |
|---|---|
| The install stops with an error | The row names the step and the reason. Check that you are online with about 1 GB free, then **Install** again. |
| The row says **Failed** | **Show log** says why. On Windows, an antivirus may block it: allow it, then **Restart**. |
| **Models** says "Start [omnia-infer](../glossary/README.md#omnia-infer) to [prepare](../glossary/README.md#prepare) or remove models" | Press **Start omnia-infer**. The list shown meanwhile is the last one, greyed. |
| **Models** says "omnia-infer could not read this computer" | Press **Try again**; **Show log** says why. Only CPU chips show until it can. |
| A Prepare fails | The row says why (a full disk says how much it needs). Free some space, then **Retry**. |
| A model's row says **Cancelling…** | Cancel was pressed: it can take half a minute. The row then says **Cancelled** until you prepare it again. |
| The row says "This omnia-infer is older than this Omnia needs: press Update" | Press **Update**. Your prepared models and downloads are kept. |
| A card list is empty, or a model is missing from it | Its runtime is not prepared for that mode, and this key cannot prepare it: prepare it under **Models** (or ask the server's operator), then open the list again. |
| **Save** asked "Prepare … for these models?" | You picked a model whose runtime the server does not have yet. **OK** prepares it there, then downloads the model; **Cancel** sends nothing. |
| A model says no speed | The server is older, or does not know its GPU: it says one once it has measured itself. |
| "… is not prepared on this computer yet" after **Save** | Prepare it under **Models** in that mode, then download it again. |
| A feature says no text (or speech) model is set up | Add it in **🔑 Keys** if you have not, then install one on its card's model row and **Save**. |
| "This endpoint has not installed …" | That model was removed, or never installed: install it on the endpoint's card, or pick another model. |
| "The model is still loading" | Its first use after a while: it keeps loading. Try again in a moment. |
| The card says "omnia-infer is not running yet" | Press **Try again**. If you pressed **Stop**, press **Restart** first. |
| A download fails or stops | The line under the rows says why. Nothing changed: pick it again and **Save**. |
| The **GPU** row is blurred | No model of the card runs on the GPU: there is nothing to stop. |
| Another program stopped working after **New key** | Give it the new key. |

## Where

- *AI settings* → **[Local models](../glossary/README.md#local-models)** → **omnia-infer (local)**: **Install**, its **Address** and
  **[API key](../glossary/README.md#api-key)** with **Copy**, **Restart**, **Stop**, **New key**, **Show log**, **Uninstall**.
- *AI settings* → **Local models** → **Models**: **[Prepare](../glossary/README.md#prepare)**, **Cancel**, **Retry**, **Update**,
  **Remove runtime**, the kind tabs and each card's sizes.
- *AI settings* → **🔑 Keys** → the [endpoint](../glossary/README.md#endpoint) you added for it → its model rows, each with
  **CPU | GPU**: **⬇ Download** a model, **🗑 Remove** an installed one, then **Save**.
