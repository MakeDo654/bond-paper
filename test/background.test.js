// node test/background.test.js -- the background page against a made-up Thunderbird.
const assert = require("assert");
const fs = require("fs");
const vm = require("vm");

const day = 86400e3, now = Date.now();
const mail = [
  { id: 1, author: "News <n@x.example>", date: new Date(now - 2 * day) },
  { id: 2, author: "News <n@x.example>", date: new Date(now - day) },
];
const store = {}, posts = [], handlers = {};
const event = name => ({ addListener: f => (handlers[name] = f) });
let headers = { "list-unsubscribe": ["<https://x.example/u>"], "list-unsubscribe-post": ["List-Unsubscribe=One-Click"] };
const messenger = {
  bondPaper: { apply: async () => {} },
  storage: { local: { get: async k => Object.fromEntries([].concat(k).filter(x => x in store).map(x => [x, store[x]])), set: async o => Object.assign(store, o) } },
  mailTabs: { query: async () => [], onDisplayedFolderChanged: event("folder") },
  messages: { query: async () => ({ messages: mail }), getFull: async () => ({ headers }), listInlineTextParts: async () => [] },
  messageDisplay: { getDisplayedMessage: async () => mail[1], onMessageDisplayed: event("shown") },
  messageDisplayAction: { enable: async () => {}, disable: async () => {} },
  messageDisplayScripts: { register: async () => {} },
  runtime: { onMessage: event("message") },
  accounts: { list: async () => [] }, contacts: { quickSearch: async () => [] },
};
const context = vm.createContext({ messenger, console, URL, Date, fetch: async (url, o) => (posts.push([url, o.method, o.body]), { ok: true }) });
for (const file of ["lib.js", "background.js"]) {
  vm.runInContext(fs.readFileSync(`${__dirname}/../addon/${file}`, "utf8"), context);
}

(async () => {
  store.senders = { "n@x.example": "News" };
  const s = await handlers.message({ cmd: "stamp", tabId: 1 }, {});
  assert.deepStrictEqual([s.kind, s.host, s.count, s.floods.length], ["one-click", "x.example", 2, 1]);
  assert.strictEqual(posts.length, 0, "opening the stamp must send nothing");
  const r = await handlers.message({ cmd: "unsubscribe", tabId: 1 }, {});
  assert.ok(r.ok);
  assert.deepStrictEqual(posts, [["https://x.example/u", "POST", "List-Unsubscribe=One-Click"]]);
  assert.ok(store.left["n@x.example"]);
  mail[1].junk = true;
  assert.strictEqual(await handlers.message({ cmd: "stamp", tabId: 1 }, {}), null, "no stamp on junk");
  console.log("background: ok");
})().catch(e => { console.error(e); process.exit(1); });
