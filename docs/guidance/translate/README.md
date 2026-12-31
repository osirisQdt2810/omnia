# Translate

## How to use

Shows what you select in your own language, on any page or in any app.

- It works through the Omnia clippers, in Chrome or in any desktop app.
- Each clipper has its own language: Vietnamese, until you change it.

You read *It completely slipped my mind.* on a web page and want to be sure what it means.

1. **Switch it on.** *Tools → Omnia* → **Translate**. It uses
   [Omnia’s default](../glossary/README.md#omnias-default) text model, or the one in its **Model** row.

   ![Translate's pane: the Model row and the instructions](images/01-pane.png)

2. **Select the text.** The clipper's round buttons appear beside it. Press the translate button, the
   purple one after the green wand.
3. **Read the translation.** The **Translation** panel keeps the line breaks. **Copy** copies it.
   - To read it in another language, pick one at the top of the panel. This changes that panel only.
   - To change it for good, open the clipper's own settings: **Translate into**.

## Say how you want it

**Instructions for every translation** takes your own words, such as *use southern Vietnamese words*
or *keep technical terms in English*. Leave it empty for a plain translation.

## Choose a model

- **Any language model** can translate. **Omnia’s default** is the simplest choice.
- **A model made only for translation** (Hy-MT, by Tencent) is small and quick. Run it
  on [a server of your own](../local-server/README.md), then pick that server in the **Model** row: its
  translation models come first. It reads your instructions from its second generation on (Hy-MT2).

## Watch out

- **Anki must be running.** The clipper asks Omnia, and Omnia asks your model.
- **Each new text is one request** to your model. A text you already translated is answered from this
  computer, free.
- **Up to 5,000 characters at once**, about a page.
- **The language it came from** is shown only when Omnia is sure of it.

## When something looks wrong

| You see | What to do |
|---|---|
| No translate button beside the selection | Switch Translate on in *Tools → Omnia*. Then check **🌐 Translate a selection** in that clipper's panel on the [Clippers page](../clippers/README.md), and update the clipper there. |
| *Translate is switched off in Omnia* | Switch Translate on in *Tools → Omnia*. |
| *That is too long to translate at once* | Select a shorter part. |
| *Could not translate that — …* | The words after the dash are the model's own. Check its key in *AI settings*, or that your server is running. |
| *The model answered with no translation* | Press **Try again**, or choose another model in the **Model** row. |
| The translation reads badly | Add an instruction, or choose a stronger model in the **Model** row. |
| It is in the wrong language | Change **Translate into** in the clipper's own settings. |

## Where

- *Tools → Omnia* → **Translate**, under **AI**: the switch, the model and your instructions.
- *Tools → Omnia* → **AI** → **Features** → **Clippers**: whether each clipper shows the button.
- The clipper's own settings: **Translate into**.
