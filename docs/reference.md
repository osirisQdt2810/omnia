# Omnia reference

The details the [README](../README.md) leaves out: the ways to install Omnia, where it keeps
your settings and keys, and where developers start.

- [Install](#install)
- [Where your settings and data live](#where-your-settings-and-data-live)
- [AI providers and keys](#ai-providers-and-keys)
- [Companion clippers](#companion-clippers)
- [For developers](#for-developers)

## Install

Omnia runs **inside Anki** (25.09 or newer), on macOS, Windows and Linux. There is nothing to
run separately and nothing to install with pip: everything it needs ships inside the add-on.

There are three ways to install it. They differ only in where the code comes from, so pick one:
two copies at once means every feature runs twice.

| Way | For | How | Updates |
|---|---|---|---|
| **AnkiWeb**, code `726991726` | everyone | paste the code into Anki | Anki updates it for you |
| **`.ankiaddon` file** | an offline computer, or trying a build before it is published | *Install from file…* | by installing the next file |
| **A copy of the source** | developers | see [For developers](#for-developers) | by updating the copy |

All three end in the same place: **Tools → Omnia**.

### From AnkiWeb (the normal way)

1. In Anki: **Tools → Add-ons → Get Add-ons…**
2. Paste the code **`726991726`** and press **OK**.
3. Restart Anki.

Anki checks for updates by itself. The add-on page is
<https://ankiweb.net/shared/info/726991726>.

### From an `.ankiaddon` file

1. Download `omnia.ankiaddon` from the
   [latest release](https://github.com/osirisQdt2810/omnia/releases).
2. In Anki: **Tools → Add-ons → Install from file…** and pick it.
3. Restart Anki.

This copy is installed under its own name, so it never clashes with an AnkiWeb copy, and Anki
does not update it.

### What is downloaded later

The add-on itself is small (about 1 MB). The larger pieces are fetched only when you first use
them, once per computer:

- an offline **Piper** voice (about 60 MB each), the first time a field is read with it;
- the engines under **AI settings → Native runtimes** (offline voices, speech recognition), when
  you switch one on.

### On a second computer

Install Omnia there the same way. Your feature settings arrive with your collection through
AnkiWeb sync. Two things are per computer and have to be set up again: your **API keys**, and
any **native runtime** you use.

## Where your settings and data live

Omnia keeps almost everything inside your Anki collection, so it follows your collection to
every device.

| What | Where | Synced through AnkiWeb? |
|---|---|---|
| Which features are on, and their options | your collection | yes |
| AI usage counts | your collection | yes |
| The list of voices fetched from a provider | your collection | yes |
| **AI provider settings and API keys** | `user_files/config/` in the add-on folder | **no**, never |
| Downloaded Piper voices | `user_files/models/piper/` | no |
| Native runtimes and their models | `user_files/` | no |
| Omnia's log | `user_files/omnia.log` | no |

To open the add-on folder: **Tools → Add-ons → Omnia → View Files**.

`user_files/` survives add-on updates. It does **not** survive uninstalling Omnia, so copy
`user_files/config/` somewhere safe first if you want to keep your keys. A downloaded voice is
safe to delete: it is fetched again the next time it is needed.

Your feature settings are in the collection, so reinstalling Omnia does not reset them.

## AI providers and keys

Only the AI features need this: Smart Notes, Phrase Check and the voice features. Everything
else works with no account and no network.

Open **Tools → Omnia → AI → AI settings**:

1. **🔑 Keys**: fill in your provider's card and press **Save**. Gemini (AI Studio or Vertex AI)
   and OpenRouter have their own cards; any other OpenAI-compatible service, or a server of your
   own, is added with **Add endpoint** (its address and a key).
2. **Text**, **Image** and **Sound**: choose the default model and voice, then check them with
   **Run test** in the **Test playground**.
3. **Native runtimes**: switch on the local engines you want.

Free voices that need no key: `edge_tts` and `google_translate`. Local voices that need no key
once installed: Kokoro (English), Piper and VietTTS (Vietnamese).

Guides: [AI settings](guidance/ai-settings/README.md) ·
[Self-hosted models](guidance/local-server/README.md) ·
[Smart Notes](guidance/smart-notes/README.md).

Keys are kept in `user_files/config/providers.toml` and `user_files/config/.secrets/`. You
never need to edit these by hand; AI settings writes them for you.

## Companion clippers

The Web Clipper (Chrome) and the Desktop Clipper (macOS, Windows, Linux) are installed from
inside Omnia: **Tools → Omnia → AI → Smart Notes → Configure… → ⚙ Options → Integrations**.
Each has its own repository:

| Clipper | Captures from | Source |
|---|---|---|
| Omnia Web Clipper | any web page | <https://github.com/osirisQdt2810/omnia-web-clipper> |
| Omnia Desktop Clipper | any desktop app, plus text on screen | <https://github.com/osirisQdt2810/omnia-desktop-clipper> |

Step-by-step install and use: [the user guide, sections 5 and 6](guide.md#5-installing-the-clippers).

## For developers

To run Omnia from a copy of this repository, clone it and run `scripts/sync_to_anki.py`, which
checks the copy and installs it into your Anki in one step:

```bash
git clone --recurse-submodules https://github.com/osirisQdt2810/omnia.git
cd omnia
python scripts/sync_to_anki.py
```

Then restart Anki. The script's own help (`--help`) lists its options, including setting up the
development tools.

Everything else for developers (the architecture, building the `.ankiaddon`, running the tests,
and how to add a feature or a provider) is in [`.claude/CLAUDE.md`](../.claude/CLAUDE.md), with
the coding standards in [`.claude/CONVENTIONS.md`](../.claude/CONVENTIONS.md).
