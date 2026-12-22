
  /**
   * Answer Grading stats panel — part 3 of 6 of the panel IIFE (load order matters).
   * Mounts the panel card into the stats grid and draws the SVG donut chart.
   */

  /**
   * Instantiate the panel card element from the stashed HTML template.
   * @return {?Element}
   */
  function makeCardElement() {
    const tpl = window.__TA_HTML_TEMPLATE;
    if (!tpl) {
      dbg("[JSDBG] missing __TA_HTML_TEMPLATE"); // i18n: keep (a log line)
      return null;
    }
    const wrap = document.createElement("div");
    wrap.innerHTML = tpl;
    return wrap.firstElementChild;
  }

  /**
   * Swap the classes this card took from Anki for `next` (on one element).
   * @param {!Element} el The element to dress.
   * @param {string} key Where the classes it took last are remembered on `el`.
   * @param {string} next The classes to take now.
   */
  function swapAdopted(el, key, next) {
    const add = next.split(/\s+/).filter(Boolean);
    const had = el[key] || [];
    if (had.join(" ") === add.join(" ")) {
      return;
    }
    for (const c of had) {
      el.classList.remove(c);
    }
    for (const c of add) {
      el.classList.add(c);
    }
    el[key] = add;
  }

  /**
   * Dress the panel as one of Anki's own cards: the classes of the card that holds "Today"
   * (its frame, and its light or dark shadow) go on ours, its heading's on our title.
   *
   * Anki's classes carry a build hash (`svelte-…`), so they are read off the page, never
   * written here; stats.css draws the same frame from Anki's colour variables for a page where
   * that card is not found. Run on every refresh: Anki may restyle its cards (a theme switch).
   * @param {!Element} cardEl The mounted panel card.
   */
  function adoptCardClass(cardEl) {
    const grid = cardEl.parentElement;
    // Anki's own heading, matched to find its card; never shown by Omnia.
    const heading = findTextNodeExact("Today"); // i18n: keep
    let ankiCard = heading;
    while (ankiCard && ankiCard.parentElement !== grid) {
      ankiCard = ankiCard.parentElement;
    }
    if (!ankiCard || ankiCard === cardEl) {
      return;
    }
    swapAdopted(cardEl, "__taAdopted", String(ankiCard.className || ""));
    const title = cardEl.querySelector(".ta-title");
    if (title && heading.tagName === title.tagName) {
      swapAdopted(title, "__taAdopted", String(heading.className || ""));
    }
  }

  /**
   * Ensure the panel card is mounted (rebuilding it if corrupted) and return it.
   * @return {?Element}
   */
  function ensureMounted() {
    // Remove duplicates if Anki / observer storms created multiple nodes with the same id.
    try {
      const all = Array.from(document.querySelectorAll("#ta-card"));
      if (all.length > 1) {
        for (let i = 1; i < all.length; i++) {
          all[i].remove();
        }
      }
    } catch (e) {}

    let card = document.getElementById("ta-card");

    // If the card exists but looks "corrupted" (children wiped by re-render), rebuild it.
    try {
      if (card) {
        const hasTitle = !!card.querySelector(".ta-title");
        const hasDonut = !!card.querySelector("#ta_donut_wrap");
        const hasStats = !!card.querySelector("#ta_good_val") && !!card.querySelector("#ta_total_val");
        if (!hasTitle || !hasDonut || !hasStats) {
          card.remove();
          card = null;
        }
      }
    } catch (e) {
      // If anything goes wrong during validation, force rebuild.
      try {
        if (card) {
          card.remove();
        }
      } catch (e2) {}
      card = null;
    }

    if (card) {
      return card;
    }

    const container = findGridContainer();
    if (!container) {
      return null;
    }

    card = makeCardElement();
    if (!card) {
      return null;
    }
    // The template is mounted after the page's own static-text pass ran: give it its language.
    applyStaticText(card);

    // Ensure the id is correct even if the template changes.
    try {
      card.id = "ta-card";
    } catch (e) {}

    card.style.width = "auto";
    card.style.maxWidth = "none";
    card.style.minWidth = "0";
    card.style.gridColumn = "span 1";

    // Guard to prevent observer self-trigger loops during insertion.
    window.__TA_MOUNTING = true;
    try {
      const firstChild = container.querySelector("section, div");
      if (firstChild) {
        container.insertBefore(card, firstChild);
      } else {
        container.insertBefore(card, container.firstChild || null);
      }
    } finally {
      window.__TA_MOUNTING = false;
    }

    adoptCardClass(card);
    dbg("[JSDBG] mounted ta-card into grid container"); // i18n: keep (a log line)
    return card;
  }

  /**
   * Build the SVG path "d" for a donut arc.
   * @param {number} cx Center x.
   * @param {number} cy Center y.
   * @param {number} r Radius.
   * @param {number} startAngle Start angle in degrees.
   * @param {number} endAngle End angle in degrees.
   * @return {string}
   */
  function arcPath(cx, cy, r, startAngle, endAngle) {
    const rad = (a) => (a * Math.PI) / 180;
    const x1 = cx + r * Math.cos(rad(startAngle));
    const y1 = cy + r * Math.sin(rad(startAngle));
    const x2 = cx + r * Math.cos(rad(endAngle));
    const y2 = cy + r * Math.sin(rad(endAngle));
    const large = endAngle - startAngle > 180 ? 1 : 0;
    return `M ${x1} ${y1} A ${r} ${r} 0 ${large} 1 ${x2} ${y2}`;
  }

  /**
   * Render a donut chart of the given parts into an <svg> element.
   * @param {!SVGElement} svg The target SVG node.
   * @param {!Array<{value: number, color: string}>} parts The slices.
   */
  function renderDonut(svg, parts) {
    const total = parts.reduce((s, p) => s + (p.value || 0), 0);
    svg.innerHTML = "";

    const cx = 60;
    const cy = 60;
    const r = 46;
    const stroke = 18;

    const base = document.createElementNS("http://www.w3.org/2000/svg", "circle");
    base.setAttribute("cx", cx);
    base.setAttribute("cy", cy);
    base.setAttribute("r", r);
    base.setAttribute("fill", "none");
    base.style.stroke = "var(--border-subtle, rgba(128, 128, 128, 0.2))";
    base.setAttribute("stroke-width", stroke);
    svg.appendChild(base);

    if (!total) {
      return;
    }

    let angle = -90;
    for (const p of parts) {
      const v = p.value || 0;
      if (v <= 0) {
        continue;
      }
      const span = (v / total) * 360;
      // One slice that is the whole (all right, or all wrong) is a ring: an arc whose ends
      // meet draws nothing.
      const whole = span >= 360;
      const path = document.createElementNS("http://www.w3.org/2000/svg",
        whole ? "circle" : "path");
      if (whole) {
        path.setAttribute("cx", cx);
        path.setAttribute("cy", cy);
        path.setAttribute("r", r);
      } else {
        path.setAttribute("d", arcPath(cx, cy, r, angle, angle + span));
      }
      path.setAttribute("fill", "none");
      path.setAttribute("stroke", p.color);
      path.setAttribute("stroke-width", stroke);
      path.setAttribute("stroke-linecap", "butt");
      svg.appendChild(path);
      angle += span;
    }
  }
