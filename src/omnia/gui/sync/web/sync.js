(function () {
  "use strict";

  function send(op, data, cb) {
    pycmd("omnia:" + JSON.stringify({plugin: "sync", op: op, data: data}), cb);
  }

  const peer = document.getElementById("sync-peer");
  const check = document.getElementById("sync-check");
  const sharing = document.getElementById("sync-sharing");

  if (sharing) {
    sharing.addEventListener("change", function () {
      // Disabled while Python answers: the switch controls a SOCKET, and a second click
      // mid-bind would ask for the opposite of something not finished yet.
      sharing.disabled = true;
      send("sharing", {on: sharing.checked});
    });
  }

  const peerCode = document.getElementById("sync-peer-code");

  if (check) {
    check.addEventListener("click", function () {
      const id = (peer && peer.value) || "";
      const code = (peerCode && peerCode.value) || "";
      // Both halves are required, and the empty one gets the focus rather than a message: the
      // user knows what is missing the moment the cursor lands in it.
      if (!id.trim()) { if (peer) peer.focus(); return; }
      if (!code.trim()) { if (peerCode) peerCode.focus(); return; }
      check.disabled = true;
      check.textContent = t("Checking…", "Đang kiểm tra…");
      send("connect", {id: id, code: code});
    });
  }

  // One handler for every Copy button; each names what it copies with data-copy. The dialog is
  // a webview inside Anki, where the clipboard API is unreliable, so Python owns the clipboard
  // and the button behaves the same on every platform.
  Array.prototype.forEach.call(
    document.querySelectorAll("[data-copy]"),
    function (button) {
      button.addEventListener("click", function () {
        const source = document.getElementById(button.getAttribute("data-copy"));
        if (!source) { return; }
        send("copy", {text: source.textContent || ""});
        button.textContent = t("Copied", "Đã sao chép");
        setTimeout(function () { button.textContent = t("Copy", "Sao chép"); }, 1200);
      });
    }
  );

  // The number this computer offers on (sync-port): Python checks it, keeps it, redraws.
  const portBox = document.getElementById("sync-port");
  const portUse = document.getElementById("sync-port-use");
  function usePort() {
    if (portUse.disabled) { return; }
    portUse.disabled = true;
    send("port", {port: portBox.value});
  }
  if (portBox && portUse) {
    portUse.addEventListener("click", usePort);
    portBox.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter") { usePort(); }
    });
  }

  const regen = document.getElementById("sync-regen");
  if (regen) {
    regen.addEventListener("click", function () {
      regen.disabled = true;
      send("regenerate", {});
    });
  }

  // The mesh-network row: each button names its op with data-mesh. Disabled once pressed —
  // Python answers by pushing the row back (omniaSyncMesh), and a second press of Install would
  // start a second download of the same installer.
  function bindMesh(root) {
    Array.prototype.forEach.call(root.querySelectorAll("[data-mesh]"), function (button) {
      button.addEventListener("click", function () {
        const op = button.getAttribute("data-mesh");
        button.disabled = true;
        if (op === "check") { button.textContent = t("Checking…", "Đang kiểm tra…"); }
        send("mesh-" + op, {});
      });
    });
  }
  bindMesh(document);

  // The row, replaced in place: a whole redraw would reload the page and empty the other
  // computer's boxes of anything typed but not checked yet.
  window.omniaSyncMesh = function (markup) {
    const row = document.getElementById("sync-mesh");
    if (!row) { return; }
    row.outerHTML = markup;
    const fresh = document.getElementById("sync-mesh");
    if (fresh) { bindMesh(fresh); }
  };

  [peer, peerCode].forEach(function (box) {
    if (!box) { return; }
    box.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter" && check) { check.click(); }
    });
  });
})();
