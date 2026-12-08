  /**
   * Settings form — the bands track, several cutoffs on one axis drawn as one control.
   */

  /**
   * One track, N handles, N+1 bands: several cutoffs that split the same axis.
   *
   * Separate sliders can hold the same numbers. What they cannot show is the RELATIONSHIP —
   * which band starts where — and that is the whole content of the setting. Each band between
   * the handles is a button: its label is what the band does, and clicking it switches the band
   * to the "off" value (drawn as `offLabel`) and back. A band carries its declared `tone` as a
   * colour, so bands stay distinguishable where a label does not fit. A `fixed` band always
   * acts: it is drawn as a plain segment and chip, nothing to click, and saves no value.
   *
   * A narrow band cannot hold its label: drawn anyway it is clipped ("Goo") and half under a
   * handle. So the label shows inside a segment only when it fits, measured after layout, and a
   * row of chips under the track names every open band in full — with its range — and toggles it
   * exactly as the segment does.
   *
   * Three rules carry the weight, and each is here because breaking it changed a stored setting:
   *
   * - LOOKING CHANGES NOTHING. Stored values in order come back exactly as stored — no snapping
   *   to the step grid, no rounding — so opening the panel and pressing Save to change something
   *   else leaves every cutoff where it was. Out-of-order values (synced from another device)
   *   are shown and saved as the grading they already produce: the lead cutoff is
   *   authoritative, one below it reads as at most the lead, one above it at least the lead.
   * - WHICH HANDLE A PRESS MEANS IS NEVER DECIDED BY PAINT ORDER. Handles that share a position
   *   wait for the first movement: right takes the highest, left the lowest.
   * - A CLOSED TOP BAND IS A STATE, NOT A POSITION. With `topClosedValue` set, dragging the top
   *   handle PAST the end of the track (or clearing its box, or typing a value the grader reads
   *   as closed) closes the band and stores that value; the handle then parks hollow just past
   *   the end, where it cannot cover a handle at the end. A release AT the end, typing the
   *   maximum, or a key press to it keeps the band open with no width — "only a perfect
   *   answer" — which is a different setting from "no top band".
   *
   * @param {!Object} field The field payload: `cutoffs` and `bands`, low to high.
   * @return {{node: !Element, read: function(): *, extra: !Object}}
   */
  function bandsControl(field) {
    const cutoffs = field.cutoffs || [];
    const bands = field.bands || [];
    const n = cutoffs.length;
    const lead = Math.max(0, cutoffs.findIndex(function (c) { return c.key === field.key; }));
    const low = Number(field.min);
    const high = Number(field.max);
    const step = Number(field.step) || 0.05;
    const span = high - low;
    const closedValue = field.topClosedValue === null || field.topClosedValue === undefined
      ? null : Number(field.topClosedValue);
    const top = n - 1;
    // Only a top band that is not the lead's own can close: the lead's row IS its value.
    const canClose = closedValue !== null && n > 1 && top !== lead;

    const clampToScale = function (v) { return Math.min(high, Math.max(low, v)); };
    const snap = function (value) {
      return Number((Math.round(Number(value) / step) * step).toFixed(4));
    };

    // Positions as the grader reads them; see "looking changes nothing" above.
    const raw = cutoffs.map(function (c) { return Number(c.value); });
    const pos = raw.map(clampToScale);
    for (let i = lead - 1; i >= 0; i--) { pos[i] = Math.min(pos[i], pos[i + 1]); }
    for (let i = lead + 1; i < n; i++) { pos[i] = Math.max(pos[i], pos[i - 1]); }
    let closed = canClose && (raw[top] === closedValue || raw[top] < pos[top - 1]);
    const toggles = bands.map(function (b) { return String(b.value); });

    const isClosed = function (i) { return closed && i === top; };
    const lowerBound = function (i) { return i === 0 ? low : pos[i - 1]; };
    const upperBound = function (i) {
      if (i === top || (i + 1 === top && closed)) { return high; }
      return pos[i + 1];
    };
    /** Clamp to the scale, then between the neighbours: handles never cross, never push. */
    const place = function (i, v) {
      pos[i] = Math.min(upperBound(i), Math.max(lowerBound(i), clampToScale(v)));
    };

    // Only a track whose top handle can park past the end needs room for it there.
    const wrap = el("div", canClose ? "omnia-bands omnia-bands-closable" : "omnia-bands");
    const track = el("div", "omnia-bands-track");
    const chipRow = el("div", "omnia-bands-chips");
    const legend = el("div", "omnia-bands-legend");
    const segs = [];
    const segLabels = [];
    const chips = [];
    // A chip with the ⓘ saying what its band means (one holder, so both hide together).
    const chipItems = [];
    const handles = [];
    const boxes = [];

    // DOM order seg0, h0, seg1, h1, …: Tab walks the track left to right.
    bands.forEach(function (band, j) {
      // A fixed band has no switch, so it is not a button: nothing to press, nothing to focus.
      const seg = el(band.fixed ? "div" : "button", "omnia-bands-seg");
      if (band.fixed) {
        seg.setAttribute("data-fixed", "true");
      } else {
        seg.type = "button";
        seg.addEventListener("click", function () { toggle(j); });
      }
      seg.setAttribute("data-band", String(j));
      if (band.tone) { seg.setAttribute("data-tone", band.tone); }
      seg.style.setProperty("--band-t", String(bands.length > 1 ? j / (bands.length - 1) : 1));
      // A span, so the label can be hidden while it does not fit without the segment losing the
      // width the measurement reads.
      const segLabel = el("span", "omnia-bands-seg-label");
      seg.appendChild(segLabel);
      segs.push(seg);
      segLabels.push(segLabel);
      track.appendChild(seg);

      const chip = el(band.fixed ? "span" : "button", "omnia-bands-chip");
      if (band.fixed) {
        chip.setAttribute("data-fixed", "true");
      } else {
        chip.type = "button";
        // The same function as the segment: two ways to reach one toggle, never two toggles.
        chip.addEventListener("click", function () { toggle(j); });
      }
      if (band.tone) { chip.setAttribute("data-tone", band.tone); }
      chip.appendChild(el("span", "omnia-bands-chip-name"));
      chip.appendChild(el("span", "omnia-bands-chip-range"));
      chips.push(chip);
      // What a band means is behind an ⓘ beside its chip, which the keys reach, never in a
      // title only a pointer can read; a chip is a button, so the ⓘ sits next to it.
      const chipItem = el("span", "omnia-bands-chip-item");
      chipItem.appendChild(chip);
      if (band.help) { chipItem.appendChild(omniaInfoMarker(band.label, band.help)); }
      chipItems.push(chipItem);
      chipRow.appendChild(chipItem);
      if (j >= n) { return; }
      const c = cutoffs[j];
      const h = el("div", "omnia-bands-handle");
      h.tabIndex = 0;
      h.setAttribute("role", "slider");
      h.setAttribute("aria-label", c.label);
      h.setAttribute("aria-valuemin", String(low));
      h.setAttribute("aria-valuemax", String(high));
      h.addEventListener("mousedown", function (ev) { startDrag(ev, j); });
      h.addEventListener("keydown", function (ev) { onKey(ev, j); });
      handles.push(h);
      track.appendChild(h);

      const out = el("label", "omnia-bands-out", c.label);
      const box = document.createElement("input");
      box.type = "number";
      box.className = "omnia-slide-value";
      box.min = String(low);
      box.max = String(high);
      box.step = String(step);
      box.setAttribute("aria-label", c.label);
      // The lead's help is printed under the row already; the others have no row of their own,
      // so theirs is behind an ⓘ after the cutoff's name.
      if (j !== lead && c.help) { out.appendChild(omniaInfoMarker(c.label, c.help)); }
      if (canClose && j === top) {
        // Empty with "off" showing, rather than the stored 0: 0 is how "closed" is STORED, not
        // what it means — and clearing the box is how it is typed.
        box.placeholder = t("off", "tắt");
      }
      box.addEventListener("input", function () { onType(j, box); });
      // Only once editing ends is a box tidied: out of range back inside, an abandoned edit
      // back to the value actually held.
      box.addEventListener("blur", function () { paint(null); });
      boxes.push(box);
      out.appendChild(box);
      legend.appendChild(out);
    });

    const pct = function (v) { return span ? ((v - low) / span) * 100 : 0; };
    /** A cutoff as the chips print it: "0.9", "1.0", "0.42" — tenths at least, never dust. */
    const fmt = function (v) {
      const r = Math.round(v * 100) / 100;
      return r % 1 === 0 ? r.toFixed(1) : String(r);
    };

    /**
     * Show a segment's label only where it fits. Measured on the laid-out segment — the label
     * keeps its space while hidden (`visibility`), so a re-measure reads the same width — and
     * re-run whenever positions change or the track is resized. Before the control is in the
     * document both widths are 0, which reads as "fits"; the resize observer fires once it is
     * laid out.
     */
    const fit = function () {
      segs.forEach(function (seg) {
        if (seg.hidden) { return; }
        const over = Number(seg.scrollWidth) > Number(seg.clientWidth);
        seg.setAttribute("data-fit", String(!over));
      });
    };
    if (typeof ResizeObserver === "function") {
      new ResizeObserver(fit).observe(track);
    }
    /**
     * Where cutoff `i` is drawn, as CSS. An open top band is never narrower than
     * `--omnia-bands-sliver`: at the far end it would otherwise have no width to click, and a
     * band that is on but cannot be seen reads as one that is off.
     *
     * The cap applies to EVERY handle of a closable track, not only the top one: capped alone,
     * the top handle at 1.0 was drawn left of a pass mark at 0.95 on a narrow track. `min()` is
     * monotonic, so capping them all keeps the drawn order the stored order.
     */
    const edge = function (i) {
      if (isClosed(i)) { return "100%"; }
      const at = pct(pos[i]) + "%";
      return canClose ? "min(" + at + ", calc(100% - var(--omnia-bands-sliver)))" : at;
    };

    /**
     * Draw the current state. `editing` is the box being typed into, which is left alone:
     * rewriting an input under the cursor turns "0" on the way to "0.95" into a fight.
     * @param {?Element=} editing
     */
    const paint = function (editing) {
      bands.forEach(function (band, j) {
        const seg = segs[j];
        const from = j === 0 ? "0%" : edge(j - 1);
        const to = j === n ? "100%" : edge(j);
        const startV = j === 0 ? low : (isClosed(j - 1) ? high : pos[j - 1]);
        const endV = j === n ? high : (isClosed(j) ? high : pos[j]);
        // The open top band of a closable track keeps its sliver even at the far end.
        const sliver = canClose && j === n && !closed;
        seg.hidden = (j === n && closed) || (!sliver && !(endV > startV));
        seg.style.left = from;
        seg.style.width = "calc(" + to + " - " + from + ")";
        const on = band.fixed || toggles[j] !== String(band.off);
        const text = on ? band.label : (field.offLabel || t("Off", "Tắt"));
        segLabels[j].textContent = text;
        if (!band.fixed) { seg.setAttribute("aria-pressed", String(on)); }
        seg.setAttribute(
          "aria-label", t("{band} band: {state}", "Dải {band}: {state}", {band: band.label, state: text})
        );

        const chip = chips[j];
        const range = startV === endV ? fmt(startV) : fmt(startV) + "\u2013" + fmt(endV);
        chip.hidden = seg.hidden;
        chipItems[j].hidden = seg.hidden;
        chip.children[0].textContent = text;
        chip.children[1].textContent = range;
        if (!band.fixed) { chip.setAttribute("aria-pressed", String(on)); }
        chip.setAttribute("aria-label", t(
          "{band} band, {range}: {state}",
          "Dải {band}, {range}: {state}",
          {band: band.label, range: range, state: text}
        ));
      });
      // The rounded ends belong to whichever bands are visible at the ends right now: with no
      // Again band the Hard band starts the track, with no top band the one below ends it.
      const shown = segs.filter(function (seg) { return !seg.hidden; });
      segs.forEach(function (seg) {
        const first = seg === shown[0];
        const last = seg === shown[shown.length - 1];
        seg.setAttribute("data-edge", first && last ? "both" : first ? "start" : last ? "end" : "");
      });
      handles.forEach(function (h, i) {
        const shut = isClosed(i);
        h.style.left = shut ? "" : edge(i);
        h.classList.toggle("omnia-bands-parked", shut);
        h.setAttribute("aria-valuenow", String(shut ? high : pos[i]));
        h.setAttribute("aria-valuetext", shut ? t("off", "tắt") : String(pos[i]));
        if (editing !== boxes[i]) {
          boxes[i].value = shut ? "" : String(pos[i]);
        }
      });
      fit();
    };

    /**
     * Move handle `i` to the step-grid value nearest `v`, as a drag does. A closable top handle
     * dragged PAST the end — into the zone where it parks — closes its band; dragged back in
     * from there, it reopens at the pointer.
     *
     * Past the end, not "snaps to the end": released AT the end the handle is 1.0, only a
     * perfect answer, and a closing rule keyed on the snapped value made that unreachable by
     * mouse and silently turned a stored 1.0 into "no top band" the moment it was nudged.
     */
    const dragTo = function (i, v) {
      if (canClose && i === top) {
        closed = v > high;
        if (closed) { paint(null); return; }
      }
      place(i, snap(v));
      paint(null);
    };

    const valueAt = function (clientX) {
      const box = track.getBoundingClientRect();
      if (!box.width) { return low; }
      return low + ((clientX - box.left) / box.width) * span;
    };

    const startDrag = function (ev, i) {
      ev.preventDefault();
      if (typeof handles[i].focus === "function") { handles[i].focus(); }
      // Every OPEN handle at this one's position. Several handles can share a value (an empty
      // band between them), and the one painted last would take every press — so a shared
      // press waits for the first movement and lets the direction choose.
      const group = isClosed(i) ? [i] : handles.map(function (_h, j) { return j; })
        .filter(function (j) { return !isClosed(j) && pos[j] === pos[i]; });
      let which = group.length > 1 ? null : i;
      const x0 = ev.clientX;
      const move = function (e) {
        if (which === null) {
          const dx = e.clientX - x0;
          if (Math.abs(dx) < 1) { return; }
          which = dx > 0 ? group[group.length - 1] : group[0];
        }
        dragTo(which, valueAt(e.clientX));
      };
      const stop = function () {
        window.removeEventListener("mousemove", move);
        window.removeEventListener("mouseup", stop);
      };
      window.addEventListener("mousemove", move);
      window.addEventListener("mouseup", stop);
    };

    /**
     * Arrows move one step, Page keys ten, Home/End to the neighbours. On a closable top handle
     * End closes the band, a step right from the end closes it, and a step left (or Home) from
     * closed reopens it at the end (only a perfect answer) — so the keyboard reaches every state
     * the mouse does.
     */
    const onKey = function (ev, i) {
      const by = {ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1,
                  PageDown: -10, PageUp: 10}[ev.key];
      const closable = canClose && i === top;
      if (ev.key === "Home" && closable && closed) {
        closed = false;
        pos[i] = high;
      } else if (ev.key === "Home") {
        pos[i] = lowerBound(i);
      } else if (ev.key === "End") {
        if (closable) { closed = true; } else { pos[i] = upperBound(i); }
      } else if (by === undefined) {
        return;
      } else if (closable && closed) {
        if (by < 0) {
          closed = false;
          pos[i] = high;
        }
      } else if (closable && by > 0 && pos[i] >= high) {
        closed = true;
      } else {
        place(i, snap(pos[i] + by * step));
      }
      ev.preventDefault();
      paint(null);
    };

    /**
     * A typed value is taken EXACTLY — snapped, the box could not reach 0.72 any more than the
     * track can — and only clamped into range and between the neighbours. `badInput` is the
     * browser saying the text is not a number YET ("-", "1."), which is mid-edit, not a value.
     *
     * In a closable top box, a value the grader reads as closed (the closed value itself, or
     * one below the mark beneath) closes the band, exactly as it would on load. Clamping it up
     * to that mark instead would open the band at the pass mark: every pass Easy, from typing
     * the "0" the help says means "no Easy band". Mid-edit is safe — "0" on the way to "0.95"
     * closes for a keystroke, then reopens, and the box being typed into is never rewritten.
     */
    const onType = function (i, box) {
      if (box.validity && box.validity.badInput) { return; }
      const text = String(box.value).trim();
      if (!text) {
        // Cleared on purpose closes a closable top band; any other box is mid-edit.
        if (canClose && i === top) {
          closed = true;
          paint(box);
        }
        return;
      }
      const v = parseFloat(text);
      if (isNaN(v)) { return; }
      if (canClose && i === top) {
        closed = v === closedValue || v < pos[top - 1];
        if (closed) {
          paint(box);
          return;
        }
      }
      place(i, v);
      paint(box);
    };

    const toggle = function (j) {
      if (bands[j].fixed) { return; }
      toggles[j] = toggles[j] === String(bands[j].off) ? String(bands[j].on)
                                                        : String(bands[j].off);
      paint(null);
    };

    const readCutoff = function (i) {
      return function () { return isClosed(i) ? closedValue : pos[i]; };
    };

    wrap.appendChild(track);
    wrap.appendChild(chipRow);
    wrap.appendChild(legend);
    paint(null);

    // Every setting the track owns except the lead, whose row this is: saving is a plain
    // "read every key" loop, and a key with no reader here would simply not be saved.
    const extra = {};
    cutoffs.forEach(function (c, i) {
      if (i !== lead) { extra[c.key] = readCutoff(i); }
    });
    bands.forEach(function (b, j) {
      if (!b.fixed) { extra[b.key] = function () { return toggles[j]; }; }
    });
    // `_set` / `_toggle` are for the tests, and are the same functions a drag and a click call:
    // a harness driving a copy of the logic passes while the shipped control is broken.
    return {node: wrap, read: readCutoff(lead), extra: extra, _set: dragTo, _toggle: toggle};
  }
