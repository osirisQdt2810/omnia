/**
 * @fileoverview The Clippers page: the connection service, a card per clipper, and what happens
 * to the notes the clippers add.
 *
 * Drawn from one payload (`window.__CLIPPERS`, gui/shell/clippers/payload.py), baked in at
 * first paint and pushed again (`window.clippers.update`) when the pane is shown after another
 * pane changed something it shows (a feature switched on, a lookup profile saved). Installing a
 * clipper streams its progress through `window.clippers.install*` (installs.py).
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
   * One thing a clipper can do: its name, whether it is ready and, when not, the way to fix it.
   * @param {string} name
   * @param {boolean} ready
   * @param {string} words What its state says.
   * @param {?HTMLElement=} link Where to go to make it ready.
   * @return {!HTMLElement}
   */
  function feature(name, ready, words, link) {
    const item = el("li", "cl-feature");
    const head = el("div", "cl-feature-head");
    head.appendChild(el("span", "cl-feature-name", name));
    const state = el("span", "cl-state", words);
    state.setAttribute("data-tone", ready ? "ok" : "");
    head.appendChild(state);
    if (link && !ready) head.appendChild(link);
    item.appendChild(head);
    return item;
  }

  /**
   * The list of what one clipper can use, from the payload's features.
   * @param {!Object} clipper
   * @return {!HTMLElement}
   */
  function featureList(clipper) {
    const on = payload.features || {};
    const running = (payload.service || {}).state === "running";
    const ready = t("Ready", "Sẵn sàng");
    const smartNotes = t("Open Smart Notes", "Mở Smart Notes");
    const features = el("ul", "cl-features");
    features.appendChild(feature(
      t("🔍 Look words up", "🔍 Tra từ"), running,
      running ? ready : t("Needs the connection service", "Cần dịch vụ kết nối")));

    const notes = feature(
      t("(+) New notes filled by Smart Notes", "(+) Note mới được Smart Notes điền"),
      !!on.smart_notes,
      on.smart_notes ? t("Smart Notes is on", "Smart Notes đang bật")
        : t("Smart Notes is off", "Smart Notes đang tắt"),
      paneLink(smartNotes, "smart_notes"));
    const toggle = el("label", "cl-check");
    const box = document.createElement("input");
    box.type = "checkbox";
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
    notes.appendChild(toggle);
    features.appendChild(notes);

    const regenerate = !!on.smart_notes && !!on.regenerate;
    features.appendChild(feature(
      t("Regenerate fields from the lookup panel", "Tạo lại field từ khung tra cứu"),
      regenerate,
      regenerate ? ready
        : !on.smart_notes ? t("Needs Smart Notes", "Cần Smart Notes")
          : t("Off: switch on Regenerate from clippers in Smart Notes' options",
            "Đang tắt: bật Tạo lại từ clipper trong tùy chọn của Smart Notes"),
      paneLink(smartNotes, "smart_notes")));

    features.appendChild(feature(
      t("🪄 Fix a phrase", "🪄 Sửa một câu"), !!on.phrase_check,
      on.phrase_check ? ready : t("Phrase Check is off", "Phrase Check đang tắt"),
      paneLink(t("Open Phrase Check", "Mở Phrase Check"), "phrase_check")));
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
   * One clipper's card.
   * @param {!Object} clipper
   * @return {!HTMLElement}
   */
  function card(clipper) {
    const section = el("section", "cl-card");
    section.setAttribute("data-key", clipper.key);
    const head = el("div", "cl-head");
    const titles = el("div", "cl-head-text");
    titles.appendChild(el("h2", "", clipper.name));
    if (clipper.about) titles.appendChild(el("p", "cl-note", clipper.about));
    head.appendChild(titles);
    const line = el("p", "cl-msg");
    line.id = "cl-install-msg-" + clipper.key;
    line.setAttribute("role", "status");
    if (clipper.kind) head.appendChild(installActions(clipper, line));
    section.appendChild(head);
    section.appendChild(line);

    const lookup = el("div", "cl-sub");
    lookup.appendChild(el("h3", "", t("Looking words up", "Tra cứu")));
    const row = el("div", "cl-row");
    row.appendChild(el("span", "cl-lookup cl-note", clipper.lookup));
    const settings = el("button", "cl-btn cl-btn-quiet",
      t("Lookup settings…", "Thiết lập tra cứu…"));
    settings.type = "button";
    settings.addEventListener("click", function () {
      send("configure_lookup", {key: clipper.key});
    });
    row.appendChild(settings);
    lookup.appendChild(row);
    section.appendChild(lookup);

    const can = el("div", "cl-sub");
    can.appendChild(el("h3", "", t("What it can do", "Nó làm được gì")));
    can.appendChild(featureList(clipper));
    can.appendChild(el("p", "cl-note", t(
      "Notes it has added so far: {count}", "Số note nó đã thêm: {count}",
      {count: clipper.count || 0})));
    section.appendChild(can);
    return section;
  }

  function drawClippers() {
    list.textContent = "";
    (payload.clippers || []).forEach(function (clipper) {
      list.appendChild(card(clipper));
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

  /** Ask which clippers are installed; a button still unanswered after 10 s is resolved. */
  function refreshInstallStatus() {
    if (statusAsked || !document.querySelector("[data-install-key]")) return;
    statusAsked = true;
    send("refresh_install_status", {});
    setTimeout(function () {
      document.querySelectorAll("[data-install-key]").forEach(function (btn) {
        if (!(btn.getAttribute("data-install-key") in installStates)) {
          applyInstallState(btn, {installed: false, upgrade: false});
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
