/* Why an Experiment: no WebExtension API can style the mail window or choose where a
   double-clicked message opens. It does those two things and nothing else. */
"use strict";
/* globals ExtensionCommon, Services, Cc, Ci */

const SHEETS = ["theme/userChrome.css", "theme/userContent.css"];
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

this.bondPaper = class extends ExtensionCommon.ExtensionAPI {
  sheets() {
    const service = Cc["@mozilla.org/content/style-sheet-service;1"].getService(Ci.nsIStyleSheetService);
    return { service, uris: SHEETS.map(p => Services.io.newURI(this.extension.rootURI.resolve(p))) };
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
    Services.obs.notifyObservers(null, "startupcache-invalidate");
  }
};
