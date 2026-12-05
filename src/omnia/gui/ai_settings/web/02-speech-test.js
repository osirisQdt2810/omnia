  /**
   * AI settings page — the Speech recognition playground (after part 2 of the page IIFE).
   * One take, recorded with Anki's recorder or picked from a file, transcribed by the engine
   * and model the picker above shows; each word tinted by how sure the model was
   * (omniaSpeechWords, gui/web/speech-words.js). "Compare with…" runs a local model size on the
   * same take and puts the two side by side, the words they heard differently marked.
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
  const sttCompareSel = document.getElementById("sn-stt-compare-model");
  const sttCompareBtn = document.getElementById("sn-stt-compare");
  const sttCompareMsg = document.getElementById("sn-stt-compare-msg");
  const sttColumnsEl = document.getElementById("sn-stt-columns");
  // The playground's state: recording now, a take to transcribe, the main result shown, and
  // which transcription is on its way (a new take drops both: Python discards their results).
  const sttState = {recording: false, hasTake: false, main: null, running: false,
    comparing: false};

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

  /** Fill "Compare with" with the local sizes, the next one up from the take's model. */
  function sttFillCompare() {
    const sizes = ((CATALOG.stt && CATALOG.stt.local_models) || []).slice();
    const pick = sttState.main ? sttState.main.stronger : "";
    sttCompareSel.innerHTML = "";
    sizes.forEach(function (size) {
      sttCompareSel.appendChild(opt(size, size, size === pick));
    });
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
    sttRefresh();
  }

  sttRecordBtn.addEventListener("click", function () {
    const action = sttState.recording ? "stop" : "start";
    send("stt_record", {action: action}, function (res) {
      if (res && res.error) {
        sttSay(sttTakeEl, res.error, true);
      }
      sttState.recording = !!(res && res.recording);
      if (action === "stop" && res && res.ok) {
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
    if (res && res.error) {
      sttSay(sttTakeEl, res.error, true);
      sttRefresh();
      return;
    }
    sttNewTake(res);
  };

  sttRunBtn.addEventListener("click", function () {
    // What the picker shows (a pick may not be saved yet), as Run test reads it.
    const sels = acctDefaultEl.querySelectorAll(".sn-acct-default-sel");
    const provider = sels[0] ? sels[0].value : "";
    const model = sels[1] ? sels[1].value : "";
    sttState.running = true;
    sttRefresh();
    sttSay(sttMsgEl, t("Transcribing…", "Đang chép lời…"), false, true);
    send("stt_transcribe", {slot: "main", provider: provider, model: model}, function (res) {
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
    send("stt_transcribe", {slot: "compare", model: sttCompareSel.value}, function (res) {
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
    sttFillCompare();
    sttRefresh();
  };

  // Nothing recorded yet: only Record and Choose a file do anything.
  sttRefresh();
