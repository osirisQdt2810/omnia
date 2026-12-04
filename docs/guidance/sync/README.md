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
  code** (nine digits), each with **Copy**, and **New code**. At its foot, a **Tailscale** line
  for computers on different networks (see the next section).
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
| On **different networks** (two homes, an office and a home, one on mobile data) | **No**, not on its own | Set up **Tailscale** on both from Sync's Tailscale line (below) |
| On a **public, guest or office Wi-Fi** | Often no, even on the same Wi-Fi | These networks usually stop devices from talking to each other: use Tailscale |

**Different networks: use Tailscale**

Sync sets Tailscale up for you. Open **Sync**: at the foot of **This computer**, a Tailscale line
says where this computer stands, with one button for the next step. Do this on **both**
computers, until both say *Connected*:

| The Tailscale line says | What to do |
|---|---|
| *To copy between computers on different networks, install Tailscale.* | Press **Install Tailscale**. Omnia downloads Tailscale's official installer, checks that it is complete and unaltered, and opens it. Then approve it: Windows asks whether the installer may make changes (choose **Yes**); macOS asks you to approve the installer, then to allow Tailscale's system extension and VPN configuration. On Linux the button is **Open install page**: Tailscale is installed from a terminal there, so its official steps open in your browser. |
| *Tailscale is installed, but this computer is not connected through it.* | Press **Open Tailscale** and sign in: on Windows from the Tailscale icon next to the clock, on macOS from the Tailscale icon in the menu bar, on Linux as Tailscale's install page describes. Use the **same account** on both computers. |
| *Connected through Tailscale — your ID works from any network.* | Nothing: this computer is ready. |
| *This computer may already be reachable from other networks, but Tailscale was not found on it…* | Something else (a phone's hotspot, a mobile or campus network) gave this computer the kind of address Tailscale uses. Try Sync as it is; if the other computer cannot connect, press **Install Tailscale**. |

Then press **Check again**: the line does not change by itself while Sync is open (it is checked
again every time you open Sync).

- **Nothing installs silently.** The installer needs your approval, and Tailscale needs you to sign
  in, on each computer.
- **The ID changes once.** When the sharing computer connects, Sync gives it a new ID that works
  from any network and says so under the ID. Use **that** ID and its code on the other computer.
- **From then on, the network does not matter.** With Tailscale connected on both computers, they
  reach each other whether they are on the same network or not.
- **Not needed on the same network.** The line says so too: two computers on the same Wi-Fi or
  router copy without it.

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
| *The other machine did not answer in time. It may be asleep…* | Check, in this order: the two computers are on **different networks** without Tailscale; Tailscale is installed but the ID was copied **before** it connected (on the sharing computer, press **Check again** on the Tailscale line or open Sync again, and use the new ID); the **Windows firewall** blocks Anki; the other computer is asleep |
| *Something answered at that ID, but it was not Omnia…* | A mistyped ID that happens to point at something else |
| A lockout message | Five wrong codes; wait a minute and type the code carefully |
| *The copy stopped part way through. Nothing was added to this collection — try again.* | The connection dropped. Nothing was added, so trying again is safe |
| *Could not download …* under the Tailscale line | The download stopped or the file did not match what Tailscale publishes; nothing was kept. Try again, or install Tailscale from its website |
| The Tailscale line still says *not connected* after signing in | Press **Check again**. If it still says so, make sure Tailscale is switched on in its own menu |
| A big deck takes minutes before the percentage appears | The sharing computer packs everything, media included, before sending; it allows itself 15 minutes |
