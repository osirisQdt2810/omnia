# Sync

## How to use

Sync copies decks, [note types](../glossary/README.md#note-type) and Omnia settings from one of your computers to another.
It goes straight between the two computers: no AnkiWeb, no export file.

You copy your decks from your desktop to your laptop. Both are on the same home Wi-Fi.

1. **Share from the desktop.** Open **Sync** and switch sharing on. This computer shows its
   **ID** and **Access code**.

   ![This computer, sharing: its ID and its Access code](images/01-share.png)

2. **Connect from the laptop.** Open **Sync** there. Under **The other computer**, type the ID
   and the code, then press **Check**.

   ![The other computer: its ID and access code typed in, beside Check](images/02-connect.png)

3. **Pick what to copy.** The pane now lists what the desktop has. Click a deck to take it with
   its sub-decks. Note types a deck needs light up; click one to leave it behind. Under
   **Settings**, click the Omnia features whose settings you want.

   ![The picker: On Desktop, its decks, the note types they need and the settings](images/03-picker.png)

4. **Press Copy to this computer.** A last check lists where each thing lands. Choose what
   happens to a note that is on both computers, then press **Copy**.

   ![Before it copies: where each thing lands, and what happens to a note on both computers](images/04-check.png)

5. **Keep studying.** The **Sync** button fills up while it copies. A sentence then counts the
   decks, notes, media and settings that arrived.

### Two computers on different networks

On two networks (home and office, or one on mobile data) Sync needs Tailscale on both.
Internet on both is not enough by itself.

1. **Read the Tailscale line.** It sits at the foot of **This computer** and says where this
   computer stands.

   ![The Tailscale line: Install Tailscale and Check again](images/06-tailscale-install.png)

2. **Press Install Tailscale.** Omnia downloads Tailscale's official installer and opens it.
   Windows asks if it may make changes: choose **Yes**. macOS asks you to approve the installer,
   its system extension and its VPN configuration.
   On Linux the button is **Open install page**.
3. **Sign in with the same account on both computers.** Press **Open Tailscale** if the line
   says Tailscale is installed but not connected.

   ![The Tailscale line: installed but not connected, with Open Tailscale](images/07-tailscale-sign-in.png)

4. **Press Check again.** The line does not update by itself while Sync is open.
   It turns green once this computer is connected.

   ![This computer, connected through Tailscale: the line is green and the ID works from any network](images/08-tailscale-connected.png)

5. **Do the same on the other computer.** Then share and connect as above.
   Use the ID the sharing computer shows after Tailscale connected: it changes once.

## Watch out

- **Which network you are on:**

| The two computers are | Sync works? | What to do |
|---|---|---|
| On the same Wi-Fi or router | Yes | Nothing more |
| On different networks | No, not alone | Tailscale on both |
| On a public, guest or office Wi-Fi | Often no | Tailscale on both |

- **Windows firewall:** the first time you share, Windows may ask if Anki may accept connections.
  Choose **Allow**. If you dismissed it, allow Anki in Windows Security → Firewall & network
  protection → Allow an app through firewall.
- **Only the laptop changes.** The sharing computer only answers.
- **A backup comes first.** Anki's backup folder gets a copy before anything is added.
  To undo a copy, restore it with Open Backup… in Anki's profile manager.
- **Notes on both computers** keep this computer's version unless you pick **Replace it with
  the arriving one**. [Note types](../glossary/README.md#note-type) are replaced only by a newer one.
- **API keys never travel.** Set them up again on the laptop.
- **Five wrong codes** in a row lock the sharing computer for a minute.
- **New code** stops the old code at once. Switching sharing off closes the door.
- **Try a spare profile first:** a copy adds to the collection you have open.

## When something looks wrong

| You see | What to do |
|---|---|
| *Nothing is sharing on that machine right now…* | Switch sharing on over there, with its profile open |
| *The other machine did not answer in time…* | Different networks without Tailscale; the ID copied before Tailscale connected (press **Check again** there, use the new ID); the Windows firewall; or it is asleep |
| *That access code does not open the other machine…* | The code changed over there. Read it off that screen again |
| *Something answered at that ID, but it was not Omnia…* | A mistyped ID. Check it |
| *…too many wrong codes — wait a minute…* | Wait a minute, then type the code carefully |
| *The copy stopped part way through…* | The connection dropped. Nothing was added, so try again |
| *Could not find Tailscale's installer…* under the Tailscale line | Check your internet, try again, or install Tailscale from its website |
| The Tailscale line still says not connected after signing in | Press **Check again**. Make sure Tailscale is switched on in its own menu |
| A big deck takes minutes before a percentage shows | Normal: the other computer packs everything, media too, first |
| *Sharing could not start — port 8767 is in use…* | Close the other copy of Anki. Or open **Port 8767** at the foot of **This computer**, type another port (1024–65535) and press **Use this port**. Then give the other computer the new ID |

## Where

- Tools → Omnia → the **Sync** button (↻) beside **Omnia** at the top of the sidebar.
- The Tailscale line: at the foot of **This computer**, in Sync.
- **Port**: the closed line under it. Change it only when another program holds the port.
