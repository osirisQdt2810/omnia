/**
 * @fileoverview Smart Notes config page — GENERATION-ORDER PREVIEW (loaded between 06-graph and
 * 07-init; a fragment of the shared page IIFE, so it uses graphData / baseSel / esc directly).
 *
 * The "▶ Preview gen order" button animates the ORDER fields are generated in, from a seed the
 * user picks: the base Word is always "given"; Context (and any other input) are optional
 * checkboxes. It replays the engine's dependency route (mirrors engine/ordering.order_rules +
 * the NoteRun block gate): HARD edges ORDER — a field waits for its hard prerequisites — and
 * those of them the field's tool actually READS also BLOCK it while they are empty. The two
 * are not the same set: an edge onto a field nothing in the chain opens orders without
 * blocking, and Python decides which is which (each edge carries a `blocks` flag). SOFT edges
 * order best-effort (the prerequisite generates first so the dependent is richer). A row with an
 * "Only notes with" field the seed leaves out is passed over, as the run passes over a row the
 * note is not meant for.
 *
 * It mirrors the order, NOT the timing. Generation runs a whole dependency LEVEL at a time (see
 * engine/ordering.order_rule_levels), so independent fields really finish together, while this
 * reveals them one after another for legibility. Purely a visual simulation over graphData — it
 * generates nothing.
 */

const gpBtn = document.getElementById("sn-genpreview-btn");
const gpPanel = document.getElementById("sn-genpreview-panel");
const gpSeedList = document.getElementById("sn-gp-seed-list");
const gpPlay = document.getElementById("sn-gp-play");
const gpReplay = document.getElementById("sn-gp-replay");
const gpStatus = document.getElementById("sn-gp-status");
const gpClose = document.getElementById("sn-gp-close");
const gpSpeed = document.getElementById("sn-gp-speed");

// Per-field reveal delay (ms). The Speed slider (1 = slow … 10 = fast) maps to it LIVE, so a
// change mid-animation affects the remaining steps.
let gpStepMs = 720;

/** Map the 1..10 speed slider to a step delay in ms (1 → 1400ms slow, 10 → 120ms fast). */
function gpSpeedToMs(value) {
  return Math.round(1400 - (Number(value) - 1) * (1280 / 9));
}
if (gpSpeed) {
  gpStepMs = gpSpeedToMs(gpSpeed.value);
  gpSpeed.addEventListener("input", function () {
    gpStepMs = gpSpeedToMs(gpSpeed.value);
  });
}
let gpTimer = null; // active step timer, so exit/replay can cancel a running animation

/** The node <g> element in the graph SVG for a field name (case-insensitive scan). */
function gpNodeEl(name) {
  const lc = (name || "").toLowerCase();
  let found = null;
  document.querySelectorAll("#sn-graph-svg [data-node]").forEach(function (g) {
    if ((g.getAttribute("data-node") || "").toLowerCase() === lc) {
      found = g;
    }
  });
  return found;
}

/** A field's prerequisite names of one kind ("hard"/"soft"), read from graphData edges. */
function gpPrereqs(name, kind) {
  const lc = (name || "").toLowerCase();
  const out = [];
  (graphData.edges || []).forEach(function (e) {
    if ((e.dst || "").toLowerCase() === lc && e.kind === kind) {
      out.push(e.src);
    }
  });
  return out;
}

/**
 * The prerequisites that would actually HOLD BACK `name` — the run's own set.
 *
 * Not every hard edge: one onto a field the chain never reads orders without blocking. This
 * animation used to filter on `kind === "hard"` and so marked a node blocked that generates
 * perfectly well, which is the same wrong message the run itself stopped giving.
 * @param {string} name The field.
 * @return {!Array<string>} Prerequisite field names.
 */
function gpBlockers(name) {
  const lc = (name || "").toLowerCase();
  const out = [];
  (graphData.edges || []).forEach(function (e) {
    if ((e.dst || "").toLowerCase() === lc && e.blocks) {
      out.push(e.src);
    }
  });
  return out;
}

/**
 * The topological generation order (excluding the base), mirroring engine order_rules: HARD edges
 * are strict constraints; SOFT edges are added only when they don't close a cycle (best-effort);
 * stable Kahn's breaks ties by input order.
 * @return {!Array<!Object>} The ordered non-base node payloads.
 */
function gpComputeOrder() {
  // Only ENABLED (Generate-on) non-base fields are generated — mirrors config.generatable_fields.
  // Generate-off fields are excluded from the order entirely (shown as "won't generate").
  const nodes = (graphData.nodes || []).filter(function (n) {
    return !n.is_base && n.enabled;
  });
  const idx = {};
  nodes.forEach(function (n, i) {
    idx[n.name.toLowerCase()] = i;
  });
  const n = nodes.length;
  const hardAdj = [];
  for (let i = 0; i < n; i++) {
    hardAdj.push({});
  }
  const softEdges = [];
  (graphData.edges || []).forEach(function (e) {
    const s = idx[(e.src || "").toLowerCase()];
    const d = idx[(e.dst || "").toLowerCase()];
    if (s === undefined || d === undefined || s === d) {
      return; // an edge to/from the base field, or a self-loop
    }
    if (e.kind === "hard") {
      hardAdj[s][d] = true;
    } else {
      softEdges.push([s, d]);
    }
  });
  function reaches(from, to) {
    const stack = [from];
    const seen = {};
    while (stack.length) {
      const cur = stack.pop();
      if (cur === to) {
        return true;
      }
      if (seen[cur]) {
        continue;
      }
      seen[cur] = true;
      Object.keys(hardAdj[cur]).forEach(function (x) {
        stack.push(+x);
      });
    }
    return false;
  }
  softEdges.forEach(function (pair) {
    if (!reaches(pair[1], pair[0])) {
      hardAdj[pair[0]][pair[1]] = true; // keep the soft ordering unless it would cycle
    }
  });
  const indeg = new Array(n).fill(0);
  hardAdj.forEach(function (set) {
    Object.keys(set).forEach(function (d) {
      indeg[+d]++;
    });
  });
  const ready = [];
  for (let i = 0; i < n; i++) {
    if (indeg[i] === 0) {
      ready.push(i);
    }
  }
  const order = [];
  const done = {};
  while (ready.length) {
    ready.sort(function (a, b) {
      return a - b;
    });
    const u = ready.shift();
    order.push(u);
    done[u] = true;
    Object.keys(hardAdj[u]).forEach(function (v) {
      v = +v;
      if (--indeg[v] === 0) {
        ready.push(v);
      }
    });
  }
  for (let i = 0; i < n; i++) {
    if (!done[i]) {
      order.push(i); // a stray hard cycle (guarded elsewhere) — never drop a node
    }
  }
  return order.map(function (i) {
    return nodes[i];
  });
}

/** Dim EVERY edge (preview starts with all edges dark; used ones light up as fields generate). */
function gpDimAllEdges() {
  document.querySelectorAll("#sn-graph-svg .sn-edge-g").forEach(function (g) {
    g.classList.add("sn-gp-edge-dim");
    g.classList.remove("sn-gp-edge-live");
  });
}

/**
 * Light (permanently) + pulse every edge feeding INTO `name`: they were just "used" to generate
 * the field, so they brighten and stay lit; edges that never light (feeding blocked/ungenerated
 * fields) remain dark, making the unused dependencies visible.
 */
function gpLightEdgesInto(name) {
  const lc = (name || "").toLowerCase();
  document.querySelectorAll("#sn-graph-svg .sn-edge-g").forEach(function (g) {
    if ((g.getAttribute("data-dst") || "").toLowerCase() === lc) {
      g.classList.remove("sn-gp-edge-dim");
      g.classList.add("sn-gp-edge-live", "sn-edge-flow");
      setTimeout(function () {
        g.classList.remove("sn-edge-flow"); // the flow pulse is transient; "live" stays
      }, gpStepMs);
    }
  });
}

/** Strip every preview visual (node states + edge dim/live/flow) so the normal graph shows. */
function gpResetVisuals() {
  document.querySelectorAll("#sn-graph-svg [data-node]").forEach(function (g) {
    g.classList.remove(
      "sn-gp-given",
      "sn-gp-pending",
      "sn-gp-gen",
      "sn-gp-blocked",
      "sn-gp-off"
    );
  });
  document.querySelectorAll("#sn-graph-svg .sn-edge-g").forEach(function (g) {
    g.classList.remove("sn-gp-edge-dim", "sn-gp-edge-live", "sn-edge-flow");
  });
}

/** Cancel a running animation (leaves the current frame visible). */
function gpCancel() {
  if (gpTimer) {
    clearTimeout(gpTimer);
    gpTimer = null;
  }
}

/** Populate the seed checklist: the base is pinned "given"; every other field is optional. */
function gpBuildSeedList() {
  gpSeedList.innerHTML = "";
  const base = baseSel.value || "";
  const pin = document.createElement("span");
  pin.className = "sn-gp-seed-base";
  pin.textContent = base
    ? t("🔵 {field} (always given)", "🔵 {field} (luôn có)", {field: base})
    : t("(no base field)", "(không có field gốc)");
  gpSeedList.appendChild(pin);
  (graphData.nodes || []).forEach(function (nd) {
    if (nd.is_base || nd.name.toLowerCase() === base.toLowerCase()) {
      return;
    }
    const lbl = document.createElement("label");
    lbl.className = "sn-gp-seed-item";
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.value = nd.name;
    // Pre-check a "Context"-like field, since Word + Context is the common clip seed.
    if (/context/i.test(nd.name)) {
      cb.checked = true;
    }
    lbl.appendChild(cb);
    lbl.appendChild(document.createTextNode(" " + nd.name));
    gpSeedList.appendChild(lbl);
  });
}

/** Open the preview panel (only meaningful on the graph view). */
function gpOpen() {
  if (!gpPanel) {
    return;
  }
  gpBuildSeedList();
  gpResetVisuals();
  gpStatus.textContent = t(
    "Pick what you'll provide, then Play to see the generation order.",
    "Chọn những gì bạn sẽ cung cấp, rồi bấm Phát để xem thứ tự tạo."
  );
  gpReplay.hidden = true;
  gpPlay.disabled = false;
  gpPanel.hidden = false;
  // Default position (only until the user drags it): top-right of the graph area. position:fixed →
  // viewport coords, so it can then be dragged anywhere in the window.
  if (!gpPanel.dataset.moved) {
    const wrap = document.getElementById("sn-graph-view");
    const wr = wrap
      ? wrap.getBoundingClientRect()
      : {right: window.innerWidth, top: 8};
    gpPanel.style.left =
      Math.max(6, wr.right - gpPanel.offsetWidth - 8) + "px";
    gpPanel.style.top = Math.max(6, wr.top) + "px";
  }
}

/** Exit the preview: cancel, clear visuals, hide the panel. */
function gpExit() {
  gpCancel();
  gpResetVisuals();
  if (gpPanel) {
    gpPanel.hidden = true;
  }
  const wrap = document.getElementById("sn-graph-view");
  if (wrap) {
    wrap.classList.remove("sn-gp-open"); // restore the full-height canvas
  }
}

/** Run the animation from the current seed selection. */
function gpPlay_() {
  gpCancel();
  const base = (baseSel.value || "").toLowerCase();
  const seed = {};
  if (base) {
    seed[base] = true;
  }
  gpSeedList
    .querySelectorAll("input[type=checkbox]:checked")
    .forEach(function (cb) {
      seed[cb.value.toLowerCase()] = true;
    });

  const order = gpComputeOrder();
  gpResetVisuals();
  gpDimAllEdges(); // start with every edge dark; each generated field lights the edges it uses
  (graphData.nodes || []).forEach(function (nd) {
    const el = gpNodeEl(nd.name);
    if (!el) {
      return;
    }
    if (nd.is_base || seed[nd.name.toLowerCase()]) {
      el.classList.add("sn-gp-given"); // provided input
    } else if (!nd.enabled) {
      el.classList.add("sn-gp-off"); // Generate off → excluded, never in the order
    } else {
      el.classList.add("sn-gp-pending"); // will generate when its turn comes
    }
  });

  const working = {};
  Object.keys(seed).forEach(function (k) {
    working[k] = true;
  });
  gpReplay.hidden = false;
  gpPlay.disabled = true;
  let step = 0;

  function next() {
    if (step >= order.length) {
      const gen = Object.keys(working).length - Object.keys(seed).length;
      gpStatus.innerHTML = t(
        "✓ Done — <b>{n}</b> fields generate in order (blocked ones are missing an input their tool reads).",
        "✓ Xong — <b>{n}</b> field được tạo theo thứ tự (field bị chặn là do thiếu đầu vào mà công cụ của nó cần đọc).",
        {n: gen}
      );
      gpPlay.disabled = false;
      gpTimer = null;
      return;
    }
    const node = order[step];
    step += 1;
    const el = gpNodeEl(node.name);
    if (el) {
      el.classList.remove("sn-gp-pending");
    }
    // The run's first gate: a row the seed is not meant for (its "Only notes with" field is
    // not given) is passed over — neither made nor blocked.
    if (node.applies_when && !working[node.applies_when.toLowerCase()]) {
      if (el) {
        el.classList.add("sn-gp-off");
      }
      gpStatus.innerHTML =
        "(" +
        step +
        "/" +
        order.length +
        ") ⤼ " +
        t("<b>{field}</b> is not for this note: {when} is empty", "<b>{field}</b> không dành cho note này: {when} đang trống", {
          field: esc(node.name),
          when: esc(node.applies_when),
        });
      gpTimer = setTimeout(next, gpStepMs);
      return;
    }
    // Held, not recomputed: the same list decides whether the node is blocked and, when it
    // is not, what the "←" annotation names. Removing one of its two readers and leaving the
    // other reading a binding that no longer existed threw a ReferenceError inside the
    // timeout callback, before the line that reschedules it — so the animation stopped dead
    // on the first field for everyone, with Play left disabled.
    const blockers = gpBlockers(node.name);
    const missing = blockers.filter(function (p) {
      return !working[p.toLowerCase()];
    });
    if (missing.length) {
      if (el) {
        el.classList.add("sn-gp-blocked");
      }
      gpStatus.innerHTML =
        "(" +
        step +
        "/" +
        order.length +
        ") ⛔ " +
        t("<b>{field}</b> blocked — missing input: {missing}", "<b>{field}</b> bị chặn — thiếu đầu vào: {missing}", {
          field: esc(node.name),
          missing: missing.map(esc).join(", "),
        });
    } else {
      if (el) {
        el.classList.add("sn-gp-gen");
        gpLightEdgesInto(node.name);
      }
      working[node.name.toLowerCase()] = true;
      const soft = gpPrereqs(node.name, "soft").filter(function (p) {
        return working[p.toLowerCase()];
      });
      let msg = "(" + step + "/" + order.length + ") ⚡ <b>" + esc(node.name) + "</b>";
      if (blockers.length) {
        msg += " ← " + blockers.map(esc).join(", ");
      }
      if (soft.length) {
        msg += " · " + t("enriched by {fields}", "bổ sung từ {fields}", {fields: soft.map(esc).join(", ")});
      }
      gpStatus.innerHTML = msg;
    }
    gpTimer = setTimeout(next, gpStepMs);
  }
  gpStatus.textContent = t(
    "Seed given → generating in dependency order…",
    "Đã có dữ liệu → đang tạo theo thứ tự phụ thuộc…"
  );
  gpTimer = setTimeout(next, gpStepMs);
}

if (gpBtn) {
  gpBtn.addEventListener("click", function () {
    if (gpPanel && !gpPanel.hidden) {
      gpExit();
    } else {
      gpOpen();
    }
  });
}
if (gpPlay) {
  gpPlay.addEventListener("click", gpPlay_);
}
if (gpReplay) {
  gpReplay.addEventListener("click", gpPlay_);
}
if (gpClose) {
  gpClose.addEventListener("click", gpExit);
}

// Make the panel DRAGGABLE by its header so the user can move it off the graph (it defaults to
// top-right but isn't pinned there). Dragging switches it to left/top positioning; the position
// persists across open/close. Clamped so the header always stays inside the graph area.
(function gpDraggable() {
  const head = gpPanel ? gpPanel.querySelector(".sn-gp-head") : null;
  if (!head) {
    return;
  }
  let sx = 0;
  let sy = 0;
  let startLeft = 0;
  let startTop = 0;
  function onMove(ev) {
    // position:fixed → clamp to the WINDOW (not the graph area) so the panel can be dragged
    // anywhere in the dialog. Keep the header on-screen (a small margin so it's always grabbable).
    let nx = startLeft + (ev.clientX - sx);
    let ny = startTop + (ev.clientY - sy);
    nx = Math.max(-gpPanel.offsetWidth + 60, Math.min(nx, window.innerWidth - 60));
    ny = Math.max(0, Math.min(ny, window.innerHeight - 34));
    gpPanel.style.left = nx + "px";
    gpPanel.style.top = ny + "px";
  }
  function onUp() {
    document.removeEventListener("mousemove", onMove);
    document.removeEventListener("mouseup", onUp);
  }
  head.addEventListener("mousedown", function (ev) {
    if (ev.button !== 0 || (ev.target.closest && ev.target.closest("#sn-gp-close"))) {
      return; // left-button only; never start a drag from the ✕ close button
    }
    const pr = gpPanel.getBoundingClientRect(); // fixed → these are viewport coords
    startLeft = pr.left;
    startTop = pr.top;
    sx = ev.clientX;
    sy = ev.clientY;
    gpPanel.dataset.moved = "1"; // remember the user's placement across open/close
    gpPanel.style.right = "auto";
    gpPanel.style.left = startLeft + "px";
    gpPanel.style.top = startTop + "px";
    ev.preventDefault();
    document.addEventListener("mousemove", onMove);
    document.addEventListener("mouseup", onUp);
  });
})();
