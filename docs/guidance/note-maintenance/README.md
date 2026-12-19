# Note Maintenance

## How to use

Note Maintenance cleans up text in many notes at once. You see every change before it is written.
It uses no AI, no network and no [API key](../glossary/README.md#api-key).

Your vocabulary notes hold synonyms like *modest, meek (ˈmɒdɪst, miːk)*. You want each word
paired with its own IPA, and a copy without IPA in **SynonymsNoIPA**.

1. **Add your note type.** On Note Maintenance's page, type its name under **[Note types](../glossary/README.md#note-type)** and
   press **Add**.
   ![Note Maintenance: the note type added under Note types, its tasks below](images/01-note-type.png)
2. **Tick the tasks and pick their fields.** Tick **Reformat synonyms** and set its **[Field](../glossary/README.md#field)** to
   Synonyms. Tick **Strip IPA**: under **Fields to strip**, read Synonyms and write to
   SynonymsNoIPA. Tasks run top to bottom; **▲** / **▼** change the order. Each change saves as
   you make it: a message at the bottom says it was saved, with **Undo**.
   ![Strip IPA selected: read Synonyms, write to SynonymsNoIPA](images/02-tasks.png)
3. **Select the notes in Browse.** Right-click them → **🧹 Omnia · Maintain Notes…**.
   A mix of note types is fine.
   ![Browse: the right-click menu, with 🧹 Omnia · Maintain Notes… at the bottom](images/03-menu.png)
4. **Check the preview.** Each note that would change is listed, with every field before (−) and
   after (+). Untick anything you want to keep as it is.
   ![The preview: each note's Synonyms before (−) and after (+), each change ticked](images/04-preview.png)
5. **Press Apply.** A tooltip counts the notes updated. **Ctrl+Z** puts the whole batch back.

What the two tasks do to one note:

| Step | Synonyms | SynonymsNoIPA |
|---|---|---|
| Before | modest, meek (ˈmɒdɪst, miːk) | |
| After Reformat synonyms | modest (ˈmɒdɪst), meek (miːk) | |
| After Strip IPA | modest (ˈmɒdɪst), meek (miːk) | modest, meek |

The other tasks: **Extract audio file name**, **Fill first example** and **Replace text in all
fields**. Select a task to see its options; hover ⓘ for what each one means.

## Watch out

- **Try a few notes first,** then a whole deck.
- **Pick your own fields.** The boxes start with example names such as Synonyms.
- **Order matters.** Put a task that prepares text (Reformat synonyms) before one that reads it.
- **One undo.** Press Ctrl+Z right away to undo the whole batch.
- **Smart Notes treats these fields as yours afterwards.** With **When overwriting, replace** set
  to "Only what Omnia generated", a regeneration leaves them alone.
- **Notes you edit while the preview is open** are skipped.
- **Replace text in all fields** stays unticked until you tick it. **Text to find** is exact and
  case-sensitive.

## When something looks wrong

| You see | What to do |
|---|---|
| *Omnia: select the notes to maintain first.* | Select notes in Browse's note list |
| *Omnia: no note type has a maintenance task switched on…* | Add a [note type](../glossary/README.md#note-type) and tick a task |
| *Omnia: nothing to maintain.* with a list of note types | Those note types are not on your list. Add them |
| *Omnia: the selected notes need no maintenance.* | The ticked tasks found nothing to change |
| No **🧹 Omnia · Maintain Notes…** in the menu | Note Maintenance is off, or you right-clicked the sidebar |
| *…note(s) changed since the preview — left alone.* | You edited them during the preview. Run it again |
| **Replace text in all fields** did nothing | It is unticked, **Text to find** is empty, or the capitals differ |
| A note at the top of the page says *Not saved* | Your last change was not kept. Change it again, or check the field it names |

## Where

- Tools → Omnia → **Note Maintenance** in the sidebar, under **Editing**.
- Run it from Browse: select notes, right-click → **🧹 Omnia · Maintain Notes…**.
