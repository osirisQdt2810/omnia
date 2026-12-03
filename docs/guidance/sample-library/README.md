# Sample Library

A library of ready-made note types. Each sample is a complete setup that works straight away:
the fields, the card templates and their styling, the Smart Notes rules that fill the fields
for you, and any helper tools those rules use. Each one also comes with a **study guide**: what
every card is for, and the order to review them in.

Use it to get a note type you built on one computer onto another, or to give someone new a
working setup without explaining how it was made.

## Where

*Tools → Omnia* → the **Sample Library** tile → *Configure…*

The library is on by default and adds nothing to Anki's menus; it opens from its tile in
Omnia's settings. Nothing changes in your collection until you press **Install**, **Update** or
**Mark as installed**.

## The window

- **Left:** the samples, each with its status:
  - **Not installed**: you do not have it yet.
  - **Installed**: you have the current version.
  - **Update available**: a newer version shipped with Omnia.
  - **Tools missing on this computer**: the note type reached this computer through AnkiWeb
    sync, but its helper tools did not (they never sync). Press **Install tools**.
  - **In your collection**: you already have a note type with the sample's name, with every
    one of its fields and card types (for example, the note type the sample was made from).
    Press **Update** to bring its card templates, styling and Smart Notes rules up to this
    version, or **Mark as installed** to just record it, changing nothing (see below).
  - **Another note type uses this name**: you have a note type with the same name, but its
    fields or card types differ from the sample's (for example, one you built by hand). Press
    **Install** to choose between updating it and installing a copy. Hover the status for the
    details.
  - **Coming soon**: being prepared; its guide can be read, but there is nothing to install yet.
- **Show hidden samples:** also lists samples that are still being prepared.
- **Right:** the sample's summary, its **Install** and **Update** buttons, and its study guide,
  followed by a table of recommended settings.
- **EN / VI:** above the guide. Switches Omnia's language, the same switch as **EN | VI** beside
  **Sync** at the top of Omnia's settings: the study guide and the rest of Omnia change together,
  and the choice follows your collection to your other computers. A sample without a Vietnamese
  guide shows its English one, with a note above it saying so.

## Install a sample

1. Pick the sample and press **Install**.
2. If you already have a note type with that name, choose:
   - **Update templates & CSS (keep fields; add missing fields)**: your note type gets the
     sample's card designs and styling, plus any fields it is missing. Your notes, your fields
     and any extra card types you made stay.
   - **Install as a copy**: a second note type is added beside yours, with *(Omnia sample)*
     after its name. Yours is not touched.
3. Read the summary of what will change and confirm.
4. If the sample brought new tools, **restart Anki** so Smart Notes picks them up.

The note type change is one step: *Edit → Undo* right after installing takes it back.

## A sample that is already in your collection

If the library shows **In your collection**, the note type is already there; the library just
did not install it, so it cannot tell you about updates yet. Either:

- press **Update** to refresh its card templates, styling and Smart Notes rules (the same as
  updating an installed sample, below); the library records it as installed afterwards; or
- press **Mark as installed** to record it as installed without changing anything in your
  collection. From then on the library tells you when a newer version ships. If the sample's
  helper tools are not on this computer yet, it then shows **Tools missing on this computer**;
  press **Install tools**.

## Update an installed sample

When a sample shows **Update available**, select it and press **Update**. The card templates,
the styling and the sample's Smart Notes rules are brought up to the new version. Read the
summary before you confirm (the confirmation defaults to **No**):

- no field, card type or note is ever deleted; missing fields are added;
- **the note type's styling (CSS) is replaced** by the sample's; your own styling is not kept;
- a new card type creates new cards for the notes you already have, and a new field is empty
  on them until Smart Notes fills it, so those cards show a gap there at first;
- for each field the sample configures, its Smart Notes rule is replaced by the sample's, but
  **your choice of provider, model and voice is kept**;
- Smart Notes rules for your own extra fields are kept;
- your sort field, deck restriction and graph layout are kept.

If a field or card type in your note type has the same name as the sample's but different
capitals (*word* and *Word*), the update is refused: Smart Notes matches names exactly. Rename
it in *Tools → Manage Note Types*, or install a copy instead.

Adding a field or a card type to an existing note type changes its structure, so Anki asks for a
one-way (full) sync to AnkiWeb next time. The confirmation tells you when that is the case.

## Tools you have edited

Some samples include helper tools that Smart Notes runs (they live in Omnia's tools folder, the
same place as tools you create on the Smart Notes *Tools* tab).

- A tool you never changed is updated without asking.
- If you changed one, or have your own tool with the same name, you are asked first: **Replace**
  (your version is kept beside it as a `.bak` file) or **Keep mine**.

Tools are files on each computer; AnkiWeb does not sync them.

## On your other computers

Install a sample **once**, on one computer. AnkiWeb sync then brings the note type, your notes
and the Smart Notes setup to your other computers by itself.

On another computer, open the library: the sample shows **Tools missing on this computer**.
Press **Install tools**. That copies the tools only and changes nothing in your collection.
Then restart Anki. Do not press **Install** there: the note type is already in your
collection.

## Card roles for Memory Stages

A sample can say what each of its card types is for (for AnkiVocabulary: word2mean and
mean2word are the core cards, mean2word is the honest test, wordweb is unlocked later), and how
Memory Stages' answer panel asks its cards (for Interview Speaking: the answer field, answers
said aloud, the key phrases to hide, where wrong options come from). The library hands that to
the Memory Stages feature when you install or update. Settings you already chose yourself are
kept.

## What to do when something looks wrong

- **The list is empty:** the samples did not ship with your copy of Omnia. Reinstall Omnia.
- **Your own copy of a sample shows "Another note type uses this name":** at least one field or
  card type is missing or named differently, even only in capitals (*Word Web* is not
  *wordweb*). Compare the names in *Tools → Manage Note Types* with the sample's guide, or press
  **Install** and choose an update (your fields are kept, missing ones are added) or a copy.
- **A sample's fields stay empty after adding a note:** check that Smart Notes is on and has a
  provider set up (*Tools → Omnia → Smart Notes → Configure…*). If the library shows **Tools
  missing on this computer**, press **Install tools**, then restart Anki.
- **You chose Update by mistake:** use *Edit → Undo* straight away. Tools and card roles are not
  part of the undo; your previous tool versions are in the `.bak` files.
- **You want a clean start:** install as a copy, try it on a spare profile, or delete the copied
  note type afterwards in *Tools → Manage Note Types*.
