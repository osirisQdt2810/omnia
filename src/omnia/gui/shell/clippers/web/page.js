/**
 * @fileoverview The Clippers page: the connection service, a panel per clipper with its five
 * feature switches, and what happens to the notes the clippers add.
 *
 * Drawn from one payload (`window.__CLIPPERS`, gui/shell/clippers/payload.py), baked in at
 * first paint and pushed again (`window.clippers.update`) when the pane is shown after another
 * pane changed something it shows (a feature switched on, a lookup profile saved). A switch or
 * a save box is answered with the payload as stored, and the panels are drawn again from it:
 * one switch may move another (Regenerate goes off with Look words up or New notes). Installing
 * a clipper streams its progress through `window.clippers.install*` (installs.py).
 */
(function () {
  "use strict";

  /**
   * Send one of this page's ops to Python.
   * @param {string} op
   * @param {!Object} data
   * @param {?function(*)=} cb
   */
  function send(op, data, cb) {
    omniaSend("clippers", op, data || {}, cb);
  }

  /**
   * A new element with a class and text.
   * @param {string} tag
   * @param {string=} cls
   * @param {string=} text
   * @return {!HTMLElement}
   */
  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    return node;
  }

  let payload = window.__CLIPPERS || {};
  // Each clipper's install state as last told ({installed, upgrade}), kept so a redraw of the
  // cards does not put their buttons back on "Checking…".
  const installStates = {};
  let statusAsked = false;

  // --- the connection service ----------------------------------------------------------

  const portBox = document.getElementById("cl-port");
  const portApply = document.getElementById("cl-port-apply");
  const portMsg = document.getElementById("cl-port-msg");
  const serviceState = document.getElementById("cl-service-state");

  /**
   * Say what the service is doing, and put its port in the box.
   * @param {!Object} service {port, state}
   */
  function drawService(service) {
    const port = service.port;
    if (service.state === "running") {
      serviceState.setAttribute("data-tone", "ok");
      serviceState.textContent = t("Running on port {port}", "Đang chạy ở cổng {port}",
        {port: port});
    } else if (service.state === "taken") {
      serviceState.setAttribute("data-tone", "warn");
      serviceState.textContent = t(
        "Port {port} is in use by another program: pick another port and press Apply.",
        "Cổng {port} đang bị một chương trình khác dùng: hãy chọn cổng khác rồi bấm Áp dụng.",
        {port: port});
    } else {
      serviceState.setAttribute("data-tone", "");
      serviceState.textContent = t("Not running", "Đang không chạy");
    }
    portBox.value = String(port);
  }

  function applyPort() {
    if (portApply.disabled) return;
    portApply.disabled = true;
    portMsg.textContent = "";
    send("apply_port", {port: portBox.value}, function (res) {
      portApply.disabled = false;
      if (!res) return;
      if (res.service) {
        payload.service = res.service;
        drawService(res.service);
        drawClippers();
      }
      portMsg.setAttribute("data-tone", res.saved ? "" : "warn");
      portMsg.textContent = res.saved ? t("Saved", "Đã lưu") : (res.error || "");
    });
  }
  portApply.addEventListener("click", applyPort);
  portBox.addEventListener("keydown", function (ev) {
    if (ev.key === "Enter") applyPort();
  });

  // --- the clippers --------------------------------------------------------------------

  const list = document.getElementById("cl-clippers");

  /**
   * A button that opens another pane of the settings window (a feature's).
   * @param {string} label
   * @param {string} pane The pane's id (a component id).
   * @return {!HTMLElement}
   */
  function paneLink(label, pane) {
    const link = el("button", "cl-link", label);
    link.type = "button";
    link.addEventListener("click", function () {
      send("open_feature", {id: pane});
    });
    return link;
  }

  /**
   * A line saying a feature this switch needs is off, with the way to its pane.
   * @param {string} words
   * @param {!HTMLElement} link
   * @return {!HTMLElement}
   */
  function needs(words, link) {
    const row = el("div", "cl-row");
    const state = el("span", "cl-state", words);
    state.setAttribute("data-tone", "warn");
    row.appendChild(state);
    row.appendChild(link);
    return row;
  }

  /**
   * Draw the page again from what Python answered a change with; a change it did not answer
   * is put back.
   * @param {?Object} res {saved, payload}
   * @param {function()} undo Puts the control back as it was.
   */
  function redrawFrom(res, undo) {
    if (res && res.payload) {
      payload = res.payload;
      drawClippers();
      return;
    }
    undo();
  }

  /**
   * One of a clipper's five switches: its name, what it shows or hides, and what it needs
   * under it while it is on.
   * @param {!Object} clipper
   * @param {{name: string, title: string, line: string, needs: string}} spec
   * @param {?HTMLElement} sub What sits under it while it is on (null: nothing).
   * @return {!HTMLElement}
   */
  function featureRow(clipper, spec, sub) {
    const switches = clipper.switches || {};
    const on = switches[spec.name] !== false;
    const item = el("li", "cl-feature");
    item.setAttribute("data-feature", spec.name);
    item.setAttribute("data-off", String(!on));
    const head = el("div", "cl-feature-head");
    const wrap = el("label", "cl-switch");
    const box = document.createElement("input");
    box.type = "checkbox";
    box.setAttribute("role", "switch");
    box.setAttribute("aria-label", spec.title);
    box.checked = on;
    box.disabled = !!spec.needs;
    wrap.appendChild(box);
    wrap.appendChild(el("span", "cl-slider"));
    head.appendChild(wrap);
    const text = el("div", "cl-feature-text");
    text.appendChild(el("span", "cl-feature-name", spec.title));
    text.appendChild(el("span", "cl-note", spec.line));
    head.appendChild(text);
    if (spec.needs) {
      // Why it cannot be switched, where the pointer is when it tries.
      head.setAttribute("title", spec.needs);
    }
    item.appendChild(head);
    box.addEventListener("change", function () {
      const asked = box.checked;
      box.disabled = true;
      send("set_switch", {key: clipper.key, name: spec.name, on: asked}, function (res) {
        redrawFrom(res, function () {
          box.disabled = false;
          box.checked = !asked;
        });
      });
    });
    if (on && sub) {
      item.appendChild(sub);
    }
    return item;
  }

  /**
   * Under Look words up: what this clipper's lookup searches, and its settings.
   * @param {!Object} clipper
   * @return {!HTMLElement}
   */
  function lookupSub(clipper) {
    const sub = el("div", "cl-sub");
    const row = el("div", "cl-row");
    row.appendChild(el("span", "cl-lookup cl-note", clipper.lookup));
    const settings = el("button", "cl-btn cl-btn-quiet",
      t("Lookup settings…", "Thiết lập tra cứu…"));
    settings.type = "button";
    settings.addEventListener("click", function () {
      send("configure_lookup", {key: clipper.key});
    });
    row.appendChild(settings);
    sub.appendChild(row);
    return sub;
  }

  /**
   * Under New notes: whether Smart Notes runs, and whether it fills this clipper's notes.
   * @param {!Object} clipper
   * @return {!HTMLElement}
   */
  function notesSub(clipper) {
    const running = payload.running || {};
    const sub = el("div", "cl-sub");
    if (!running.smart_notes) {
      sub.appendChild(needs(t("Smart Notes is off", "Smart Notes đang tắt"),
        paneLink(t("Open Smart Notes", "Mở Smart Notes"), "smart_notes")));
    }
    const toggle = el("label", "cl-check");
    const box = document.createElement("input");
    box.type = "checkbox";
    box.className = "cl-autogen";
    box.checked = !!clipper.autogen;
    box.addEventListener("change", function () {
      box.disabled = true;
      send("set_autogen", {key: clipper.key, on: box.checked}, function (res) {
        box.disabled = false;
        if (!res || !res.saved) box.checked = !box.checked;
        else clipper.autogen = box.checked;
      });
    });
    toggle.appendChild(box);
    toggle.appendChild(el("span", "cl-note", clipper.autogen_label));
    sub.appendChild(toggle);
    return sub;
  }

  /**
   * Under Regenerate: Smart Notes, which does the regenerating, when it would refuse.
   * @return {?HTMLElement}
   */
  function regenerateSub() {
    const running = payload.running || {};
    const link = paneLink(t("Open Smart Notes", "Mở Smart Notes"), "smart_notes");
    if (!running.smart_notes) {
      const sub = el("div", "cl-sub");
      sub.appendChild(needs(t("Smart Notes is off", "Smart Notes đang tắt"), link));
      return sub;
    }
    if (!running.smart_notes_regenerate) {
      const sub = el("div", "cl-sub");
      sub.appendChild(needs(
        t("Off in Smart Notes' options: Regenerate from clippers",
          "Đang tắt trong tùy chọn của Smart Notes: Tạo lại từ clipper"), link));
      return sub;
    }
    return null;
  }

  /**
   * The box of the note type a fixed phrase is saved as, picked or typed.
   * @param {!Object} clipper
   * @param {string} field "note_type".
   * @param {string} label
   * @param {string} options The id of the list it offers.
   * @return {!HTMLElement}
   */
  function saveField(clipper, field, label, options) {
    const row = el("div", "cl-field");
    const input = document.createElement("input");
    input.className = "cl-input cl-name";
    input.id = "cl-save-" + field + "-" + clipper.key;
    input.setAttribute("list", options);
    input.setAttribute("data-save", field);
    input.value = (clipper.save || {})[field] || "";
    const name = el("label", "cl-label", label);
    name.setAttribute("for", input.id);
    row.appendChild(name);
    row.appendChild(input);
    input.addEventListener("change", function () {
      const before = (clipper.save || {})[field] || "";
      send("set_save", {key: clipper.key, field: field, value: input.value}, function (res) {
        redrawFrom(res, function () { input.value = before; });
      });
    });
    return row;
  }

  /**
   * Where a fixed phrase is saved: a deck picked from the collection's, never typed; Add deck…
   * makes a new one (gui/shell/kit/web/deck-picker.js).
   * @param {!Object} clipper
   * @return {!HTMLElement}
   */
  function deckField(clipper) {
    const row = el("div", "cl-field");
    const before = (clipper.save || {}).deck || "";
    row.appendChild(el("span", "cl-label", t("Deck", "Deck")));
    const picker = omniaDeckPicker({
      value: before,
      decks: payload.decks || [],
      label: t("Deck", "Deck"),
      onChange: function (value) {
        send("set_save", {key: clipper.key, field: "deck", value: value}, function (res) {
          redrawFrom(res, drawClippers);
        });
      },
      onCreate: function (name, done) {
        send("create_deck", {name: name}, function (res) {
          done(res && res.error ? res.error : "", res && res.name);
        });
      },
    });
    row.appendChild(picker.element);
    return row;
  }

  /**
   * Under Fix a phrase: whether Phrase Check runs, and where this clipper saves a fixed phrase.
   * @param {!Object} clipper
   * @return {!HTMLElement}
   */
  function fixSub(clipper) {
    const running = payload.running || {};
    const sub = el("div", "cl-sub");
    if (!running.phrase_check) {
      sub.appendChild(needs(t("Phrase Check is off", "Phrase Check đang tắt"),
        paneLink(t("Open Phrase Check", "Mở Phrase Check"), "phrase_check")));
    }
    sub.appendChild(el("span", "cl-note", t(
      "A phrase you save from this clipper goes to:", "Câu bạn lưu từ clipper này vào:")));
    sub.appendChild(deckField(clipper));
    sub.appendChild(saveField(clipper, "note_type", t("Note type", "Note type"),
      "cl-note-types"));
    return sub;
  }

  /**
   * Under Translate a selection: Translate, which does the translating, when it is off.
   * @return {?HTMLElement}
   */
  function translateSub() {
    if ((payload.running || {}).translate) return null;
    const sub = el("div", "cl-sub");
    sub.appendChild(needs(t("Translate is off", "Translate đang tắt"),
      paneLink(t("Open Translate", "Mở Translate"), "translate")));
    return sub;
  }

  /**
   * The five switches of one clipper, in order; Regenerate only with both of its needs on.
   * @param {!Object} clipper
   * @return {!HTMLElement}
   */
  function featureList(clipper) {
    const switches = clipper.switches || {};
    const blocked = switches.lookup === false || switches.add_note === false;
    const features = el("ul", "cl-switches");
    features.appendChild(featureRow(clipper, {
      name: "lookup",
      title: t("🔍 Look words up", "🔍 Tra từ"),
      line: t("Shows or hides the magnifier button, which looks a word up in Anki.",
        "Hiện hoặc ẩn nút kính lúp, để tra một từ trong Anki."),
      needs: "",
    }, lookupSub(clipper)));
    features.appendChild(featureRow(clipper, {
      name: "add_note",
      title: t("(+) New notes with Smart Notes", "(+) Note mới với Smart Notes"),
      line: t("Shows or hides the + button, which adds the word as a new note.",
        "Hiện hoặc ẩn nút +, để thêm từ thành một note mới."),
      needs: "",
    }, notesSub(clipper)));
    features.appendChild(featureRow(clipper, {
      name: "regenerate",
      title: t("↻ Regenerate from the lookup panel", "↻ Tạo lại từ khung tra cứu"),
      line: t("Shows or hides the regenerate buttons in the lookup panel.",
        "Hiện hoặc ẩn các nút tạo lại trong khung tra cứu."),
      needs: blocked ? t(
        "Needs Look words up and New notes with Smart Notes both on.",
        "Cần bật cả Tra từ và Note mới với Smart Notes.") : "",
    }, regenerateSub()));
    features.appendChild(featureRow(clipper, {
      name: "fix_phrase",
      title: t("🪄 Fix a phrase", "🪄 Sửa một câu"),
      line: t("Shows or hides the wand button, which checks a phrase and fixes it.",
        "Hiện hoặc ẩn nút đũa phép, để kiểm tra và sửa một câu."),
      needs: "",
    }, fixSub(clipper)));
    features.appendChild(featureRow(clipper, {
      name: "translate",
      title: t("🌐 Translate a selection", "🌐 Dịch phần đã chọn"),  // i18n: keep (the verb)
      line: t("Shows or hides the translate button. The language is set in the clipper itself.",
        "Hiện hoặc ẩn nút dịch. Ngôn ngữ được đặt trong chính clipper."),
      needs: "",
    }, translateSub()));
    return features;
  }

  /**
   * The Install (desktop) / Set up… (web) button, its Open / Reload partner and their line.
   * @param {!Object} clipper
   * @param {!HTMLElement} line Where progress and outcomes are said.
   * @return {!HTMLElement}
   */
  function installActions(clipper, line) {
    const web = clipper.kind === "web";  // i18n: keep (an install kind)
    const actions = el("div", "cl-actions");
    const install = el("button", "cl-btn cl-btn-quiet", t("Checking…", "Đang kiểm tra…"));
    install.type = "button";
    install.id = "cl-install-" + clipper.key;
    install.setAttribute("data-install-key", clipper.key);
    install.setAttribute("data-install-kind", clipper.kind);
    install.disabled = true;
    install.addEventListener("click", function () {
      install.disabled = true;
      line.textContent = t("Starting…", "Đang bắt đầu…");
      send("install_integration", {key: clipper.key}, function (res) {
        if (!res || res.started === false) {
          install.disabled = false;
          line.textContent = (res && res.error) || t("Could not start.", "Không bắt đầu được.");
        }
      });
    });
    const launch = el("button", "cl-btn cl-btn-quiet",
      web ? t("Reload", "Nạp lại") : t("Open", "Mở"));
    launch.type = "button";
    launch.id = "cl-launch-" + clipper.key;
    launch.disabled = true;
    launch.addEventListener("click", function () {
      launch.disabled = true;
      line.textContent = web ? t("Reloading…", "Đang nạp lại…") : t("Opening…", "Đang mở…");
      send("launch_integration", {key: clipper.key}, function (res) {
        if (!res || res.started === false) {
          launch.disabled = false;
          line.textContent = (res && res.error) || t("Could not start.", "Không bắt đầu được.");
        }
      });
    });
    actions.appendChild(install);
    actions.appendChild(launch);
    if (clipper.key in installStates) applyInstallState(install, installStates[clipper.key]);
    return actions;
  }

  /**
   * One clipper's panel: its header, then its five switches.
   * @param {!Object} clipper
   * @return {!HTMLElement}
   */
  function panel(clipper) {
    const section = el("section", "cl-card cl-panel");
    section.setAttribute("data-key", clipper.key);
    const head = el("div", "cl-head");
    const titles = el("div", "cl-head-text");
    titles.appendChild(el("h2", "", clipper.name));
    if (clipper.about) titles.appendChild(el("p", "cl-note", clipper.about));
    titles.appendChild(el("p", "cl-count", t(
      "Notes it has added so far: {count}", "Số note nó đã thêm: {count}",
      {count: clipper.count || 0})));
    head.appendChild(titles);
    const line = el("p", "cl-msg");
    line.id = "cl-install-msg-" + clipper.key;
    line.setAttribute("role", "status");
    if (clipper.kind) head.appendChild(installActions(clipper, line));
    section.appendChild(head);
    section.appendChild(line);
    section.appendChild(featureList(clipper));
    return section;
  }

  /**
   * Offer the collection's names in a list a save box reads.
   * @param {string} id
   * @param {?Array<string>} names
   */
  function fillOptions(id, names) {
    const options = document.getElementById(id);
    if (!options) return;
    options.textContent = "";
    (names || []).forEach(function (name) {
      const option = document.createElement("option");
      option.value = name;
      options.appendChild(option);
    });
  }

  function drawClippers() {
    list.textContent = "";
    fillOptions("cl-note-types", payload.note_types);
    (payload.clippers || []).forEach(function (clipper) {
      list.appendChild(panel(clipper));
    });
  }

  // --- installing ----------------------------------------------------------------------

  /**
   * Set an install button from its {installed, upgrade} state: not installed → "Install app" /
   * "Set up…"; new commits upstream → "Update"; at the latest → "Up to date" (disabled).
   * @param {!HTMLElement} btn
   * @param {?Object} st
   */
  function applyInstallState(btn, st) {
    const web = btn.getAttribute("data-install-kind") === "web";  // i18n: keep (an install kind)
    // The launch button tracks the same state: nothing to open until something is installed.
    const launch = document.getElementById("cl-launch-" + btn.getAttribute("data-install-key"));
    if (launch) launch.disabled = !(st && st.installed);
    if (!st || !st.installed) {
      btn.textContent = web ? t("Set up…", "Thiết lập…") : t("Install app", "Cài ứng dụng");
      btn.disabled = false;
    } else if (st.upgrade) {
      btn.textContent = t("Upgrade", "Nâng cấp");
      btn.disabled = false;
    } else {
      btn.textContent = t("Up to date", "Đã mới nhất");
      btn.disabled = true;
    }
  }

  /**
   * Ask which clippers are installed; a button still unanswered after 10 s is resolved to
   * "not installed" (enabled), and kept so, so a later redraw does not put it back on a disabled
   * "Checking…". An answer that comes after all still names them.
   */
  function refreshInstallStatus() {
    if (statusAsked || !document.querySelector("[data-install-key]")) return;
    statusAsked = true;
    send("refresh_install_status", {});
    setTimeout(function () {
      document.querySelectorAll("[data-install-key]").forEach(function (btn) {
        const key = btn.getAttribute("data-install-key");
        if (!(key in installStates)) {
          installStates[key] = {installed: false, upgrade: false};
          applyInstallState(btn, installStates[key]);
        }
      });
    }, 10000);
  }

  window.clippers = {
    /** @param {!Object} fresh The payload as it stands now. */
    update: function (fresh) {
      payload = fresh || {};
      drawService(payload.service || {});
      discard.checked = !!payload.discard;
      drawClippers();
    },
    /** @param {string} key @param {string} message */
    installProgress: function (key, message) {
      const line = document.getElementById("cl-install-msg-" + key);
      if (line) line.textContent = message;
    },
    /** @param {!Object} states {key: {installed, upgrade}} */
    installStatus: function (states) {
      states = states || {};
      document.querySelectorAll("[data-install-key]").forEach(function (btn) {
        const key = btn.getAttribute("data-install-key");
        installStates[key] = states[key] || {installed: false, upgrade: false};
        applyInstallState(btn, installStates[key]);
      });
    },
    /** @param {string} key @param {!Object} result {ok, action, error?, message?} */
    installDone: function (key, result) {
      const btn = document.getElementById("cl-install-" + key);
      const line = document.getElementById("cl-install-msg-" + key);
      const launch = document.getElementById("cl-launch-" + key);
      // Which job finished is TOLD, never inferred: opening an app proves nothing about whether
      // the clone is current, so only an install may relabel the button to "Up to date".
      const wasLaunch = result && result.action === "launch";
      if (result && result.ok) {
        if (wasLaunch) {
          if (launch) launch.disabled = false;
          if (line) line.textContent = result.message || t("Done ✓", "Xong ✓");
        } else {
          installStates[key] = {installed: true, upgrade: false};
          if (btn) applyInstallState(btn, installStates[key]);
          if (line) line.textContent = t("Done ✓", "Xong ✓");
        }
        return;
      }
      if (wasLaunch) {
        if (launch) launch.disabled = false;
      } else if (btn) {
        btn.disabled = false;  // let them retry (the label stays the actionable one)
      }
      if (line) {
        line.textContent = t("Failed: {error}", "Không thành công: {error}", {
          error: (result && result.error) || t("unknown error", "lỗi không rõ"),
        });
      }
    },
  };

  // --- the notes the clippers add ------------------------------------------------------

  const discard = document.getElementById("cl-discard");
  discard.addEventListener("change", function () {
    discard.disabled = true;
    send("set_discard", {on: discard.checked}, function (res) {
      discard.disabled = false;
      if (!res || !res.saved) discard.checked = !discard.checked;
    });
  });

  window.clippers.update(payload);
  refreshInstallStatus();
})();
