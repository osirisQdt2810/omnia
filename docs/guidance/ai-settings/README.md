# AI settings

Every AI feature in Omnia (Smart Notes, Phrase Check, and the voice features) uses the same
language models, voices and speech recognition. **AI settings** is the one place where you set
them up, inside Omnia's settings.

![AI settings, Keys tab: one card per provider](images/keys.png)

## What it does

- **One place for every provider:** choose the models and voices, enter their keys, see how much
  each has been used, and try one out.
- **Omnia's default:** the model every AI feature uses unless you choose another in that
  feature's own page, beside the setting that uses it.
- **Optional local engines:** install the engines that run on your own computer, such as offline
  voices, speech recognition and **omnia-infer**, a language model that needs no cloud account.
- **Works on its own:** it works whether or not any AI feature is switched on, so you can set a
  provider up before you turn on the feature that needs it.

## Where it is

| To… | Go to |
|---|---|
| Open it | *Tools → Omnia* → the ⚙ button at the left of **AI** in the sidebar (**AI settings**) |
| Open it from Smart Notes | Smart Notes' page → **⚙ Options** → **Settings ↗** (it opens on **🔑 Keys**) |
| Install a local engine from Smart Notes | **⚙ Options → Advanced** → **Native runtimes** → **Open Settings ↗** |
| Choose the model one feature uses | That feature's own page, beside the setting that uses it (see *Give one feature its own model* below) |

It has six tabs along the top: **Text**, **Image**, **Sound**, **Speech recognition**,
**🔑 Keys** and **Native runtimes**.

## Set up a provider

1. Open **🔑 Keys** and fill in the card of the provider you use:
   - **Gemini · AI Studio** and **OpenRouter** take an API key.
   - **Gemini · Vertex AI** takes a service-account JSON file (pick it with **Browse…**) and a
     location.
   - **Your own server, or any other OpenAI-compatible service**: type a name under the cards and
     press **Add endpoint**, then fill in its **Base URL** and **API key**: its **Text model**,
     **Image model** and **Speech model** lists fill in with what it serves. See
     [Self-hosted models](../local-server/README.md).

   Press **Save** on the card. Keys are kept on this computer only; they are never synced.
2. Open **Text** and set **Omnia’s default**: the provider and model every AI feature uses
   unless you choose another in its own page. Pick it in two lists: **Provider**, where the
   engines Omnia runs itself come first as `builtin::…`, then cloud services and your own
   endpoints as `remote::…` (your endpoints, such as an omnia-infer, come last); then **Model** (on
   **Sound**, **Voice**): a builtin engine lists its sizes with where they run (`small.en · CPU`),
   a cloud service the models Omnia knows, and one of your endpoints the models it serves, asked
   of the endpoint itself when you pick it (**Loading models…** while it answers; an omnia-infer
   marks each `· CPU` or `· GPU` and which it serves). If the endpoint cannot be reached or has no
   model of that kind, the list says why, with a **Retry** entry. A model you saved before that the
   list no longer has stays on offer as "(saved)". A model belongs
   to its provider, so the two
   are saved together: pick both, then press **Save** in the bar that appears under them
   (`Ctrl+S`, `⌘S` on macOS), or **Revert** to keep what was saved. Do the same on **Image** if you generate
   pictures, on **Speech recognition** if you answer cards by voice, and on **Sound** for spoken
   audio. **Sound** fetches the full voice list the first time you open it (**Loading voices…** in
   the voice list meanwhile, a **Retry** entry if it cannot), and **Choose voices…** sets which
   voice speaks each language when a sound field is left on *Auto-detect*.
3. Check it: type something under **Test playground** and press **Run test**. Text appears in the
   box, an image opens with **🔍 Preview image**, and audio plays (with **🔊 Play again**).

## Try speech recognition (the Speech recognition playground)

**Speech recognition** has a **Test playground** of its own, under its default picker. Use it to
see how well a model understands you before you answer cards with it, or to compare two model
sizes on the same recording. It uses the provider and model chosen in the picker above it, saved
or not: change the picker to try another one.

1. Press **🎤 Record**, say something, and press **■ Stop**. Or press **📂 Choose a file…** and
   pick a recording (WAV, MP3, M4A, OGG, FLAC or WebM, up to 100 MB). **▶ Play back** plays it.
2. Press **Transcribe**. The recording is transcribed by the provider and model in the picker
   above.
3. Read the result. Each word is marked by how sure the model was of it:

   | The word looks | It means |
   |---|---|
   | plain | the model was sure |
   | dotted underline, light orange | the model was unsure |
   | wavy underline, light red, with a **?** | the model was close to guessing |

   Hover a word to see its percentage and when it was said. The line under the words gives the
   model, the language, the length of the recording, the overall confidence and how long it
   took. A cloud service or an endpoint that reports no confidence per word shows its words all
   plain.
4. To compare, choose another model under **Compare with**, the playground's only picker:
   **Builtin** (a size of the local engine; the next size up is chosen for you) or **Remote** (a
   cloud service, or one of your own endpoints from **🔑 Keys**, and the model name it serves).
   Then press **Compare**. The two results appear side by side; a word
   the two heard differently is framed and marked **≠**.

**Check your pronunciation against a text**

The playground has Voice Answer's **Pronunciation check**, for any sentence you choose.

1. Type or paste what you mean to say in **Expected text**, above **🎤 Record**.
2. Record yourself saying it (or choose a file), and press **Transcribe**.
3. Under the result, the **Pronunciation check** lines your text up against what was heard: a word
   heard as another is marked **≠**, a word not heard shows **—**, an extra word shows **+**, and
   the line above counts the words heard as expected.
4. Press **🔊** beside a word, or **🔊 Hear the expected answer**, to hear it in your default voice
   (set in **Sound**).
5. Press **Is it me or the model?**: a synthetic voice reads your text to the same model. *What it
   means* then says, per word, whether to practise it or whether the model is the weak link.
6. **Compare with** a bigger model: its result counts as the re-check, and *What it means* says
   when it heard you right.

- Edit the text at any time: the check follows without transcribing again.
- Leave **Expected text** empty to only transcribe.

- The first time a model size is used, it downloads (from about 80 MB for `tiny` to about
  3.1 GB for `large-v3`), and a progress window says so.
- The recording stays on this computer, in a temporary file that is deleted when you record
  again or close the settings. A cloud or self-hosted engine receives it, as it would from
  Voice Answer.

## Give one feature its own model

Omnia's default suits most features. Give one feature a model of its own when it should use
something else:

- a cheaper model for frequent, short jobs;
- a stronger one where the answers matter more;
- a cloud speech service for Voice Answer only.

The choice is made in the feature's own page, not in AI settings:

| Feature | Where its model is chosen |
|---|---|
| Voice Answer | Its page in Omnia's settings: **Speech recognition model** under *Recording*, and **Text model** right under **Ask the AI for feedback** (it appears once that is on) |
| Phrase Check | Its page in Omnia's settings: **Model**, after *Explain in (language)* |
| Smart Notes | Its page → **Change**, beside *Models these fields use* at the top |
| Omnia Assistant | Its pane → **Model**, at the top |

1. On a feature's page in Omnia's settings, each model is a row of its own, beside the setting
   that uses it, with a line saying what the feature does with it. A model only used while a
   switch is on (Voice Answer's **Text model**, for **Ask the AI for feedback**) appears under
   that switch when you turn it on, and is hidden again when you turn it off.
2. Press the button on the row: it shows the model in use (`builtin::faster_whisper · small.en`,
   `remote::<endpoint> · <model>`, or **Omnia’s default — …**) and opens a menu. The first entry,
   **Omnia’s default — …**, follows the tab of that kind here and says what it is now. Point at
   **Builtin (on this computer)** for each engine and its models, or at **Remote (an endpoint)**
   for each cloud service (`remote::…`) and each of your own endpoints (with the mode its server
   runs in, once known), then at the model. Each model shows where it runs (**CPU** or **GPU**),
   and a warning such as "not recommended on CPU (slow)" when its server says so. An endpoint's
   models are asked of the endpoint when you open it: **Loading models…** while it answers, and
   why it could not, with a **Retry** entry, when it cannot. The keyboard works too: the arrow
   keys move and open, **Enter** picks, **Esc** closes, and typing a letter jumps to the entry
   starting with it. Where there is no builtin engine for that kind of work (text, for now), only
   **Remote** is offered.
3. A choice is saved as soon as you make it: **Saved** appears at the bottom of the window.

**Example.** Phrase Check is frequent and short, so you give it a cheap model: in Phrase Check's
page, open the list in its **Model** row and pick `openai/gpt-4o-mini` under
`remote::openrouter`.
Smart Notes keeps writing cards with Omnia's default, and Voice Answer keeps recognising speech on
your computer.

> **⚠ Watch out**
>
> - **The choice syncs; keys do not.** It is saved at once and comes with your collection to
>   every computer you sync. A provider you choose needs its key on every computer that uses it.
> - **A Smart Notes field with its own Provider keeps it.** Only fields left on *(inherit)*
>   follow the model chosen under Smart Notes' **Model**.
> - **Older settings become the starting choice.** A model set in Phrase Check's or Voice
>   Answer's own settings before a feature had its own model row shows there as its choice.
>   Picking **Omnia’s default** in that row replaces it.

## What each tab shows

| Tab | What you find there |
|---|---|
| **Text**, **Image**, **Sound** | The default provider and model for that kind, a usage table (calls, characters or tokens in and out, last use) for every model in use, the OpenRouter balance when that is your provider, and the test playground |
| **Speech recognition** | This computer's default speech engine and model: the local engine with a model size, a cloud service set up in the `[stt]` section of `providers.toml`, or one of your own endpoints from **🔑 Keys** that serves speech recognition (its speech models are listed, asked of the endpoint); and a test playground that shows what a model hears, word by word |
| **🔑 Keys** | One card per provider, with its fields, a link to its console, and for OpenRouter a live credit bar. An endpoint you added also has **Text model**, **Image model** and **Speech model** lists of what it serves and, when its server supports it, a **GPU** row to stop its models or set how long they stay loaded, and **Models & mode** to choose its models (omnia-infer) |
| **Native runtimes** | Optional engines that run on this computer: **omnia-infer (local)**, a language model, at the top; offline voices such as Piper and VietTTS; and the audio codec that lets cloze audio cut MP3 voices. Switch one on to install it; switch it off to remove it (omnia-infer has buttons instead, see below) |

The usage table lists the defaults, every model a Smart Notes field is set to use, and anything
else that has been called, so a one-off test shows up too.

## Native runtimes

![AI settings, Native runtimes tab: audio codec, speech recognition, Kokoro, Piper and VietTTS](images/native-runtimes.png)

- **Switch one on to install it, off to remove it.** Nothing is installed until you switch it on.
- A native runtime is installed into its own folder inside Omnia's data, apart from Anki.
- The first install downloads it, which can take a few minutes (VietTTS is the largest); the switch
  shows the progress and turns on when it is done.
- Switching one off says **Uninstalling…** until it is removed; on Windows that can take a few
  seconds while its engine stops. If something could not be deleted, the row says what and where.
- If the computer has no Python that suits the runtime, the first install also downloads Omnia's
  own copy of Python (25–70 MB, once); every runtime then uses it.
- When a feature needs a runtime you have not installed, its message names this tab.
- **omnia-infer (local)** has buttons instead of a switch: see the next section.

## omnia-infer (local): models on this computer

**omnia-infer (local)** is the first row on **Native runtimes**. It runs language models and
speech recognition on this computer, so the AI features can work without a cloud account or a key.
It used to be called omnia-llm: an install from before is moved over by itself, with its models
and its key (see the end of this section).

1. Press **Install**. Nothing is asked and no model is downloaded: Omnia installs omnia-infer
   (about 200 MB), makes a key, and starts it on the processor (CPU). The row shows each step with
   its progress. **Cancel** stops the install and removes what it downloaded.
2. When the row says **Running**, it shows the **Address** and the **API key**, each with
   **Copy**; the key stays hidden until you press **Show**. **🔑 Keys** now has an endpoint called
   **omnia-infer (local)**, with no model yet.
3. Pick its models on that card: **🔑 Keys** → **omnia-infer (local)** → **Models & mode** (next
   section). Only what you pick is downloaded.
4. To use it, pick **omnia-infer (local)** as **Omnia’s default** on **Text** or **Speech
   recognition**, or for one feature in that feature's own model row. Press **Run test** to try it:
   the first answer takes a few seconds while the model loads.

Other programs on this computer can use it too: copy the address and the key into them.

| Button | What it does |
|---|---|
| **Restart** | Starts it again, or starts it after a Stop |
| **Stop** | Stops it and keeps it stopped, even after Anki restarts, until you press **Restart**. Meanwhile, a feature that uses it says "omnia-infer is stopped — press Restart" |
| **New key** | Makes a new key. A program that used the old key needs the new one |
| **Show log** | The last lines of its log and of the two models used last, with the key hidden |
| **Uninstall** | Removes omnia-infer, its engines and its models from this computer. The endpoint stays in **🔑 Keys** and says "not installed" until you install it again |

- Opening Settings never starts or stops it. Unless you pressed **Stop**, it starts in the
  background when Anki opens, and stops when Anki closes.
- It listens on this computer only, and every request needs its key.

### Models & mode: picking models, CPU or GPU

An endpoint card for omnia-infer (this computer's, or one on a server) has a **Models & mode** line:

- **Mode**: **CPU** | **GPU**, the mode the server runs in highlighted. Press the other one to
  switch. When the machine cannot use a GPU, GPU is greyed out and the line says "GPU: not
  supported —" and why (no GPU, a driver missing or too old, an Intel Mac, and so on); Omnia
  installs nothing for it and does not try another way. When the mode cannot be changed from this card,
  the line says why: the key is not an admin key, or the server runs a config file written by hand
  (its mode is fixed there).
- **Text model** and **Speech model**: what the machine can run in that mode, **Recommended** first,
  then **Also runs here (slow, or may not fit)**. Each shows where it runs (**CPU** or **GPU**: on a
  Mac, speech recognition stays on the CPU in GPU mode), its size, whether it is downloaded, and a
  warning such as "not recommended on CPU (slow)" or "may not fit". **(none)** serves no model of
  that kind.

Pick a model, or the other mode, and confirm. The server downloads what is missing and loads it;
the line shows the step, the percent and the file, with **Cancel** while it downloads (nothing is
changed then). When it is done, the card's **Text model** or **Speech model** list shows the model
picked, and every feature using this endpoint uses it.

Switching the mode keeps the models the server serves, so a model its catalog marks not worth
running in the new mode (such as a large text model when you go back to **CPU**) is swapped for
that mode's default: the question before the switch names each one and what replaces it.

- A speech model picked here appears under the endpoint in every speech-recognition choice:
  **Speech recognition**'s default, its test playground, and Voice Answer's re-check
  (**Remote** → **omnia-infer (local)** → the model).
- If the server says the disk is full, it says how much it needs and how much is free.

### An omnia-infer on another machine

Add it as an endpoint on **🔑 Keys** with its address and a key. A key that may only use the server
shows **Models & mode** read-only: "This key cannot change the server; paste an admin key". To
change its models and mode from here, ask whoever runs it for an **admin key** and paste it into
**Admin key (optional)**, then **Save**. Keep an admin key private: reach the server through
Tailscale or an SSH tunnel, not a public address. A server that runs a config file written by hand
shows its models read-only: they are changed in that file.

### Moved from omnia-llm

When Omnia opens after the update, an omnia-llm install you had running (or stopped) is moved to
omnia-infer by itself: the row says **Installing…** with the step "Moving omnia-llm's files to
omnia-infer". Its downloaded model, its key and its address are kept, and so is every choice that
named it: the endpoint is now called **omnia-infer (local)**, and a choice that still says
**omnia-llm (local)** reaches it. An omnia-llm install that never finished waits for you: press
**Install**, and what it had downloaded is reused.

## When something looks wrong

| You see | Check |
|---|---|
| A feature says a provider has no key, or answers "HTTP 401" | The card on **🔑 Keys**: the key, then **Save** |
| "This provider has no Base URL set" | The endpoint's card on **🔑 Keys**: fill in **Base URL**, then **Save** |
| An endpoint you just added is missing from Smart Notes' pickers | Close Settings: Smart Notes refreshes its pickers when the window closes |
| Voices fetched on **Sound** are missing from Smart Notes' pickers | The window was closed before the voice list finished loading. Close and reopen Smart Notes; the voices are kept, so they appear then |
| "… isn't installed — enable it in … Native runtimes" | Switch that runtime on under **Native runtimes** |
| "omnia-infer is stopped — press Restart …" | You pressed **Stop**. Press **Restart** on its row under **Native runtimes** |
| "omnia-infer is not installed — install it …" | It was uninstalled. **Install** it again, or pick another provider |
| "Uninstalled, but … in … could not be deleted: still in use" | Something still had them open when they were deleted (on Windows, usually the runtime's engine in the second after it stopped). Close Anki and delete the folder the message names, or install that runtime again (**Install** on the omnia-infer row, the switch on the others), which starts from a clean folder |
| The omnia-infer row says **Failed** | **Show log** says why. On Windows, an antivirus may have blocked the engine: allow it, then press **Restart**. If GPU mode stopped working, its card in **🔑 Keys** says so: pick **CPU** there |
| The omnia-infer install stops with an error | The row names the step and omnia-infer's own reason. Make sure the computer is online and has about 1 GB free, then press **Install** again |
| A feature using omnia-infer says no text (or speech) model is set up | No model is chosen yet: **🔑 Keys** → its card → **Models & mode** |
| **Models & mode** says "omnia-infer is not running yet" | It starts with its first request; press **Try again** to start it now. If you pressed **Stop**, press **Restart** first |
| **Models & mode** is greyed out with "paste an admin key" | That key may use the server but not change it. Paste an admin key into **Admin key (optional)** and **Save** |
| A model download fails or stops | The line says why (a full disk says how much it needs). Nothing was changed: pick the model again, or a smaller one |
| Another program stopped working after **New key** | Give it the new key |
| An install ends with an error | Make sure the computer is online, then switch it on again. If the error asks for a Python version, install that one from python.org first |
| The usage table shows only the defaults | Nothing else has been used yet. Rows appear after the first call |
| In the speech playground, every word is plain | The engine reports no confidence per word (a cloud service, or an endpoint that does not send word data). The builtin engine does |
| A remote endpoint in the speech playground answers with an error | The endpoint may not serve speech recognition, or not that model any more: pick the endpoint again in **Provider** to list what it serves now |
| The model list of an endpoint says it cannot reach it, or lists nothing | Check its **Base URL** and **API key** on **🔑 Keys**, then press **Retry**. An omnia-infer with no model of that kind: pick one on its card (**Models & mode**) |
| The speech playground says "Could not open the microphone" | Allow Anki to use the microphone in the system's privacy settings, or choose a file instead |
| A feature fails on one computer only, naming a provider or asking for a key | The model chosen in its page came with the sync, but that computer has no key for the provider. Add the key on that computer's **🔑 Keys**, or set that model row back to **Omnia’s default** |
| A provider in a feature's model list reads "(saved)" | That provider is not set up on this computer (an endpoint removed, or added on another computer). Pick another one, or add it under **🔑 Keys** |
