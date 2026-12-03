# Smart Notes

Smart Notes fills a note's fields (text, images and audio) from one base field, usually the
word. You describe once, per note type, how each field is made; Omnia then fills new notes as
you add them, or a whole deck at once.

## Where things are

| To… | Go to |
|---|---|
| Set it up | *Tools → Omnia* → **Smart Notes** → *Configure…* (the "Smart Notes ✨" window) |
| Choose providers, enter keys, see usage, try a prompt | [AI settings](../ai-settings/README.md): *Tools → Omnia* → **AI** → **AI settings**, or that window → **⚙ Options** → **AI settings ↗** |
| Change how generation behaves | That window → **⚙ Options** → **General** |
| Fill one note | In the Add or Browse editor: the **✨** button, or `Ctrl+Shift+G` |
| Fill one field | Right-click inside the field → **✨ Omnia · Generate this field** |
| Fill many notes | Browser → select notes → right-click → **✨ Omnia · Generate Smart Fields**. It is also on a deck or note type in the Browser's sidebar |
| See the order fields are made in | The window's **Dependencies** view → **▶ Preview gen order** |

The window shows one note type at a time: its **Note type**, **Base field** and **Decks** at the
top, then the **Fields** table (or the **Dependencies** view), and along the bottom
**+ Create field**, **✨ Auto-prompt**, **✦ Improve all prompts**, **⚙ Options**, **⤓ Export**
and **⤒ Import**. Press **Save** to keep your changes.

## Set it up

1. **A provider.** In [AI settings](../ai-settings/README.md), enter keys under **🔑 Keys**,
   pick a default for each kind on the **Text**, **Image** and **Sound** tabs, and check each
   with **Run test**. To give Smart Notes a different text or image model from the rest of
   Omnia, set it on Smart Notes' card under **Per feature**:
   - *Text and images:* a hosted provider with its API key, or your own server (see
     [Self-hosted models](../local-server/README.md)).
   - *Audio:* `google_translate` and `edge_tts` need no key. `google_cloud` (the Neural2 and
     WaveNet voices) needs a Google Cloud project with **billing enabled**. `kokoro` gives
     natural English voices on your own computer (see [Kokoro voices](../kokoro/README.md)).
2. **A note type.** Pick the note type and its base field, for example `Word`. **Decks** limits
   generation to some decks; with none ticked, every deck counts.
3. **A row per field.** In the Fields table, give each field you want filled a **Type** (text,
   image or sound) and a prompt, and tick **Generate**. **✨ Auto-prompt** drafts the prompts for
   you. For example:

   | Field | Type | Prompt | Provider |
   |---|---|---|---|
   | Definition | text | `Write a one-sentence definition of {{Word}}.` | your provider |
   | Example | text | `One natural example sentence using {{Word}}.` | your provider |
   | Picture | image | `A simple flat illustration of {{Word}}.` | your provider |
   | Example audio | sound | reads the Example field | `edge_tts` |

   **Tools** can fill a field without an AI: a cloze made from another field, or a tool of your
   own from **⚙ Options → Tools**. The default is the AI alone.

   `{{Word}}` is replaced by that field of the note. A row without a prompt sends the base field
   itself. On a text or image row, **Provider** and **Model** left on *(inherit)* use Smart
   Notes' choice under **AI settings → Per feature**, or Omnia's default when it has none.
   **Preview** tries a row's prompt on a random note.

## Use it

- **One note:** add a note with only `Word` filled and press **✨**. Text fields fill, the
  picture arrives as an image (its file name starts with `omnia-`), and the audio field gets the
  example read aloud. The usage table in **AI settings** (on its **Text**, **Image** and
  **Sound** tabs) counts each call against the provider that made it.
- **Many notes:** select them in the Browser and run **✨ Omnia · Generate Smart Fields**. When
  it finishes, a summary counts the fields that were generated, skipped, blocked and failed.
- **One field:** right-click it → **✨ Omnia · Generate this field**.

### The options

**⚙ Options → General** applies to every note type. Hover an option for its full explanation.

| Option | On |
|---|---|
| Pre-generate at review | When a card is shown, its empty smart fields are filled in the background |
| Refresh after a review edit | When you change a field while reviewing, the fields made from it are made again after you answer (below) |
| Generate in the background | A batch runs without Anki's progress window, so you can keep studying. Its progress shows on the Smart Notes tile in Omnia's settings, where you can also stop it |
| Regenerate when batching | A batch also regenerates fields that already have content |
| When overwriting, replace | Whose work a regeneration may replace (below) |
| Regenerate from clippers | The Web and Desktop Clippers may regenerate a note's fields |
| Allow empty sources | A field is generated even when every field its prompt uses is empty |
| Record generation status in a field | Each note's last result is also written into an `Omnia (gen status)` field (below) |

### Finding notes that did not fully generate

A note whose field failed is tagged `omnia::gen::failed`; a note with a blocked field is tagged
`omnia::gen::blocked`. A field whose tools found nothing to make (a cloze whose word is not in
the sentence) is not a failure and adds no tag. Generating or regenerating the note again
removes the tag once nothing fails or waits any more. Generating only some fields (for example
**Generate this field**) can add a tag but removes one only when every other empty field was
part of that run, because Omnia cannot tell whether a field it did not try still fails. While
you review, a refresh or pre-generation that wrote nothing also changes no tag, so the card on
screen is not redrawn just for a tag.

To also see the result on the note itself, tick **Record generation status in a field** and
save. Omnia then asks before adding a field named `Omnia (gen status)` to your Smart Notes note
types. Adding a field changes the note type, so your next sync is a one-way full sync (Anki asks
which side to keep). After that, every run writes a line such as
`failed: Image; blocked: Definition · 2026-12-02 16:40` or `ok · 2026-12-02 16:40` into it; a
run that covered only some fields starts with `partial:`. If you say no, the option stays on and
only the tags are written. Omnia asks again whenever you save the settings of a note type that
still lacks the field, which is also how a note type you set up later gets it. Unticking never
removes the field. Omnia never generates into this field and never uses it as an input.

When you send a word from a clipper, a tooltip says that generation started. The summary at
the end stays up longer when something failed or was blocked.

### When a field waits

A field waits only for the fields its tool actually reads. A prompt that uses `{{Definition}}`
waits until Definition has content; a row without a prompt waits for the base field. A waiting
field is reported as **blocked**, the message names the missing field, and no request is sent
for it, so it costs nothing.

In the **Dependencies** view you can draw arrows between fields: drag from one field's border
onto another. An arrow sets the **order** fields are made in; it makes a field wait only if
that field's tool reads the other one. **▶ Preview gen order** animates the order and marks a
field blocked only when an input it reads is missing.

### What a regeneration may replace

A field that already has content is left alone unless you ask for it to be regenerated: tick
**Overwrite** in its row (for that field, every time), or turn on **Regenerate when batching**
(for every field, during a batch). **When overwriting, replace** then decides whose work may be
thrown away:

- *Anything*: every filled field is regenerated.
- *Only what Omnia generated (and you have not edited)*: keeps everything you typed or edited
  yourself.
- *Only what Omnia did NOT generate*: keeps the audio and images Omnia already made, so you do
  not pay for them twice.

Omnia recognises its own work because it marks every text it writes with an invisible
fingerprint and names its media files `omnia-…`. A field that Omnia wrote and you then edited
counts as yours. Fields filled before this option existed carry no mark, so they count as not
Omnia's.

When an image or audio field is regenerated, the old file goes to Anki's media trash only if
Omnia made it. An image you pasted, or another add-on's audio, is never removed.

### When you edit a field while reviewing

Turn on **Refresh after a review edit** to keep a note's generated fields in step with your
corrections. Change a field while a card is on screen (with Edit Field During Review, the Edit
window or the Browser), then answer the card as usual. In the background, Omnia makes again every
field that is generated from what you changed, and every field generated from those: fix a typo
in *Example 1*, and *Example 1 (vi)*, *Example 1 (audio)* and *Example 1 (cloze)* are remade
from the corrected sentence.

- The field you changed is never overwritten, and neither is a field you change while the
  refresh is still running.
- **When overwriting, replace** still decides whose content may be replaced, and a field whose
  **Generate** is unticked is left alone. With *Anything* (the default), a remade field replaces
  whatever it held, including text you typed into it yourself. Choose *Only what Omnia
  generated* to keep your own writing in the fields that get remade.
- Nothing happens until you answer. Leaving the review without answering keeps your edit and
  remakes nothing.
- Editing the base field remakes almost the whole note, and every remade field is a request to
  your provider. The option is off by default for that reason.

### The pace of generated audio

In a sound row's **Voice** cell, the speed picker slows the voice down (0.7× to 0.9×) or speeds
it up (1.1× to 1.5×). **Speed: inherit** uses the add-on's default rate.

### Mixing voices

To hear more than one speaker across your cards, pick a provider in a sound row's **Provider**
cell, then choose **Random voice (<Language>)** in its **Voice** cell. Each note is then read by
one of that provider's voices for the language: hover over the choice to see which ones.

The voice follows the note's word, so a note keeps the same voice every time it is regenerated,
whether from a batch, the editor, review or a clipper. Changing the word may change the voice.
Two random sound fields on one card choose independently, so they may differ.

The choice is only offered when a provider is picked (not with **(inherit)**) and only for
languages where that provider has at least two voices.

## When it looks wrong

| You see | Likely cause |
|---|---|
| Nothing happens on ✨ | The note type is not set up in Smart Notes, or no row has **Generate** ticked |
| Every field of a batch failed | The provider: check it with **Run test** in **AI settings** |
| A field is blocked | The message names the missing field its tool reads. Fill that field, or change the tool |
| Audio fails with `403 … billing` | The `google_cloud` voices need billing; enable it, or switch the row to `edge_tts` |
| An image field fails but text works | The provider has no image model. Set **Image model** on its card in **AI settings → 🔑 Keys** |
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
