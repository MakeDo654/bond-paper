/* Pure functions, shared by the background page, the experiment and test/lib.test.js. */
"use strict";

var BondLib = (() => {
  const unquoted = text => String(text || "").split(/\r?\n/)
    .filter(line => !/^\s*>/.test(line)).join("\n")
    .split(/\n-- ?\n|\n-{2,} ?(?:Original Message|Ursprüngliche Nachricht) ?-{2,}|\n(?:On|Am) [^\n]{0,200}(?:wrote|schrieb)[^\n]{0,100}:\s*(?:\n|$)/i)[0];

  const preview = text => unquoted(text)
    .replace(/<?https?:\/\/\S+>?/g, "").replace(/\[image:[^\]]*\]/g, "")
    .replace(/[-=_*#]{3,}/g, " ").replace(/\s+/g, " ").trim().slice(0, 180);

  function mailbox(author) {
    const m = /^\s*"?(.*?)"?\s*<([^<>]+)>\s*$/.exec(author || "");
    const email = (m ? m[2] : author || "").trim().toLowerCase();
    return { name: m ? m[1].trim() : "", email };
  }

  const nameKey = name => String(name || "").normalize("NFKC").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim();

  function validIban(iban) {
    if (!/^[A-Z]{2}\d{2}[A-Z0-9]{11,30}$/.test(iban)) {
      return false;
    }
    let rest = 0;
    for (const c of iban.slice(4) + iban.slice(0, 4)) {
      const n = parseInt(c, 36);
      rest = (rest * (n > 9 ? 100 : 10) + n) % 97;
    }
    return rest === 1;
  }

  function ibans(text) {
    const found = new Set();
    // Written solid or in blocks of four. A following word may be swallowed, so shorten until the check digits hold.
    for (const m of String(text || "").matchAll(/\b[A-Z]{2}\d{2}(?:[ \u00a0]?[A-Z0-9]){11,30}/g)) {
      let s = m[0].replace(/[ \u00a0]/g, "");
      while (s.length >= 15 && !validIban(s)) {
        s = s.slice(0, -1);
      }
      if (s.length >= 15) {
        found.add(s);
      }
    }
    return [...found];
  }

  /** headers: as messages.getFull gives them, lower-case names with arrays of values. */
  function unsubscribe(headers) {
    const list = ((headers && headers["list-unsubscribe"]) || []).join(",");
    const links = [...list.matchAll(/<([^>]+)>/g)].map(m => m[1].replace(/\s+/g, ""));
    const https = links.find(l => /^https:\/\//i.test(l));
    const mailto = links.find(l => /^mailto:/i.test(l));
    const oneClick = /List-Unsubscribe=One-Click/i.test(((headers && headers["list-unsubscribe-post"]) || []).join(""));
    if (https && oneClick) {
      return { kind: "one-click", url: https };
    }
    if (mailto) {
      return { kind: "mail", url: mailto };
    }
    return https ? { kind: "page", url: https } : null;
  }

  return { unquoted, preview, mailbox, nameKey, validIban, ibans, unsubscribe };
})();
if (typeof module !== "undefined") {
  module.exports = BondLib;
}
