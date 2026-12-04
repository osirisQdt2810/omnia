# Sync

Sync copies the decks you choose straight from one of your computers to another, with their media
and your Omnia settings, without AnkiWeb or export files.

## What it does

- **Copies what you choose:** decks with their cards and media, note types, and Omnia's own feature
  settings, from one computer's collection onto another.
- **Directly between the two computers.** It is not AnkiWeb and goes through no server.
- **Only one side changes.** The computer that **shares** only answers; the computer that **pulls**
  is the only one that changes.

## Where

*Tools → Omnia* → the **Sync** button (↻) beside **Omnia** at the top of the sidebar. Sync opens in
the window, in two halves:

- **This computer**: the sharing switch, this computer's **ID** (eleven digits) and **Access
  code** (nine digits), each with **Copy**, and **New code**.
- **The other computer**: type the two numbers it shows, then press **Check**.

## Before you start

- Omnia on both computers. Nothing else needs installing for Sync itself. A pull imports into
  the collection of the computer that pulls, so try it on a spare profile first.
- Nothing listens until sharing is switched on.
- **The network decides whether Sync can work at all.** Read the next section before the first
  pull.

## The network: the one thing that must be right

Sync goes **straight from one computer to the other**. There is no server in between, so an
internet connection on both computers is **not enough** by itself. The ID carries the sharing
computer's address on its network, which is why it is long.

**Pick the case that matches your two computers:**

| Where the two computers are | Does it work? | What to do |
|---|---|---|
| On the **same network** (the same home Wi-Fi or router) | Yes | Nothing more: share, type the ID and code, pull |
| On **different networks** (two homes, an office and a home, one on mobile data) | **No**, not on its own | Install **Tailscale** on both (below) |
| On a **public, guest or office Wi-Fi** | Often no, even on the same Wi-Fi | These networks usually stop devices from talking to each other: use Tailscale |

**Different networks: use Tailscale**

1. Install **Tailscale** (free, from tailscale.com) on **both** computers.
2. Sign in to Tailscale with the **same account** on both, and leave it connected.
3. On the sharing computer, open **Sync** again (switch sharing off and on if it was already
   on), so it reads its new address. Omnia picks the Tailscale address by itself, so nothing
   needs choosing.
4. Use **that** ID and code on the other computer. From then on the two computers reach each
   other wherever they are.

**Windows: allow Anki through the firewall**

The first time sharing is switched on, Windows may ask whether Anki may accept connections.
Choose **Allow** (at least for private networks). If the question was dismissed, the other
computer cannot connect: allow **Anki** in *Windows Security → Firewall & network protection →
Allow an app through firewall*.

**A quick check before the first pull:** both computers awake, Anki open on the sharing computer
with its profile loaded, sharing **on**, and (on different networks) Tailscale connected on
both.

## Copy from another computer

1. **On the computer that shares:** open Sync, switch sharing **on**, and read out its ID and
   access code.
2. **On the computer that pulls:** type both into **The other computer** and press **Check**.
   It says *Connected to …*, and the picker takes the place of the two halves: what the other
   computer has. **← Sync** goes back to them.
3. **Choose** what to copy: decks, note types, and the settings of any Omnia feature. Before
   anything moves, the picker says where each choice will land, for example that a deck of the
   same name already exists and will receive the cards.
4. **Copy.** You can leave Sync, or close the window, and keep studying. The **Sync** button
   fills up as the copy runs, and hovering it shows how far along it is. It first shows *Packing
   it up on the other computer…* while the sharing computer prepares everything, then a
   percentage.

When it finishes, a sentence counts what arrived: decks, notes, media and settings. Then:

- The decks are there with their cards, audio and images.
- **A backup was taken first**, into Anki's own backup folder. To undo a pull, restore that
  backup with *Open Backup…* in Anki's profile manager.
- The chosen settings are applied. Notes and note types are imported **only if newer**, so two
  computers that also sync through AnkiWeb do not end up with duplicates.

### A note type on its own

In the picker, click a note type that no chosen deck needs: it arrives without notes, ready for
you to add cards of that kind on the second computer. A note type's chip has three states:
needed by a chosen deck (click to leave it behind), left behind (click to take it back), and
wanted by nothing (click to bring just the note type).

## Keeping it private

- **Five wrong codes** in a row make the sharing computer stop answering for a minute. That
  lockout is what keeps a nine-digit code safe.
- **New code** retires the old one at once: anyone who had it can no longer connect.
- **Sharing off** closes the door. A package that was packed and never collected is deleted.

## When it looks wrong

| You see | Likely cause |
|---|---|
| *Nothing is sharing on that machine right now…* | Sharing is off on the other computer, or its profile is closed |
| *The other machine did not answer in time. It may be asleep…* | Check, in this order: the two computers are on **different networks** without Tailscale; Tailscale is installed but the ID was copied **before** it connected (open Sync again on the sharing computer for a new ID); the **Windows firewall** blocks Anki; the other computer is asleep |
| *Something answered at that ID, but it was not Omnia…* | A mistyped ID that happens to point at something else |
| A lockout message | Five wrong codes; wait a minute and type the code carefully |
| *The copy stopped part way through. Nothing was added to this collection — try again.* | The connection dropped. Nothing was added, so trying again is safe |
| A big deck takes minutes before the percentage appears | The sharing computer packs everything, media included, before sending; it allows itself 15 minutes |
