# omnia-infer (local)

## How to use

Runs language models and speech recognition on this computer, with no cloud account and no paid key.

You install it, add it in **🔑 Keys** as an endpoint, pick its models, and use it like any other provider.

1. **Install it.** *AI settings* → **Native runtimes** → **omnia-infer (local)** → **Install**.
   - About 200 MB. No model is downloaded yet.
   - It installs, makes a key and starts; the row shows each step.
   - **Cancel** stops the install and removes what it downloaded.

   ![Native runtimes: omnia-infer (local), not installed, with Install](images/o01-install.png)

2. **Copy its address and key.** The row says **Running**, with its **Address** and **API key**
   (press **Show** to see the key). Each has **Copy**.
   - The row says **Add it in 🔑 Keys as an endpoint to use it**: nothing is added for you.

   ![omnia-infer (local), Running: its Address, its API key, the line about 🔑 Keys and its buttons](images/o02-running.png)

3. **Add it in 🔑 Keys.** Type a name under the cards, such as `omnia-infer (local)`, and press
   **Add endpoint**. On its card, paste the **Address** as **Base URL** and the **API key** as
   **API key**, then **Save**.
   - The card then says **This is this computer's omnia-infer**.
   - Adding endpoints is the same for any server: see [Self-hosted models](../local-server/README.md).
4. **Pick its models.** On that card, each model row (**Text model**, **Speech model**) is a list
   with **CPU | GPU** beside it.
   - Press **CPU** or **GPU** on the row first: the list shows that mode's models.
   - **Recommended** come first, then **Also runs here (slow, or may not fit)**.
   - Each shows its size and **downloaded** or **not downloaded yet**.
   - Pick one and confirm: the line under the rows shows the step, the percent and the file, with
     **Cancel**.
   - Before anything is chosen, the card says **No model chosen yet — pick one per row.**

   ![Your omnia-infer card: this computer's omnia-infer, each model row with CPU or GPU, and a download in progress](images/o03-models.png)

5. **Use it.** On **Text** (or **Speech recognition**), pick your endpoint as **Provider**, then its
   model, and **Save**. Or pick it for one feature in that feature's **Model** row.
6. **Try it.** Press **Run test**. The first answer takes a few seconds while the model loads.

### Run a model on the GPU

1. **Press GPU** on that model's row.
   - Greyed out with "GPU: not supported —" and the reason when this computer cannot use it.
   - Nothing is installed for an unsupported mode, and no other way is tried.
2. **Confirm.** The same model moves to the GPU; when the GPU list does not have it, the question
   names that mode's default instead.
3. **Wait for the download.** On an NVIDIA GPU, the first GPU setup also downloads about 1.3 GB of
   CUDA runtimes, once. On a Mac, speech recognition stays on the CPU.
4. **The other rows keep their mode.** Text on the GPU and speech on the CPU run side by side.
   - The **GPU** row (**■ Stop GPU now**, **Auto-stop after**) works only while a model of the card
     runs on the GPU; otherwise it is blurred. **■ Stop GPU now** stops only the GPU's models.

## Watch out

- **It starts with Anki.** It starts in the background when Anki opens and stops when Anki closes.
  **Stop** keeps it stopped until you press **Restart**.
- **Only this computer can reach it,** and every request needs its key.
- **Other programs can use it** with the **Address** and **API key** shown.
- **New key replaces the old one.** Your endpoints in **🔑 Keys** that used the old key get the new
  one; another program needs it pasted again.
- **Uninstall removes it,** with its engines and models. Its key is kept for the next install, and
  your endpoint stays in **🔑 Keys**, saying "not installed".
- **Coming from an earlier version?** It added an endpoint called **omnia-infer (local)** by itself.
  That endpoint is removed once if nothing uses it. If Omnia's default or a feature still uses it,
  it stays: it is an ordinary endpoint now, which you can delete in **🔑 Keys**.
- **An omnia-llm install is moved over by itself,** with its models and key.
- **An omnia-infer on another machine** is an endpoint you add: see
  [Self-hosted models](../local-server/README.md).

## When something looks wrong

| You see | What to do |
|---|---|
| The install stops with an error | The row names the step and the reason. Check that you are online with about 1 GB free, then **Install** again. |
| The row says **Failed** | **Show log** says why. On Windows, an antivirus may block the engine: allow it, then **Restart**. |
| A feature says no text (or speech) model is set up | Add it in **🔑 Keys** if you have not, then pick one on its card's model row. |
| The card says "omnia-infer is not running yet" | Press **Try again**. If you pressed **Stop**, press **Restart** first. |
| "omnia-infer is stopped — press Restart" | Press **Restart** on its row under **Native runtimes**. |
| A model download fails or stops | The line says why (a full disk says how much it needs). Nothing changed: pick it again, or a smaller one. |
| GPU mode stopped working | Its card in **🔑 Keys** says so. Press **CPU** on the model's row. |
| The **GPU** row is blurred | No model of the card runs on the GPU: there is nothing to stop. |
| Another program stopped working after **New key** | Give it the new key. |
| Two endpoints for it in the pickers | One is the endpoint an earlier version added. Delete the one you do not use in **🔑 Keys**. |

## Where

- *AI settings* → **Native runtimes** → **omnia-infer (local)**: **Install**, its **Address** and
  **API key** with **Copy**, **Restart**, **Stop**, **New key**, **Show log**, **Uninstall**.
- *AI settings* → **🔑 Keys** → the endpoint you added for it → its model rows, each with
  **CPU | GPU**.
