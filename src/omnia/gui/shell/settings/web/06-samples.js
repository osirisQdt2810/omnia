  /**
   * Settings page — a sample's pane (decision item 11, ADR-040): where the sample stands in this
   * collection, the buttons that status calls for, every feature it uses in one list that leads to
   * each (04-leads), then the ones that are its own, each a form kept saved as it changes
   * (`save-sample-feature`) with Undo (`undo-sample-feature`). Its study guide is read in place from its header's Guide (06-guide), and a feature's
   * guide from the feature's Details. A button's questions are Qt dialogs: Python runs them on a
   * later turn (`sample-action`) and draws the pane again when they end (`showSample`).
   */

  // The sample pane open now: its id, its pane, and each feature's form and saver.
  let sample = null;

  /**
   * Draw sample pane `id` from what Python sent, and keep its features' forms saved.
   * @param {string} id The pane's id (`sample:<id>`).
   * @param {!Object} payload What Python sent: id, title, version, status, actions, whatsNew,
   *     news, features, featuresNote, members (a bundle's), partOf (a member's bundle).
   */
  function openSample(id, payload) {
    const pane = paneOf(id);
    const body = pane ? pane.querySelector(".omnia-sample") : null;
    if (!body) {
      return;
    }
    stopSample();
    // The previous draw's forms are gone with its markup: a recorded shortcut lands nowhere.
    dropForms();
    sample = {id: id, pane: pane, forms: []};
    body.textContent = "";
    // Where the sample stands goes first, above a page its feature draws (Study Path's map).
    const top = pane.querySelector(".omnia-sample-top") || body;
    if (top !== body) {
      top.textContent = "";
    }
    top.appendChild(sampleCard(payload));
    body.appendChild(el("h2", "omnia-sample-heading",
      t("Features this sample uses", "Tính năng mẫu này dùng")));
    if (payload.featuresNote) {
      body.appendChild(el("p", "omnia-sample-note", payload.featuresNote));
    }
    if ((payload.used || []).length) {
      body.appendChild(leadList(payload.used));
    }
    if ((payload.setUp || []).length) {
      body.appendChild(leadFold(
        t("Other features it sets up", "Tính năng khác được mẫu thiết lập"), payload.setUp, id
      ));
    }
    (payload.features || []).forEach(function (feature) {
      body.appendChild(featureBlock(pane, feature));
    });
    refuse(pane, "");
    restateSample(payload);
  }

  /**
   * Where the sample stands, its version, what that means, and its buttons.
   * @param {!Object} payload
   * @return {!Element}
   */
  function sampleCard(payload) {
    const card = el("div", "omnia-group omnia-sample-card");
    const head = el("div", "omnia-sample-state");
    const badge = el("span", "omnia-sample-badge", payload.status.label);
    badge.setAttribute("data-hue", payload.status.tone);
    head.appendChild(badge);
    head.appendChild(el("span", "omnia-sample-version", payload.version));
    card.appendChild(head);
    if (payload.status.explanation) {
      card.appendChild(el("p", "omnia-sample-explain", payload.status.explanation));
    }
    if (payload.partOf) {
      card.appendChild(bundleLink(payload.partOf));
    }
    if (payload.members && payload.members.length) {
      card.appendChild(memberList(payload.members));
    }
    if (payload.whatsNew) {
      card.appendChild(whatsNew(payload.whatsNew));
    }
    const row = el("div", "omnia-sample-actions");
    // What the button under the pointer or the focus does, said under the row.
    const tip = el("p", "omnia-sample-tip");
    tip.hidden = true;
    (payload.actions || []).forEach(function (action) {
      const button = el("button", "omnia-btn" + (action.primary ? " omnia-btn-primary" : ""),
        action.label);
      button.type = "button";
      button.disabled = !action.enabled;
      button.setAttribute("data-op", action.op);
      button.addEventListener("click", function () {
        send("sample-action", {id: payload.id, op: action.op}, null);
      });
      const say = function (on) {
        tip.textContent = on ? action.tip : "";
        tip.hidden = !on || !action.tip;
      };
      ["mouseenter", "focus"].forEach(function (type) {
        button.addEventListener(type, function () { say(true); });
      });
      ["mouseleave", "blur"].forEach(function (type) {
        button.addEventListener(type, function () { say(false); });
      });
      row.appendChild(button);
    });
    card.appendChild(row);
    card.appendChild(tip);
    return card;
  }

  /**
   * A bundle's members (ADR-107), installed and updated with it, drawn inside it, set
   * in one level: each a short role title, its ⓘ (what the role is for, with an example), then
   * its note type, opening its pane, and its own state.
   * @param {!Array<!Object>} members Python's `members`: id, pane, title, noteType, role,
   *     roleHelp, version, status, tone.
   * @return {!Element}
   */
  function memberList(members) {
    const block = el("div", "omnia-sample-members");
    members.forEach(function (member) {
      const row = el("div", "omnia-sample-member");
      row.setAttribute("data-member", member.id);
      const dot = el("span", "omnia-tone-dot");
      dot.setAttribute("data-hue", member.tone);
      dot.setAttribute("aria-hidden", "true");
      row.appendChild(dot);
      if (member.role) {
        const role = el("span", "omnia-sample-member-role", member.role);
        if (member.roleHelp) {
          role.appendChild(omniaInfoMarker(member.role, member.roleHelp));
        }
        role.appendChild(document.createTextNode(":"));
        row.appendChild(role);
      }
      // A button of its own: the ⓘ beside it is a button too, and buttons do not nest.
      const open = el("button", "omnia-sample-member-name", member.noteType || member.title);
      open.type = "button";
      open.setAttribute("data-pane", member.pane);
      open.addEventListener("click", function () { goTo(member.pane, ""); });
      row.appendChild(open);
      row.appendChild(el("span", "omnia-sample-member-state",
        member.status + " · " + member.version));
      block.appendChild(row);
    });
    return block;
  }

  /**
   * On a member's pane, the way to its bundle, where it is installed and updated.
   * @param {!Object} bundle Python's `partOf`: id, title.
   * @return {!Element}
   */
  function bundleLink(bundle) {
    const link = el("button", "omnia-btn omnia-sample-bundle",
      t("Open {title}", "Mở {title}", {title: bundle.title}));
    link.type = "button";
    link.addEventListener("click", function () { goTo("sample:" + bundle.id, ""); });  // i18n: keep (a pane id)
    return link;
  }

  /**
   * What an available update brings: each newer version's bullets, then what it keeps.
   * @param {!Object} notes Python's `whatsNew`: title, entries [{version, notes}], more,
   *     reassure.
   * @return {!Element}
   */
  function whatsNew(notes) {
    const block = el("div", "omnia-sample-news");
    block.appendChild(el("h3", "omnia-sample-news-title", notes.title));
    notes.entries.forEach(function (entry) {
      block.appendChild(el("p", "omnia-sample-news-version", entry.version));
      const list = el("ul", "omnia-sample-news-list");
      entry.notes.forEach(function (note) { list.appendChild(el("li", "", note)); });
      block.appendChild(list);
    });
    if (notes.more) {
      block.appendChild(el("p", "omnia-sample-news-more", notes.more));
    }
    notes.reassure.forEach(function (line) {
      block.appendChild(el("p", "omnia-sample-news-keep", line));
    });
    return block;
  }

  document.addEventListener("click", function (ev) {
    const more = ev.target.closest(".omnia-pane-more");
    if (more) {
      const open = more.getAttribute("aria-expanded") !== "true";
      more.setAttribute("aria-expanded", String(open));
      more.textContent = open ? t("Less", "Thu gọn") : t("More", "Xem thêm");
      more.nextElementSibling.hidden = !open;
    }
  });

  /**
   * Go where a row leads (04-leads.js): a sample feature's form on its own page or on the Features
   * pane, or one of Omnia's features with the note type (and card) open to be edited; then mark
   * the setting, so the reader sees where they landed.
   * @param {!Object} target pane, tab, key, note_type (its id in a feature, its name on a sample
   *     feature's form), card.
   */
  function openLead(target) {
    goTo(target.pane, "", target.tab, function () {
      if (target.tab) {
        showNoteTypeOf(target);
        return;
      }
      if (!target.note_type) {
        flash(target.key, "");
        return;
      }
      enterNoteType(target.pane, target.note_type, target.card, true, function () {
        const form = paneOf(target.pane).querySelector(".omnia-nt-fields");
        const row = target.key ? rowOf(form, target.key) : null;
        const folded = row ? row.closest('.omnia-section-collapsible[data-open="false"]') : null;
        if (folded) { folded.querySelector(".omnia-section-toggle").click(); }
        if (row && row._reveal) { row._reveal(); }
        pointAt(row, "center");
      });
    });
  }

  /**
   * Put the note type a row came for on screen, where its feature is drawn.
   * @param {!Object} target pane, tab, note_type ("" for none).
   */
  function showNoteTypeOf(target) {
    const pane = paneOf(target.pane);
    const items = pane && target.note_type ? pane.querySelectorAll(".omnia-map-item") : [];
    Array.prototype.forEach.call(items, function (item) {
      const place = item.closest('[data-tab="' + target.tab + '"], [data-feature="' + target.tab + '"]');
      if (place && item.getAttribute("data-name") === target.note_type) { item.click(); }
    });
  }

  /**
   * One feature that is the sample's own: its name and line, its guide, and its form.
   * @param {!Element} pane
   * @param {!Object} feature Its payload: id, name, description, guide, fields.
   * @return {!Element}
   */
  function featureBlock(pane, feature) {
    const block = el("section", "omnia-sample-feature");
    block.setAttribute("data-feature", feature.id);
    const head = el("div", "omnia-sample-feature-head");
    const titles = el("div", "omnia-sample-feature-titles");
    titles.appendChild(el("h3", "omnia-sample-feature-name", feature.name));
    titles.appendChild(el("p", "omnia-sample-feature-desc", feature.description));
    head.appendChild(titles);
    if (feature.face) {
      const face = el("div", "omnia-face");
      face.setAttribute("aria-hidden", "true");
      face.innerHTML = feature.face;  // a shipped drawing (``faces``), never a learner's text
      head.appendChild(face);
    }
    if (feature.guide) {
      const details = el("button", "omnia-btn omnia-sample-details", t("Details", "Chi tiết"));
      details.type = "button";
      details.addEventListener("click", function () { openGuide(pane, feature.id); });
      head.appendChild(details);
    }
    block.appendChild(head);
    const container = el("div", "omnia-config-fields");
    container.setAttribute("data-fields", feature.id);
    block.appendChild(container);
    sample.forms.push(featureForm(pane, container, feature));
    // Its one note type's settings are rows of the form: what is set elsewhere comes after them all.
    const foot = container.querySelector(".omnia-map-foot");
    if (foot) { block.appendChild(foot); }
    return block;
  }

  /**
   * Draw a feature's form into `container`, kept saved as it changes.
   * @param {!Element} pane
   * @param {!Element} container
   * @param {!Object} feature Its payload: id, fields.
   * @return {!Object} Its saver (`autoApply`).
   */
  function featureForm(pane, container, feature) {
    const fields = feature.fields || [];
    const form = buildForm(container, fields);
    const names = namesOf(fields);
    const open = sample;
    const face = container.previousElementSibling;
    followForm(face && face.querySelector(".omnia-face"), container, function () {
      return formValues(form);
    });
    const apply = autoApply(form, {
      save: function (values, done) {
        send("save-sample-feature", {feature: feature.id, values: values}, function (res) {
          done((res && res.error) || "");
          // A switch the feature refused to turn on: its form alone is drawn again as stored
          // (off), the focus back on the setting it was on; the other forms, and what they
          // still wait to save, stay as they are. The reason stays on screen (`refused`).
          const fresh = res && res.error && res.sample && sample === open &&
            (res.sample.features || []).filter(function (f) { return f.id === feature.id; })[0];
          if (fresh) {
            const key = focusedKey(container);
            apply.stop();
            open.forms[open.forms.indexOf(apply)] = featureForm(pane, container, fresh);
            refocus(container, key);
          }
        });
      },
      saved: function (before, after) {
        refuse(pane, "");
        toast(savedText(before, after, names), undoSampleFeature);
      },
      refused: function (reason) {
        refuse(pane, reason);
      },
    });
    return apply;
  }

  /** Take the last feature save back; the pane is drawn again from what Python answers. */
  function undoSampleFeature() {
    send("undo-sample-feature", {}, function (res) {
      if (!res) {
        return;
      }
      if (res.error) {
        toast(res.error);
        return;
      }
      if (res.sample) {
        showSample(res.sample);
      }
      toast(t("Undone", "Đã hoàn tác"));
    });
  }

  /**
   * Python's word on a sample after one of its buttons ran: its pane drawn again if it is the
   * one open, and its status re-stated on its overview row.
   * @param {!Object} payload As `openSample` takes it.
   */
  function showSample(payload) {
    const id = "sample:" + payload.id;  // i18n: keep (a pane id)
    if (sample && sample.id === id) {
      openSample(id, payload);
    } else {
      restateSample(payload);
    }
  }

  /**
   * Re-state a sample's status on its rows (the overview's, the Samples pane's), and the button
   * that status now points at and its newest change on its Samples row.
   * @param {!Object} payload
   */
  function restateSample(payload) {
    const primary = (payload.actions || []).filter(function (action) {
      return action.primary && action.enabled;
    })[0];
    withAttr(".omnia-frow", "data-sample", payload.id).forEach(function (row) {
      const text = row.querySelector(".omnia-frow-status-text");
      if (text) {
        text.textContent = payload.status.label;
      }
      const dot = row.querySelector(".omnia-tone-dot");
      if (dot) {
        dot.setAttribute("data-hue", payload.status.tone);
      }
      const news = row.querySelector(".omnia-frow-news");
      if (news) {
        news.textContent = payload.news || "";
        news.setAttribute("title", payload.news || "");
        news.hidden = !payload.news;
      }
      const button = row.querySelector(".omnia-frow-action");
      if (button) {
        button.hidden = !primary;
        button.textContent = primary ? primary.label : "";
        button.setAttribute("data-op", primary ? primary.op : "");
      }
    });
  }

  // A sample's button on its Samples row: the one its status points at, run as its pane's is.
  document.querySelectorAll(".omnia-frow-action").forEach(function (button) {
    button.addEventListener("click", function () {
      send("sample-action", {id: button.getAttribute("data-sample-id"),
                             op: button.getAttribute("data-op")}, null);
    });
  });

  /** Stop keeping the open sample's forms saved (they are being taken off the page). */
  function stopSample() {
    if (!sample) {
      return;
    }
    sample.forms.forEach(function (apply) { apply.stop(); });
    sample = null;
  }

  /** Save what the open sample's forms still hold, then take its pane's content off. */
  function leaveSample() {
    if (!sample) {
      return;
    }
    const open = sample;
    open.forms.forEach(function (apply) { apply.flush(); });
    stopSample();
    [".omnia-sample", ".omnia-sample-top"].forEach(function (selector) {
      const node = open.pane.querySelector(selector);
      if (node) {
        node.textContent = "";
      }
    });
    dropForms();
  }
