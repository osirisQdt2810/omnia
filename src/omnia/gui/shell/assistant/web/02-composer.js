  /**
   * The Assistant's pane — part 2: the composer. Enter sends, Shift+Enter adds a line, Esc
   * stops an answer on its way (or closes the reader, or drops a spoken question). While an
   * answer comes, the box is closed and Send becomes Stop. The microphone takes one spoken
   * question into the box, to read and send (gui/shell/assistant/voice/composer_mic.py): live
   * (ADR-120), its words appear in the box while spoken, greyed and read-only, and the final
   * pass replaces them; Esc ends a live question keeping its words, and drops one recorded
   * whole.
   */

  const input = byId("as-input");
  const sendButton = byId("as-send");
  const mic = byId("as-mic");
  const share = byId("as-share");
  const cards = byId("as-cards");
  /** The spoken question in progress: live or whole, and what the box held before it. */
  const spoken = {live: false, before: null};

  /** @param {boolean} busy An answer is on its way. */
  function composerBusy(busy) {
    input.disabled = busy;
    sendButton.setAttribute("data-stop", busy ? "true" : "false");
    sendButton.textContent = busy ? t("Stop", "Dừng") : t("Send", "Gửi");
  }

  /** Ask what is in the box. */
  function submit() {
    if (pending) {
      return;
    }
    const text = String(input.value || "").trim();
    if (!text) {
      return;
    }
    input.value = "";
    startPending(text, null);
    send("ask", {text: text}, function (res) {
      if (res && res.request) {
        if (pending && pending.request === null) {
          pending.request = res.request;
        }
        return;
      }
      // Not taken (an error, or no answer at all when the op failed): the question goes back in
      // the box, with why, and the box opens again; nothing is left waiting.
      if (pending) {
        const turn = pending.answer.parentNode;
        turn.parentNode.removeChild(turn);
        pending = null;
      }
      composerBusy(false);
      input.value = text;
      intro.hidden = !!thread.querySelector(".as-turn");
      setStatus((res && res.error) || t("The question could not be asked — see the Omnia log.",
                                        "Không gửi được câu hỏi — xem log của Omnia."));
    });
  }

  function stop() {
    if (pending) {
      send("stop", {});
    }
  }

  byId("as-composer").addEventListener("submit", function (ev) {
    ev.preventDefault();
    if (pending) {
      stop();
    } else {
      submit();
    }
  });

  input.addEventListener("keydown", function (ev) {
    if (ev.key === "Enter" && !ev.shiftKey && !ev.isComposing) {
      ev.preventDefault();
      submit();
    }
  });

  document.addEventListener("keydown", function (ev) {
    if (ev.key !== "Escape") {
      return;
    }
    if (pending) {
      ev.preventDefault();
      stop();
    } else if (!byId("as-reader").hidden) {
      closeReader();
    } else if (mic.getAttribute("aria-pressed") === "true") {
      send(spoken.live ? "mic-stop" : "mic-cancel", {});
    }
  });

  mic.addEventListener("click", function () {
    send("mic", {}, function (res) {
      if (res && res.error) {
        setStatus(res.error);
      }
    });
  });

  /**
   * The box with a spoken question's words after what it held before the question.
   * @param {string} text
   * @return {string}
   */
  function withSpoken(text) {
    const before = String(spoken.before || "").trim();
    return before && text ? before + " " + text : (before || text);
  }

  /**
   * @param {!Object} payload {phase, text, done, tentative, live, error, note, label} — the
   *     microphone.
   */
  function onMic(payload) {
    const active = payload.phase === "listening" || payload.phase === "recording";
    mic.setAttribute("aria-pressed", active ? "true" : "false");
    mic.setAttribute("data-phase", payload.phase);
    mic.setAttribute("data-live", payload.live ? "true" : "false");
    spoken.live = !!payload.live;
    if (payload.error) {
      setStatus(payload.error);
    } else if (payload.note) {
      setStatus(payload.note);
    } else {
      setStatus(payload.label || "");
    }
    if (spoken.before === null && payload.phase !== "idle") {
      spoken.before = String(input.value || "");
    }
    if (payload.tentative && !payload.done) {
      input.value = withSpoken(payload.text || "");
      input.classList.add("as-tentative");
      input.readOnly = true;
      return;
    }
    if (payload.phase !== "idle" && !payload.done) {
      return;
    }
    input.classList.remove("as-tentative");
    input.readOnly = false;
    if (spoken.before !== null) {
      input.value = withSpoken(payload.done ? (payload.text || "") : "");
    } else if (payload.done && payload.text) {
      const before = String(input.value || "").trim();
      input.value = before ? before + " " + payload.text : payload.text;
    }
    spoken.before = null;
    if (payload.done && payload.text) {
      input.focus();
    }
  }

  /** @param {!Array<string>} questions */
  function drawSuggestions(questions) {
    const box = byId("as-suggestions");
    box.textContent = "";
    (questions || []).forEach(function (question) {
      const button = el("button", "as-suggestion", question);
      button.type = "button";
      button.addEventListener("click", function () {
        input.value = question;
        submit();
      });
      box.appendChild(button);
    });
  }

  share.addEventListener("change", function () {
    send("share-setup", {on: !!share.checked});
    cards.disabled = !share.checked;
  });

  cards.addEventListener("change", function () {
    send("include-cards", {on: !!cards.checked});
  });

