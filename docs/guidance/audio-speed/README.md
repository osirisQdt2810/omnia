# Audio Speed

Audio Speed plays a card's audio faster or slower with a keyboard shortcut, with a separate speed
for the front and the back.

![Audio Speed's page in Omnia's settings: speeds, behaviour and the seven shortcuts](images/settings-pane.png)

## What it does

- **Faster or slower, from the keyboard.** One press moves the speed one step, and a tooltip shows
  the new speed.
- **A speed for each side.** A one-word prompt and a long example sentence rarely want the same
  speed, so the front and the back keep their own.
- **Works on all card audio.** It works on `[sound:]` clips and on audio the card template plays
  itself, and the speed you choose is still there the next time you open Anki.

## Where

- *Tools → Omnia* → **Audio Speed** in the sidebar, under **Reviewing**. Its switch is at the top
  right of its page, and its settings are below it.
- While it is on, Anki's **Tools** menu has seven entries named *Omnia · Audio: …*, one for each
  shortcut. Use the shortcuts while you review.

## How to use

1. Start reviewing a deck whose cards have audio.
2. Press a shortcut:

   | Press | To |
   |---|---|
   | `]` / `[` | make both sides faster / slower by one step (`0.1×`) |
   | `Alt+]` / `Alt+[` | change only the front |
   | `Shift+]` / `Shift+[` | change only the back |
   | `Ctrl+]` | put both sides back to `1×` |

3. A tooltip shows the new speed, for example *Audio speed 1.2×*; for one side it names the side:
   *Audio speed 0.8× (back)*.

- On macOS, `Ctrl` in these shortcuts is the **Cmd** key and `Alt` is **Option**.
- You can change the back's speed while the front is on screen: the new speed is kept and you hear
  it when the card turns over.
- `]` and `[` move both sides by the same step, so a difference you set between them is kept.

### Example

Say the front of a card plays one word and the back a long example sentence that is hard to
follow. Slow the back down, nudge both sides up a step, then put them back to normal:

| You press | Front | Back | Tooltip |
|---|---|---|---|
| `Shift+[` twice | 1× | 0.8× | *Audio speed 0.8× (back)* |
| `]` once | 1.1× | 0.9× | *Audio speed — front 1.1×, back 0.9×* |
| `Ctrl+]` | 1× | 1× | *Audio speed 1×* |

## Watch out

> **⚠ Before you rely on a shortcut**
>
> - If another add-on already holds a key (often an older audio-speed add-on), Omnia says so when
>   Audio Speed is switched on, and that key does nothing: remove the other add-on or pick another
>   key.
> - `[sound:]` clips change speed only when Anki plays sound through mpv; audio the template plays
>   itself always does.
> - With **Remember rate** off, every Anki launch starts at `1×`.

## Settings

The settings are grouped under **Speed**, **Behaviour** and **Shortcuts**.

| Setting | What it does |
|---|---|
| **Rate** / **Answer rate** | The front's and the back's current speed. The shortcuts write them here. |
| **Step** | How far one press moves a speed, from `0.05` to `1` (default `0.1`). |
| **Min rate** / **Max rate** | The slowest and fastest the shortcuts go (default `0.5` and `3.0`). |
| **Remember rate** | On: the speeds are kept between sessions and sync with your collection. Off: every Anki launch starts at `1×`. |
| **Show tooltip** | Show the new speed each time a shortcut changes it. |
| The seven shortcuts | Any key or key combination, such as `]` or `Ctrl+Up`. To change one, press **Change…** beside it, then press the keys; **Esc** cancels and **Backspace** clears. **✕** leaves the action without a shortcut. If another menu action already uses the keys, you are told which, and can still keep them. Change one if your keyboard layout cannot type it. |

## When something looks wrong

| You see | What to do |
|---|---|
| A message *"… is already used by …"* when Audio Speed is switched on, and that key does nothing | Another add-on holds the same key, often an older audio-speed add-on. Remove it (*Tools → Add-ons*) or choose another key on Audio Speed's page. |
| `Alt+]` or `Alt+[` does nothing | Your keyboard layout does not send that combination. Pick another key for the front-only shortcuts. |
| The tooltip adds *(HTML audio only — mpv is not the active player)* | Anki is not playing sound through mpv on this computer. Audio the template plays itself changes speed; `[sound:]` clips stay at `1×`. |
| A video clip stays at `1×` on Windows | Videos are played by a separate program the speed does not reach. Audio files are not affected. |
| A shortcut changed nothing you can hear | It moved the other side's speed (the tooltip says *(front)* or *(back)*). You hear it after the card turns over. |
| Back to `1×` after restarting Anki | **Remember rate** is off. |
