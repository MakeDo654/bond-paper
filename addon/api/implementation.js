/* Why an Experiment: no WebExtension API can style the mail window, choose where a
   double-clicked message opens, or add a line to the message list. */
"use strict";

/* globals ExtensionCommon, Services, ChromeUtils, Cc, Ci */

const SHEETS = ["chrome://bondpaper/content/userChrome.css", "chrome://bondpaper/content/userContent.css"];
const SAVED = "extensions.bondpaper.saved";
const PREFS = {
  "mail.openMessageBehavior": 1,   // one reused window, not a new tab
  "mail.threadpane.listview": 0,   // cards
  "mailnews.default_sort_type": 18,
  "mailnews.default_sort_order": 2,
  "mailnews.default_view_flags": 1,
  "mail.addressDisplayFormat": 2,
  "mail.fixed_width_messages": false,
};

const getPref = name => Services.prefs.getPrefType(name) === Services.prefs.PREF_BOOL
  ? Services.prefs.getBoolPref(name) : Services.prefs.getIntPref(name);
const setPref = (name, value) => typeof value === "boolean"
  ? Services.prefs.setBoolPref(name, value) : Services.prefs.setIntPref(name, value);

/* ---------- preview lines in the message cards ---------- */

const { MsgHdrToMimeMessage } = ChromeUtils.importESModule("resource:///modules/gloda/MimeMessage.sys.mjs");

function previews(lib) {
  const cache = new Map();   // "folder#key" -> text
  const waiting = new Map(); // "folder#key" -> [callbacks]
  const patched = new Map(); // about:3pane window -> original _fillRow

  function read(hdr, id, done) {
    if (cache.has(id)) {
      return done(cache.get(id));
    }
    if (waiting.has(id)) {
      return waiting.get(id).push(done);
    }
    const finish = text => {
      cache.set(id, text);
      if (cache.size > 2000) {
        cache.delete(cache.keys().next().value);
      }
      (waiting.get(id) || []).forEach(f => f(text));
      waiting.delete(id);
    };
    waiting.set(id, [done]);
    // A list must never make an IMAP server send messages.
    if (hdr.folder.server.type === "imap" && !(hdr.flags & Ci.nsMsgMessageFlags.Offline)) {
      return finish(lib.preview(hdr.getStringProperty("preview")));
    }
    try {
      MsgHdrToMimeMessage(hdr, null, (_hdr, mime) => {
        let text = "";
        try {
          if (mime && !mime.isEncrypted) {
            text = lib.preview(mime.coerceBodyToPlaintext(hdr.folder));
          }
        } catch (e) {
          console.warn(e);
        }
        finish(text);
      }, true, { examineEncryptedParts: false, partsOnDemand: true });
    } catch (e) {
      finish("");
    }
    return undefined;
  }

  function fill(win, row) {
    const last = row.querySelector(".thread-card-last-row");
    if (!last) {
      return;
    }
    let line = last.querySelector(".bond-preview");
    if (!line) {
      line = win.document.createElement("span");
      line.className = "bond-preview";
      last.querySelector(".sort-header-details").after(line);
    }
    let hdr = null;
    try {
      if (!row.matches('[data-properties~="dummy"]')) {
        hdr = win.gDBView.getMsgHdrAt(row._index);
      }
    } catch (e) {}
    const id = hdr ? `${hdr.folder.URI}#${hdr.messageKey}` : "";
    line.dataset.id = id;
    line.textContent = "";
    if (hdr) {
      read(hdr, id, text => {
        if (line.dataset.id === id) {
          line.textContent = text;
        }
      });
    }
  }

  function patch(win) {
    const card = win?.customElements?.get("thread-card");
    if (!card || patched.has(win)) {
      return;
    }
    const original = card.prototype._fillRow;
    patched.set(win, original);
    card.prototype._fillRow = function () {
      original.call(this);
      fill(win, this);
    };
    win.document.getElementById("threadTree")?.invalidate();
  }

  function scan() {
    for (const window of Services.wm.getEnumerator("mail:3pane")) {
      for (const tab of window.document.getElementById("tabmail")?.tabInfo || []) {
        patch(tab.chromeBrowser?.contentWindow);
      }
    }
  }

  function stop() {
    for (const [win, original] of patched) {
      if (!win.closed) {
        win.customElements.get("thread-card").prototype._fillRow = original;
        win.document.querySelectorAll(".bond-preview").forEach(n => n.remove());
      }
    }
  }

  return { scan, stop };
}

this.bondPaper = class extends ExtensionCommon.ExtensionAPI {
  sheets() {
    const service = Cc["@mozilla.org/content/style-sheet-service;1"].getService(Ci.nsIStyleSheetService);
    if (!this.chrome) {
      const startup = Cc["@mozilla.org/addons/addon-manager-startup;1"].getService(Ci.amIAddonManagerStartup);
      this.chrome = startup.registerChrome(Services.io.newURI("manifest.json", null, this.extension.rootURI),
        [["content", "bondpaper", "theme/"]]);
    }
    return { service, uris: SHEETS.map(p => Services.io.newURI(p)) };
  }

  getAPI() {
    return {
      bondPaper: {
        apply: async () => {
          const { service, uris } = this.sheets();
          for (const uri of uris) {
            if (!service.sheetRegistered(uri, service.USER_SHEET)) {
              service.loadAndRegisterSheet(uri, service.USER_SHEET);
            }
          }
          if (!this.previews) {
            const scope = {};
            Services.scriptloader.loadSubScript(this.extension.rootURI.resolve("lib.js"), scope);
            this.previews = previews(scope.BondLib);
          }
          this.previews.scan();
          if (!Services.prefs.prefHasUserValue(SAVED)) {
            const before = {};
            for (const name of Object.keys(PREFS)) {
              before[name] = Services.prefs.prefHasUserValue(name) ? getPref(name) : null;
            }
            Services.prefs.setStringPref(SAVED, JSON.stringify(before));
            for (const [name, value] of Object.entries(PREFS)) {
              setPref(name, value);
            }
          }
        },
      },
    };
  }

  onShutdown(isAppShutdown) {
    if (isAppShutdown) {
      return;
    }
    this.previews?.stop();
    const { service, uris } = this.sheets();
    for (const uri of uris) {
      if (service.sheetRegistered(uri, service.USER_SHEET)) {
        service.unregisterSheet(uri, service.USER_SHEET);
      }
    }
    if (Services.prefs.prefHasUserValue(SAVED)) {
      const before = JSON.parse(Services.prefs.getStringPref(SAVED));
      for (const [name, value] of Object.entries(before)) {
        if (value === null) {
          Services.prefs.clearUserPref(name);
        } else {
          setPref(name, value);
        }
      }
      Services.prefs.clearUserPref(SAVED);
    }
    this.chrome?.destruct();
    Services.obs.notifyObservers(null, "startupcache-invalidate");
  }
};
