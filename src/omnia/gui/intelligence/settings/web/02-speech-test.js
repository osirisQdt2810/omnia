  /**
   * AI settings page — the Speech recognition playground (after part 2 of the page IIFE).
   * One take, recorded with Anki's recorder or picked from a file, transcribed by the provider
   * and model the tab's default picker shows above it (saved or not: `shownDefault`, part 2);
   * each word tinted by how sure the model was (omniaSpeechWords, gui/shell/kit/web/speech-words.js).
   * "Compare with", the playground's only picker (the shared two-source control,
   * omniaModelSource, gui/shell/kit/web/model-source.js), runs another model, from either source, on the
   * same take and puts the two side by side, the words they heard differently marked.
   * With an Expected text typed in, each result also carries the Pronunciation check against it,
   * drawn by the reviewer's panel (omniaPronunciationPanel, gui/shell/kit/web/pronunciation-panel.js):
   * the alignment and its score, 🔊 per word, "Is it me or the model?", "Compare with"'s model
   * counted as the re-check, and the reviewer's own controls: Words or Sounds, the sounds model,
   * "Hint the expected answer", and the link to 🔑 Keys where a sounds model is downloaded.
   */

  const sttTestEl = document.getElementById("sn-stt-test");
  const sttRecordBtn = document.getElementById("sn-stt-record");
  const sttPickBtn = document.getElementById("sn-stt-pick");
  const sttPlayBtn = document.getElementById("sn-stt-play");
  const sttTakeEl = document.getElementById("sn-stt-take");
  const sttRunBtn = document.getElementById("sn-stt-run");
  const sttMsgEl = document.getElementById("sn-stt-msg");
  const sttOutEl = document.getElementById("sn-stt-out");
  const sttCompareRow = document.getElementById("sn-stt-compare-row");
  const sttCompareEngineEl = document.getElementById("sn-stt-compare-engine");
  /**
   * What "Compare with" offers, and its words (baked by Python: core/intelligence/providers/hub/views), read
   * when a picker is built: an endpoint added in 🔑 Keys replaces them (applyEndpointCatalog).
   * @return {{sources: !Object, labels: !Object}}
   */
  function sttSources() {
    return CATALOG.stt_sources || {sources: {builtin: [], remote: []}, labels: {}};
  }
  // The model to compare with (built with each result, the next size up).
  let sttComparePicker = null;
  const sttCompareBtn = document.getElementById("sn-stt-compare");
  const sttCompareMsg = document.getElementById("sn-stt-compare-msg");
  const sttColumnsEl = document.getElementById("sn-stt-columns");
  const sttExpectedEl = document.getElementById("sn-stt-expected");
  const sttCheckEl = document.getElementById("sn-stt-check");
  // The Expected text is checked again a moment after the learner stops typing.
  let sttExpectTimer = null;
  // The playground's state: recording now, a take to transcribe, the main result shown, and
  // which transcription is on its way (a new take drops both: Python discards their results).
  const sttState = {recording: false, hasTake: false, main: null, running: false,
    comparing: false, awaitingTake: false};

  /**
   * Say something in a message line.
   * @param {!Element} el The line.
   * @param {string} text What to say ("" clears it).
   * @param {boolean=} error Whether it is a failure.
   * @param {boolean=} busy Whether a spinner leads it.
   */
  function sttSay(el, text, error, busy) {
    el.className = "sn-msg" + (error ? " sn-err" : "");
    el.textContent = "";
    if (busy) {
      const spin = document.createElement("span");
      spin.className = "sn-spin";
      el.appendChild(spin);
    }
    const words = document.createElement("span");
    words.textContent = text || "";
    el.appendChild(words);
  }

  /** Enable what the playground's state allows. */
  function sttRefresh() {
    sttRecordBtn.textContent = sttState.recording
      ? t("■ Stop", "■ Dừng")
      : t("🎤 Record", "🎤 Ghi âm");
    const waiting = sttState.running || sttState.comparing;
    sttPickBtn.disabled = sttState.recording;
    sttPlayBtn.disabled = sttState.recording || !sttState.hasTake;
    sttRunBtn.disabled = sttState.recording || !sttState.hasTake || waiting;
    sttCompareBtn.disabled = sttState.recording || waiting;
    sttCompareRow.hidden = !sttState.main;
  }

  /**
   * Put a two-source picker in `host`, starting on `value`.
   * @param {!Element} host Where it goes (emptied first).
   * @param {?Object} value {provider, model}.
   * @return {{element: !Element, value: function(): !Object}}
   */
  function sttPicker(host, value) {
    const offered = sttSources();
    const picker = omniaModelSource(offered.sources, value, offered.labels);
    host.innerHTML = "";
    host.appendChild(picker.element);
    return picker;
  }

  /** "Compare with": a picker on the builtin size up from the one that heard the take. */
  function sttFillCompare() {
    const local = (CATALOG.stt && CATALOG.stt.local) || "";
    sttComparePicker = sttPicker(sttCompareEngineEl, {
      provider: local,
      model: sttState.main ? sttState.main.stronger : "",
    });
  }

  /** What the learner meant to say (the Expected text box). */
  function sttExpected() {
    return sttExpectedEl.value || "";
  }

  /**
   * Draw the Pronunciation check, or take it away.
   * @param {?Object} check `CheckReport.payload` (null: nothing to check yet).
   */
  function sttDrawCheck(check) {
    sttCheckEl.innerHTML = "";
    sttCheckEl.hidden = !check;
    if (!check) {
      return;
    }
    sttCheckEl.appendChild(omniaPronunciationPanel(check, {
      say: function (text) { send("stt_say", {text: text}, null); },
      probe: function () { send("stt_probe", {}, null); },
      // The check's own picks: the answer is the check as they hear the take now (a part
      // still on its way arrives in window.__sttCheck).
      options: function (picks) {
        send("stt_options", picks, function (res) {
          if (res && res.ok) { sttDrawCheck(res.check || null); }
        });
      },
      openKeys: function () { showSubtab("keys"); },
    }));
  }

  /** A new take: forget the results of the previous one. */
  function sttNewTake(res) {
    if (!res || !res.ok) {
      if (res && res.error) {
        sttSay(sttTakeEl, res.error, true);
      }
      sttRefresh();
      return;
    }
    sttState.hasTake = true;
    sttState.main = null;
    sttState.running = sttState.comparing = false;
    sttSay(sttTakeEl, res.label || "");
    sttSay(sttMsgEl, "");
    sttOutEl.className = "sn-stt-out";
    sttOutEl.innerHTML = "";
    sttColumnsEl.hidden = true;
    sttColumnsEl.innerHTML = "";
    sttDrawCheck(null);
    sttRefresh();
  }

  sttRecordBtn.addEventListener("click", function () {
    const action = sttState.recording ? "stop" : "start";
    // macOS's recorder hands the take over at once, so ``__sttTake`` can run before this
    // reply: only a take still on its way is "being saved".
    sttState.awaitingTake = action === "stop";
    send("stt_record", {action: action}, function (res) {
      if (res && res.error) {
        sttSay(sttTakeEl, res.error, true);
      }
      sttState.recording = !!(res && res.recording);
      if (action === "stop" && res && res.ok && sttState.awaitingTake) {
        sttSay(sttTakeEl, t("Saving the recording…", "Đang lưu bản ghi…"), false, true);
      } else if (sttState.recording) {
        sttSay(sttTakeEl, t("Recording… press Stop when you are done.",
          "Đang ghi âm… nhấn Dừng khi bạn nói xong."), false, true);
      }
      sttRefresh();
    });
  });

  sttPickBtn.addEventListener("click", function () {
    send("stt_pick", {}, sttNewTake);
  });

  sttPlayBtn.addEventListener("click", function () {
    send("stt_play", {}, null);
  });

  /**
   * Receive a recording once Anki's recorder has written it (pushed by Python).
   * @param {?Object} res {ok, label} or {error}.
   */
  window.__sttTake = function (res) {
    sttState.recording = false;
    sttState.awaitingTake = false;
    if (res && res.error) {
      sttSay(sttTakeEl, res.error, true);
      sttRefresh();
      return;
    }
    sttNewTake(res);
  };

  sttRunBtn.addEventListener("click", function () {
    // The provider and model shown above, as the other kinds' playgrounds test theirs.
    const choice = shownDefault();
    sttState.running = true;
    sttRefresh();
    sttSay(sttMsgEl, t("Transcribing…", "Đang chép lời…"), false, true);
    send("stt_transcribe", {slot: "main", provider: choice.provider, model: choice.model,
      expected: sttExpected()},
      function (res) {
        if (res && res.error) {
          sttState.running = false;
          sttSay(sttMsgEl, res.error, true);
          sttRefresh();
        } else if (res && res.downloading) {
          sttSay(sttMsgEl, t("Downloading the model — first use only…",
            "Đang tải model — chỉ lần đầu…"), false, true);
        }
      });
  });

  sttCompareBtn.addEventListener("click", function () {
    sttState.comparing = true;
    sttRefresh();
    sttSay(sttCompareMsg, t("Transcribing…", "Đang chép lời…"), false, true);
    const choice = sttComparePicker ? sttComparePicker.value() : {provider: "", model: ""};
    send("stt_transcribe", {slot: "compare", provider: choice.provider, model: choice.model,
      expected: sttExpected()},
      function (res) {
        if (res && res.error) {
          sttState.comparing = false;
          sttSay(sttCompareMsg, res.error, true);
          sttRefresh();
        }
      });
  });

  /**
   * One transcript block: its title, its words, the legend and its line of facts.
   * @param {string} title The heading ("" for none).
   * @param {!Array<!Object>} words The word rows.
   * @param {!Object} res The result (labels, legend, meta).
   * @param {boolean} legend Whether to draw the legend under it.
   * @return {!Element}
   */
  function sttBlock(title, words, res, legend) {
    const block = document.createElement("div");
    block.className = legend ? "omnia-sw-host" : "";
    if (title) {
      const head = document.createElement("div");
      head.className = "sn-stt-col-title";
      head.textContent = title;
      block.appendChild(head);
    }
    block.appendChild(omniaSpeechWords(words, res.labels || {}));
    if (legend) {
      block.appendChild(omniaSpeechLegend(res.legend, res.labels || {}));
    }
    const meta = document.createElement("div");
    meta.className = "sn-stt-meta";
    meta.textContent = res.meta || "";
    block.appendChild(meta);
    return block;
  }

  /**
   * Receive a transcription (pushed by Python, off the Qt thread).
   * @param {?Object} res {slot, words, meta, model, labels, legend[, main_words]} or
   *     {slot, error}.
   */
  window.__sttResult = function (res) {
    if (!res) {
      return;
    }
    if (res.slot === "compare") {
      sttState.comparing = false;
      sttRefresh();
      if (res.error) {
        sttSay(sttCompareMsg, res.error, true);
        return;
      }
      sttSay(sttCompareMsg, "");
      const main = sttState.main;
      sttColumnsEl.innerHTML = "";
      const left = sttBlock(main.model, res.main_words, main, false);
      const right = sttBlock(res.model, res.words, res, false);
      left.className = right.className = "sn-stt-col";
      sttColumnsEl.appendChild(left);
      sttColumnsEl.appendChild(right);
      sttColumnsEl.hidden = false;
      sttDrawCheck(res.check || null);
      return;
    }
    sttState.running = false;
    sttRefresh();
    if (res.error) {
      sttSay(sttMsgEl, res.error, true);
      return;
    }
    sttSay(sttMsgEl, "");
    sttState.main = res;
    sttOutEl.className = "sn-stt-out";
    sttOutEl.innerHTML = "";
    sttOutEl.appendChild(sttBlock("", res.words, res, true));
    sttColumnsEl.hidden = true;
    sttDrawCheck(res.check || null);
    sttFillCompare();
    sttRefresh();
  };

  /**
   * Receive the Pronunciation check again (pushed by Python: a probe or a 🔊 finished, or failed).
   * @param {?Object} check `CheckReport.payload`, or null.
   */
  window.__sttCheck = sttDrawCheck;

  sttExpectedEl.addEventListener("input", function () {
    clearTimeout(sttExpectTimer);
    sttExpectTimer = setTimeout(function () {
      // Nothing transcribed yet: the text goes with the next Transcribe.
      if (!sttState.main) {
        return;
      }
      send("stt_check", {expected: sttExpected()}, function (res) {
        if (res && res.ok) {
          sttDrawCheck(res.check || null);
        }
      });
    }, 400);
  });

  // Nothing recorded yet: only Record and Choose a file do anything.
  sttRefresh();
