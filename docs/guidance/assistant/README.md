# Assistant

## How to use

Answers your questions about Omnia, Anki and your decks, and says where each part comes from.

It reads:

- **Omnia's guides**, always. Each feature you name gets its own guide's sections.
- **Omnia's code**, and that of omnia-infer and the clippers, when it says exactly how something
  works (the order graders decide in). The answer says it in plain words; ask for code to see it.
- **Your collection**, while **Use my collection** is on: the decks, note types and card you ask about,
  and the card templates (front, back, styling) of a note type or card you name.
- **Your notes**, only with **Include card contents** on, when you ask about a card's content.
- **General Anki knowledge**, marked as such, with links to Anki's manual.

There is nothing to download: it finds what to read by its words. It needs a text model.

You ask how two features work together, then about one of your decks.

1. **Open it.** *Tools → Omnia* → the speech-bubble button beside Sync, at the top of the sidebar.

   ![The Assistant: its options and suggested questions](images/01-open.png)

2. **Ask.** Type a question, or press a suggested one. **Enter** sends; **Shift+Enter** starts a new line.

   ![A question typed in the Assistant's box](images/02-question.png)

3. **Read the answer.** While the model writes, a dimmed draft shows. It is checked against its
   sources, then the answer replaces it. Each part carries a numbered source. **Esc** (or **Stop**)
   stops the answer.

   ![The answer: each part with its numbered source, the sources listed under it](images/03-answer.png)

4. **Open a source.** Press its number: that guide section opens beside the answer.
   **Open in its pane** goes to the feature itself. A piece of code shows its file and line; a
   template or a note shows exactly what was read, and a note offers **Open in Browse**.

   ![The source open beside the answer: Memory Stages, Watch out](images/04-source.png)

5. **Ask about your deck.** Name it as the deck list writes it. A part read from your collection
   carries a **C** source; press it to see exactly what was read.

   ![A question about a deck: the answer cites C, Your collection](images/05-collection.png)

6. **See what is sent.** Press **What is sent**: the setup sent with every question, and what was read
   for the last one. **Include card contents** (off by default) also sends a card's fields as text.

   ![What is sent: the setup and the collection facts sent with a question](images/06-what-is-sent.png)

- **Model** chooses the text model that answers and the speech recognition the microphone uses.
- Never chosen, it uses this computer's omnia-infer (the endpoint you added for it in **🔑 Keys**) when it has a text model and is not stopped;
  otherwise Omnia’s default text model.
- A short follow-up ("and in Auto mode?") is read with your previous question. **Clear the thread**
  starts over.

### Ask by voice

1. **Press the microphone** beside the box, and ask your question.
2. **Pause.** It stops by itself after a moment of silence (or press it again).
3. **Check the words** that appear in the box, fix a misheard one, and press **Enter**.

- The microphone only writes your words. The Assistant never reads its answer aloud.

## Watch out

- **It never changes anything:** not a deck, a card, a note or a setting. It tells you where to.
- **A part without a source is removed.** *Parts without a source were removed* says so.
- **A draft that does not match its sources is not shown.** *The answer couldn't be matched to its
  sources* says so, and offers sections to read.
- **Off-topic questions are refused** before any model is asked, so they cost nothing.
- **Card contents go only with Include card contents on.** Then the notes that match your question are
  sent to the model you chose. Pictures and sounds read as *(picture)* and *(sound)*.
- **Never sent:** media files, review history beyond counts, keys, endpoint addresses.
- **A deck name that reads like an instruction** is not sent: it shows as
  *[withheld: reads like an instruction]*.
- **The conversation lasts while the Omnia window is open.** Closing it forgets the thread.

## When something looks wrong

| You see | What to do |
|---|---|
| *Set up a model in AI settings …* | Press **Open AI settings**: install omnia-infer (local) and add it in **🔑 Keys**, or add a provider key. Then **Choose a model**. |
| *omnia-infer is stopped — press Restart …* | Press **Restart** in *AI settings* → **Native runtimes**, or pick another **Model**. |
| *The model could not be reached* | No internet, an expired key, or a busy server. Try again later. |
| *I can only help with Omnia and Anki* for a real Omnia question | Name the feature ("in Auto Flip, …") or ask more fully. |
| *Omnia's guides don't say* | Open the sections offered under it, or ask about the feature's settings. |
| *The answer couldn't be matched to its sources* | Ask again, naming each feature. Or open the sections offered under it. |
| It does not know your deck | Turn **Use my collection** on and name the deck as the deck list writes it. |
| It says nothing about what a card says | Turn **Include card contents** on, and ask while the card is in the reviewer. |
| The first answer from omnia-infer is slow | It loads its model on the first question. Later answers come faster. |
| The microphone cannot open | Let Anki use the microphone in the system's privacy settings. |
| A spoken question comes out wrong | Speak closer to the microphone, and fix the words before sending. |

## Where

- *Tools → Omnia* → the speech-bubble button beside Sync.
- Its model: **Model**, at the top of the Assistant.
- Your data: **Use my collection**, **Include card contents**, **What is sent**.
