# Memory Stages

A card's interval says how long Anki waited last time, not how well you know the card today.
Memory Stages follows your chance of recalling each card **right now**, and asks the card the way
that chance needs: multiple choice while it is shaky, a hint as it gets stronger, free recall once
you know it.

![A Phrasal Verbs card asked as multiple choice; the wrong pick is red and the right answer green](images/overlay-choice.png)

## What it does

Study for a month, stop for six weeks and come back: every interval is still long, and a template
that switches from the definition to an example sentence at "interval 4 days or more" treats the
card as well known. Memory Stages measures something else: the chance you would recall the card
right now. With FSRS this is the card's *retrievability*, and it falls every day you are away. It
uses it for four things:

- **It tells your card templates where you stand** with each card: its stage (meaning, usage or
  transfer) and the best way to ask it (multiple choice, a hint, or free recall). Templates can
  then show the definition while a card is shaky and the example sentence once it holds, and go
  back to the definition by themselves after a break.
- **It keeps relation cards locked until the note is secure.** Cards about a note's neighbours
  (synonyms, antonyms, word family, other phrasal verbs with the same verb) only help once you
  know the note itself. They stay suspended until it is strong, a few notes are unlocked each
  day, and on a day the note turns shaky they are held back until tomorrow.
- **It grades from your template's own quiz.** A template that runs its own check (pick the right
  meaning, fill the gap) can report the result, and the card is graded from it instead of from
  the button press. This includes the Good that Auto Flip presses for you.
- **It can ask the question itself.** Choose the field you must recall, and a panel under the
  card asks it in the right format: four buttons, a hint, or a box to type in. No template
  editing, for any note type. See [Ask without editing templates](#ask-without-editing-templates-the-answer-overlay).

Good to know:

- **It works with any note type.** Vocabulary is the obvious use, but phrasal verbs, grammar
  patterns, formulas or kanji work the same way, and no special field is needed. See
  [Use it for any note type](#use-it-for-any-note-type) for a complete example that has nothing to
  do with the AnkiVocabulary sample.
- **"Note" means whatever one of your notes teaches:** a word, a phrasal verb, a grammar pattern.
  The settings window and the template keys call it the *word* (the word's strength,
  `word_stage`), a name kept from when the feature was built for vocabulary.
- **FSRS makes it precise.** It works best with FSRS switched on (*Deck options → Advanced →
  FSRS*). Without it, the card's interval stands in for stability and the results are rougher.

**Use it on**

- Any note type with a card where you really have to produce the answer: give that card the
  **Truth** role.
- Any note type at all, with an **Answer field** chosen: even a plain two-field note type then
  gets multiple choice, hints and typed answers that follow your memory.
- Answers you practise out loud: set **Answer mode** to **Say** and mark what you said.

**Avoid it on**

- Drawing the answer panel on a note type whose templates already draw their own options (like
  the AnkiVocabulary sample): it would ask twice. Leave its answer field at (none).
- The panel on a cloze note type: each cloze card hides a different part of one field, which one
  answer field cannot hold.
- The **Relation** role for a card that asks for the answer the same way as a Truth or Core card:
  locked, it would hide the card that makes the note secure.
- Self-marked spoken cues with Auto Flip in its **Auto** mode: Auto Flip turns the question over by
  itself, so they are asked hands-free, and nothing measures them. Use **Semi-auto** instead.

## Where

- *Tools → Omnia* → **Memory Stages** in the sidebar, under **Reviewing**. Switch it on at the top
  right of its page; its settings are on the same page, below. You can set it up while it is off.

Its settings have three parts:

- **At the top**, your note types on the left and the card templates of the selected note type
  beside them, each with its role and its **Overlay** switch, and under them the question
  formats its cards can show. Below those, the note type's **Answer overlay** (the field to
  recall, a hint field, a choices field) and the **Check of this note type**. A short reminder
  of what the roles mean sits next to them.
- **Below**, the thresholds, grouped into five sections: *Stages*, *Question format*, *Relation
  cards: unlock & hold-back*, *Grading of interactive cards* and *Templates*.
- **At the top right**, a **Glossary** button; **at the bottom**, **Revert** and **Save**.

Help is one click away:

- **Every setting's name is a link.** Click it (or the small ⓘ after it) and a help panel opens
  over the right of the page, with four parts: what the setting is, what it changes on your cards, a
  worked example with real numbers, and the terms it uses.
- Each term is a link to its glossary entry; **Back** returns to the previous page, **×** (or
  Escape) closes the panel.
- The panel stays open while you change values, so you can read and adjust side by side.
- The top line of each page shows the current value, the default, and how the value is stored in
  Omnia's configuration.

The settings and their explanations are in Omnia's language: switch it with **EN | VI** at the bottom
of the sidebar in Omnia's settings, which changes the rest of Omnia too and follows your
collection to your other computers. While this page has changes not saved yet, the switch brings
you back here instead: save or revert them first.

Values are shown in everyday units:

- a chance of recall as a percentage (85 %, stored as 0.85);
- the stage change margin in percentage points (3 pts);
- durations in days or seconds (the slow answer limit is shown as 60 s);
- the daily unlock limit in words (notes).

Decimals always use a dot. A value you do not touch is saved exactly as it was.

## How to use

1. **Add the note type** you want it to manage: type part of its name in the search box on the
   left and pick it (or press Enter, or click **Add**). It joins the list below: your
   vocabulary, your phrasal verbs, any note type you study. The **×** on a row removes it again;
   its roles are kept for when you add it back.
2. **Give each card template a role** on the right:
   - **Core**: a card that tests the note itself, such as word → meaning or a cloze of the
     example sentence.
   - **Truth (typed card)**: the card where you really have to produce the answer, usually the
     one where you type it. How well you know the note is read from this card, because cards
     studied hands-free with Auto Flip are graded Good by a timer and look stronger than they
     are. Until a truth card has been reviewed, the weakest core card stands in. A note type you
     have never set up starts with its typing cards as Truth and everything else as Core.
   - **Relation**: cards about the note's neighbours (synonym, antonym, word-family, related
     phrasal verbs). These are the ones that get locked.
   - **Not used**: the card is left out of the note's strength.
3. **Tick the formats its cards can show** under the templates (*Formats these cards can
   show*: choice, cued, produce; all three by default). Untick the ones your templates cannot
   draw; see [When a card cannot show every format](#when-a-card-cannot-show-every-format).
4. **Optional: let Memory Stages ask the question.** Under *Answer overlay*, choose the
   **Answer field**, and if you like a **Cue field** and a **Choices field**; see
   [Ask without editing templates](#ask-without-editing-templates-the-answer-overlay).
5. **Save** (at the bottom; nothing is kept until you press it, and **Revert** throws your changes
   away). Memory Stages first checks the setup of every note type in your list. If something looks
   wrong (see [The check when you save](#the-check-when-you-save)) it lists the problems, and you
   choose **Save anyway** or **Go back**.

![Memory Stages' page: AnkiVocabulary's card templates with their roles, its answer overlay and its check](images/settings.png)

After you save:

- A first sweep of relation cards runs a couple of seconds later, and again every time you open
  your profile, after every sync, and after you answer a core or truth card.
- Until a note type is added, nothing is locked or held back. Templates of every note type still
  receive each card's own stage.

### Example

Say you saved a *Phrasal Verbs* note type with **Phrasal** as its answer field. One of its notes
shows the meaning *to stop trying to do something*, and you must recall `give up`:

| When | Your chance of recall | How the card asks |
|---|---|---|
| Day one | new card | **choice**: four buttons, *give up*, *give in*, *take up*, *find out* (as in the picture at the top of *What it does*) |
| After a long break | between 75% and 90% | **cued**: a hint, *g___ u_* (or your cue field, such as *từ bỏ*) |
| Once you know it well | 90% and above | **produce**: an empty box; you type it yourself |

Meanwhile its relation card (*give in*, *give out*, *give away*: what does each mean?) stays
locked until *give up* is secure. The full day-by-day picture is in
[Example: a Phrasal Verbs note type](#example-a-phrasal-verbs-note-type), under *Use it for any
note type*.

## Watch out

> **⚠ Who decides the grade**
>
> Omnia's grading features act in a fixed order. Each one starts from the grade the one before
> it left, so **a later one wins**:
>
> - **0 · Your button**, or Auto Flip's **Good**: the starting grade.
> - **1 · Typing Accuracy**: a card with a typing box.
> - **2 · Voice Answer**: only with *Grade speaking cards from coverage* on, and never on a
>   card with a typing box.
> - **3 · Memory Stages**: a quiz score: a template's own quiz (such as the Interview Speaking
>   sample's Order card), or the answer panel's choice, typing box or self-marked spoken cue.
> - **4 · Overdue Guard**: last. It only lowers a grade that nothing measured (steps 1 to 3).
>
> *A later one wins:* you type a card's answer 89% right (Typing Accuracy: **Good**), and its
> template quiz scores 1 of 2 (Memory Stages: **Hard**). Memory Stages comes later, so
> **Hard** is recorded, whichever button you press. Overdue Guard leaves it alone, even on a
> late card.
>
> **Grading Status** shows this decision live, in a corner of the card.

> **⚠ Locked cards and removing Omnia**
>
> - **A card you suspended yourself is never touched.** Memory Stages only unsuspends cards it
>   marked as locked.
> - **Switching Memory Stages off** unsuspends every card it locked and removes its marks. Cards it
>   buried today come back tomorrow as usual.
> - **Before you remove Omnia, switch Memory Stages off first** and wait a few seconds. Removing
>   the add-on while Memory Stages is on leaves its locked relation cards suspended, with nothing
>   left to unlock them; you would then have to find and unsuspend them in the Browser yourself.
> - Each check is one step in *Edit → Undo*, named "Omnia: Memory Stages". After you answer a
>   card, the changes that answer caused are part of the answer's own undo step, so one undo
>   takes back both.

> **⚠ With Auto Flip**
>
> - While a choice or a typing box of the answer panel waits for you, Auto Flip does not turn the
>   card over: the card turns when you answer, graded from your answer.
> - A hint (cued) does not wait: Auto Flip turns it over on its timer, and nothing is measured.
> - A spoken cue (*Answer mode: Say*) depends on Auto Flip's mode. In **Semi-auto** you turn the
>   question over yourself, the cued card asks for your marks, Auto Flip waits for them, and the
>   card is graded from them. In **Auto** it is asked hands-free (the hint, Auto Flip's pause,
>   then the answer) and nothing is measured. To mark your answers, switch Auto Flip to
>   Semi-auto, or pause it (Ctrl+J).

## Settings

Every threshold is a **starting value**. Study with the defaults for a few weeks, then adjust
them; click a setting's name first to see what it will change.

| Setting | Default | What it changes |
|---|---|---|
| **Usage stage: stability at least** / **recall at least** | 4 days / 80% | when a card moves up to *usage* |
| **Transfer stage: stability at least** / **recall at least** | 21 days / 85% | when a card moves up to *transfer*; if transfer cards feel too hard, raise the stability (say to 30 days) |
| **Stage change margin** | 3 pts | a little more than a threshold to move up, a little less to move down, so a card does not switch back and forth on alternate days |
| **Cued question from recall** | 75% | below it, a card is asked as multiple choice; if notes you know well keep getting multiple choice, lower it |
| **Free recall from recall** | 90% | from here up, a card is asked with no hint |
| **Unlock relations: word stability at least** / **word recall at least** | 21 days / 85% | when a note is secure enough to unlock its relation cards |
| **Words unlocked per day** | 10 | how many notes may unlock their relation cards each day, the strongest first |
| **Unlocked cards go first** | on | unlocked relation cards move to the front of the new-card queue |
| **Hold relations back below recall** | 80% | on a day the note is below it, its relation cards due today are buried until tomorrow |
| **Slow answer after** | 60 s | an all-right quiz or choice that took longer is graded Hard instead of Good |
| **Tell card templates the stage** | | gives templates `window.omniaMastery` (see *For template authors*) |
| **Draw the overlay** | on once an answer field is chosen | draws the answer panel for this note type |
| **Formats these cards can show** | all three | which of choice, cued and produce the note type's cards may be asked in |

## What happens to relation cards

- **Taking a card over.** A relation card that is new, not suspended and not yet handled by
  Memory Stages is taken over the first time Memory Stages sees it. This includes the thousands
  of cards Anki creates when you add a relation template to an existing note type.
  - If the note is not secure yet, the card is **suspended and marked as locked**.
  - If the note is secure and today's unlock allowance is not used up, the card stays active and
    is **marked as unlocked**.
- **When a note is secure.** Its truth card has a stability of at least **21 days** and at least
  an **85%** chance of recall right now. Each day at most **10** notes are unlocked, the strongest
  first, so a large collection does not flood your new-card queue in one go.
- **Unlocked cards go to the front of the new-card queue.**
  - When you add a relation template to notes you already have, Anki puts the new cards at the
    very end of the queue, behind every other new card in the deck, so an unlocked card could
    wait weeks before it is shown.
  - With **Unlocked cards go first** on (the default), a note's relation cards move to the front
    when they unlock and come up in your next session, alongside the note's other cards.
  - Only cards you have never studied move; the rest of your new cards keep their order.
  - Cards that were unlocked before this option existed are moved to the front once, at the first
    check after the update.
  - Switch the option off to leave unlocked cards where Anki put them.
- **Held back on a shaky day.** Once unlocked, a note's relation cards are never locked again. On
  a day when the note is shaky (below an **80%** chance of recall, or you just failed one of its
  cards) its relation cards that are due today are **buried until tomorrow**. Nothing is
  rescheduled.

## The stages

| Stage | When | What a template usually shows |
|---|---|---|
| meaning | new, learning, just failed, or not yet strong | the definition |
| usage | stability of 4 days or more and at least an 80% chance of recall | an example sentence |
| transfer | stability of 21 days or more and at least an 85% chance of recall | harder prompts |

After a break the chance of recall drops, so a transfer card drops back to usage, and after a
long break to meaning. To keep a card from switching back and forth on alternate days, it needs
a little more than the threshold to move up and a little less than it to move down (the **Stage
change margin**, 3 percentage points).

The question format follows the chance of recall of the card on screen, limited to the formats
the note type's cards can show:

| Format | When | Meant for |
|---|---|---|
| choice | below 75%, and every new or learning card | one-click multiple choice with immediate feedback |
| cued | 75% up to 90% | a hint (first letter, a gap), or prompt, pause, answer when studying hands-free |
| produce | 90% and above | typing or saying the answer |

## Reading the numbers, with an example

- **S, stability (days):** roughly how many days until your chance of recalling the card drops
  to 90%. It grows each time you recall the card and shrinks when you forget it. Time away does
  not change it.
- **R, chance of recall (0 to 1):** your chance of recalling it right now. Close to 1 just after
  a review, then falling every day along your own forgetting curve. A long break lowers R and
  leaves S as it was.

A card you answered Again today counts as meaning until tomorrow, or until you recall it in a
review. The note as a whole (what unlocks and holds back its relation cards) is judged by its
truth card; each card's own stage and format follow that card's own numbers.

Take a truth card with **S = 30 days**:

| When | R | Format | Stage | Relation cards |
|---|---|---|---|---|
| reviewed yesterday | about 0.99 | produce | transfer | unlocked |
| 2 months away | about 0.85 | cued | at the transfer bar: stays transfer if it showed transfer last time, otherwise usage | still available |
| 6 months away | about 0.74 | choice | meaning | held back for the day |

S stays 30 days in every row; only R changed. These R values assume a fairly flat forgetting
curve (an FSRS decay of about 0.15). On a steeper curve (decay 0.5, the older FSRS default, also
assumed for a card with no decay value) R falls faster: about 0.82 after two months and 0.64
after six.

Every threshold is a **starting value**. Study with the defaults for a few weeks, then adjust
them on its page: for example, if transfer cards feel too hard, raise **Transfer stage:
stability at least** (say from 21 to 30 days); if notes you know well keep getting multiple
choice, lower **Cued question from recall**. Click either name first to see what it will change.

## Use it for any note type

Memory Stages does not look inside your notes. It reads the scheduling numbers Anki already
keeps on every card, so it works the same for vocabulary, phrasal verbs, grammar patterns or
anything else you study.

**What it needs:**

- **No special field.** Your note type can have any fields and any card types; none has to be
  named or filled in a particular way.
- **FSRS** switched on (*Deck options → Advanced → FSRS*). Without FSRS it still works, with the
  card's interval standing in for stability; the results are rougher.
- **The note type added, and a role for each card type** (Truth, Core, Relation or Not used), as
  in [How to use](#how-to-use). Without this, templates still receive each card's own stage, but
  nothing is locked, unlocked or held back.
- **Optionally, an answer field.** With one chosen, Memory Stages draws the question itself, so
  even a plain two-field note type gets multiple choice, hints and typed answers that follow
  your memory. Without one, nothing is drawn and your templates decide alone.

**What the stage and the format are:** hints a card template *may* read, as
`window.omniaMastery.stage` and `window.omniaMastery.format`. A template that ignores them looks
exactly as it did before. Locking, unlocking and holding back relation cards work whatever your
templates contain, and a template that reports its own quiz score is graded from it whether or
not it reads the stage.

### The three question formats

- **choice**: pick the answer from a few options. This is recognition, the easiest kind of
  question, for a card you are still learning or have not seen for a long time. Example: *to
  stop doing something* → give in · give out · give up · give away?
- **cued**: a hint is shown (the first letter, a translation) and you recall the rest, silently
  or aloud, then flip to check. Nothing has to be typed or clicked, so it suits hands-free study
  with Auto Flip. Example: *to stop doing something* → g… u…
- **produce**: type or say it with no hint at all. For a card you know well. Example: *to stop
  doing something* → an empty typing box.

### When a card cannot show every format

Not every template can draw all three. A card with no list of options has nothing to offer as
multiple choice; a card with no hint can only be asked with or without help. Tell Memory Stages
which formats a note type's cards can show: in the settings, under the card templates of the
selected note type, tick them in **Formats these cards can show**. All three are ticked until
you change it, and the last one cannot be unticked.

The format is still chosen from the chance of recall first. When the cards cannot show it, the
nearest ticked one is used instead:

- a card that should get **choice** gets **cued**, or **produce** if cued is not ticked either;
- a card that should get **produce** gets **cued**, or **choice** if cued is not ticked either;
- a card that should get **cued**, when only choice and produce are ticked, gets **choice**, the
  easier of the two: a question that is too easy costs you one easy answer, one that is too hard
  a failed card;
- with a single format ticked, every card is asked that way.

Your template is told both: `format`, the one to show (always a ticked one), and
`format_wanted`, what the chance of recall alone suggests. A template that has only a hint can
still use `format_wanted` to make the hint stronger when the wanted format was choice.

For the Phrasal Verbs example below: if your phrasal-verb cards had no list of options (no Family
field to build one from, say), tick only **cued** and **produce**. A phrasal verb you have mostly
forgotten, which would get a multiple choice, then gets the hinted version instead: *to stop
doing something* → g… u…, rather than a multiple choice the card cannot draw.

### Example: a Phrasal Verbs note type

Say you have your own note type **Phrasal Verbs** with the fields Phrasal (*give up*), Meaning
(*to stop doing something*), Example (*She ___ smoking last year.*) and Family (*give in · give
out · give away*). Its four card types get these roles:

| Card type | What it asks | Role | Why |
|---|---|---|---|
| Meaning → Phrasal (typed) | the meaning; you type *give up* | Truth | you have to produce the answer, so this card says how well you really know it |
| Example sentence | the sentence with the gap; you say the phrasal verb, then flip | Core | tests the phrasal verb itself, and speaks for the note until the typed card has been studied |
| Same verb, other particles | *give in*, *give out*, *give away*: what does each mean? | Relation | only useful once *give up* itself is secure; earlier it competes with it |
| Listening (hands-free) | the audio of *give up*, studied with Auto Flip | Not used | Auto Flip grades it Good on a timer, so it says nothing about recall |

Here is what you see for the note *give up*, with the default thresholds. The typed card is
reviewed on its due day each time (so R is 0.90 when it is shown), the forgetting curve is the
flat one above (decay about 0.15), and the stabilities are examples: your own depend on your
answers.

| Day | Typed card when shown | Stage | Format | The relation card |
|---|---|---|---|---|
| 1 | new | meaning | choice | locked (suspended) at the first check |
| 4 | S = 3 days, R = 0.90 | meaning | produce | locked |
| 12 | S = 8 days, R = 0.90 | usage | produce | locked |
| 31 | S = 19 days, R = 0.90 | usage | produce | unlocked right after you answer |
| 76 | S = 45 days, R = 0.90 | transfer | produce | a normal card |
| 316, after 8 months away | S = 60 days, R = 0.78 | usage | cued | held back for the day |

- **Day 1.** Everything is new. The typed card asks in *choice* format, and a template that reads
  the format shows four options (with only cued and produce ticked, it would be *cued*: the
  first letter). The relation card is new and the note is not secure, so at the
  first check it is suspended and marked as locked: you never see it.
- **Day 4.** Stability is only 3 days, below the 4 days *usage* needs, so the stage is still
  *meaning*. You are on time (R = 0.90), so the format is *produce*: no hint. Had you come one
  day late, R would be 0.88 and the format *cued*.
- **Day 12.** S = 8 days and R = 0.90, above the 83% needed to move up (80% plus the 3-point
  margin): *usage*. A template that reads the stage now shows the example sentence instead of
  the definition.
- **Day 31.** Still *usage*: S = 19 days is below the 21 days of *transfer*. You answer, FSRS
  raises S to 45 days, and the check that follows sees S = 45 and R close to 1.00: the note is
  secure. The relation card is unsuspended, marked as unlocked and moved to the front of the
  new-card queue. It comes up in your next session: today if your daily new-card limit has room
  left, otherwise tomorrow. If 10 notes were already unlocked today, it waits for tomorrow's
  check.
- **Day 76.** S = 45 days and R = 0.90, above the 88% needed to move up to *transfer*. You answer
  and S grows to 60 days.
- **Day 316, after 8 months away.** S is still 60 days, but R has fallen to 0.78. *Transfer* needs
  82% to stay (85% minus the margin), *usage* 77%, so the stage drops to *usage*. Between 75% and
  90% the format is *cued*: the first letter is shown. The note is below 80%, so its relation card,
  if due today, is buried until tomorrow. Recall the typed card and R is back near 1.00: tomorrow
  the relation card is back. Answer Again and the typed card relearns, at *meaning* in *choice*
  format, and the relation card waits until you recall the typed card again.
- **After a full year away** (S = 60 days), R would be 0.74: *meaning* and *choice*, a gentle
  restart (or *cued*, if choice is not ticked).

The *Example sentence* card climbs the same stages on its own numbers, and its template can show
the definition beside the gap at *meaning* and drop it at *usage*.

### A template that switches its hint by format

The front of *Meaning → Phrasal (typed)*. It reads the format and shows options, a first letter or
nothing. The options come from the note's own Family field; that is the template's choice, Omnia
never reads it.

```html
<div>{{Meaning}}</div>
<div id="hint"></div>
{{type:Phrasal}}

<script>
(function () {
  var m = window.omniaMastery;            // missing in the editor and the previewer
  var format = m ? m.format : "produce";  // missing: the card looks as it always did
  var answer = "{{text:Phrasal}}";
  var hint = document.getElementById("hint");
  if (format === "choice") {
    var options = [answer].concat("{{text:Family}}".split(" · ")).sort();
    hint.textContent = "One of: " + options.join(" · ");
  } else if (format === "cued") {
    hint.textContent = "Starts with: " + answer.charAt(0) + "…";
  }
})();
</script>
```

With Memory Stages off, or in the previewer, `window.omniaMastery` is missing and the card is
the plain typed card it always was.

## Ask without editing templates (the answer overlay)

The stage and the format only change what you see if a card template reads them, and writing
that template is the hard part. The answer overlay does it for you: Memory Stages draws the
question in a panel at the bottom of the card area, on the question side, outside your card.
Your card looks exactly as it does today; the panel floats over the bottom of it, in the light
and the dark theme, and a long card gets a little room at its end so you can still scroll its
last lines above the panel.

### Choose the fields

In the settings, select the note type, then under **Answer overlay**:

| Setting | What to choose | If you leave it at (none) |
|---|---|---|
| **Answer field** | the field you must recall | no panel for this note type |
| **Cue field** | a hint: a translation, a definition | the answer's first letters, *give up* → *g___ u_* |
| **Answer mode** | **Type**, or **Say** for answers you speak aloud | Type |
| **Cue phrases field** | the key phrases of a sentence-long answer | the cue field is the hint |
| **Choices field** | wrong options you wrote yourself | other notes' answers |
| **Group field** | a field that groups notes: a section, a lesson | every note alike |
| **Distinct field** | a field no wrong option may share: a topic | nothing kept out |
| **Draw the overlay** | on (as soon as an answer field is chosen) | |

Beside each card template, the **Overlay** column switches the panel on or off for that card
type. By default it is on for Truth and Core card types and off for Relation and Not used
ones; until you click a switch yourself, it follows the role you give the card type.

### What you see

- **choice**: the answer and three wrong options as buttons (one per line when they are
  sentences). Click one: it turns green if right, red if wrong with the right one in green, the answer is shown, and about a second
  later the card turns over. The card is graded from your click: right is Good (Hard if it
  took longer than **Slow answer after**), wrong is Again, whichever button is pressed next,
  including Auto Flip's.
- **cued**: *Hint* and the hint, with a **Show answer** button. Recall the answer, turn the card
  over and grade yourself as usual (or let Auto Flip do it). Nothing is measured.
- **produce**: a box. Type the answer and press Enter (or **Check**). Case, spaces and
  punctuation do not matter: *Give Up!* is *give up*. Spelling does: a typo is wrong, where
  Typing Accuracy would grade a near miss Hard. A field holding several spellings separated by
  a semicolon (*colour; color*) accepts any of them; a comma does not separate spellings, so
  *Yes, please* and *1,000* are one answer each. Don't know it? Press Enter on the empty box:
  the answer is shown and the card is graded Again. The box turns green or red, the answer is
  shown, the card turns over, and it is graded like a choice.

A card whose front already has Anki's own typing box gets no second box: when it is due for
produce, nothing is drawn, and Typing Accuracy grades what you type in Anki's box. The hint
and the choices are still drawn for it on the other formats; when Anki's box asks for the
same field as the answer field, a click on a choice also fills it, so the answer side compares
what you chose.

A card type whose template already runs its own quiz and reports its score (the AnkiVocabulary
*wordweb* card, for example) never gets the panel: it would ask twice.

**With Auto Flip.** While a choice or a typing box waits for you, Auto Flip does not turn the
card over: the card turns when you answer, and Auto Flip then times the answer side as usual,
graded from your answer. A hint (cued) does not wait: Auto Flip turns it over on its timer, as
it would without the panel. Spoken answers have their own rules: see *Spoken answers* below.

### The hint and the choices

- **The hint never gives the answer away.** If the cue field contains the answer, in any form,
  it is masked the same way as the first letters: *she gave up smoking* becomes
  *she g___ u_ smoking*.
- **Writing your own wrong options.** Put them in a field in any of three ways: on one line
  separated by two bars (`give in || give out || take up`), one per line, or as JSON with an
  `options` list. The answer may be in the list; it is left out. With fewer than three, the rest
  come from other notes.
- **Without a choices field**, the wrong options are other notes' answers from the same note
  type, the most confusable first: the same first letter, the same number of words, a similar
  length. The options and their order stay the same while the card is on screen and change from
  one review to the next. A note type with fewer than four notes that have an answer cannot make
  a choice, and the card is asked with the hint instead.
- The panel respects **Formats these cards can show**: a format you untick is never drawn.

### Spoken answers (Answer mode: Say)

Some answers are practised out loud: interview answers, a short speech, a definition you must
be able to explain. For those, set **Answer mode** to **Say**. Two formats change; choice stays
as it is.

- **produce: say it.** There is no typing box. The panel reads *Say the answer out loud, then
  show it*, with a **Show answer** button. Nothing is measured: the card gets the button you
  press on the answer side, or Auto Flip's Good.
- **cued: say it, then mark it.** The panel shows the hint (usually the answer with its key
  phrases hidden, see the next section) and **Show the missing parts**. Say the whole answer
  aloud, then press it: the full answer appears, with one ticked chip per hidden phrase. Untick
  the ones you did not say, and press **Done**. The card turns over a second later and is graded
  from your marks, the way a choice is: all ticked is Good (Hard if you took longer than **Slow
  answer after** to say it), some ticked is Hard, none is Again. If the answer had no hidden
  phrase, there is one chip, *I said it*: untick it if you could not say the answer.

With **Say**, a semicolon or a spaced slash inside a sentence is punctuation: the answer is read
as several spellings only when every part is four words or fewer (*look forward to it / can't
wait*).

**With Auto Flip.** It depends on its mode:

- **Semi-auto**: you turn the question over yourself, so the cued card asks for your marks, and
  Auto Flip waits for them. After **Done** the answer side is timed and graded as usual, from
  your marks.
- **Auto**: Auto Flip turns the question over by itself, so the cued card is asked hands-free
  instead: the hint, Auto Flip's pause, then the answer, and nothing is measured. To mark your
  answers, switch Auto Flip to Semi-auto, or pause it (Ctrl+J).

### Key-phrase cues

The first letters are no hint for an answer that is a whole sentence. Choose a **Cue phrases
field** that lists the phrases a good answer must contain, written like a choices field
(`two weeks || cutting the scope`, one per line, or JSON). On a cued card the hint is then the
answer itself with exactly those phrases hidden:

> *We shipped it in t__ w____ by c______ t__ s____ early.*

You recall the missing words while saying the whole answer. A phrase is found in any form
(the phrase *give up* also hides *gave up*); a phrase the answer does not contain is skipped. A note where
none is found falls back to the cue field, then to the first letters. This works in both answer
modes; with **Say**, the hidden phrases are also the chips you mark.

### Where wrong options come from (group / distinct field)

Without written options, a choice borrows other notes' answers. Two optional fields aim that
borrowing:

- **Group field** (a section, a lesson): notes of the same group are used first, so the wrong
  options look like the answer. Other notes fill in when the group has too few.
- **Distinct field** (a topic, the question itself): an answer from a note with the same value
  is never offered as a wrong option. Use it when several notes answer the same question: their
  answers are all right, and offering one as "wrong" would teach you something false.

Notes with the field empty form no group and keep nothing out. The two cannot be the same
field. When the answer is a sentence (four words or more), the most confusable wrong options
are the ones with a similar number of words, whatever letter they start with.

### Example: Phrasal Verbs

For the note type in the example above, choose **Phrasal** as the answer field and
**Meaning (vi)** as the cue field. A choices field is optional: leave it at (none) and the
wrong options come from your other phrasal verbs, or point it at a field holding
`give in || give out || take up`. Turn the **Overlay** switch off for *Listening*, a card you
study hands-free.

For *give up* you then see, on *Meaning → Phrasal*: four buttons on day 1 (*give in*,
*give out*, *give away*, *give up*); *Hint: từ bỏ* after a long break; a typing box when you
know it well. If that card already has Anki's typing box, the produce days use Anki's box
instead.

### When not to use it

A note type whose templates already read the format and draw their own options, like the
AnkiVocabulary sample, should not get a second question: leave its answer field at (none), or
untick **Draw the overlay**.

## The check when you save

When you press **Save**, every note type in your list is checked. If a note type you added or
changed since the page was opened looks wrong, its problems are listed above the Save bar and you
choose: **Save anyway**
keeps your settings as they are, **Go back** lets you fix them. Problems of note types you did
not change are listed under them, for information only, and never stop a save on their own.
The same list is shown under each note type's fields, as **Check of this note type**, and
updates while you change things.

| What is listed | Why it matters |
|---|---|
| no card type is Truth or Core | the note's strength has nothing to be read from |
| a Truth card type has no typing box, Auto Flip grades its deck, and the panel is not drawn on it | the timer grades it Good, which says nothing about recall |
| a Relation card type asks for the answer the same way as a Truth or Core one | it is really a main card; locked, it would hide the card that makes the note secure |
| the answer field is not in the note type, or is empty in more than 20% of the notes checked | those cards get no panel |
| the choices field cannot be read in more than 20% of the notes that fill it | the wrong options fall back to other notes' answers |
| the cue field is the answer field | the hint would be the answer, so the first letters are shown instead |
| the panel is on for a cloze note type | each cloze card hides a different part of one field, which one answer field cannot hold |
| the panel is on for a card type whose template runs its own quiz | the panel is not drawn on it |
| the cue phrases field is not in the note type, or none of its phrases is found in the answer in more than 20% of the notes that fill it | those cards get the cue field or the first letters as their hint |
| the group field or the distinct field is not in the note type | it scopes nothing |
| the group field is also the distinct field | the group would never be used |
| answers are said aloud, and Auto Flip in its Auto mode turns over the questions of a card type that gets the panel | while it does, cued cards are asked hands-free and nothing measures them |

The fields are checked on a sample of up to 300 notes of the note type.

## For template authors

**The names a template uses keep the feature's original name.** The feature is called Memory
Stages in the settings, but everything a template or the collection stores still says
*word_mastery* or *mastery*: the object **window.omniaMastery**, the event **omnia:mastery**, the
message prefix **omnia:word_mastery:**, keys such as **word_stage**, the settings section
*word_mastery*, and the marks Omnia leaves on cards. New keys may be added to the object (as
*format_wanted* was); none is ever renamed or removed. They live in your templates and your
collection, sync to your other devices, and are not upgraded with the add-on, so they never
change: a template written against them keeps working.

Memory Stages gives the template a JavaScript object named **window.omniaMastery** on both the
question and the answer side. It is set before your template's own scripts run, so read it
directly. Memory Stages also fires a document event named **omnia:mastery** whose detail is the
same object; by the time your script runs it has already fired, so reading the object is what
works. The object is missing in the card editor, the previewer and when Memory Stages is off;
give your template a fallback for that case.

| Key | Value |
|---|---|
| card_id | the id of the card on screen; send it back with a score (below) |
| stage | "meaning", "usage" or "transfer" (the card on screen) |
| stage_index | 0, 1 or 2 |
| retrievability | the card's chance of recall now, 0 to 1 |
| stability_days | the card's stability in days |
| format | "choice", "cued" or "produce": the format to show, always one ticked under *Formats these cards can show* |
| word_stage | the note's stage: from its truth card, or its weakest core card before that is reviewed |
| word_retrievability | the note's chance of recall now |
| truth_stage | the truth card's stage, or null while no truth card has been reviewed |
| truth_retrievability | the truth card's chance of recall now, or null |
| auto_flip_active | true when Auto Flip is switched on and will grade this card by timer |
| reps | how many times you have answered this card before (0 the first time you see it) |
| lapses | how many times you have forgotten this card (answered Again on a review) |
| format_wanted | the format the chance of recall alone suggests; differs from format only when the cards cannot show it |

A relation card that asks one of several items (synonyms, antonyms) can use **reps** to choose
which: the first showing asks the closest pair, the next showing the next one, and so on. Unlike
the date, this moves on every time the card is shown, even twice in one day.

To report the result of your template's own check, send the bridge message
**omnia:word_mastery:score:CORRECT:TOTAL:MILLISECONDS:CARD_ID** through Anki's pycmd function,
where CARD_ID is the card_id above. For example, 3 right out of 4 in 5.2 seconds on card 1234
is omnia:word_mastery:score:3:4:5200:1234. The card id may be left off, but with it a score can
never be counted for a different card. Check that pycmd exists before calling it: it does not
in every place a card is drawn. Card Layout and the previewer also provide it, but a score sent
from there is ignored; only the reviewer's own card is graded. The card is then graded:

| Result | Grade |
|---|---|
| all correct | Good, or Hard if it took longer than **Slow answer after** (60 seconds) |
| some correct | Hard |
| none correct | Again |

The grade applies to whichever answer button is pressed next, including Auto Flip's. A report is
forgotten when the next card appears, and a card with no report is graded as usual. If Display
Interval is on, its label updates to the reported grade.

The time counts from the moment the card appears, its audio included. The default became 60
seconds because a quiz with several blanks, some with several right answers, takes longer than
a single click; a value you saved before is kept.

How a reported score works with Omnia's other grading features:

- It replaces any button press, Again and Easy included, and Auto Flip's Good.
- **Typing Accuracy** measures Anki's own typing box. If one card had both a reported score and a
  typed answer, the reported score wins.
- **Overdue Guard** leaves a reported score alone, however late the card is; it only lowers a
  grade nothing measured.
- An answer key pressed while the question is still showing grades nothing, and leaves the report
  in place for the real answer.

The AnkiVocabulary sample's guide (*Samples & study guides*) has the full picture for its three
cards, card by card.

## When something looks wrong

| You see | What to do |
|---|---|
| Nothing is ever locked | Check that the note type is in the list and its relation templates are set to Relation, and that Memory Stages is on in Omnia's settings (its row on the overview says so). A relation card you suspended yourself, or one you have already studied, is never locked. |
| Too many or too few relation cards unlock | Lower or raise **Words unlocked per day**, or the two **Unlock relations: …** thresholds. Remember the note's strength comes from its truth card: if that card is new, the weakest core card decides instead. |
| A note stays at "meaning" although you know it | Look at its truth card in the Browser: if you failed it recently, it is still in relearning, or its stability is still low. Hands-free cards graded by Auto Flip do not count while a reviewed truth card exists. |
| Cards you expected today are missing | They were held back because the note is shaky today; they come back tomorrow. *Browser → search "is:buried"* lists them. |
| An unlocked relation card never comes up | Check that **Unlocked cards go first** is on. Your daily new-card limit still applies, so unlocked cards share it with the other new cards at the front. If the relation cards live in their own subdeck, the deck option *New card gather order* decides which subdeck is drawn from first: with "Deck", a subdeck further down the list is only reached after the ones above it, whatever the card's position. |
| The template shows the same thing every time | The template needs to read window.omniaMastery; check that **Tell card templates the stage** is on and that you are in the reviewer, not the previewer. A template that never reads it is not wrong: it simply looks as it did before. |
| A locked card should be studied now | Unsuspend it in the Browser as usual. Memory Stages does not suspend it again. |
| The answer panel does not appear | Check that the note type is ticked, that an **Answer field** is chosen and **Draw the overlay** is on, that the card type's **Overlay** switch is on, and that this note's answer field is not empty. A card with Anki's own typing box shows no panel when it is due for produce. The panel is not drawn in the previewer or the card editor. |
| The panel asks with a hint instead of multiple choice | There were not three wrong options for this card: write some in a **Choices field**, or add more notes to the note type. |
| A typed answer is marked wrong although it is right | Only the answer field's text (and the spellings in it separated by a semicolon) is accepted, exactly; add the other spelling to the field, separated by `;`. |
| A spoken cued card has no parts to mark | Auto Flip, in its Auto mode, is turning that card's question over by itself, so the card is asked hands-free. Switch Auto Flip to Semi-auto mode, or pause it (Ctrl+J), to mark your answers. |
| The hint shows first letters instead of the hidden phrases | None of the note's listed phrases was found in its answer: check the spelling in the **Cue phrases field**. |
| Save shows a list of problems | Read each line; **Go back** to fix it, or **Save anyway** if it is what you meant. |
