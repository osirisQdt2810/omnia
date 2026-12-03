# Kokoro voices

Kokoro is a small open-weight English speech model (Kokoro-82M, Apache-2.0 licence). Omnia offers it
as the **kokoro** sound provider in Smart Notes.

## What it does

- **Natural English voices:** they sound natural enough for listening and speaking practice.
- **On your own computer:** no account and no key, and once it is set up it works offline.
- **English only**, in American and British accents. For other languages keep using `edge_tts`,
  `google_translate`, `piper` or `viettts`.

## The voices

| Voice | Accent | Speaker |
|---|---|---|
| `af_heart` (the default) | American | Heart, female |
| `af_bella` | American | Bella, female |
| `af_nicole` | American | Nicole, female |
| `af_sarah` | American | Sarah, female |
| `am_michael` | American | Michael, male |
| `am_fenrir` | American | Fenrir, male |
| `am_puck` | American | Puck, male |
| `am_adam` | American | Adam, male |
| `bf_emma` | British | Emma, female |
| `bf_isabella` | British | Isabella, female |
| `bm_george` | British | George, male |
| `bm_fable` | British | Fable, male |
| `bm_lewis` | British | Lewis, male |

The first letter is the accent (`a` American, `b` British), the second the speaker (`f` female,
`m` male). Kokoro has a few more English voices of lower quality; you can type one of them into
the Voice cell if you want it, but they are not offered in the pickers.

## Set it up

1. **Install the runtime.** Open **Tools → Omnia**, go to the **AI** section and press **AI settings**.
   Under **Native runtimes**, tick **Kokoro (English neural, local)**.
   - Omnia creates a separate environment for it and installs Kokoro and PyTorch there; this takes
     a few minutes. Anki itself is not changed.
   - The download is about 1.5 GB on macOS and Windows; on Linux it is several GB, because the Linux
     PyTorch includes the NVIDIA graphics libraries.
   - You need Python 3.10, 3.11 or 3.12 installed on the computer for this step (see *When it goes
     wrong* below).
2. **Pick it for a sound field.** In the Fields table, set a sound row's **Provider** to
   `kokoro` and choose a voice in its **Voice** cell. To make Kokoro the default for new sound
   rows, choose it in **AI settings → Sound**.
3. **Generate once.** The first generation downloads the voice model (about 330 MB) and shows
   the progress in the window that is open.
   - **Cancel** stops waiting; the download carries on in the background, so the next try picks it
     up.
   - Later generations start in a few seconds and need no internet.

Kokoro's audio is saved as MP3, like Edge's.

## A different voice on each note

Set the row's **Voice** cell to **Random voice (English)**. Each note is then read by one of the
voices in the table above, mixing American and British speakers. A note keeps its voice every
time it is regenerated; see *Mixing voices* in the [Smart Notes guide](../smart-notes/README.md).

## Speed

The row's speed picker (and the global speed under **AI settings → Sound**) works with Kokoro
from 0.5× to 2×.

## English in Auto-detect

Kokoro's voices are listed in the **English** row of **Auto-detect voices** (**AI settings →
Sound**). Choose one there and every sound field left on Auto-detect speaks English with it.

## Settings

Kokoro's settings are the `[tts.kokoro]` section of `providers.toml`, in the add-on's
`user_files/config` folder. Close Anki before editing it, and reopen it afterwards.

| Setting | What it does |
|---|---|
| `voice` | The voice used when a field does not pick one. Default `af_heart` |
| `device` | What runs the model: `auto` (an NVIDIA graphics card on Linux if there is one, else the processor), or `cpu`, `cuda`, `mps` to choose. On Windows the runtime installs the processor-only PyTorch, so Kokoro always uses the processor there, graphics card or not. `mps` is the Apple Silicon graphics chip, which is usually slower than the processor for Kokoro. A choice the computer does not have falls back to the processor |
| `base_url` | Leave empty to use the runtime installed above. Fill it in to use a Kokoro server running somewhere else instead (see below) |

## Using a Kokoro server on another computer

If you already run a Kokoro server that offers the OpenAI-style speech endpoint (for example
Kokoro-FastAPI, often on a computer with a graphics card), set `base_url` to its address ending
in `/v1`, such as `http://<server>:8880/v1`. Omnia then sends the text there and installs and
starts nothing locally, so step 1 above is not needed. The voices and **Random voice (English)**
work the same way.

The general `openai_compatible` provider can also reach such a server (with `kokoro` as the
model), but its voice picker lists OpenAI's voice names, not Kokoro's.

## When it goes wrong

| What you see | What to do |
|---|---|
| *Kokoro (English neural, local) isn't installed — enable it in Tools → Omnia → AI → AI settings → Native runtimes* | Do step 1 above |
| *kokoro: needs Python >= 3.10 and < 3.13, but no suitable interpreter was found* | Install Python 3.12 from python.org (it can sit next to a newer Python), restart Anki, and tick the runtime again. Kokoro does not support Python 3.13 yet |
| The install fails with a pip error | Check the internet connection and that there is a few GB of free disk space, then untick and tick the runtime again |
| *Kokoro could not prepare its voice model: could not download …* | The first-use download failed; check the internet connection and generate again |
| *… did not match its pinned size and checksum and was removed* | The download was damaged; generate again to fetch it afresh |
| *Kokoro voice … is not an English voice* | The Voice cell holds a voice Kokoro cannot speak here; pick one from the table above |
| *… Is the Kokoro server reachable at …?* | `base_url` is set, so Omnia uses that server; check that it is running and the address is right, or clear `base_url` to use the local runtime |
| The first audio of a session is slow | Normal: the model loads once per Anki session, then each note takes a moment |
| A batch of many sound fields takes a while | Kokoro reads one note at a time on your computer, so a batch finishes field by field rather than all at once |

To free the disk space, untick the runtime in **AI settings → Native runtimes**: that removes the runtime and the
downloaded model together.
