"use strict";
const el = id => document.getElementById(id);

(async () => {
  const [tab] = await messenger.tabs.query({ active: true, currentWindow: true });
  const data = await messenger.runtime.sendMessage({ cmd: "stamp", tabId: tab.id });
  if (!data) {
    el("who").textContent = "No way out offered";
    return;
  }
  el("who").textContent = data.who;
  el("count").textContent = `${data.count} ${data.count === 1 ? "mail" : "mails"} in the last 30 days.` + (data.left ? ` You unsubscribed on ${data.left}.` : "");
  const go = el("go");
  go.textContent = { "one-click": "Unsubscribe", mail: "Write the unsubscribe mail", page: "Open their unsubscribe page" }[data.kind];
  el("note").textContent = `Goes to ${data.host}.`;
  go.hidden = false;
  go.addEventListener("click", async () => {
    go.disabled = true;
    const result = await messenger.runtime.sendMessage({ cmd: "unsubscribe", tabId: tab.id });
    el("note").textContent = result.text;
    go.disabled = result.ok;
  });
  for (const f of data.floods) {
    const li = document.createElement("li");
    li.className = f.left ? "left" : "";
    const name = document.createElement("span");
    name.textContent = f.who;
    name.title = f.email;
    const n = document.createElement("b");
    n.textContent = f.count;
    li.append(name, n);
    document.querySelector("ol").append(li);
  }
  el("floods").hidden = !data.floods.length;
})();
