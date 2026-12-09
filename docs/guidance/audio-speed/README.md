# Audio Speed

## How to use

Audio Speed plays card audio faster or slower with a key. The front and the back keep their own
speed.

You review a listening deck whose example sentences are too fast:

1. **Switch it on.** Its page shows the current **Rate** (front) and **Answer rate** (back). One
   press moves a speed by **Step** (`0.1`), between **Min rate** and **Max rate**.

   ![Audio Speed's page: Rate, Answer rate, Step, Min rate and Max rate](images/01-pane.png)
2. **Slow the back down.** On the back of a card, press `Shift+[` twice. The tooltip reads
   *Audio speed 0.8× (back)*.

   | Press | To |
   |---|---|
   | `]` / `[` | make both sides faster / slower by one step |
   | `Alt+]` / `Alt+[` | change only the front |
   | `Shift+]` / `Shift+[` | change only the back |
   | `Ctrl+]` | put both sides back to `1×` |

   - On macOS, `Ctrl` is **Cmd** and `Alt` is **Option**.
   - **Show tooltip** off hides the tooltip.

   ![The back of a card, with the tooltip "Audio speed 0.8× (back)"](images/02-tooltip-back.png)
3. **Nudge both sides.** Press `]` once. Both sides move one step and keep their difference: the
   tooltip reads *Audio speed — front 1.1×, back 0.9×*.
   - `Ctrl+]` puts both back to `1×`.
   - With **Remember rate** on, the speeds are still there the next time you open Anki.

   ![The tooltip "Audio speed — front 1.1×, back 0.9×"](images/03-tooltip-both.png)

## Watch out

- **Another add-on on the same key** (often an older audio-speed add-on): Omnia names the key when
  Audio Speed is switched on, and that key does nothing. Remove the other add-on, or press
  **Change…** beside the shortcut on Audio Speed's page.
- **`[sound:]` clips** change speed only when Anki plays sound through mpv. Audio the [template](../glossary/README.md#card-template)
  plays itself always does.
- **Remember rate** off: every Anki launch starts at the speeds set on Audio Speed's page (a note
  type with its own speeds starts at those); a shortcut changes them for that session only.
- **Video on Windows** stays at `1×`: a separate program plays it.

## When something looks wrong

| You see | What to do |
|---|---|
| *"… is already used by …"* when Audio Speed is switched on, and that key does nothing | Another add-on holds the key. Remove it (*Tools → Add-ons*) or choose another key on Audio Speed's page. |
| `Alt+]` or `Alt+[` does nothing | Your keyboard layout does not send it. Pick another key for the front-only shortcuts. |
| The tooltip adds *(HTML audio only — mpv is not the active player)* | Anki does not play sound through mpv here. [Template](../glossary/README.md#card-template) audio changes speed; `[sound:]` clips stay at `1×`. |
| A video stays at `1×` on Windows | Expected: the speed does not reach the video player. Audio is not affected. |
| A shortcut changed nothing you can hear | It moved the other side (the tooltip says *(front)* or *(back)*). You hear it after the card turns over. |
| Back to the page's speeds after restarting Anki | **Remember rate** is off: turn it on to keep what the shortcuts set. |
| One side back to the page's speed after restarting, though **Remember rate** is on | That card's note type has its own speed for the other side only, so a shortcut on this side lasts the session. To keep it, give the note type its own speed for both sides (**Note types** on Audio Speed's page). |

## Where

- *Tools → Omnia* → **Audio Speed**, under **Reviewing**: its switch, speeds and shortcuts.
- **Note types** beside **Guide** on that page: a [note type's own](../glossary/README.md#note-type-settings) speeds.
- Anki's **Tools** menu, while it is on: seven *Omnia · Audio: …* entries, one per shortcut.
