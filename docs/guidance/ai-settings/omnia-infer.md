# omnia-infer (local)

## How to use

Runs AI models on this computer — text, speech recognition, voices, sentence embedding — with no
cloud account and no paid key.

You install it, [prepare](../glossary/README.md#prepare) the models you will use, add it in **🔑 Keys** as an [endpoint](../glossary/README.md#endpoint), pick its
models there, and use it like any other [provider](../glossary/README.md#provider).

1. **Install it.** *AI settings* → **[Native runtimes](../glossary/README.md#native-runtimes)**. Before it is installed, the page is one
   card, **Run AI models on this computer**: press **Install omnia-infer**.
   - About 200 MB. No model is downloaded yet.
   - The row that appears shows each step; **Cancel** stops the install and removes what it
     downloaded.

   ![Native runtimes: the Run AI models on this computer card, with Install omnia-infer](images/o01-install.png)

2. **Read the model list.** Once it runs, **Models** lists every model this computer can run,
   one kind at a time: pick a tab, **Text**, **Image**, **Speech recognition**, **Voices** or
   **Sentence embedding** (only kinds this computer can run have a tab). It opens on **Text**.
   - The first lines say what this computer is (its cores, memory and GPU) and the disk used by
     runtimes and model [weights](../glossary/README.md#weights).
   - Each model shows its size, its licence and language, and a chip per mode: **CPU ✓**, **GPU ✓**.
   - Sizes of one model share one card: **Qwen3 Instruct** has **1.7B** and **4B**, **Whisper** has
     **tiny** to **large-v3-turbo**. Click a size (or use the arrow keys) to see its size on disk,
     its chips, and whether its weights are downloaded or what picking it downloads. The card
     opens on the size in use (else one already downloaded, else the recommended size, else the
     smallest).
   - A greyed chip is a mode this computer cannot run the model in: point at its ⓘ for why (too
     slow, not enough memory…). A model greyed in every mode cannot run here at all.
3. **Prepare a model.** On its card, press **Prepare for GPU · 870 MB** (or CPU). The button says
   what it downloads now: the runtime the model needs, not the model itself.
   - The runtime is shared: preparing it once prepares every size on the card for that mode, and
     any other model that runs on the same runtime. Then pick any size in **🔑 Keys**.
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
6. **Pick its models, then Save.** On that card, each model row (**Text model**, **Image model**,
   **Speech model**, **Sound model**, **Sentence embedding model**) is a list with **CPU | GPU**
   beside it.
   - A list holds every model whose runtime is prepared for that mode, every size of a card
     included, a model's sizes together under its name, smallest first. Each says **Ready** (its
     weights are here; it loads on first use) or **Downloads 1.1 GB** (what picking it downloads).
     The one picked says **selected**, or **loaded** while it is in memory.
   - Opening a list reads the server again, so a model you just prepared under **Models** is
     there.
   - The line above the GPU row says **Selected: …** and which of them are **loaded now**: a
     selected model loads when it is first used and stops after it sits idle.
   - Picking does nothing yet: the card says **Not saved yet** and what **Save** will download.
   - Press **Save**. The weights download with their percent and **Cancel**, then the model loads.
   - The list under **Models** shows **Downloading weights 37% (picked in 🔑 Keys)** meanwhile.
7. **Use it.** On **Text** (or **Speech**, **Sound**), pick your endpoint as
   **Provider**, then its model, and **Save**. Or pick it for one feature in that feature's
   **Model** row.
8. **Try it.** Press **Run test**. The first answer takes a few seconds while the model loads.

### Run a model on the GPU

1. **Prepare it for GPU** on **Native runtimes** (its **▾** offers GPU when CPU is the main one).
   A greyed **GPU** chip says why this computer cannot. On an NVIDIA GPU the first GPU runtime also
   downloads the GPU libraries, once.
2. **Press GPU** on the model's row of the card in **🔑 Keys**, pick it, and **Save**.
   - The other rows keep their mode: text on the GPU and speech on the CPU run side by side.
   - On the **GPU** row, **■ Stop GPU now** works only while a model is loaded on the GPU, and the
     row says which (**On GPU now: …**); otherwise the button is blurred and the row says **GPU
     idle — nothing loaded**. It stops only the GPU's models. **Auto-stop after** can be changed
     at any time with an admin key, or on this computer's own omnia-infer.

### Free disk space

On a model's card, **⋯** offers:
- **Remove the weights (keeps it prepared)**, for the size shown: they download again the next
  time you pick it.
- **Remove the GPU runtime** (or CPU): every size on the card, and every other model that uses the
  same runtime, needs preparing again.

A model in use asks first: what uses it stops working until you pick it again.

## Watch out

- **Prepare here, pick in 🔑 Keys.** [Preparing](../glossary/README.md#prepare) installs what a model needs to run; its [weights](../glossary/README.md#weights)
  download only when you pick it on the card and **Save**. A model you did not prepare is not on
  the card's lists.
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
- **Coming from an earlier version?** Pick each model again on its card: its weights are kept, so
  nothing downloads twice.
- **An omnia-infer on another machine** is an endpoint you add: its operator prepares its models
  there. See [Self-hosted models](../local-server/README.md).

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
| A card list is empty, or a model is missing from it | Its runtime is not prepared for that mode: prepare it under **Models**, then open the list again. |
| "… is not prepared on this computer yet" after **Save** | Prepare it under **Models** in that mode, then pick it again. |
| A feature says no text (or speech) model is set up | Add it in **🔑 Keys** if you have not, then pick one on its card's model row and **Save**. |
| The card says "omnia-infer is not running yet" | Press **Try again**. If you pressed **Stop**, press **Restart** first. |
| A [weights](../glossary/README.md#weights) download fails or stops | The line under the rows says why. Nothing changed: pick it again and **Save**. |
| The **GPU** row is blurred | No model of the card runs on the GPU: there is nothing to stop. |
| Another program stopped working after **New key** | Give it the new key. |

## Where

- *AI settings* → **[Native runtimes](../glossary/README.md#native-runtimes)** → **omnia-infer (local)**: **Install**, its **Address** and
  **[API key](../glossary/README.md#api-key)** with **Copy**, **Restart**, **Stop**, **New key**, **Show log**, **Uninstall**.
- *AI settings* → **Native runtimes** → **Models**: **[Prepare](../glossary/README.md#prepare)**, **Cancel**, **Retry**, **Update**,
  **⋯** (Remove), the kind tabs and each card's sizes.
- *AI settings* → **🔑 Keys** → the [endpoint](../glossary/README.md#endpoint) you added for it → its model rows, each with
  **CPU | GPU**, then **Save**.
