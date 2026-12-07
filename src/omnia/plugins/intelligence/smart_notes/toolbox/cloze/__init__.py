"""The ``cloze`` tool: hide a word inside a sentence, with no AI.

The first deterministic builtin, and the reason the whole tool seam exists: a field configured
``[cloze, ai]`` costs nothing when the word really is in the sentence, and only falls through to
the paid provider when it is not (:class:`~omnia.plugins.intelligence.smart_notes.engine.tools.base.NotApplicable`).

Three details carry the tool's whole value, and each is a documented decision below:

* **Inflection works in BOTH directions.** ``core.language.notes.word_forms`` de-inflects
  INFLECTED → base ("survived" → "survive"), so a headword field holding the base form finds
  nothing in a sentence that inflects it — the common case here, since the base field usually
  holds the lemma. :class:`ClozeRewriter` therefore also de-inflects the SENTENCE's own tokens
  and keeps the ones that share a base form with the word.
* **Matching sees text; rewriting edits the ORIGINAL value.** The scan runs over the field's
  plain-text spans only (see :func:`~.spans.plain_spans`), so a match can never start inside an HTML
  tag, a ``[sound:…]`` reference or an existing cloze — and the value that comes back is the
  original markup with only the matched surfaces wrapped.
* **The SURFACE form is what gets masked**, never the lemma: the hint must match what the
  author wrote, so "survived" becomes ``s_______`` (eight letters), not the lemma's seven.

**The ``mask`` param picks ONE output format, and that is the only thing the field gets.** The
four are two pairs — Anki's ``{{c1::…}}`` markup, with or without a hint, and the word itself
replaced by a letter hint — and they answer different needs:

===================  ====================================  ==================================
``mask``             "She survived it." becomes            what it is for
===================  ====================================  ==================================
``anki``             ``She {{c1::survived}} it.``          a real cloze CARD; Anki hides it
``anki_hint``        ``She {{c1::survived::s______d}} it.``the same card, with a letter hint
``letters_first``    ``She s_______ it.``                  plain text any template renders
``letters_first_last`` ``She s______d it.``                the same, with the last letter too
===================  ====================================  ==================================

The two shapes are genuinely different things, which is why this is one choice rather than two
switches. Anki's markup makes a cloze CARD — the note type has to have a cloze template, the
answer stays in the text, and anything that unwraps the markup can read it
(:func:`omnia.core.language.notes.text.strip_markup` does exactly that, which is why speaking such a
field needs the ``cloze_audio`` tool). The letter formats make ordinary text: no template
requirement, nothing to unwrap, and no answer in the field at all.

``cloze_audio`` reads both. It masks at the ``{{cN::…}}`` markers, at the underscore runs the
letter formats leave, and at the headword's own occurrences — so it can be pointed at either
this tool's output or the original sentence.

Pure logic — no ``aqt``/``anki`` imports.

- ``params``: the ``mask`` formats and :class:`ClozeParams`, what a cloze step is configured with.
- ``spans``: which parts of a field's markup are plain text a match may start in.
- ``rewriter``: :class:`ClozeRewriter`, finding the word's surface forms and wrapping them.
- ``tool``: :class:`ClozeTool`, the registered tool, and the field defaults it reads.

"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.toolbox.cloze.params import (
    FORMAT_ANKI,
    FORMAT_ANKI_HINT,
    FORMAT_DEFAULT,
    FORMAT_LABELS,
    FORMAT_LETTERS_FIRST,
    FORMAT_LETTERS_FIRST_LAST,
    FORMATS,
    ClozeParams,
    cloze_format,
)
from omnia.plugins.intelligence.smart_notes.toolbox.cloze.rewriter import (
    ClozeRewriter,
)
from omnia.plugins.intelligence.smart_notes.toolbox.cloze.tool import (
    ClozeTool,
    default_source_field,
    default_word_field,
    field_value,
)

__all__ = [
    "FORMATS",
    "FORMAT_ANKI",
    "FORMAT_ANKI_HINT",
    "FORMAT_DEFAULT",
    "FORMAT_LABELS",
    "FORMAT_LETTERS_FIRST",
    "FORMAT_LETTERS_FIRST_LAST",
    "ClozeParams",
    "ClozeRewriter",
    "ClozeTool",
    "cloze_format",
    "default_source_field",
    "default_word_field",
    "field_value",
]
