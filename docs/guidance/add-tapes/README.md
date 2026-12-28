# Add Tapes

## How to use

Makes tapes for the **Dictation Notebook** sample from listening [notes](../glossary/README.md#note) you have: a sound that
reads a few lettered lines, and those lines as text. The notes you have stay as they are.

1. **Open it.** *Tools → Omnia* → **Samples** → **Dictation Notebook** → **Add tapes…**
2. **Choose a deck** on the notebook's page. The player says how many tapes it can make and how many are made already; at the
   bottom stands the deck they go to.

   ![The decks on the notebook's page, and the player: three tapes to make](images/01-deck.png)
3. **Press Make the tapes.** Omnia finds each line in the sound, compares the text with what is said, and chooses the key
   phrases. A hundred notes take two or three minutes. You can go on using Anki, or stop.
4. **Look at the lines that differ.** Old texts have typing errors. Your word is crossed out and the sound's stands under it. A
   ticked line takes the sound's words; press **▶** beside it to be sure.

   ![Two lines that differ: what the note says, and what the sound says](images/02-lines.png)
5. **Press Add.** One **Undo** takes all of them back.

Example: your note says *He's rowing home against the tied*, and the sound says *against the tide*. The ticked line is corrected on the
tape. Your old note keeps its text.

### Which notes become tapes

| What is needed | How it is found |
|---|---|
| a sound | the first field with a sound in it |
| two or more lines | a field with rows that begin with A, B, C…: *(A) She's reading.* or *A) She's reading* |
| a picture, a translation, the right letter | taken along when the note has them |

The names of your fields do not matter.

### Settings

- **Compare the text with the sound** (on), and with it the **Model that listens**. Without a speech model the tapes are made
  from your text as it is.
- **Model that names and marks**: the text model that chooses the key phrases and a title. Without one a simple rule takes the
  words after *is* or *are*, and the tapes have no title.
- **New tapes go under** (*Dictation Notebook*): each deck you add from becomes a deck of the same name in there.

## Watch out

- **The sound must pause** after each letter and each line, as in a listening test. A talk that runs on cannot be cut.
- **The new cards use the same sound and picture files.** Do not delete those files with the old notes.
- **Press it again after you add notes**: only the new ones are made.
- **A cloud model is sent the sounds and the lines.** One on your computer keeps them there.

## When something looks wrong

| You see | What to do |
|---|---|
| *No such notes in this deck* | Its notes have no sound, or no lines that begin with A, B, C |
| *Reading the sounds needs Omnia's audio codec* | Press **Install** beside it, once |
| *Its lines could not be told apart in the sound* | Add that tape by hand, as the sample's guide shows under *Your own tapes*: its **Guide** button is on the same page |
| *The texts were not compared with the sounds* | Set a speech model in *Tools → Omnia* → **AI** → **Settings** |
| A line starts too early or is cut off | Correct its two times in the note's **Lines** field |

## Where

- *Tools → Omnia* → **Samples** → **Dictation Notebook** → **Add tapes…**
