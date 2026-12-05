# Note Maintenance

Note Maintenance cleans up text your notes already contain, with a preview first. It uses no AI, no
network and no API key.

![Note Maintenance's page in Omnia's settings: its note types, a note type's tasks, and the selected task's options](images/settings-pane.png)

## What it does

- **Tidies existing text.** It strips IPA transcriptions, copies a file name out of a
  `[sound:…]` tag, pairs synonyms back with their transcriptions, refills an example sentence
  from its cloze, and finds and replaces text in every field.
- **Shows every change first.** Nothing is written until you have seen every change.
- **One undo.** The whole batch is one undo step.

## Where

- *Tools → Omnia* → **Note Maintenance** in the sidebar, under **Editing**. Switch it on at the top
  right of its page. Its settings are on the same page, below: the note types, their tasks and
  each task's options. You can set it up while it is off.
- You run it from Anki's **Browse** window: select notes, right-click → **🧹 Omnia · Maintain
  Notes…**.

## How to use

1. On its page, type a note type's name in the search box on the left (*Search note types…*)
   and press **Add**. Add every note type you want to maintain.
2. Select a note type in the list. On the right, tick the tasks to run for it.
   - Select a task to see its options; the field boxes list that note type's fields.
   - Use **▲** / **▼** to change the order the tasks run in.
3. Press **Save** at the bottom of the page (nothing is kept until you do; **Revert** throws your
   changes away). While changes wait to be saved, the **EN | VI** switch brings you back here
   instead of changing the language: save or revert first.
4. In **Browse**, select the notes to clean (a mix of note types is fine), right-click →
   **🧹 Omnia · Maintain Notes…**.
5. The **Omnia — maintain notes** window lists each note that would change, and under it each
   field, with the text before (−) and after (+). Untick anything you want to keep as it is.
6. Press **Apply**. A tooltip says how many notes were updated. `Ctrl+Z` (*Edit → Undo*) puts the
   whole batch back.

### Example

Say a vocabulary note type has a **Synonyms** field and an empty **SynonymsNoIPA** field. You add
the note type and tick **Reformat synonyms** and **Strip IPA**, in that order:

| Step | Synonyms | SynonymsNoIPA |
|---|---|---|
| Before | modest, meek (ˈmɒdɪst, miːk) | |
| After Reformat synonyms | modest (ˈmɒdɪst), meek (miːk) | |
| After Strip IPA | modest (ˈmɒdɪst), meek (miːk) | modest, meek |

At step 5 the preview shows both changes on that note; **Apply** writes them.

## Watch out

> **⚠ Before a whole deck**
>
> - Try it on a handful of notes before a whole deck.
> - The fields start with example names (such as **Synonyms**): pick your own note type's fields in
>   each box.
> - Tasks run in the order of the list, so put a task that prepares text (like **Reformat
>   synonyms**) before one that reads it.
> - A change you did not want: press `Ctrl+Z` right away, and the whole batch is undone.

## Settings

Every note type keeps its own task list and options. The tasks:

| Task | What it does | Options |
|---|---|---|
| **Reformat synonyms** | Turns `a, b (ipa-a, ipa-b)` into `a (ipa-a), b (ipa-b)`. | **Field**; **Only pair when the counts match** (on: a list with fewer or more transcriptions than words is left alone). |
| **Strip IPA** | Removes the transcriptions from a comma-separated word list. | **Fields to strip**: a field to read, and a field to write to (empty = change the field itself). |
| **Extract audio file name** | Copies `meek.mp3` out of `[sound:meek.mp3]`. | **Audio fields to read**: an audio field, and a field to write the name to (empty = replace the tag in the audio field itself). |
| **Fill first example** | Refills a plain example sentence from its cloze version when the two have drifted apart. | **Source field**, **Target field**, **Similarity threshold** (`0.75`: how alike the two must be to be left alone). |
| **Replace text in all fields** | Replaces a piece of text everywhere in the note. Unticked until you tick it. | **Find** (exact text, case-sensitive), **Replace with** (empty = delete it). |

## When something looks wrong

| You see | What to do |
|---|---|
| *Omnia: select the notes to maintain first.* | No note is selected in Browse. |
| *Omnia: no note type has a maintenance task switched on* | Add a note type on Note Maintenance's page, tick at least one task, and press **Save**. |
| *Omnia: nothing to maintain.* followed by a list of note types | The selected notes' note types are not in your list. Add them on Note Maintenance's page. |
| *Omnia: the selected notes need no maintenance.* | The ticked tasks found nothing to change. |
| No **🧹 Omnia · Maintain Notes…** in the right-click menu | Note Maintenance is off, or you right-clicked the sidebar instead of the note list. |
| *… note(s) changed since the preview — left alone* | You edited those notes while the preview was open. Run it again. |
| **Replace text in all fields** did nothing | It is unticked, **Find** is empty, or the text differs in upper/lower case. |
| A change you did not want | Press `Ctrl+Z` right away: the whole batch is undone. |
