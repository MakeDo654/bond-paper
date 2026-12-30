// node test/lib.test.js
const assert = require("assert");
const L = require("../addon/lib.js");

assert.deepStrictEqual(L.mailbox('"Clara W." <Clara@Example.org>'), { name: "Clara W.", email: "clara@example.org" });
assert.deepStrictEqual(L.mailbox("a@b.de"), { name: "", email: "a@b.de" });
assert.strictEqual(L.preview("Hi there,\n\n> old\nsee https://x.example/y now\n-- \nSig"), "Hi there, see now");
assert.strictEqual(L.preview("Yes.\n\nOn Tue, Bob wrote:\n> no"), "Yes.");
assert.deepStrictEqual(L.ibans("IBAN: DE89 3704 0044 0532 0130 00 BIC COBADEFF"), ["DE89370400440532013000"]);
assert.deepStrictEqual(L.ibans("to GB82WEST12345698765432."), ["GB82WEST12345698765432"]);
assert.deepStrictEqual(L.ibans("ref DE00 3704 0044 0532 0130 00"), []);
assert.deepStrictEqual(L.ibans(L.unquoted("> DE89370400440532013000")), []);
const h = { "list-unsubscribe": ["<mailto:u@x.example>, <https://x.example/u>"] };
assert.strictEqual(L.unsubscribe(h).kind, "mail");
assert.deepStrictEqual(L.unsubscribe({ ...h, "list-unsubscribe-post": ["List-Unsubscribe=One-Click"] }), { kind: "one-click", url: "https://x.example/u" });
assert.strictEqual(L.unsubscribe({ "list-unsubscribe": ["<http://x.example/u>"] }), null);
assert.strictEqual(L.unsubscribe({}), null);
console.log("lib: ok");
