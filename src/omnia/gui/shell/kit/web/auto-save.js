/**
 * @fileoverview A settings page drawn in a pane's frame that saves as it changes: `omniaAutoSave`.
 *
 * Prepended by a page that keeps its settings in a page of its own (Memory Stages, Note
 * Maintenance; gui/shell/kit/assets.auto_save). Such a page edits values that belong together (a
 * note type's whole setup), so each save sends the page's whole edit and Python judges it as one.
 * The settings window around it says how that went, as it does for every other pane (gui/shell/
 * settings 05-apply, 07-panel): a save in the toast with Undo, a change that was not kept (or a
 * setup that looks wrong) in the callout under the pane's header. The page reaches them through
 * `window.omniaHost`, given by its frame's bridge (gui/shell/kit/embedded/frames.py). A page
 * shown in a window of its own has none, and says it in its own status line instead.
 *
 * A text box waits for a pause in the typing (`later`); a pick, a tick or a press saves at once
 * (`now`). Only a change the learner made is sent: looking at a note type sends nothing. A change
 * that was not kept stays on screen and goes again with the next one, as the settings window's
 * forms do.
 */

/**
 * Keep a page's edit saved as it changes.
 * @param {{read: function(): !Object, send: function(!Object, function(*)),
 *     summary: function(!Object, !Object): string, status: ?Element}} how
 *     `read()` is the page's whole edit now; `send(edit, done)` posts it and calls `done` with
 *     Python's answer (`{saved, warning}`, or `{error}` when nothing was written);
 *     `summary(before, after)` is what the toast says a save changed; `status` is where a page
 *     in a window of its own says how a save went.
 * @return {{later: function(), now: function(), flush: function(function(boolean)=)}}
 */
function omniaAutoSave(how) {
  // Long enough that a word being typed is one save, short enough that leaving loses nothing.
  const DELAY_MS = 500;
  // The edit as it was last kept: what is compared with, and what the toast's words are
  // measured from.
  let kept = how.read();
  // A change the learner made that is not kept yet: waiting, being sent, or refused.
  let dirty = false;
  // The callout says a change was refused (it goes once that change is taken back).
  let refused = false;
  let timer = null;
  let inFlight = false;
  let waiting = [];

  /** @param {boolean} kept Whether everything is kept now (false: a change was refused). */
  function settle(kept) {
    const done = waiting;
    waiting = [];
    done.forEach(function (cb) { cb(kept); });
  }

  /**
   * Say how a save went: to the settings window around the page, else in its own status line.
   * @param {string} summary The toast's words, or "" for a change that was not kept.
   * @param {string} note What the callout says: why it was not kept, what looks wrong, or "".
   */
  function say(summary, note) {
    const host = window.omniaHost;
    if (host) {
      if (summary) {
        host.saved(summary, note);
      } else {
        host.refused(note);
      }
      return;
    }
    if (how.status) {
      how.status.textContent = note || summary;
      how.status.hidden = !(note || summary);
    }
  }

  const saver = {
    /** A change in a text box: saved once the typing pauses. */
    later: function () {
      dirty = true;
      window.clearTimeout(timer);
      timer = window.setTimeout(function () { saver.flush(); }, DELAY_MS);
    },
    /** A pick, a tick or a press: saved at once. */
    now: function () {
      dirty = true;
      saver.flush();
    },
    /**
     * Save now what is waiting, if anything; `then` runs once nothing is (saved or refused),
     * told whether everything is kept (false: a change was refused and is still on screen).
     * @param {function(boolean)=} then
     */
    flush: function (then) {
      window.clearTimeout(timer);
      timer = null;
      if (then) { waiting.push(then); }
      if (inFlight) {
        return;  // the answer to the save in flight comes back here, and goes again
      }
      const edit = how.read();
      if (dirty && JSON.stringify(edit) === JSON.stringify(kept)) {
        // Changed back to what is kept: nothing to send, and a refusal said is over.
        dirty = false;
        if (refused) {
          refused = false;
          say("", "");
        }
      }
      if (!dirty) {
        settle(true);
        return;
      }
      dirty = false;
      inFlight = true;
      how.send(edit, function (answer) {
        inFlight = false;
        if (answer && answer.saved) {
          refused = false;
          say(how.summary(kept, edit), answer.warning || "");
          kept = edit;
          saver.flush();  // a change made while this one was being saved
          return;
        }
        // Not kept: it stays on screen and goes again with the next change.
        dirty = true;
        refused = true;
        say("", (answer && answer.error) ||
          t("Not saved — see the Omnia log.", "Chưa lưu — xem log của Omnia."));
        settle(false);
      });
    },
  };
  return saver;
}
