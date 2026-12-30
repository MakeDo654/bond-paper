/* Draws the Letter of Credit above a message. Styles are inline and !important inside a closed
   shadow root, so the mail underneath cannot restyle or hide it. */
"use strict";

messenger.runtime.sendMessage({ cmd: "verdict" }).then(warnings => {
  if (!warnings || !warnings.length) {
    return;
  }
  const host = document.createElement("bond-warning");
  host.setAttribute("data-count", warnings.length);
  host.style.cssText = ["display:block", "visibility:visible", "opacity:1", "position:sticky", "top:0", "z-index:2147483647",
    "margin:0 0 14px", "padding:0", "transform:none", "filter:none", "clip-path:none", "height:auto", "width:auto"]
    .map(rule => rule + " !important").join(";");
  const root = host.attachShadow({ mode: "closed" });
  for (const { title, text } of warnings) {
    const box = document.createElement("div");
    box.setAttribute("role", "alert");
    box.style.cssText = "font:14px/1.5 system-ui,sans-serif;color:#0f2218;background:#fbf1ee;border:3px double #9c1d30;padding:10px 14px;margin-bottom:6px;text-align:left";
    const head = document.createElement("div");
    head.style.cssText = "color:#9c1d30;font-weight:700;letter-spacing:.09em;text-transform:uppercase;font-size:11px";
    head.textContent = title;
    const line = document.createElement("div");
    line.textContent = text;
    box.append(head, line);
    root.append(box);
  }
  document.body.prepend(host);
});
