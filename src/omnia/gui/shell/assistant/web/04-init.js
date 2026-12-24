  /**
   * The Assistant's pane — part 4: the page as it opens, and what Python pushes into it.
   * The thread is drawn from the session's state (it survives a language switch: the session
   * lives on the settings window, not on this page), and an answer still on its way picks up
   * where it was. This fragment CLOSES the IIFE.
   */

  share.checked = !!STATE.share;
  cards.checked = !!STATE.cards;
  cards.disabled = !share.checked;
  drawSuggestions(STATE.suggestions || []);
  setHeader(STATE.title || "", !!STATE.bookmarked);
  setModelChip(STATE.model);
  (STATE.thread || []).forEach(drawTurn);
  if (STATE.pending) {
    startPending(STATE.pending.question, STATE.pending.request);
    pending.citations = STATE.pending.citations || [];
    if (STATE.pending.step) {
      onStep({request: STATE.pending.request, label: STATE.pending.step,
              citations: pending.citations});
    }
    if (STATE.pending.streamed) {
      onChunk({request: STATE.pending.request, text: STATE.pending.streamed});
    }
  }
  setFooter(STATE.footer || "");
  scrollDown();

  window.omniaAssistant = {
    begin: onBegin,
    step: onStep,
    chunk: onChunk,
    final: function (payload) {
      onFinal(payload);
      onTurnSaved(payload);
      // The model may have been changed in AI settings meanwhile: the chip says what is next.
      refreshModelChip();
    },
    mic: onMic,
    askShortcut: onAskShortcut,
    /** The Quick asks view (the panel's own link to its questions). */
    openQuickAsks: function () { showAsks(true); },
    /** The Assistant's own guide, in the reader (its card's Details button in AI settings). */
    openGuide: function () { send("open-guide", {}, openReader); },
  };
})();
