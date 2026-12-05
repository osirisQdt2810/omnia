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
  voices, speech recognition and **omnia-llm**, a language model that needs no cloud account.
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
     press **Add endpoint**, then fill in its **Base URL** and **API key** and press
     **↻ Load models**. See [Self-hosted models](../local-server/README.md).

   Press **Save** on the card. Keys are kept on this computer only; they are never synced.
2. Open **Text** and set **Omnia’s default**: the provider and model every AI feature uses
   unless you choose another in its own page. Pick it in three steps: **Source** is
   **Builtin (on this computer)** for an engine Omnia runs itself, or **Remote (an endpoint)** for
   a cloud service or one of your own endpoints; then the engine or endpoint, shown as `builtin::…`
   or `remote::…` (your own endpoints, such as an omnia-infer, come last under Remote); then its
   model (on **Sound**, its voice). A model belongs to its provider, so the two
   are saved together: pick both, then press **Save** in the bar that appears under them
   (`Ctrl+S`, `⌘S` on macOS), or **Revert** to keep what was saved. Do the same on **Image** if you generate
   pictures, on **Speech recognition** if you answer cards by voice, and on **Sound** for spoken
   audio. On **Sound**, **↻ Refresh voices** fetches the full voice list, and
   **Choose voices…** sets which voice speaks each language when a sound field is left on
   *Auto-detect*.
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
2. Open its list. The first entry, **Omnia’s default — …**, follows the tab of that kind here and
   says what it is now. Under **Builtin (on this computer)** are each engine's models
   (`builtin::faster_whisper · small.en`); under **Remote (an endpoint)** are the cloud services
   and your own endpoints. A remote one takes its model in the box beside the list. Where there
   is no builtin engine for that kind of work (text, for now), only **Remote** is offered.
3. A choice is saved as soon as you make it: **Saved** appears at the bottom of the window.

**Example.** Phrase Check is frequent and short, so you give it a cheap model: in Phrase Check's
page, open the list in its **Model** row, pick `remote::openrouter`, and type
`openai/gpt-4o-mini` in the box beside it.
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
| **Speech recognition** | This computer's default speech engine and model: the local engine with a model size, a cloud service set up in the `[stt]` section of `providers.toml`, or one of your own endpoints from **🔑 Keys** that serves speech recognition (type the model it serves); and a test playground that shows what a model hears, word by word |
| **🔑 Keys** | One card per provider, with its fields, a link to its console, and for OpenRouter a live credit bar. An endpoint you added also has **↻ Load models** and, when its server supports it, a **GPU** row to stop its models or set how long they stay loaded |
| **Native runtimes** | Optional engines that run on this computer: **omnia-llm (local)**, a language model, at the top; offline voices such as Piper and VietTTS; and the audio codec that lets cloze audio cut MP3 voices. Switch one on to install it; switch it off to remove it (omnia-llm has buttons instead, see below) |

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
- **omnia-llm (local)** has buttons instead of a switch: see the next section.

## omnia-llm (local): a language model on this computer

**omnia-llm (local)** is the first row on **Native runtimes**. It runs a small language model on
this computer, so the AI features can work without a cloud account or a key.

1. Press **Install**. Nothing is asked: Omnia installs omnia-llm, picks the model it recommends
   for this computer's memory, downloads that model (about 1.1 GB) and the engine that runs it,
   makes a key, and starts it. The row shows each step with its progress. **Cancel** stops the
   install and removes what it downloaded.
2. When the row says **Running**, it shows the **Address** and the **API key**, each with
   **Copy**; the key stays hidden until you press **Show**. **🔑 Keys** now has an endpoint called
   **omnia-llm (local)**.
3. To use it, pick **omnia-llm (local)** as **Omnia’s default** on **Text**, or for one feature
   in that feature's own model row. Press **Run test** to try it: the first answer takes a few seconds while
   the model loads.

Other programs on this computer can use it too: copy the address and the key into them.

| Button | What it does |
|---|---|
| **Restart** | Starts it again, or starts it after a Stop |
| **Stop** | Stops it and keeps it stopped, even after Anki restarts, until you press **Restart**. Meanwhile, a feature that uses it says "omnia-llm is stopped — press Restart" |
| **New key** | Makes a new key. A program that used the old key needs the new one |
| **Show log** | The last lines of its log, with the key hidden |
| **Uninstall** | Removes omnia-llm, its engine and its model from this computer. The endpoint stays in **🔑 Keys** and says "not installed" until you install it again |

- Opening Settings never starts or stops it. Unless you pressed **Stop**, it starts in the
  background when Anki opens, and stops when Anki closes.
- It listens on this computer only, and every request needs its key.

### CPU or GPU

omnia-llm starts on the processor (CPU), which works on every computer. To use the GPU, open
**🔑 Keys** → the **omnia-llm (local)** card → the **Mode** line under **GPU**:

- **CPU** or **GPU**. GPU is greyed out, with the reason, when this computer cannot use it: no GPU,
  a driver that is missing or too old, an Intel Mac, and so on.
- Under it are the models recommended for that mode, with their size and whether they are
  downloaded already. Click one to switch: omnia-llm downloads what is missing, then restarts in
  that mode. Follow it on **Native runtimes**.
- If GPU mode does not start, the row on **Native runtimes** says why; pick a CPU model on the same
  line to go back.

On the card of an omnia-llm running on another machine, the **Mode** line only shows what that
machine can run.

## When something looks wrong

| You see | Check |
|---|---|
| A feature says a provider has no key, or answers "HTTP 401" | The card on **🔑 Keys**: the key, then **Save** |
| "This provider has no Base URL set" | The endpoint's card on **🔑 Keys**: fill in **Base URL**, then **Save** |
| An endpoint you just added is missing from Smart Notes' pickers | Close Settings: Smart Notes refreshes its pickers when the window closes |
| Voices fetched with **↻ Refresh voices** are missing from Smart Notes' pickers | The window was closed before the refresh finished. Close and reopen Smart Notes; the voices are kept, so they appear then |
| "… isn't installed — enable it in … Native runtimes" | Switch that runtime on under **Native runtimes** |
| "omnia-llm is stopped — press Restart …" | You pressed **Stop**. Press **Restart** on its row under **Native runtimes** |
| "omnia-llm is not installed — install it …" | It was uninstalled. **Install** it again, or pick another provider |
| "Uninstalled, but … in … could not be deleted: still in use" | Something still had them open when they were deleted (on Windows, usually the runtime's engine in the second after it stopped). Close Anki and delete the folder the message names, or install that runtime again (**Install** on the omnia-llm row, the switch on the others), which starts from a clean folder |
| The omnia-llm row says **Failed** | **Show log** says why. On Windows, an antivirus may have blocked the engine: allow it, then press **Restart**. If it failed in GPU mode, pick a CPU model on its card in **🔑 Keys** |
| The omnia-llm install stops with an error | The row names the step and the reason. Make sure the computer is online and has about 2 GB free, then press **Install** again |
| Another program stopped working after **New key** | Give it the new key |
| An install ends with an error | Make sure the computer is online, then switch it on again. If the error asks for a Python version, install that one from python.org first |
| The usage table shows only the defaults | Nothing else has been used yet. Rows appear after the first call |
| In the speech playground, every word is plain | The engine reports no confidence per word (a cloud service, or an endpoint that does not send word data). The builtin engine does |
| A remote endpoint in the speech playground answers with an error | The endpoint may not serve speech recognition, or not the model you typed. Check the model name with whoever runs it |
| The speech playground says "Could not open the microphone" | Allow Anki to use the microphone in the system's privacy settings, or choose a file instead |
| A feature fails on one computer only, naming a provider or asking for a key | The model chosen in its page came with the sync, but that computer has no key for the provider. Add the key on that computer's **🔑 Keys**, or set that model row back to **Omnia’s default** |
| A provider in a feature's model list reads "(saved)" | That provider is not set up on this computer (an endpoint removed, or added on another computer). Pick another one, or add it under **🔑 Keys** |
