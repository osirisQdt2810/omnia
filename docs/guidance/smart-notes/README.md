# Smart Notes

## How to use

Type the word; Omnia writes the rest of the note: text, pictures and audio.

- You describe each [field](../glossary/README.md#field) once, per [note type](../glossary/README.md#note-type).
- Fields build on each other: the audio reads the example, which uses the word.

You set up a vocabulary note type, then add *resilient*.

1. **Set up a provider.** In [AI settings](../ai-settings/README.md), add a key and pick Omnia’s
   default. `edge_tts` and `google_translate` voices need no key.
2. **Choose the note type.** *Tools → Omnia* → **Smart Notes**, switch it on. In the sentence at the
   top, pick the note type and the field you type, such as `Word`. **All decks** limits it to some decks.

   ![Smart Notes: Fill Vocabulary (demo) notes from their Word field, in All decks](images/01-sentence.png)

3. **Describe each field.** In **Fields**, for each row:
   - turn **Generate** on and pick its **Type**: text, image or sound;
   - write its **Prompt**, such as `One natural example sentence using {{Word}}.`; `{{Word}}` is
     replaced by the note's field;
   - leave **[Provider](../glossary/README.md#provider)** and **Model** on *[(inherit)](../glossary/README.md#inherit)* to use Smart Notes' own model (**Change**, beside
     **Models these fields use**: **Text**, **Image** and **Sound**) or [Omnia’s default](../glossary/README.md#omnias-default); a sound row
     picks its **Provider**, then its **Model**, then its **Voice**, for every provider.
   - a sound row's **Voice** can be **Auto-detect (per language)**: each note is read in the voice
     set for its language in *AI settings* → **Sound** → **Choose voices…**. On a row whose
     **Provider** is *(inherit)*, **Voice** offers *(inherit)* and **Auto-detect (per language)**;
     *(inherit)* speaks with the **Sound** model, a provider with its model and its voice, and that
     voice can be **Auto-detect** too (offered once a language has a voice). Until you pick, it is
     Omnia’s default with the **Auto-detect** voice.
   - to hear several speakers, set the row's **Voice** to **Random voice** with the language you
     want, such as **Random voice (Vietnamese)**: each note gets one of the voices listed when you
     point at it, and keeps it when its audio is made again. A server of your own offers it when
     the **Sound model** on its card has two or more voices of a language. Open *AI settings* →
     **Sound** once while the server runs, so that Omnia knows its voices.
   - an image row draws its **Prompt** as written, so keep it a short, concrete scene (the image
     model reads only about the first 50 words); the AnkiVocabulary sample's **Image** row instead
     asks the **Text** model to turn its prompt into such a scene, then draws that.
   - a row meant for one kind of note only picks, under its name, **Only notes with** a field
     that kind fills, such as the field that makes its card. On a note that leaves that field
     empty, the row is left alone: not made, not *blocked*, not counted. The default is
     **Every note**.
   - Not sure what to write? **✨ Auto-prompt** drafts the prompts.

   ![The Fields table scrolled right: each row's Type, Prompt, Provider and Model, and the sound row's Voice](images/02-fields.png)

4. **Save.** *Unsaved changes* shows beside **Save** until you do (`Ctrl+S`, `⌘S` on macOS).
5. **Add a note.** In Anki's Add window, type `resilient` in **Word** and press **✨** (or
   `Ctrl+Shift+G`).

   ![The Add window: resilient typed in Word, the ✨ button at the end of the toolbar](images/03-add-button.png)

6. **Read the note.** A few seconds later the definition, the example, its audio and a picture are in.

   ![The Add window after ✨: Definition, Example, Example audio and Picture filled in](images/04-filled.png)

### Fill many notes

1. **Select notes** in the Browser, right-click → **✨ Omnia · Generate Smart Fields…**. On a deck
   or note type in the Browser's sidebar, it fills every note under it whose note type is set up
   in Smart Notes. A note type limited to some decks is filled only in those decks; its notes
   elsewhere count as skipped.
2. **Pick the fields and the overwrite.** Every field is ticked; untick the ones to leave alone.
   *Don't overwrite* fills empty fields only, except a field that follows another (a word's
   audio): it is remade when the field it follows changes. The other choices remake the ticked fields, and
   follow **When overwriting, replace**. The dialog starts on what your options say.

   ![Generate Smart Fields on 3 notes: every field ticked, and the overwrite choice](images/05-batch.png)

3. **Carry on studying.** It runs in the background, a chunk of notes at a time. A short tooltip
   shows when it starts, about every 100 notes (at most every 2 minutes), and at the end, with how
   many were generated, failed and skipped. While you review it keeps generating, until about
   2,000 notes wait to be written; what it made is written to your notes when you leave the review. Stop it on the Smart Notes card in
   *Tools → Omnia*. If you quit Anki, it goes on at the next start.

4. **Find what is left.** Search `tag:omnia::gen::failed` or `tag:omnia::gen::blocked` in the Browser.

### Read the text in a picture

A photo of a menu is in `Picture`; you want its words in `Text`.

1. **Choose the model once.** Set up a **Text-in-pictures model** as in
   [Read the text in a picture](../ai-settings/omnia-infer.md#read-the-text-in-a-picture).
2. **Set the row.** In **Fields**, on the row `Text`: turn **Generate** on, set **Type** to text, and
   click its **Tools** cell. Untick **AI** and tick **Text in a picture**.
3. **Say what to read.** **Field with the picture**: `Picture`. **Language of the text**: *English*, or
   *Vietnamese* when your omnia-infer runs on a Mac. Press **Done**, then **Save**.
4. **Fill it.** Paste the photo into `Picture` and press **✨**, or select many notes and use
   **✨ Omnia · Generate Smart Fields…**. `Text` now holds the menu, line by line.

Several pictures in the field are read in order, with an empty line between their texts. The row
needs no prompt.

## Watch out

- **Every request costs.** Each [field](../glossary/README.md#field) that reaches the AI is a request to your [provider](../glossary/README.md#provider).
- **A regeneration replaces what you typed** when **When overwriting, replace** is on *Anything* (the
  default). Choose *Only what Omnia generated (and you have not edited)* to keep your writing.
- **Edits count as yours.** A field changed by you or by Note Maintenance is no longer Omnia's, so
  *Only what Omnia generated* protects it.
- **Refresh after a review edit** remakes the fields made from one you edited, after you answer.
  Its change is its own undo step.
- **Record generation status in a field** adds a field to the [note type](../glossary/README.md#note-type): the next sync is a full sync.
- **`google_cloud` voices need billing** on your Google Cloud project.
- **A field you untick is not made**, not even when it is empty, unless it follows a ticked one,
  such as a picked word and its audio: that one is kept in step with it.
- **One run at a time.** A second **Generate Smart Fields…** is refused while one runs: start it
  again once the first has ended.
- **A field waits for its inputs.** It is *blocked*, and costs nothing, until the fields its prompt
  reads have content.

## When something looks wrong

| You see | What to do |
|---|---|
| Nothing happens on ✨ | Set the [note type](../glossary/README.md#note-type) up in Smart Notes, with **Generate** on in at least one row. |
| Every [field](../glossary/README.md#field) of a batch failed | Check the [provider](../glossary/README.md#provider) with **Run test** in *AI settings*. |
| A field is blocked | The message names the field its prompt reads. Fill that field first. |
| Save refuses a prompt: "A {{ }} placeholder is broken" | A `{{` is never closed, or holds no field name. Fix the braces. |
| "there is no picture in …" | Paste a picture into the field chosen as **Field with the picture**. |
| "… is a link to the web" | Copy the picture itself, not its address, and paste it into the field. |
| "… is not a PNG or JPEG picture" | Save it as PNG or JPEG and add it again. |
| "… is not in Anki's media folder" | Add the picture again, or sync the device that has it. |
| "The model wrote down its own thinking" | The model answered with its reasoning twice, so nothing was saved. Try again, or pick another model for that row. |
| Audio speaks every language in one voice | Set the row's **Voice** to **Auto-detect (per language)**, or **Change** → **Sound** → a model → **Auto-detect**. |
| **Random voice** says *the 25 voices saved* | Your server's voices have changed since you chose, or are not listed on this computer yet. It goes on working. If some notes fail because their voice is gone, pick the **Random voice** without those words and **Save**: only the notes of the missing voices, and those a new voice takes over, change voice when made again. |
| Audio fails with `403 … billing` | Enable billing for `google_cloud`, or switch the row to `edge_tts`. |
| An image field fails but text works | The provider has no image model. Set **Image model** on its card in **🔑 Keys**. |
| A regeneration kept an old value | Tick **Overwrite**, or turn on **Regenerate when batching**; check **When overwriting, replace**. |
| A field you wrote by hand was replaced | Set **When overwriting, replace** to *Only what Omnia generated (and you have not edited)*. |
| Undo after answering brought back old fields | The refresh after your edit is its own step: undo again to take back the answer. |
| A message is too short to tell what went wrong | *Tools → Add-ons* → Omnia → **View Files** → `user_files/omnia.log`. |

## Where

- *Tools → Omnia* → **Smart Notes**: the [note types](../glossary/README.md#note-type) and their [fields](../glossary/README.md#field).
- Options for every note type: **⚙ Options** → **General**.
- The clippers (installing them, which clipper's notes Smart Notes fills): **⚙ Options** →
  **Advanced** → **Open Clippers ↗**, or Tools → Omnia → **AI** → **Features** → **Clippers**.
- One note: **✨** in the Add or Browse editor, or `Ctrl+Shift+G`.
- One field: right-click in it → **✨ Omnia · Generate this field**.
- Many notes: Browser → right-click → **✨ Omnia · Generate Smart Fields…**.
