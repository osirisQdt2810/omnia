# Kokoro voices

## How to use

Natural English voices for Smart Notes audio, made on your computer.

- No account and no key. Once set up, it works offline.
- American and British accents.

You give the audio field of a vocabulary note type a Kokoro voice.

1. **Install the runtime.** *AI settings* → **Native runtimes** → switch on
   **Kokoro (English neural, local)**.
   - About 1.5 GB on macOS and Windows; about 6 GB on Linux.
   - A computer with no Python 3.10–3.12 also gets Omnia's own Python 3.12 (25–70 MB, once).

   ![Native runtimes: the Kokoro (English neural, local) switch](images/01-runtime.png)

2. **Pick it for a sound field.** In Smart Notes' **Fields**, set the sound row's **Provider** to
   `kokoro` and choose a **Voice**.
   - `af_heart` is the default. The first letter is the accent (`a` American, `b` British), the
     second the speaker (`f` female, `m` male).
   - **Random voice (English)** gives each note one of the voices; a note keeps its voice.
   - The speed picker under it goes from 0.5× to 2×.

   ![Smart Notes: a sound row with Provider kokoro and its Voice](images/02-row.png)

3. **Generate once.** The first audio downloads the voice model, about 330 MB, with its progress.
   - **Cancel** stops waiting; the download carries on, and the next try uses it.
   - Later audio starts in a few seconds, offline.
4. **Use it for every English field (optional).** *AI settings* → **Sound** → **Choose voices…** →
   pick a Kokoro voice in the **English** row. A sound field left on **Auto-detect** then speaks
   English with it.

## Watch out

- **English only.** For other languages keep `edge_tts`, `google_translate`, `piper` or `viettts`.
- **Windows uses the processor only,** even with a graphics card.
- **One note at a time.** A batch of many sound fields finishes field by field.
- **Switching the runtime off removes it,** with the voice model.
- **A Kokoro server on another computer:** set its address, ending in `/v1`, as `base_url` in the
  `[tts.kokoro]` section of `providers.toml`. Nothing is then installed here.

## When something looks wrong

| You see | What to do |
|---|---|
| *Kokoro (English neural, local) isn't installed — enable it in … Native runtimes* | Do step 1. |
| *kokoro: needs Python >= 3.10 and < 3.13, but no suitable interpreter was found* | Install Python 3.12 from python.org, restart Anki, and switch the runtime on again. |
| The install fails with a pip error | Check the connection and free a few GB of disk, then switch the runtime off and on. |
| *Kokoro could not prepare its voice model: could not download …* | The first download failed. Check the connection and generate again. |
| *… did not match its pinned size and checksum and was removed* | The download was damaged. Generate again. |
| *Kokoro voice … is not an English voice* | Pick a voice from the **Voice** list. |
| *… Is the Kokoro server reachable at …?* | A `base_url` is set: start that server, or clear `base_url` to use the runtime here. |
| The first audio of a session is slow | Normal: the model loads once per Anki session. |

## Where

- Install: *AI settings* → **Native runtimes** → **Kokoro (English neural, local)**.
- Use: Smart Notes → **Fields** → a sound row's **Provider** and **Voice**.
- English on Auto-detect: *AI settings* → **Sound** → **Choose voices…**.
