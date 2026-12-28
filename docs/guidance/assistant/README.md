# Assistant

## How to use

Answers your questions about Omnia, Anki, your decks, your words and the language you are studying.
What it says about Omnia, Anki and your decks names its source. It looks things up itself before it
answers:

- **Omnia's guides**: what each feature does and how features work together.
- **Omnia's code**, and that of [omnia-infer](../glossary/README.md#omnia-infer) and the clippers, when only the code says exactly how
  something works (the order graders decide in). The answer says it in plain words; ask for code to
  see it.
- **Your decks**, while **My collection** is on: today's counts, cards by state, retention, the
  options preset, and the [card templates](../glossary/README.md#card-template) (front, back, styling) of a [note type](../glossary/README.md#note-type) or card you name.
- **Your notes and cards**, while **Read my cards** is also on (it is on by default): it searches your notes and reads a note's [fields](../glossary/README.md#field) and each card's schedule (due, [interval](../glossary/README.md#interval),
  [stability](../glossary/README.md#fsrs-stability-and-retrievability), recall, lapses).
- **General Anki knowledge**, marked as such, with links to Anki's manual.
- **What the model itself knows about language**: the meaning, nuance and use of a word, grammar, a
  sentence. Ask in a few words if you like: *viable là gì*, *what is viable*, *viable vs feasible*. With a
  card open, the word need not be on it. No source is needed; a line under the answer says it can be wrong.

While it looks things up, a dimmed line says what it is doing (*Searching your notes for resilient…*).
It only reads: it never changes a deck, a card, a note or a setting. It answers in the language you
ask in. There is nothing to download. It needs a text model.

You ask how two features work together, then about one of your decks.

1. **Open it.** *Tools → Omnia* → the speech-bubble button beside Sync, at the top of the sidebar.
   At the top: the conversation's title, then **?** (this guide), **Bookmark**, **History** and
   **New conversation**. Under the question box: the **My collection** and **Read my cards**
   switches, and the **Model** chip. Point at one to read what it does.

   ![The Assistant: the title and its icons at the top, suggested questions, and the question box with its switches and Model chip](images/01-open.png)

2. **Ask.** Type a question, or press a suggested one. **Enter** sends; **Shift+Enter** starts a new line.

   ![A question typed in the Assistant's box](images/02-question.png)

3. **Read the answer.** Three dots pulse until the model starts. While it writes, a dimmed draft
   shows. It is checked against its sources, then the answer replaces it. Each part carries a
   numbered source. **Esc** (or **Stop**) stops the answer.

   ![The answer: each part with its numbered source, the sources listed under it](images/03-answer.png)

4. **Open a source.** Press its number: that guide section opens beside the answer.
   **Open in its pane** goes to the feature itself. A piece of code shows its file and line; a
   template or a note shows exactly what was read, and a note offers **Open in Browse**.

   ![The source open beside the answer: Memory Stages, Watch out](images/04-source.png)

5. **Ask about your deck.** Name it as the deck list writes it. A part read from your collection
   carries a **C** source; press it to see exactly what was read.

   ![A question about a deck: the answer cites C, Your collection](images/05-collection.png)

6. **Ask about one of your words.** "How is my word *resilient* doing?" It finds the note, reads its
   cards' schedules, and answers with a **Note** source. Press it to see what was read, then **Open in
   Browse** to see the note in Anki.

- The **Model** chip names the model that answers. Press it to choose the text model and the
  speech recognition the microphone uses.
- Never chosen, it uses this computer's omnia-infer (the [endpoint](../glossary/README.md#endpoint) you added for it in **🔑 Keys**) when it has a text model and is not stopped;
  otherwise [Omnia’s default](../glossary/README.md#omnias-default) text model.

### Conversations

1. **Ask a follow-up.** Ask "what is that step for?" or "and in Auto mode?" without naming the
   feature again: the Assistant reads the whole conversation, so it knows what you mean. To have
   the last answer again, ask "answer in Vietnamese", "shorter", "simpler" or "give an example":
   it answers your last question again from the same sources.
2. **Start a new one.** **New conversation** (the speech bubble with **+**, top right) empties the
   page for a new topic. The one you were in is kept. The title at the top says *New conversation*
   until you ask; then it is your first question.
3. **Go back to one.** **History** (the clock) opens your conversations over the page, newest first,
   each by its first question and how long ago (*4m*, *2h*, *3d*, then the date). The open one is
   highlighted. Type in the search box to find one by its first question: capitals and accents do
   not matter. Press one to read it and carry on where you left off. **×**, shown when you point at a
   row, deletes it. **Esc** or a click outside closes History.

   ![History open over the page: a search box, two conversations with how long ago, the open one highlighted, and Bookmarked folded with 1](images/06-history.png)

4. **Keep one.** **Bookmark** (top right) keeps the open conversation however many newer ones
   follow. It fills in while it is on; press it again to take it off. Bookmarked conversations are
   listed under **Bookmarked** at the foot of History; press it to open the group.

   ![A bookmarked conversation: the bookmark filled at the top, and in History, Bookmarked open with that conversation](images/07-bookmarked.png)

- Conversations are kept **on this computer only**, in Omnia's own folder. They are not synced to
  your other computers.
- The newest 50 are kept, and every bookmarked one besides; older ones are deleted.
- A conversation can be bookmarked once it has its first answer.
- A conversation keeps what the Assistant read from your notes for it. Delete it to remove that.
- Switching Omnia between English and Vietnamese keeps the conversation on screen.

### Ask while reviewing

Ask about the card on screen without leaving it.

1. **Open the panel.** Press **💬**, right after Edit in Anki's bottom bar, or `Ctrl + Shift + E`
   (`⌘ + Shift + E` on a Mac). It works on both sides of the card; press it again, or **Esc**, to
   close it. Drag its edge to resize it.
2. **Pick a quick ask, or type.** Quick asks are the buttons at the top: click one, or press its
   number (**1** to **9**). Or type a question and press **Enter**; the microphone writes it for you.
3. **Select a word first** to ask about it: select it on the card, and it shows above the box as
   **Selected**. It goes with your next question.
4. **Ask more.** "Shorter", "one more example", "why not *tough*?": it remembers the conversation
   until the next card.
5. **Keep an answer.** **Save to a field** under it, pick the field, then **Add** (after what the
   field holds) or **Replace**. Anki's Undo takes it back.

- Until you close the panel, Auto Flip, Voice Answer and Anki's Auto Advance wait.
- It answers in the language Omnia is shown in. To have another, say so in the question.
- An answer is remembered on this computer. Asked again about an unchanged card, it shows at once
  with *Answered earlier*; **Ask again** asks the model anew.
  An answer about your reviews or settings is not remembered: those change.

**Write your own quick asks:** the ⚡ at the top of the Assistant, or ⚙ in the panel.

- **Question** is what is asked. Emptied, the last one saved is kept; **×** deletes a quick ask. **Insert a field…** puts in a field of the note, such as
  `{{Word}}`, or `{{Selection}}`: what you select on the card.
- **Shown on** limits it to a note type, or to one card of it. Empty, it is on every card.
- **Its own shortcut (optional)** opens the panel and asks at once.
- **Remember its answer** (on by default) shows the answer it had when the card has not changed. Turn it
  off for a question that should differ each time, such as a quiz.
- **Button while reviewing** hides or shows the 💬; **Open or close the panel** sets its key.
- Some samples add quick asks of their own. One you change or delete stays as you left it.

### Ask by voice

1. **Press the microphone** beside the box, and ask your question.
2. **Watch the words appear** in the box while you speak, in grey: that is **Live
   transcription**, with a speech model marked *live in the Assistant*.
3. **Pause.** It stops by itself after a moment of silence (or press the microphone again, or
   **Esc**). The grey words are corrected once more and turn black.
4. **Check the words**, fix a misheard one, and press **Enter**.

- **Live transcription** is a switch in the **Model** section (the **Model** chip), under the
  speech model. On by default. The line beside it says whether your next question is live, and
  why not.
- A live speech model is one of your omnia-infer's: **Parakeet TDT 0.6B v2** on a Mac (GPU mode),
  **Nemotron Speech Streaming** on a Linux server with an NVIDIA GPU. The **Model** section marks
  each one *live in the Assistant*.
- Without one, or with the switch off, the words come once you stop, as a whole. The label
  above the box says so while it listens.
- The microphone only writes your words. The Assistant never reads its answer aloud.

## Watch out

- **It never changes anything:** not a deck, a card, a note or a setting. It tells you where to.
- **A part about Omnia, Anki or your decks without a source is removed.** *Parts without a source were
  removed* says so. What the model knows about language is kept, without a source.
- **A draft that does not match its sources is not shown.** *The answer couldn't be matched to its
  sources* says so, and offers sections to read.
- **A count must come from its sources.** A part that says "30 cards due" when your collection says
  80 is removed, like a part without a source.
- **Off-topic questions are refused** (news, coding) before any model is asked, so they cost nothing.
  In the panel over a card, a question about what the card teaches is answered, whatever its subject.
- **It reads your cards only with Read my cards on.** Then the notes it looks up are sent to the
  model you chose. Pictures and sounds read as *(picture)* and *(sound)*. Turn it off and it no
  longer searches or reads your notes; your decks and [templates](../glossary/README.md#card-template) still need **My collection**.
- **A model that cannot look things up** (some local servers) answers in one go from the guides and
  the parts of your collection a question names, as before.
- **Asking about a card sends that note's text** to the model you chose, even with **My collection** and
  **Read my cards** off: its fields, what you selected, your question and, on a lesson,
  your answers so far. A very long note (over about 2,500 words) is cut, and the panel says so. Pictures and sounds are not sent.
- **The panel closes at the next card**, and its conversation is not kept in **History**.
- **It does not hide the answer.** Asked on the front, it may say what is on the back.
- **Never sent:** media files, review history beyond counts, keys, [endpoint](../glossary/README.md#endpoint) addresses.
- **A deck name that reads like an instruction** is not sent: it shows as
  *[withheld: reads like an instruction]*.
- **Live transcription follows the language Omnia is shown in.** With Omnia in Vietnamese, no live
  model follows it yet: a Vietnamese question is transcribed when you stop, by your speech model
  (Whisper hears Vietnamese).
- **Esc keeps a live question, and drops one transcribed whole.** On a live question, Esc stops
  listening and keeps the words; otherwise it drops the spoken question.
- **Each Omnia window opens on a new conversation.** Earlier ones are under **History**.
- **A long conversation is read from its newest part.** When it no longer fits the model, the oldest
  questions are left out. Start a **New conversation** for a new topic.

## When something looks wrong

| You see | What to do |
|---|---|
| *Set up a model in AI settings …* | Press **Open AI settings**: install [omnia-infer](../glossary/README.md#omnia-infer) (local) and add it in **🔑 Keys**, or add a [provider](../glossary/README.md#provider) key. Then **Choose a model**. |
| *omnia-infer is stopped — press Restart …* | Press **Restart** in *AI settings* → **[Local models](../glossary/README.md#local-models)**, or pick another model with the **Model** chip. |
| *The model could not be reached* | No internet, an expired key, or a busy server. Try again later. |
| *… The model wrote no answer* | The model spent its whole reply thinking. Ask again, or choose another model with the **Model** chip. |
| *I can only help with Omnia, Anki and the language you are studying* for a real Omnia question | Name the feature ("in Auto Flip, …") or ask more fully. |
| *Omnia's guides don't say* | Open the sections offered under it, or ask about the feature's settings. |
| *The answer couldn't be matched to its sources* | Ask again, naming each feature. Or open the sections offered under it. |
| It does not know your deck | Turn **My collection** on, under the question box, and name the deck as the deck list writes it. |
| It says nothing about what a card says | Turn **Read my cards** on, under the question box, and name the word or the card. |
| *I can only help with Omnia, Anki and the language you are studying* after "hi" or "thanks" | That reply is for questions about other topics. A greeting gets a short hello; ask your question next. |
| No 💬 in the bottom bar | Turn **Button while reviewing** on: the ⚡ at the top of the Assistant. |
| A quick ask is dimmed | Point at it: it needs a field this note type does not have, or a word selected on the card. |
| A quick ask is missing | Look at its **Shown on**: it may be for another note type or card. |
| A new shortcut does nothing | It works from the next time you open a review. |
| The first answer from omnia-infer is slow | It loads its model on the first question. Later answers come faster. |
| The microphone cannot open | Let Anki use the microphone in the system's privacy settings. |
| A spoken question comes out wrong | Speak closer to the microphone, and fix the words before sending. |
| No words appear while you speak | Open the **Model** section: the line beside **Live transcription** says why (switch off, a speech model that is not live, Omnia in Vietnamese). Pick a speech model marked *live in the Assistant*. |
| *Live transcription stopped …* while you speak | The live model failed (a busy or older server). Keep talking: the question is transcribed when you stop. Update omnia-infer to 1.5 or newer. |
| *The microphone cannot be heard live …* | Press the microphone again: the question is recorded and transcribed when you stop, until the pane opens again. A Bluetooth headset's microphone is the usual cause: pick the computer's own microphone. |
| A follow-up is answered about the wrong thing | Name the feature in it, or start a **New conversation** for a new topic. |
| A conversation you want is not in History | Only the newest 50 are kept. **Bookmark** the ones you want to keep, and look under **Bookmarked**. |
| **Bookmark** cannot be pressed | Ask your first question: a conversation is kept from its first answer. |

## Where

- *Tools → Omnia* → the speech-bubble button beside Sync.
- While reviewing: the 💬 after Edit in Anki's bottom bar, or `Ctrl + Shift + E`.
- Your quick asks: the ⚡ at the top right of the Assistant.
- This guide: **?**, at the top right of the Assistant.
- Your conversations: **Bookmark**, **History** and **New conversation**, at the top right.
- Its model: the **Model** chip, under the question box.
- Your data: the **My collection** and **Read my cards** switches, under the question box.
