# omnia-infer (local)

## How to use

Runs language models and speech recognition on this computer, with no cloud account and no paid key.

You install it, pick a text model, and use it as Omnia’s default.

1. **Install it.** *AI settings* → **Native runtimes** → **omnia-infer (local)** → **Install**.
   - About 200 MB. No model is downloaded yet.
   - It installs, makes a key and starts in CPU mode; the row shows each step.
   - **Cancel** stops the install and removes what it downloaded.

   ![Native runtimes: omnia-infer (local), not installed, with Install](images/o01-install.png)

2. **See it running.** The row says **Running**, with its **Address** and **API key** (press **Show**,
   then **Copy**). **🔑 Keys** now has an endpoint called **omnia-infer (local)**.

   ![omnia-infer (local), Running: its Address, its API key and its buttons](images/o02-running.png)

3. **Pick its models.** **🔑 Keys** → **omnia-infer (local)**. Each model row (**Text model**,
   **Speech model**) is a list with **CPU | GPU** beside it.
   - Press **CPU** or **GPU** on the row first: the list shows that mode's models.
   - **Recommended** come first, then **Also runs here (slow, or may not fit)**.
   - Each shows its size and **downloaded** or **not downloaded yet**.
   - Pick one and confirm: the line under the rows shows the step, the percent and the file, with
     **Cancel**.
   - Before anything is chosen, the card says **No model chosen yet — pick one per row.**

   ![The omnia-infer (local) card: each model row with CPU or GPU, what it serves, and a download in progress](images/o03-models.png)

4. **Use it.** On **Text** (or **Speech recognition**), pick **omnia-infer (local)** as **Provider**,
   then its model, and **Save**. Or pick it for one feature in that feature's **Model** row.
5. **Try it.** Press **Run test**. The first answer takes a few seconds while the model loads.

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
- **New key replaces the old one.** A program using the old key needs the new one.
- **Uninstall removes it,** with its engines and models. The endpoint stays in **🔑 Keys** as
  "not installed".
- **An omnia-llm install is moved over by itself,** with its models and key.
- **An omnia-infer on another machine** is an endpoint you add: see
  [Self-hosted models](../local-server/README.md).

## When something looks wrong

| You see | What to do |
|---|---|
| The install stops with an error | The row names the step and the reason. Check that you are online with about 1 GB free, then **Install** again. |
| The row says **Failed** | **Show log** says why. On Windows, an antivirus may block the engine: allow it, then **Restart**. |
| A feature says no text (or speech) model is set up | Pick one: **🔑 Keys** → its card → that model's row. |
| The card says "omnia-infer is not running yet" | Press **Try again**. If you pressed **Stop**, press **Restart** first. |
| "omnia-infer is stopped — press Restart" | Press **Restart** on its row under **Native runtimes**. |
| A model download fails or stops | The line says why (a full disk says how much it needs). Nothing changed: pick it again, or a smaller one. |
| GPU mode stopped working | Its card in **🔑 Keys** says so. Press **CPU** on the model's row. |
| The **GPU** row is blurred | No model of the card runs on the GPU: there is nothing to stop. |
| Another program stopped working after **New key** | Give it the new key. |

## Where

- *AI settings* → **Native runtimes** → **omnia-infer (local)**: **Install**, **Restart**, **Stop**,
  **New key**, **Show log**, **Uninstall**.
- *AI settings* → **🔑 Keys** → **omnia-infer (local)** → its model rows, each with **CPU | GPU**.
