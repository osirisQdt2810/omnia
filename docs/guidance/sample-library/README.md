# Sample Library

Designing a good note type takes days. The Sample Library installs a finished one in one click,
with a study guide that explains what each card is for.

![Interview Speaking's pane in Omnia's settings, nested under Samples in the sidebar: its status, its buttons and its note type features](images/sample-pane.png)

## What it does

- **Ready-made note types.** Each sample is a complete setup that works straight away: the fields,
  the card templates and their styling, the Smart Notes rules that fill the fields for you, and any
  helper tools those rules use.
- **A study guide with each one:** what every card is for, and the order to review them in. The
  guide can be read in English or Vietnamese.
- **Safe to install.** Installing never deletes a field, a card type or a note.
- **Features for its note type.** A sample can bring a feature made for its note type, such as
  Conversation View with Interview Speaking. It is on for that note type once the sample is
  installed, and you can add it to other note types too (see *Note type features* and *The
  Features pane* below).

Use it to get a note type you built on one computer onto another, or to give someone new a working
setup without explaining how it was made.

**AnkiVocabulary** is the first sample: an English vocabulary note type with three cards per word.

| Card | What it trains |
|---|---|
| *word2mean* | hear the word, recall its meaning |
| *mean2word* | type the word from its meaning |
| *wordweb* | synonyms, antonyms and word family, unlocked once you know the word |

## Where

- *Tools → Omnia* → **Samples**, in the sidebar under **Samples & study**. Its pane lists every
  sample (**AnkiVocabulary**, **Interview Speaking**, **Learning Quiz**), each with its status and,
  when there is something to do, the button for it (**Install**, **Update**, **Install tools**).
  Select a sample's row to open its pane.

![The Samples pane: every sample with its status and the button its status calls for](images/samples-pane.png)

- The sample you open is listed under **Samples** in the sidebar, indented, and marked while its
  pane is on screen. It stays there while you visit other panes, so one click takes you back; opening
  another sample takes its place.
- **Features**, at the right end of the **Samples & study** heading, opens the note type features
  in one pane (see *The Features pane* below).
- The overview lists the samples too, each with its status.
- A sample that is still being prepared is not listed. Search finds it by its name, marked
  *in preparation*; searching for *in preparation* lists every such sample. Its guide can be read,
  but it may not be ready to install.
- The library is always there: it has no switch and is not one of the features you turn on. It
  adds nothing to Anki's menus.
- Nothing changes in your collection until you press **Install**, **Update** or **Mark as
  installed**.

## How to use

1. Open **Samples** in the sidebar, select the sample and press **Install** in its pane (or the
   **Install** on its row).
2. If you already have a note type with that name, choose:
   - **Update templates & CSS (keep fields; add missing fields)**: your note type gets the
     sample's card designs and styling, plus any fields it is missing. Your notes, your fields
     and any extra card types you made stay.
   - **Install as a copy**: a second note type is added beside yours, with *(Omnia sample)*
     after its name. Yours is not touched.
3. Read the summary of what will change and confirm.
4. If the sample brought new tools, **restart Anki** so Smart Notes picks them up.

The note type change is one step: *Edit → Undo* right after installing takes it back.

### Example

Installing **AnkiVocabulary**, from the Samples page to its first generated note:

1. In *Tools → Omnia*, open **Samples** in the sidebar, under **Samples & study**, and select
   **AnkiVocabulary**.
2. Press **Install**. Read the summary and confirm.
3. Restart Anki, so Smart Notes picks up the sample's helper tools.
4. Switch on **Smart Notes** and **Memory Stages**, and set up a provider in
   [AI settings](../ai-settings/README.md).
5. Add a note with only the **Word** field, for example `thrive`, and press ✨.

## A sample's pane

| Part | What it holds |
|---|---|
| **Top** | the sample's name and summary, and **Guide**, which opens its study guide (below) |
| **Status** | where the sample stands (below), its version, and what to do when that is not obvious |
| **Buttons** | **Install** and **Update**; **Install tools** or **Mark as installed** when the status calls for one. Point at a button to read what it does. |
| **Note type features** | the features on its note type: the ones the sample brings, and any you added to it from **Features** (below) |

| Status | Means | What to do |
|---|---|---|
| **Not installed** | You do not have it yet. | **Install** |
| **Installed** | You have the current version. | nothing |
| **Update available** | A newer version shipped with Omnia. | **Update** |
| **Tools missing on this computer** | The note type reached this computer through AnkiWeb sync, but its helper tools did not (they never sync). | **Install tools** |
| **In your collection** | You already have a note type with the sample's name, with every one of its fields and card types (for example, the note type the sample was made from). | **Update** to bring its card templates, styling and Smart Notes rules up to this version, or **Mark as installed** to just record it, changing nothing (see below). |
| **Another note type uses this name** | You have a note type with the same name, but its fields or card types differ from the sample's (for example, one you built by hand). The pane explains it under the status. | **Install**, then choose between updating it and installing a copy. |
| **Coming soon** | Being prepared; its guide can be read, but there is nothing to install yet. | nothing yet |

**Guide** shows the study guide in the pane, one tab per section: *What it's for*, *How it works*,
*How to study*, *Grading* (how to set up Omnia's grading features for this note type) and
*Reference*. **← Settings** above the tabs, or **Guide** again, goes back.

The study guide is in Omnia's language: switch it with **EN | VI** at the bottom of the sidebar in
Omnia's settings, which changes the rest of Omnia too and follows your collection to your other
computers. A sample without a Vietnamese guide shows its English one, with a note above it saying so.

## A sample that is already in your collection

If the sample's pane shows **In your collection**, the note type is already there; the library just did
not install it, so it cannot tell you about updates yet. Either:

- press **Update** to refresh its card templates, styling and Smart Notes rules (the same as
  updating an installed sample, below); the library records it as installed afterwards; or
- press **Mark as installed** to record it as installed without changing anything in your
  collection. From then on the library tells you when a newer version ships. If the sample's
  helper tools are not on this computer yet, it then shows **Tools missing on this computer**;
  press **Install tools**.

## Update an installed sample

When a sample shows **Update available**, open its pane and press **Update**. The card templates, the
styling and the sample's Smart Notes rules are brought up to the new version. Read the summary
before you confirm (the confirmation defaults to **No**):

- no field, card type or note is ever deleted; missing fields are added;
- **the note type's styling (CSS) is replaced** by the sample's; your own styling is not kept;
- a new card type creates new cards for the notes you already have, and a new field is empty on
  them until Smart Notes fills it, so those cards show a gap there at first;
- for each field the sample configures, its Smart Notes rule is replaced by the sample's, but
  **your choice of provider, model and voice is kept**;
- Smart Notes rules for your own extra fields are kept;
- your sort field, deck restriction and graph layout are kept.

## Tools you have edited

Some samples include helper tools that Smart Notes runs. They live in Omnia's tools folder, the
same place as tools you create on the Smart Notes *Tools* tab.

- A tool you never changed is updated without asking.
- If you changed one, or have your own tool with the same name, you are asked first: **Replace**
  (your version is kept beside it as a `.bak` file) or **Keep mine**.
- Tools are files on each computer; AnkiWeb does not sync them.

## On your other computers

1. Install a sample **once**, on one computer. AnkiWeb sync then brings the note type, your notes
   and the Smart Notes setup to your other computers by itself.
2. On another computer, open the sample's pane: it shows **Tools missing on this computer**.
3. Press **Install tools**. That copies the tools only and changes nothing in your collection.
4. Restart Anki.

Do not press **Install** there: the note type is already in your collection.

## Note type features

Some features are made for one sample's note type rather than for every card. **Conversation
View** is the first: it shows the whole interview thread of an Interview Speaking card. Such a
feature has no switch among Omnia's features; it is on or off per note type, here.

1. Open the sample from **Samples**: its features are under **Note type features** in its pane. A
   sample without any says so.
2. Each feature has its description and **Details**, which shows its guide in the pane.
3. The list on the left holds the note types the feature can run on. The sample's own note type is
   listed once the sample is installed, and the feature is on there unless you turn it off.
4. To use the feature on another note type, type its name in **Add a note type…** under the list
   and pick it.
5. Select a note type to see its settings on the right: whether the feature is on there, and which
   of its fields the feature reads, picked from that note type's own fields.
6. Below, under **For every note type**, are the settings that are the same for every note type.
7. A change is saved as you make it, and applies from the next card. The message at the bottom of
   the window offers **Undo**.

**Remove** on a note type's settings forgets them; the sample's own note type then goes back to its
default. Installing or updating a sample also applies at once: a feature that is on for the note
type it brings starts straight away.

## The Features pane

**Features**, at the right end of the **Samples & study** heading in the sidebar, shows every note
type feature in one place, one tab each (today: **Conversation View**). It holds the same settings
as the samples' panes: a change made in one shows in the other.

![The Features pane: Conversation View's settings for every note type, then its note types, with Add a note type offering an installed sample's note type](images/features-pane.png)

Each tab has, top to bottom:

- the feature's description and **Guide**, which shows its guide in the pane;
- **For every note type**: the settings that are the same on every note type it is added to (for
  Conversation View, the tag prefixes, where its button sits, and whether the later turns show);
- **Per note type**: the note types the feature is added to. Select one to see its own settings on
  the right (for Conversation View, whether the button shows and which fields it reads).

To add the feature to a note type:

1. Install the sample whose note type it is (see *How to use*). Only the note types of installed
   samples are offered here; with none installed, the tab says so.
2. Type its name in **Add a note type…** under the list, or click the box and pick it.
3. Set its fields on the right. It is added with the feature on.

The sample's own pane then lists the feature under **Note type features**, with the same settings.
**Remove** takes the note type off the list again, and its sample's pane stops listing the feature.
A note type a sample brings the feature for (Interview Speaking for Conversation View) stays on the
list: **Remove** there resets its settings to the sample's defaults; to stop the feature on it,
untick its switch instead.

A change is saved as you make it and applies from the next card; the message at the bottom of the
window offers **Undo**.

## Card roles for Memory Stages

- A sample can say what each of its card types is for. For AnkiVocabulary: word2mean and
  mean2word are the core cards, mean2word is the honest test, wordweb is unlocked later.
- It can also say how Memory Stages' answer panel asks its cards. For Interview Speaking: the
  answer field, answers said aloud, the key phrases to hide, where wrong options come from.
- The library hands that to the Memory Stages feature when you install or update.
- Settings you already chose yourself are kept.

## Voice Answer's fields

- A sample can also say which of its fields hold the answer Voice Answer compares your spoken
  answer with, and which one lists the key phrases. For Interview Speaking: **Back** and **Say**
  for the answer, **KeyPhrases** for the key phrases.
- The library hands that to Voice Answer when you install or update the sample; the summary
  after the install says so.
- A field you already chose for that note type in Voice Answer's settings is kept, even
  **(none)**. Change them there at any time.

## Watch out

> **⚠ Before you install or update**
>
> - **Update replaces the note type's styling (CSS)** with the sample's; your own styling is not
>   kept.
> - A field or card type with the sample's name in different capitals (*word* and *Word*) makes
>   the update refuse: Smart Notes matches names exactly. Rename it in *Tools → Manage Note Types*,
>   or install a copy instead.
> - Adding a field or a card type to an existing note type changes its structure, so Anki asks for
>   a one-way (full) sync to AnkiWeb next time. The confirmation tells you when that is the case.
> - *Edit → Undo* takes back the note type change, but not the tools or the card roles.

## When something looks wrong

| You see | What to do |
|---|---|
| No **Samples** under **Samples & study** | The samples did not ship with your copy of Omnia. Reinstall Omnia. |
| **Add a note type…** on **Features** offers nothing, or not the note type you want | Only the note types of samples the library installed are offered, and each only once. Install the sample first (or press **Mark as installed** if its pane shows **In your collection**). To use the feature on a note type of your own, add it from a sample's pane instead, where every note type is offered. |
| A sample you opened is no longer under **Samples** | Only the sample you opened last is listed there. Open **Samples** and select it again. |
| Your own copy of a sample shows "Another note type uses this name" | At least one field or card type is missing or named differently, even only in capitals (*Word Web* is not *wordweb*). Compare the names in *Tools → Manage Note Types* with the sample's guide, or press **Install** and choose an update (your fields are kept, missing ones are added) or a copy. |
| A sample's fields stay empty after adding a note | Check that Smart Notes is on and has a provider set up (*Tools → Omnia → Smart Notes*). If the sample's pane shows **Tools missing on this computer**, press **Install tools**, then restart Anki. |
| You chose Update by mistake | Use *Edit → Undo* straight away. Tools and card roles are not part of the undo; your previous tool versions are in the `.bak` files. |
| You want a clean start | Install as a copy, try it on a spare profile, or delete the copied note type afterwards in *Tools → Manage Note Types*. |
