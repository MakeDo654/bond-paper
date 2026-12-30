/* Three things: the window's arrangement, the Unsubscribe Stamp and the Letter of Credit.
   Everything is read on this machine. The one request that leaves it is the unsubscribe you press. */
"use strict";
/* globals BondLib */

// Three columns and an open reading pane, set once on install. Later choices are the user's.
async function arrange() {
  for (const tab of await messenger.mailTabs.query({})) {
    await messenger.mailTabs.update(tab.tabId ?? tab.id, { layout: "vertical", messagePaneVisible: true }).catch(console.error);
  }
}

messenger.bondPaper.apply().then(async () => {
  const { arranged } = await messenger.storage.local.get("arranged");
  if (!arranged) {
    await arrange();
    await messenger.storage.local.set({ arranged: true });
  }
});

// The message list is built late and again for new tabs; apply() is safe to repeat.
messenger.mailTabs.onDisplayedFolderChanged.addListener(() => messenger.bondPaper.apply());
messenger.messageDisplay.onMessageDisplayed.addListener(() => messenger.bondPaper.apply());

async function bodyText(id) {
  const parts = await messenger.messages.listInlineTextParts(id).catch(() => []);
  const plain = parts.find(p => p.contentType === "text/plain");
  if (plain) {
    return plain.content;
  }
  const html = parts.find(p => p.contentType === "text/html");
  return html ? new DOMParser().parseFromString(html.content.replace(/<\/(p|div|tr|li)>|<br\s*\/?>/gi, "$&\n"), "text/html").body.textContent : "";
}

/** The first page of a search is enough: a hundred earlier letters. */
async function search(query) {
  const page = await messenger.messages.query(query);
  if (page.id) {
    messenger.messages.abortList(page.id).catch(() => {});
  }
  return page.messages;
}

async function known(email) {
  const found = await messenger.contacts.quickSearch(email).catch(() => []);
  return found.some(c => (c.properties.PrimaryEmail || "").toLowerCase() === email);
}

async function ownAddresses() {
  const accounts = await messenger.accounts.list();
  return new Set(accounts.flatMap(a => a.identities.map(i => i.email.toLowerCase())));
}

/* ---------- Letter of Credit: a familiar name at a new address, or a changed IBAN ---------- */

async function judge(message) {
  const { name, email } = BondLib.mailbox(message.author);
  if (!email || (await ownAddresses()).has(email)) {
    return [];
  }
  const earlier = list => list.filter(m => m.id !== message.id && m.date < message.date && !m.junk);
  const fromHere = earlier(await search({ author: email })).filter(m => BondLib.mailbox(m.author).email === email);
  const warnings = [];

  let namesakes = [];
  const key = BondLib.nameKey(name);
  if (key.includes(" ") && !fromHere.length && !(await known(email))) { // a first name alone is shared by too many
    namesakes = earlier(await search({ author: name })).filter(m => {
      const other = BondLib.mailbox(m.author);
      return other.email !== email && BondLib.nameKey(other.name) === key;
    });
    if (namesakes.length) {
      const usual = BondLib.mailbox(namesakes[0].author).email;
      warnings.push({ title: "A familiar name at a new address", text: `Earlier mail from ${name} came from ${usual}. This one comes from ${email}.` });
    }
  }

  const now = BondLib.ibans(BondLib.unquoted(await bodyText(message.id)));
  if (now.length) {
    const before = new Set();
    for (const m of (fromHere.length ? fromHere : namesakes).sort((a, b) => b.date - a.date).slice(0, 25)) {
      BondLib.ibans(BondLib.unquoted(await bodyText(m.id))).forEach(i => before.add(i));
    }
    const fresh = now.filter(i => !before.has(i));
    if (before.size && fresh.length) {
      warnings.push({ title: "The IBAN has changed", text: `Now ${fresh.join(", ")}. Before: ${[...before].slice(0, 3).join(", ")}. Confirm by phone before you pay, on a number you already have.` });
    }
  }
  return warnings;
}

messenger.runtime.onMessage.addListener((request, sender) => {
  if (request.cmd === "verdict" && sender.tab) {
    return messenger.messageDisplay.getDisplayedMessage(sender.tab.id).then(m => (m ? judge(m) : []));
  }
  if (request.cmd === "stamp") {
    return stamp(request.tabId);
  }
  if (request.cmd === "unsubscribe") {
    return leave(request.tabId);
  }
  return undefined;
});

messenger.messageDisplayScripts.register({ js: [{ file: "warning.js" }] });

/* ---------- Unsubscribe Stamp ---------- */

async function offer(message) {
  if (!message || message.junk) { // a junk sender learns from any answer that the address is read
    return null;
  }
  const full = await messenger.messages.getFull(message.id).catch(() => null);
  return full && BondLib.unsubscribe(full.headers);
}

const monthAgo = () => new Date(Date.now() - 30 * 86400e3);
const monthly = async email => (await search({ author: email, fromDate: monthAgo() }))
  .filter(m => BondLib.mailbox(m.author).email === email).length;

async function stamp(tabId) {
  const message = await messenger.messageDisplay.getDisplayedMessage(tabId);
  const way = await offer(message);
  if (!way) {
    return null;
  }
  const { name, email } = BondLib.mailbox(message.author);
  const { senders = {}, left = {} } = await messenger.storage.local.get(["senders", "left"]);
  const floods = [];
  for (const [address, who] of Object.entries(senders)) {
    floods.push({ who, email: address, count: await monthly(address), left: !!left[address] });
  }
  floods.sort((a, b) => b.count - a.count);
  return { who: name || email, email, kind: way.kind, host: way.kind === "mail" ? way.url.slice(7).split("?")[0] : new URL(way.url).host,
    count: await monthly(email), left: left[email] || null, floods: floods.filter(f => f.count).slice(0, 5) };
}

async function leave(tabId) {
  const message = await messenger.messageDisplay.getDisplayedMessage(tabId);
  const way = await offer(message);
  if (!way) {
    return { ok: false, text: "This message offers no way out." };
  }
  const { email } = BondLib.mailbox(message.author);
  let text;
  if (way.kind === "one-click") {
    const answer = await fetch(way.url, { method: "POST", credentials: "omit", referrerPolicy: "no-referrer",
      headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: "List-Unsubscribe=One-Click" }).catch(() => null);
    if (!answer || !answer.ok) {
      return { ok: false, text: `The sender's server did not accept it${answer ? ` (${answer.status})` : ""}.` };
    }
    text = "Unsubscribed. The sender's server accepted it.";
  } else if (way.kind === "page") {
    await messenger.windows.openDefaultBrowser(way.url);
    return { ok: true, text: "Their page is open in your browser. Finish there." };
  } else {
    const url = new URL(way.url);
    await messenger.compose.beginNew({ to: decodeURIComponent(url.pathname), subject: url.searchParams.get("subject") || "unsubscribe",
      plainTextBody: url.searchParams.get("body") || "unsubscribe", isPlainText: true });
    return { ok: true, text: "A mail is ready. Press Send to unsubscribe." };
  }
  const { left = {} } = await messenger.storage.local.get("left");
  left[email] = new Date().toISOString().slice(0, 10);
  await messenger.storage.local.set({ left });
  return { ok: true, text };
}

messenger.messageDisplayAction.disable();
messenger.messageDisplay.onMessageDisplayed.addListener(async (tab, message) => {
  if (!(await offer(message))) {
    return messenger.messageDisplayAction.disable(tab.id);
  }
  const { name, email } = BondLib.mailbox(message.author);
  const { senders = {} } = await messenger.storage.local.get("senders");
  if (!senders[email]) {
    senders[email] = name || email;
    await messenger.storage.local.set({ senders });
  }
  return messenger.messageDisplayAction.enable(tab.id);
});
