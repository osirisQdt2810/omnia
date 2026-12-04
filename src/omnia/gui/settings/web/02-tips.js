  /**
   * Settings page — part 2 of 5 of the page IIFE: placing a card's (i) popover
   * inside the window.
   */

  // The (i) help popover is anchored below its icon by default. CSS alone cannot know where
  // the window's edges are, so just before it shows it is measured and placed:
  //   * BELOW the icon when it fits there;
  //   * else ABOVE it when it fits there. "Above" ends at the sticky header, not at the
  //     window's top: the header paints over every card, so a popover under it is cut;
  //   * else PINNED: slid up or down until the whole popover is inside the window, even if it
  //     then covers its own icon. A popover is a child of its (i), so the pointer resting on
  //     it still counts as hovering the (i) and it stays open. Only a window too short for the
  //     popover at all makes its body scroll — never one that is merely cut off;
  //   * and nudged LEFT (or right) through --tip-dx when it would run off the window's side.
  //     The arrow is counter-shifted in CSS, so it still points at the icon.
  // Everything is reset first, so a popover measured in a small window is not stuck there
  // after the window grows. A closed popover is display:none; by the time mouseenter/focus
  // fires, :hover/:focus already applies and it can be measured. Should an engine update
  // that state a frame late, the popover measures 0 and is placed once more on the next frame.
  const TIP_GAP = 8; // between the icon and the popover: `top: calc(100% + 8px)` in the CSS
  const TIP_EDGE = 8; // kept clear of every window edge
  const TIP_CHROME = 26; // the popover's vertical padding + border around its scrolling body

  function placeTip(info, retried) {
    const tip = info.querySelector(".omnia-tip");
    const body = info.querySelector(".omnia-tip-body");
    if (!tip || !body) {
      return;
    }
    if (!tip.offsetHeight) {
      if (!retried) {
        window.requestAnimationFrame(function () {
          placeTip(info, true);
        });
      }
      return;
    }
    info.classList.remove("omnia-tip-above", "omnia-tip-pinned");
    tip.style.removeProperty("--tip-dx");
    tip.style.removeProperty("top");
    tip.style.removeProperty("bottom");
    body.style.removeProperty("max-height");

    const icon = info.getBoundingClientRect();
    const header = document.querySelector(".omnia-header");
    const ceiling = (header ? Math.max(header.getBoundingClientRect().bottom, 0) : 0) + TIP_EDGE;
    const floor = window.innerHeight - TIP_EDGE;
    let height = tip.offsetHeight;
    if (height > floor - (icon.bottom + TIP_GAP)) {
      if (icon.top - TIP_GAP - height >= ceiling) {
        info.classList.add("omnia-tip-above");
      } else {
        if (height > floor - ceiling) {
          body.style.maxHeight = Math.max(floor - ceiling - TIP_CHROME, 60) + "px";
          height = tip.offsetHeight;
        }
        const top = Math.max(ceiling, Math.min(icon.bottom + TIP_GAP, floor - height));
        info.classList.add("omnia-tip-pinned");
        tip.style.top = top - icon.top + "px";
        tip.style.bottom = "auto";
      }
    }

    const box = tip.getBoundingClientRect();
    let dx = 0;
    const overflowRight = box.right - (window.innerWidth - TIP_EDGE);
    if (overflowRight > 0) {
      dx = -overflowRight;
    }
    if (box.left + dx < TIP_EDGE) {
      dx = TIP_EDGE - box.left;
    }
    tip.style.setProperty("--tip-dx", dx + "px");
  }

  document.querySelectorAll(".omnia-info").forEach(function (info) {
    const place = function () {
      placeTip(info, false);
    };
    info.addEventListener("mouseenter", place);
    info.addEventListener("focus", place);
  });
