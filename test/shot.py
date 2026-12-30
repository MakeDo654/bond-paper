#!/usr/bin/env python3
"""Headless test on the installed Thunderbird: a throwaway profile and HOME with made-up mail.
Installs Bond Paper, takes a screenshot, double-clicks a message three times and counts tabs
and windows, then removes the theme again. A running Thunderbird is left alone.

  python3 test/shot.py OUT.png              the mail window with the newest message open
  python3 test/shot.py OUT.png --all        also, next to OUT: empty.png, conversation.png,
                                            compose.png, message-window.png
  python3 test/shot.py OUT.png --scale 2    the same at two device pixels per pixel

  THUNDERBIRD=<binary> names another Thunderbird.
"""
import base64, json, os, shutil, socket, subprocess, sys, tempfile, time, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT = 28283
ARGS = sys.argv[1:]
ALL = "--all" in ARGS
ADDON = "--addon" in ARGS   # test the built .xpi in place of install.py
ADDON_ID = "bondpaper@makedo654.github.io"
SCALE = float(ARGS[ARGS.index("--scale") + 1]) if "--scale" in ARGS else 1
OUT = Path(next(a for a in ARGS if a.endswith(".png"))).resolve()
TB = os.environ.get("THUNDERBIRD") or shutil.which("thunderbird") or "/opt/apps/net.thunderbird.www/files/thunderbird/thunderbird"

tmp = Path(tempfile.mkdtemp(prefix="bondpaper"))
p = tmp / "p"
for d in ("Mail/pop.example.invalid", "Mail/Local Folders", "extensions"):
    (p / d).mkdir(parents=True)
subprocess.run([sys.executable, "-I", HERE / "gen-mails.py", p / "Mail/pop.example.invalid/Inbox"], check=True)
FEATURES = "--features" in ARGS   # mail that should trip the unsubscribe stamp and both warnings
if FEATURES:
    def mail(n, who, subject, body, date, extra=""):
        return (f"From - Mon Jan 01 00:00:00 2026\nMessage-ID: <f{n}@t.invalid>\nDate: {date}\nFrom: {who}\nTo: me@example.com\n"
                f"Subject: {subject}\n{extra}Content-Type: text/plain; charset=utf-8\n\n{body}\n\n")
    with open(p / "Mail/pop.example.invalid/Inbox", "a") as box:
        box.write(mail(1, "Harbour Print Works <billing@harbourprint.example>", "Invoice 40", "Please pay to DE89 3704 0044 0532 0130 00.", "Mon, 02 Nov 2026 09:00:00 +0100"))
        box.write(mail(2, "Harbour Print Works <billing@harbourprint-pay.example>", "Invoice 41", "Please pay to GB82 WEST 1234 5698 7654 32 today.", "Tue, 29 Dec 2026 09:00:00 +0100"))
        box.write(mail(3, "The Weekly Ledger <news@ledger.example>", "Ledger weekly", "Ten items this week.", "Tue, 29 Dec 2026 08:00:00 +0100",
                       "List-Unsubscribe: <https://ledger.example/u/1>\nList-Unsubscribe-Post: List-Unsubscribe=One-Click\n"))
with zipfile.ZipFile(p / "extensions/test@bondpaper.invalid.xpi", "w") as z:
    for f in (HERE / "select").iterdir():
        z.write(f, f.name)
(p / "prefs.js").write_text('user_pref("mail.openMessageBehavior", 2);\n')
if ADDON:
    shutil.copy(str(next((HERE.parent / "dist").glob("*.xpi"))), str(p / "extensions" / (ADDON_ID + ".xpi")))
else:
    subprocess.run([sys.executable, "-I", HERE.parent / "install.py", "--profile", p], check=True)

ROOT = "mailbox://me@pop.example.invalid"
prefs = {
    "mail.accountmanager.accounts": "account1,account2", "mail.accountmanager.defaultaccount": "account1",
    "mail.accountmanager.localfoldersserver": "server2", "mail.account.account1.identities": "id1",
    "mail.account.account1.server": "server1", "mail.account.account2.server": "server2",
    "mail.identity.id1.fullName": "Alex Example", "mail.identity.id1.useremail": "me@example.com",
    "mail.identity.id1.valid": True, "mail.server.server1.type": "pop3",
    "mail.server.server1.hostname": "pop.example.invalid", "mail.server.server1.name": "Personal",
    "mail.server.server1.userName": "me", "mail.server.server1.directory-rel": "[ProfD]Mail/pop.example.invalid",
    "mail.server.server1.login_at_startup": False, "mail.server.server1.check_new_mail": False,
    "mail.server.server2.type": "none", "mail.server.server2.hostname": "Local Folders",
    "mail.server.server2.userName": "nobody", "mail.server.server2.name": "Local Folders",
    "mail.server.server2.directory-rel": "[ProfD]Mail/Local Folders",
    "xpinstall.signatures.required": False, "extensions.autoDisableScopes": 0,
    "mail.shell.checkDefaultClient": False, "mailnews.start_page.enabled": False,
    "mail.inappnotifications.enabled": False, "datareporting.policy.dataSubmissionPolicyBypassNotification": True,
    "mail.rights.version": 1, "app.update.auto": False, "marionette.port": PORT,
    # the made-up mailboxes next to the inbox get their roles
    "mail.identity.id1.fcc_folder": ROOT + "/Sent", "mail.identity.id1.fcc_folder_picker_mode": "1",
    "mail.identity.id1.draft_folder": ROOT + "/Drafts", "mail.identity.id1.drafts_folder_picker_mode": "1",
    "mail.identity.id1.archive_folder": ROOT + "/Archives", "mail.identity.id1.archives_folder_picker_mode": "1",
    "mail.server.server1.spamActionTargetAccount": ROOT, "mail.server.server1.moveOnSpam": True,
    "mail.identity.id1.compose_html": False, "mail.spellcheck.inline": False,
    # Settings the theme is drawn for and the installer should set as well: names without
    # addresses in the list, plain text in the reader's own proportional face.
    "mail.addressDisplayFormat": 2, "mail.fixed_width_messages": False,
}
if ADDON:   # the add-on has to set these itself
    del prefs["mail.addressDisplayFormat"], prefs["mail.fixed_width_messages"]
if SCALE != 1:
    prefs["layout.css.devPixelsPerPx"] = str(SCALE)
(p / "user.js").write_text("".join(f'user_pref("{k}", {json.dumps(v)});\n' for k, v in prefs.items()))

mid = 0
def recv(s):
    buf = b""
    while not buf.endswith(b":"):
        c = s.recv(1)
        if not c:
            raise EOFError
        buf += c
    n, data = int(buf[:-1]), b""
    while len(data) < n:
        data += s.recv(n - len(data))
    return json.loads(data)

def cmd(s, name, params=None):
    global mid
    mid += 1
    m = json.dumps([0, mid, name, params or {}]).encode()
    s.sendall(str(len(m)).encode() + b":" + m)
    r = recv(s)
    if r[2]:
        raise RuntimeError(f"{name}: {r[2].get('message')}")
    return r[3]

def js(s, script):
    return cmd(s, "WebDriver:ExecuteScript", {"script": script, "args": []}).get("value")

def shot(s, name):
    out = OUT if name is None else OUT.parent / name
    out.write_bytes(base64.b64decode(cmd(s, "WebDriver:TakeScreenshot", {"full": True, "hash": False})["value"]))
    print("screenshot:", out)

def window(s, kind, width=None, height=None):
    """Makes the chrome window of this type the one that scripts and screenshots mean."""
    handles = cmd(s, "WebDriver:GetWindowHandles")
    for h in handles if isinstance(handles, list) else handles.get("value", []):
        cmd(s, "WebDriver:SwitchToWindow", {"handle": h, "focus": False})
        if js(s, 'return document.documentElement.getAttribute("windowtype")') == kind:
            if width:
                cmd(s, "WebDriver:SetWindowRect", {"width": width, "height": height})
                time.sleep(1)
            return True
    return False

PANE = 'const win = document.getElementById("tabmail").currentAbout3Pane;'
COMPOSE = """
  const fields = Cc["@mozilla.org/messengercompose/composefields;1"].createInstance(Ci.nsIMsgCompFields);
  fields.to = "Clara Whitfield <clara@whitfield.example>";
  fields.cc = "Jonas Weber <jonas@example.net>";
  fields.subject = "Re: The proofs are back from the engraver";
  fields.body = "Dear Clara,\\n\\nThursday suits me well. I will be there at ten and bring the paper sample marked B.\\n\\nPlease thin the border chain as he suggests.\\n\\nBest,\\nAlex\\n";
  const params = Cc["@mozilla.org/messengercompose/composeparams;1"].createInstance(Ci.nsIMsgComposeParams);
  params.type = Ci.nsIMsgCompType.New; params.format = Ci.nsIMsgCompFormat.PlainText; params.composeFields = fields;
  MailServices.compose.OpenComposeWindowWithParams(null, params); return 1;"""

libs = Path(TB).resolve().parent
env = dict(os.environ, HOME=str(tmp), LD_LIBRARY_PATH=f"{libs}:{libs}/extranal/lib", MOZ_CRASHREPORTER_DISABLE="1",
           MOZ_REMOTE_ALLOW_SYSTEM_ACCESS="1", MOZ_HEADLESS_WIDTH="3200", MOZ_HEADLESS_HEIGHT="2200")
proc = subprocess.Popen([TB, "--headless", "-no-remote", "-profile", str(p), "--marionette"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
try:
    for _ in range(120):
        try:
            s = socket.create_connection(("127.0.0.1", PORT), timeout=90)
            break
        except OSError:
            time.sleep(0.5)
    else:
        sys.exit("Thunderbird did not start")
    recv(s)
    cmd(s, "WebDriver:NewSession", {"capabilities": {}})
    cmd(s, "Marionette:SetContext", {"value": "chrome"})
    cmd(s, "WebDriver:SetWindowRect", {"width": 1500, "height": 950})  # CSS pixels, whatever the scale
    time.sleep(12)
    js(s, PANE + "win.threadTree.focus(); return 1;")  # as after a click on the open message
    time.sleep(1)
    shot(s, None)
    if ALL:
        js(s, PANE + "win.threadTree.expandRowAtIndex(2); win.threadTree.selectedIndex = 3; return 1;")
        time.sleep(3)
        shot(s, "conversation.png")
        js(s, PANE + "win.threadTree.collapseRowAtIndex(2); win.threadTree.selectedIndex = -1; return 1;")
        time.sleep(2)
        shot(s, "empty.png")
        js(s, COMPOSE)
        time.sleep(6)
        if window(s, "msgcompose", 940, 700):
            shot(s, "compose.png")
            js(s, "window.close(); return 1;")
            time.sleep(1)
        window(s, "mail:3pane")
        js(s, PANE + "win.threadTree.selectedIndex = 0; return 1;")  # the double clicks below open what is selected
        time.sleep(2)
    PREFS_NOW = """return ["mail.openMessageBehavior", "mail.addressDisplayFormat"].map(n => n + "=" + Services.prefs.getIntPref(n, -1))
        .concat("fixed_width=" + Services.prefs.getBoolPref("mail.fixed_width_messages", true)).join(" ");"""
    if ADDON:
        print("add-on on:", js(s, PREFS_NOW))
    if FEATURES:
        def select(subject):
            print("select", subject, js(s, PANE + f"""
              for (let i = 0; i < win.gDBView.rowCount; i++) {{
                if (win.gDBView.getMsgHdrAt(i).mime2DecodedSubject === "{subject}") {{ win.threadTree.selectedIndex = i; win.threadTree.scrollToIndex(i, true); return i; }}
              }}
              return -1;"""))
            time.sleep(6)
        BANNER = PANE + """const b = win.messageBrowser.contentWindow.document.getElementById("messagepane").contentDocument;
          const w = b && b.querySelector("bond-warning"); return w ? Number(w.getAttribute("data-count")) : 0;"""
        STAMP = PANE + """const d = win.messageBrowser.contentWindow.document;
          const btn = [...d.querySelectorAll("toolbarbutton")].find(x => x.id.startsWith("bondpaper"));
          return btn ? (btn.disabled ? "disabled" : "enabled") : "missing";"""
        print("errors:", js(s, """return Services.console.getMessageArray().map(m => m.message).filter(m => /bondpaper/i.test(m)).slice(0,4);"""))
        print("fonts:", js(s, PANE + """const used = (el) => { const r = el.ownerDocument.createRange(); r.selectNodeContents(el);
            return [...InspectorUtils.getUsedFontFaces(r)].map(f => f.name + ' <' + (f.URI || 'system') + '>').join(', '); };
          const msg = win.messageBrowser.contentDocument;
          return [used(win.document.querySelector('#threadTree .sender')), used(win.document.querySelector('#threadPaneFolderName')), used(msg.querySelector('#expandedsubjectBox .headerValue') || msg.querySelector('#expandedsubjectBox'))];"""))
        print("previews:", js(s, PANE + 'return [...win.document.querySelectorAll(".bond-preview")].slice(0,4).map(n => n.textContent.slice(0,50));'))
        select("Invoice 41")
        print("warnings on Invoice 41:", js(s, BANNER), "| stamp:", js(s, STAMP))
        shot(s, "warning.png")
        select("Invoice 40")
        print("warnings on Invoice 40:", js(s, BANNER))
        select("Ledger weekly")
        print("warnings on newsletter:", js(s, BANNER), "| stamp:", js(s, STAMP))
        print("click stamp:", js(s, PANE + """const d = win.messageBrowser.contentWindow.document;
          const btn = [...d.querySelectorAll("toolbarbutton")].find(x => x.id.startsWith("bondpaper"));
          if (btn) btn.click(); return !!btn;"""))
        time.sleep(4)
        print("popup:", js(s, """const out = [];
          for (const w of Services.wm.getEnumerator(null)) {
            const walk = doc => { for (const b of doc.querySelectorAll("browser")) { try {
                const d = b.contentDocument; if (d?.location.href.endsWith("stamp.html")) out.push(d.body.innerText); else if (d) walk(d);
              } catch (e) {} } };
            walk(w.document);
          }
          return out.join(" / ") || "not readable";"""))
        shot(s, "stamp.png")
    for row in (0, 2, 3):
        print("double-click:", js(s, f"""
          const win = document.getElementById("tabmail").currentAbout3Pane;
          const el = win.document.getElementById("threadTree").getRowAtIndex({row});
          if (!el) return "no row";
          el.querySelector(".subject").dispatchEvent(new win.MouseEvent("dblclick", {{bubbles: true, button: 0}}));
          return "row {row}";"""))
        time.sleep(3)
    print("tabs:", js(s, 'return document.getElementById("tabmail").tabInfo.length'))
    print("message windows:", js(s, 'return [...Services.wm.getEnumerator("mail:messageWindow")].length'))
    if ALL and window(s, "mail:messageWindow", 980, 720):
        shot(s, "message-window.png")
    if ADDON:
        js(s, f"""const {{AddonManager}} = ChromeUtils.importESModule("resource://gre/modules/AddonManager.sys.mjs");
          AddonManager.getAddonByID("{ADDON_ID}").then(a => a.disable()); return 1;""")
        time.sleep(4)
        print("add-on off:", js(s, PREFS_NOW))
        shot(s, "addon-disabled.png")
    try:
        cmd(s, "Marionette:Quit", {"flags": ["eForceQuit"]})
    except (RuntimeError, OSError, EOFError):
        pass
finally:
    try:
        proc.wait(20)
    except subprocess.TimeoutExpired:
        proc.kill()
    time.sleep(1)
    if not ADDON:
        subprocess.run([sys.executable, "-I", HERE.parent / "install.py", "remove", "--profile", p])
        left = [x.name for x in (p / "chrome").iterdir()]
        print("after remove, chrome/ holds:", left, "| tab default restored:",
          'user_pref("mail.openMessageBehavior", 2);' in (p / "prefs.js").read_text())
    shutil.rmtree(tmp, ignore_errors=True)
