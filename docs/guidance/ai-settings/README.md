# AI settings

## How to use

One place for the models, voices and keys every AI feature uses.

- Every feature uses **[Omnia’s default](../glossary/README.md#omnias-default)** unless you give it a model of its own in its pane.
- Models that run on your own computer are listed here too (**Local models**) and downloaded on their card in **🔑 Keys**.

You add your first key, try it, and give one feature a model of its own.

1. **Open AI settings.** *Tools → Omnia* → the ⚙ at the left of **AI** in the sidebar. Its tabs are
   **Text**, **Image**, **Sound**, **Speech**, **🔑 Keys** and **[Local models](../glossary/README.md#local-models)**.

   ![AI settings: the Text tab](images/01-open.png)

2. **Enter a key.** On **🔑 Keys**, fill in your [provider](../glossary/README.md#provider)'s card, for example **OpenRouter** →
   **[API key](../glossary/README.md#api-key)**. Press **Save** on the card. Keys stay on this computer.

   ![🔑 Keys: the OpenRouter card](images/02-keys.png)

3. **Choose Omnia’s default.** On **Text**, pick a **Provider**, a **Model**, and its **Mode** when
   there is one.
   - **Provider** lists your own [endpoints](../glossary/README.md#endpoint) first, then every cloud service, each by its own name;
     one of your own quietly says what it is beside its name (*this computer*, or *[omnia-infer](../glossary/README.md#omnia-infer)*).
   - **Mode** (**CPU** or **GPU**) is for an omnia-infer endpoint: each mode lists the models
     [installed](../glossary/README.md#installed-model) on it for that mode. A mode the server cannot run is greyed out with its reason. A
     cloud service has no **Mode**.
   - On **Sound** it is always **Provider**, then **Model**, then **Voice**, for every provider: a
     cloud service with one voice model shows that one model. The **Voice** can be **Auto-detect**:
     each text is read in the voice you set for its language under **Auto-detect voices** →
     **Choose voices…** (offered once a language has a voice).
   - They are saved together: press **Save** in the bar under them (or **Revert**).

   ![Text tab: Omnia’s default, a Provider, a Model and its Mode](images/03-default.png)

4. **Try it.** Type a prompt under **Test playground** and press **Run test**. The table above counts
   what you use, the most used first:
   - Each row is one **Provider** and one **Model**. On **Sound** it is also one **Voice**. A dash
     means the provider has no model to name.
   - **Calls** is how many times it was used, and **Last** the last day. Point at the day to see the time.
   - **In** is what Omnia sent, and **Out** what came back: tokens (*tok*) or characters (*ch*). A
     picture or a sound that came back is shown by its size (KB, MB, GB).
   - *(before this version)* marks use from an older Omnia, which did not note which server or service it was.

   ![Text tab: the Test playground, a prompt and the model's answer](images/04-test.png)

5. **Give one feature its own model.** In that feature's pane, press the button of its **Model** row.
   Point at a provider, then a model — your own endpoints come first in the menu too. It is saved
   at once.
   - An omnia-infer endpoint asks **CPU** or **GPU** first, then lists the models installed for
     that mode.
   - Each model says **CPU** or **GPU** and its size, and warns when it would be slow.
   - For a sound, the model opens its voices: pick one, the model's own voice, or **Auto-detect**.
   - The button then reads like `<your endpoint> · <model> · GPU`.

   ![Phrase Check: the Model menu, an endpoint, then GPU and its models](images/05-cascade.png)

6. **Run models on this computer (optional).** On **Local models**, press **Install omnia-infer**.
   - Its **Models** catalog then shows every model this computer can run, a tab per kind (**Text**,
     **Image**, **Speech**, **Voices**, **Sentence embedding**, **Text in pictures**, **Voice activity**), each with its sizes, licence,
     language, a **CPU** / **GPU** badge per mode (a greyed one says why that mode cannot run here)
     and whether it is installed. It has no buttons.
   - Then add omnia-infer in **🔑 Keys** with its address and key, and download its models on that
     card: **⬇ Download** on a model in a row's list (it sets up the model's runtime too when it is
     missing). **🗑 Remove** on an installed one removes it from that mode. See
     [omnia-infer](omnia-infer.md).
   - **Other runtimes** below it holds the audio codec Omnia uses to cut cloze audio.

   ![Local models: omnia-infer, installed, with its address and key](images/06-native.png)

### Try speech recognition

Speech starts with no provider chosen: pick one the first time, same as any other kind.

1. **Pick the engine.** On **Speech**, choose its **Provider** and **Model** as in step 3
   — a cloud key (OpenAI, Groq) or one of your own endpoints.
2. **Type what you will say** in **Expected text (optional)**, under **Test playground**.

3. **Record.** Press **🎤 Record**, speak, then **■ Stop**. Or press **📂 Choose a file…**.
4. **Press Transcribe.** Each word is tinted by how sure the model was; hover a word for its percentage.
5. **Read the Pronunciation check** under the result.
   - **≠**: heard as another word. **—**: not heard. **+**: an extra word.
   - **Is it me or the model?** (shown only when a word was missed) has a synthetic voice read your text to the same model.

   ![Speech: the playground's result, each word tinted, and the Pronunciation check under it](images/07-playground.png)

6. **Compare (optional).** Pick another model under **Compare with** and press **Compare**.

## Watch out

- **Keys stay on this computer; choices sync.** A model chosen in a pane comes to every computer you
  sync. Each of them needs that [provider](../glossary/README.md#provider)'s key.
- **Each feature chooses in its own pane.** AI settings only sets [Omnia’s default](../glossary/README.md#omnias-default).
- **A Smart Notes field with its own Provider keeps it.** Only [fields](../glossary/README.md#field) on *[(inherit)](../glossary/README.md#inherit)* follow the default.
- **A paid provider bills every request.** The usage table counts them.
- **Every speech engine is reached over the network.** A cloud provider's or your own server's
  recording goes to it, even when that server runs on this computer.
- **Pickers list only installed models.** An omnia-infer model you have not installed is not
  offered anywhere but on its endpoint's card in **🔑 Keys**.
- **An omnia-infer runs each model where the choice says.** Each request names its mode: one
  feature may use a model on the **CPU** while another uses it on the **GPU**, when it is
  installed for both.

## When something looks wrong

| You see | What to do |
|---|---|
| A feature says a [provider](../glossary/README.md#provider) has no key, or "HTTP 401" | On **🔑 Keys**, enter the key on its card and press **Save**. |
| "This provider has no Base URL set" | Fill in **Base URL** on the [endpoint](../glossary/README.md#endpoint)'s card in **🔑 Keys**, then **Save**. |
| A new endpoint is missing from Smart Notes' pickers | Close the settings window: Smart Notes refreshes its pickers then. |
| "… isn't installed — enable it in … [Local models](../glossary/README.md#local-models)" | Switch that runtime on under **Local models** → **Other runtimes**. |
| A model is missing from your [omnia-infer](../glossary/README.md#omnia-infer)'s lists | It is not installed: download it on the endpoint's card in **🔑 Keys** (**⬇ Download** in the row's list). Not on the card in that mode either: it has no build for that mode; try the other one. |
| An install ends with an error | Check that the computer is online, then switch it on again. |
| A model list says it cannot reach the endpoint | Check its **Base URL** and **[API key](../glossary/README.md#api-key)** on **🔑 Keys**, then open the list again: each time it opens, it asks the endpoint afresh. |
| "omnia-infer is stopped — press Restart" | Press **Restart** on its row under **Local models**. |
| A feature's **Model** reads **[Omnia’s default](../glossary/README.md#omnias-default)** though you picked another | What you picked is no longer set up on this computer (a removed endpoint, an engine Omnia no longer has). Pick another, or add it under **🔑 Keys**. |
| A feature fails on one computer only | That computer has no key for the provider chosen. Add it there, or pick **Omnia’s default**. |
| A model list says "Ask this server's admin to install one" | The server lets your key use installed models only: its admin installs models there. |
| "This endpoint has not installed …" | The model was removed from that endpoint: pick another one, or install it again on its card. |
| **GPU** is greyed out in a model list | That server cannot use a GPU; hover it for the reason. Pick **CPU**. |
| In the speech playground, every word is plain | That engine reports no confidence per word; an omnia-infer endpoint does. |
| "This server answered with … instead of …" | The server answered with another speech model than the one you picked. Pick a model it has installed, or install yours on its card in **🔑 Keys**. |
| "This server's omnia-infer is too old: Omnia needs omnia-infer 0.8 or newer" | That server is too old for this Omnia: ask whoever runs it to update it. |

## Where

- *Tools → Omnia* → the ⚙ at the left of **AI** in the sidebar.
- From Smart Notes: **⚙ Options** → **Settings ↗**.
- A feature's own model: its pane, the **Model** row.
- Your own server: [Self-hosted models](../local-server/README.md).
