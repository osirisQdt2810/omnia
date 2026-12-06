# Smart Notes

Making good cards takes longer than studying them. With Smart Notes you type the word, and Omnia
writes the rest of the note: text, images and audio.

![Smart Notes' page: the models its fields use, one sentence saying what is filled, then one row per field with its prompt, provider and voice](images/window.png)

## What it does

- **Fills a note from one field.** Smart Notes fills a note's fields (text, images and audio) from
  one base field, usually the word: a definition, the pronunciation, example sentences, a
  translation, a cloze sentence, audio of every part, and a picture.
- **You describe each field once.** Per note type, you say how each field is made. Omnia then
  fills new notes as you add them, or a whole deck at once.
- **Fields build on each other.** The example needs the word, the cloze needs the example, the
  audio reads the example: Omnia works out the order and makes each field from the ones it needs.

Good to know:

- **Some fields cost nothing.** A cloze is made from your own example sentence without asking the
  AI, and the free voices (`edge_tts`, `google_translate`) need no key.
- **Natural voices on your own computer.** Kokoro (English, American and British accents), Piper
  and VietTTS (Vietnamese) run offline once installed from **AI → Settings**.
- **Your edits are safe.** A field you wrote yourself is not overwritten unless you ask.

## Where

| To… | Go to |
|---|---|
| Set it up | *Tools → Omnia* → **Smart Notes** in the sidebar: its page, under its switch |
| Choose providers, enter keys, see usage, try a prompt | [AI settings](../ai-settings/README.md): *Tools → Omnia* → the ⚙ button at the left of **AI** in the sidebar (**AI settings**), or Smart Notes' page → **⚙ Options** → **Settings ↗** |
| Change how generation behaves | Smart Notes' page → **⚙ Options** → **General** |
| Fill one note | In the Add or Browse editor: the **✨** button, or `Ctrl+Shift+G` |
| Fill one field | Right-click inside the field → **✨ Omnia · Generate this field** |
| Fill many notes | Browser → select notes → right-click → **✨ Omnia · Generate Smart Fields**. It is also on a deck or note type in the Browser's sidebar |
| See the order fields are made in | The page's **Dependencies** view → **▶ Preview gen order** |

The page shows one note type at a time:

- at the top, the **models these fields use** for text, speech and images: Smart Notes' own
  choice, or Omnia's default. **Change** opens Smart Notes' **Model** under them, where you
  choose its text and image model (**Omnia’s default**, or an engine or endpoint and its model;
  saved as soon as you pick it). For speech it is your **Auto-detect voices**
  (**Settings → Sound**), since a voice left on **Auto-detect** speaks with the one set for the
  note's language; *(not set)* means none is set yet. **Voices in Settings** opens the AI
  settings on that tab, in the same window;
- then one sentence saying what is filled: *Fill [note type] notes from their [base field]
  field, in [decks]*, where each bracket is a control;
- then the **Fields** table (or the **Dependencies** view);
- along the bottom, **+ Create field**, **✨ Auto-prompt**, **✦ Improve all prompts**,
  **⚙ Options**, **⤓ Export** and **⤒ Import**.

The table, its decks and its options are saved together: when something waits to be saved,
*Unsaved changes* shows beside **Save**. Press **Save** (`Ctrl+S`, `⌘S` on macOS) to keep it.

## How to use

### Set it up

1. **A provider.** In [AI settings](../ai-settings/README.md), enter keys under **🔑 Keys**, pick a
   default for each kind on the **Text**, **Image** and **Sound** tabs, and check each with
   **Run test**:
   - *Text and images:* a hosted provider with its API key, or your own server (see
     [Self-hosted models](../local-server/README.md)).
   - *Audio:* `google_translate` and `edge_tts` need no key. `google_cloud` (the Neural2 and
     WaveNet voices) needs a Google Cloud project with **billing enabled**. `kokoro` gives
     natural English voices on your own computer (see [Kokoro voices](../kokoro/README.md)).
   - *A model of its own:* to give Smart Notes a different text or image model from the rest of
     Omnia, press **Change** at the top of its page and set it under **Model**.
2. **A note type.** In *Tools → Omnia*, open **Smart Notes** in the sidebar and switch it on. In
   the sentence at the top of its page, pick the note type and its base field,
   for example `Word`. The decks button (*All decks*) limits generation to some decks; with none
   ticked, every deck counts.
3. **A row per field.** In the Fields table, give each field you want filled a **Type** (text,
   image or sound) and a prompt, and tick **Generate**. Not sure what to write?
   **✨ Auto-prompt** drafts the prompts for you. For example:

   | Field | Type | Prompt | Provider |
   |---|---|---|---|
   | Definition | text | `Write a one-sentence definition of {{Word}}.` | your provider |
   | Example | text | `One natural example sentence using {{Word}}.` | your provider |
   | Picture | image | `A simple flat illustration of {{Word}}.` | your provider |
   | Example audio | sound | reads the Example field | `edge_tts` |

   - `{{Word}}` is replaced by that field of the note. A row without a prompt sends the base field
     itself.
   - **Tools** can fill a field without an AI: a cloze made from another field, or a tool of your
     own from **⚙ Options → Tools**. The default is the AI alone.
     When none of a row's tools reads the prompt, its Prompt cell is greyed out: the text is
     kept, but nothing uses it.
   - On a text or image row, **Provider** and **Model** left on *(inherit)* use Smart Notes'
     own model (**Change** at the top), or Omnia's default when it has none.
   - **Preview** tries a row's prompt on a random note.
4. **Save.**

### Generate

- **One note:** add a note with only `Word` filled and press **✨** (or `Ctrl+Shift+G`). Text
  fields fill, the picture arrives as an image (its file name starts with `omnia-`), and the audio
  field gets the example read aloud.

  ![The ✨ button in Anki's Add window](images/editor-button.png)

- **Many notes:** select them in the Browser and run **✨ Omnia · Generate Smart Fields**. When it
  finishes, a summary counts the fields that were generated, skipped, blocked and failed.
- **One field:** right-click it → **✨ Omnia · Generate this field**.
- The usage table in **AI → Settings** (on its **Text**, **Image** and **Sound** tabs) counts each
  call against the provider that made it.
- When you send a word from a clipper, a tooltip says that generation started. The summary at the
  end stays up longer when something failed or was blocked.

### Example

With a few more fields than the table in step 3, you add a note with only `resilient` and press
✨. A few seconds later the note has:

| Field | Filled with |
|---|---|
| Pronunciation | `/rɪˈzɪliənt/` |
| Definition | *able to recover quickly from difficult situations* |
| Example | *Children are often more resilient than adults think* |
| Cloze | *Children are often more r_______ than adults think* |
| Translation, audio, picture | the translation, the audio of the word and of the example, and a small picture |

## When a field waits

- A field waits only for the fields its tool actually reads. A prompt that uses `{{Definition}}`
  waits until Definition has content; a row without a prompt waits for the base field.
- A waiting field is reported as **blocked**, the message names the missing field, and no request
  is sent for it, so it costs nothing.

**See how your fields build on each other.** The **Dependencies** view draws every field as a
node, and an arrow says which field is made first: the word leads to its definition, the example
sentence to its audio, cloze and translation.

![The Dependencies view: each field is a node, arrows show which fields it is made from](images/dependencies.png)

- **Draw an arrow:** drag from one field's border onto another.
- An arrow sets the **order** fields are made in; it makes a field wait only if that field's tool
  reads the other one.
- **▶ Preview gen order** animates the order the fields will be filled in, and marks a field
  blocked only when an input it reads is missing.

## What a regeneration may replace

A field that already has content is left alone unless you ask for it to be regenerated:

- tick **Overwrite** in its row (for that field, every time), or
- turn on **Regenerate when batching** (for every field, during a batch).

**When overwriting, replace** then decides whose work may be thrown away:

| Choice | What it keeps |
|---|---|
| *Anything* | nothing: every filled field is regenerated |
| *Only what Omnia generated (and you have not edited)* | everything you typed or edited yourself |
| *Only what Omnia did NOT generate* | the audio and images Omnia already made, so you do not pay for them twice |

- Omnia recognises its own work because it marks every text it writes with an invisible
  fingerprint and names its media files `omnia-…`.
- A field that Omnia wrote and you then edited counts as yours.
- Fields filled before this option existed carry no mark, so they count as not Omnia's.
- When an image or audio field is regenerated, the old file goes to Anki's media trash only if
  Omnia made it. An image you pasted, or another add-on's audio, is never removed.

## When you edit a field while reviewing

Turn on **Refresh after a review edit** to keep a note's generated fields in step with your
corrections:

1. Change a field while a card is on screen (with Edit Field During Review, the Edit window or the
   Browser).
2. Answer the card as usual.
3. In the background, Omnia makes again every field that is generated from what you changed, and
   every field generated from those.

*Example:* fix a typo in *Example 1*, and *Example 1 (vi)*, *Example 1 (audio)* and *Example 1
(cloze)* are remade from the corrected sentence.

- The field you changed is never overwritten, and neither is a field you change while the refresh
  is still running.
- **When overwriting, replace** still decides whose content may be replaced, and a field whose
  **Generate** is unticked is left alone.
- Nothing happens until you answer. Leaving the review without answering keeps your edit and
  remakes nothing.

## Finding notes that did not fully generate

| Tag | Means |
|---|---|
| `omnia::gen::failed` | a field of the note failed |
| `omnia::gen::blocked` | a field of the note is blocked |

- A field whose tools found nothing to make (a cloze whose word is not in the sentence) is not a
  failure and adds no tag.
- Generating or regenerating the note again removes the tag once nothing fails or waits any more.
- Generating only some fields (for example **Generate this field**) can add a tag but removes one
  only when every other empty field was part of that run, because Omnia cannot tell whether a
  field it did not try still fails.
- While you review, a refresh or pre-generation that wrote nothing also changes no tag, so the card
  on screen is not redrawn just for a tag.

**To see the result on the note itself**, tick **Record generation status in a field** and save:

- Omnia then asks before adding a field named `Omnia (gen status)` to your Smart Notes note types.
- After that, every run writes a line such as
  `failed: Image; blocked: Definition · 2026-12-02 16:40` or `ok · 2026-12-02 16:40` into it; a
  run that covered only some fields starts with `partial:`.
- If you say no, the option stays on and only the tags are written. Omnia asks again whenever you
  save the settings of a note type that still lacks the field, which is also how a note type you
  set up later gets it.
- Unticking never removes the field. Omnia never generates into this field and never uses it as an
  input.

## Voices

### The pace of generated audio

In a sound row's **Voice** cell, the speed picker slows the voice down (0.7× to 0.9×) or speeds it
up (1.1× to 1.5×). **Speed: inherit** uses the add-on's default rate.

### Mixing voices

To hear more than one speaker across your cards:

1. Pick a provider in a sound row's **Provider** cell.
2. Choose **Random voice (<Language>)** in its **Voice** cell. Each note is then read by one of
   that provider's voices for the language: hover over the choice to see which ones.

- The voice follows the note's word, so a note keeps the same voice every time it is regenerated,
  whether from a batch, the editor, review or a clipper. Changing the word may change the voice.
- Two random sound fields on one card choose independently, so they may differ.
- The choice is only offered when a provider is picked (not with **(inherit)**) and only for
  languages where that provider has at least two voices.

## Watch out

> **⚠ What costs money, and what can be replaced**
>
> - Every generated field that reaches the AI is a request to your provider. Editing the base field
>   with **Refresh after a review edit** on remakes almost the whole note; the option is off by
>   default for that reason.
> - With **When overwriting, replace** on *Anything* (the default), a remade field replaces
>   whatever it held, including text you typed into it yourself. Choose *Only what Omnia
>   generated* to keep your own writing in the fields that get remade.
> - Adding the `Omnia (gen status)` field changes the note type, so your next sync is a one-way
>   full sync (Anki asks which side to keep).

## Settings

**⚙ Options → General** applies to every note type. The **ⓘ** after an option's name gives its full explanation: point at it, move to it with Tab, or click it.

| Option | On |
|---|---|
| Pre-generate at review | When a card is shown, its empty smart fields are filled in the background |
| Refresh after a review edit | When you change a field while reviewing, the fields made from it are made again after you answer (see above) |
| Generate in the background | A batch runs without Anki's progress window, so you can keep studying. Its progress shows in Smart Notes' row on the overview of Omnia's settings, where you can also stop it |
| Regenerate when batching | A batch also regenerates fields that already have content |
| When overwriting, replace | Whose work a regeneration may replace (see above) |
| Regenerate from clippers | The Web and Desktop Clippers may regenerate a note's fields |
| Allow empty sources | A field is generated even when every field its prompt uses is empty |
| Record generation status in a field | Each note's last result is also written into an `Omnia (gen status)` field (see above) |

## When something looks wrong

| You see | What to do |
|---|---|
| Nothing happens on ✨ | The note type is not set up in Smart Notes, or no row has **Generate** ticked |
| Every field of a batch failed | The provider: check it with **Run test** in **AI → Settings** |
| A field is blocked | The message names the missing field its tool reads. Fill that field, or change the tool |
| Save refuses a prompt: "A {{ }} placeholder is broken" | A `{{` is never closed (`{{Word` or `{{Word}`) or has no field name in it. Fix the braces. Literal JSON in a prompt, whose objects end in `}}`, is fine |
| Audio fails with `403 … billing` | The `google_cloud` voices need billing; enable it, or switch the row to `edge_tts` |
| An image field fails but text works | The provider has no image model. Set **Image model** on its card in **Settings → 🔑 Keys** |
| A regeneration kept an old value | Neither **Overwrite** nor **Regenerate when batching** is on, or **When overwriting, replace** protects that field |
| Every note uses the same voice with **Random voice** | The notes' word field is empty: the voice follows the word, so an empty one always gets the same voice |
| A **Random voice** row speaks with the **Auto-detect** voice | The row's provider has no voice for that language any more, so it falls back to your **Auto-detect voices** setting for it |
| A field you edited while reviewing did not update the fields made from it | **Refresh after a review edit** is off, the card was not answered, the dependent field's **Generate** is unticked, or **When overwriting, replace** protects it |
| "Omnia: couldn't refresh … field(s) after your edit" | The provider failed for those fields. The log names them; regenerate them by hand once the provider works again |
| Undo right after answering brought back the old dependent fields, not the card | The refresh after a review edit is its own undo step ("Update Note"), recorded after "Answer Card". The first undo reverses the refresh; undo again to take back the answer |
| A field you wrote by hand was replaced after a review edit | **When overwriting, replace** is set to *Anything*. Set it to *Only what Omnia generated* to protect your own writing |
| You need the notes that did not fully generate | In the Browser, search `tag:omnia::gen::*` (or `tag:omnia::gen::failed`, `tag:omnia::gen::blocked`). Regenerating a note removes its tag once it generates cleanly |
| **Record generation status in a field** is on but nothing is written | The note type has no `Omnia (gen status)` field: you said no when asked. Save that note type's settings again to be asked again |
| A note keeps its `omnia::gen::failed` tag after you regenerated a field | Another field of the note is still empty and was not part of that run. Regenerate the whole note, or that field too |
| A message is too short to tell what went wrong | Anki → *Tools → Add-ons* → Omnia → **View Files** → `user_files/omnia.log` has the full story |
