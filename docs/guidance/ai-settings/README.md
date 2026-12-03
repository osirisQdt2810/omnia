# AI settings

Every AI feature in Omnia (Smart Notes, Phrase Check, and the voice features) uses the same
language models and voices. **AI settings** is the one window where you set them up.

![AI settings, Keys tab: one card per provider](images/keys.png)

## What it does

- **One place for every provider:** choose the models and voices, enter their keys, see how much
  each has been used, and try one out.
- **Optional local engines:** install the engines that run on your own computer, such as offline
  voices and speech recognition.
- **Works on its own:** it works whether or not any AI feature is switched on, so you can set a
  provider up before you turn on the feature that needs it.

## Where it is

| To… | Go to |
|---|---|
| Open it | *Tools → Omnia* → the **AI** tile → **AI settings** (top right, beside the category name) |
| Open it from Smart Notes | The Smart Notes window → **⚙ Options** → **AI settings ↗** (it opens on **🔑 Keys**) |
| Install a local engine from Smart Notes | **⚙ Options → Advanced** → **Native runtimes** → **Open AI settings ↗** |

The window has five tabs along the top: **Text**, **Image**, **Sound**, **🔑 Keys** and
**Native runtimes**.

## Set up a provider

1. Open **🔑 Keys** and fill in the card of the provider you use:
   - **Gemini · AI Studio** and **OpenRouter** take an API key.
   - **Gemini · Vertex AI** takes a service-account JSON file (pick it with **Browse…**) and a
     location.
   - **Your own server, or any other OpenAI-compatible service**: type a name under the cards and
     press **Add endpoint**, then fill in its **Base URL** and **API key** and press
     **↻ Load models**. See [Self-hosted models](../local-server/README.md).

   Press **Save** on the card. Keys are kept on this computer only; they are never synced.
2. Open **Text** and set the **Default model**: the provider and model every AI feature uses
   unless a feature says otherwise. Do the same on **Image** if you generate pictures, and on
   **Sound** for spoken audio. On **Sound**, **↻ Refresh voices** fetches the full voice list,
   and **Choose voices…** sets which voice speaks each language when a sound field is left on
   *Auto-detect*.
3. Check it: type something under **Test playground** and press **Run test**. Text appears in the
   box, an image opens with **🔍 Preview image**, and audio plays (with **🔊 Play again**).

## What each tab shows

| Tab | What you find there |
|---|---|
| **Text**, **Image**, **Sound** | The default provider and model for that kind, a usage table (calls, characters or tokens in and out, last use) for every model in use, the OpenRouter balance when that is your provider, and the test playground |
| **🔑 Keys** | One card per provider, with its fields, a link to its console, and for OpenRouter a live credit bar. An endpoint you added also has **↻ Load models** and, when its server supports it, a **GPU** row to stop its models or set how long they stay loaded |
| **Native runtimes** | Optional engines that run on this computer: offline voices such as Piper and VietTTS, and the audio codec that lets cloze audio cut MP3 voices. Switch one on to install it; switch it off to remove it |

The usage table lists the defaults, every model a Smart Notes field is set to use, and anything
else that has been called, so a one-off test shows up too.

## Native runtimes

![AI settings, Native runtimes tab: audio codec, speech recognition, Kokoro, Piper and VietTTS](images/native-runtimes.png)

- **Switch one on to install it, off to remove it.** Nothing is installed until you switch it on.
- A native runtime is installed into its own folder inside Omnia's data, apart from Anki.
- The first install downloads it, which can take a few minutes (VietTTS is the largest); the switch
  shows the progress and turns on when it is done.
- When a feature needs a runtime you have not installed, its message names this tab.

## When something looks wrong

| You see | Check |
|---|---|
| A feature says a provider has no key, or answers "HTTP 401" | The card on **🔑 Keys**: the key, then **Save** |
| "This provider has no Base URL set" | The endpoint's card on **🔑 Keys**: fill in **Base URL**, then **Save** |
| An endpoint you just added is missing from Smart Notes' pickers | Close AI settings: Smart Notes refreshes its pickers when the window closes |
| Voices fetched with **↻ Refresh voices** are missing from Smart Notes' pickers | The window was closed before the refresh finished. Close and reopen Smart Notes; the voices are kept, so they appear then |
| "… isn't installed — enable it in … Native runtimes" | Switch that runtime on under **Native runtimes** |
| An install ends with an error | Make sure the computer is online and has a Python 3 installed, then switch it on again |
| The usage table shows only the defaults | Nothing else has been used yet. Rows appear after the first call |
