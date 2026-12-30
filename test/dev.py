#!/usr/bin/env python3
"""A design loop for Bond Paper: one headless Thunderbird that stays up while the CSS changes.

  python3 test/dev.py start [--scale 2]     start it (throwaway profile and HOME, made-up mail); stays in the foreground
  python3 test/dev.py reload                load theme/*.css again, straight from this checkout
  python3 test/dev.py shot OUT.png          screenshot of the window that has the focus of the test
  python3 test/dev.py js 'return 1 + 1'     run chrome JavaScript, print the result
  python3 test/dev.py quit

The theme is not installed here: the two stylesheets are registered as user sheets, which is
what userChrome.css and userContent.css are, so a change to a sheet or a picture shows without
a restart. test/shot.py stays the test of the real install.
A running Thunderbird of your own is left alone.
"""
import base64, json, os, shutil, socket, subprocess, sys, tempfile, time, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
THEME = HERE.parent / "theme"
PORT = 28291
STATE = Path(os.environ.get("BONDPAPER_DEV", tempfile.gettempdir())) / "bondpaper-dev"
SOCK = STATE / "sock"
TB = os.environ.get("THUNDERBIRD") or shutil.which("thunderbird") or "/opt/apps/net.thunderbird.www/files/thunderbird/thunderbird"

RELOAD = """
const sss = Components.classes["@mozilla.org/content/style-sheet-service;1"].getService(Components.interfaces.nsIStyleSheetService);
const top = Services.wm.getMostRecentWindow("mail:3pane");
for (const u of top.__bondpaper || []) {
  const uri = Services.io.newURI(u);
  if (sss.sheetRegistered(uri, sss.USER_SHEET)) sss.unregisterSheet(uri, sss.USER_SHEET);
}
top.__bondpaper = %s;
for (const u of top.__bondpaper) sss.loadAndRegisterSheet(Services.io.newURI(u), sss.USER_SHEET);
return top.__bondpaper.length;
"""


class Marionette:
    def __init__(self, port):
        for _ in range(240):
            try:
                self.s = socket.create_connection(("127.0.0.1", port), timeout=120)
                break
            except OSError:
                time.sleep(0.5)
        else:
            sys.exit("Thunderbird did not start")
        self.mid = 0
        self.recv()
        self.cmd("WebDriver:NewSession", {"capabilities": {}})
        self.cmd("Marionette:SetContext", {"value": "chrome"})

    def recv(self):
        buf = b""
        while not buf.endswith(b":"):
            c = self.s.recv(1)
            if not c:
                raise EOFError
            buf += c
        n, data = int(buf[:-1]), b""
        while len(data) < n:
            data += self.s.recv(n - len(data))
        return json.loads(data)

    def cmd(self, name, params=None):
        self.mid += 1
        m = json.dumps([0, self.mid, name, params or {}]).encode()
        self.s.sendall(str(len(m)).encode() + b":" + m)
        r = self.recv()
        if r[2]:
            raise RuntimeError(f"{name}: {r[2].get('message')}")
        return r[3]

    def js(self, script, args=None):
        return self.cmd("WebDriver:ExecuteScript", {"script": script, "args": args or []}).get("value")


def profile(tmp, scale):
    p = tmp / "p"
    for d in ("Mail/pop.example.invalid", "Mail/Local Folders", "extensions"):
        (p / d).mkdir(parents=True)
    subprocess.run([sys.executable, "-I", HERE / "gen-mails.py", p / "Mail/pop.example.invalid/Inbox"], check=True)
    with zipfile.ZipFile(p / "extensions/test@bondpaper.invalid.xpi", "w") as z:
        for f in (HERE / "select").iterdir():
            z.write(f, f.name)
    (p / "prefs.js").write_text("")
    subprocess.run([sys.executable, "-I", HERE.parent / "install.py", "--profile", p], check=True)
    shutil.rmtree(p / "chrome")  # the sheets come from the checkout, see RELOAD
    prefs = dict(TEST_PREFS, **{"marionette.port": PORT})
    if scale != 1:
        prefs["layout.css.devPixelsPerPx"] = str(scale)
    (p / "user.js").write_text("".join(f'user_pref("{k}", {json.dumps(v)});\n' for k, v in prefs.items()))
    return p


TEST_PREFS = {
    "mail.accountmanager.accounts": "account1,account2", "mail.accountmanager.defaultaccount": "account1",
    "mail.accountmanager.localfoldersserver": "server2", "mail.account.account1.identities": "id1",
    "mail.account.account1.server": "server1", "mail.account.account2.server": "server2",
    "mail.identity.id1.fullName": "Alex Example", "mail.identity.id1.useremail": "me@example.com",
    "mail.identity.id1.valid": True, "mail.identity.id1.compose_html": False, "mail.server.server1.type": "pop3",
    "mail.server.server1.hostname": "pop.example.invalid", "mail.server.server1.name": "Personal",
    "mail.server.server1.userName": "me", "mail.server.server1.directory-rel": "[ProfD]Mail/pop.example.invalid",
    "mail.server.server1.login_at_startup": False, "mail.server.server1.check_new_mail": False,
    "mail.server.server2.type": "none", "mail.server.server2.hostname": "Local Folders",
    "mail.server.server2.userName": "nobody", "mail.server.server2.name": "Local Folders",
    "mail.server.server2.directory-rel": "[ProfD]Mail/Local Folders",
    "xpinstall.signatures.required": False, "extensions.autoDisableScopes": 0,
    "mail.shell.checkDefaultClient": False, "mailnews.start_page.enabled": False,
    "mail.inappnotifications.enabled": False, "datareporting.policy.dataSubmissionPolicyBypassNotification": True,
    "mail.rights.version": 1, "app.update.auto": False, "mail.spellcheck.inline": False,
    "mail.compose.big_attachments.notify": False, "ui.prefersReducedMotion": 0,
    # the made-up mailboxes next to the inbox get their roles
    "mail.identity.id1.fcc_folder": "mailbox://me@pop.example.invalid/Sent", "mail.identity.id1.fcc_folder_picker_mode": "1",
    "mail.identity.id1.draft_folder": "mailbox://me@pop.example.invalid/Drafts", "mail.identity.id1.drafts_folder_picker_mode": "1",
    "mail.identity.id1.archive_folder": "mailbox://me@pop.example.invalid/Archives", "mail.identity.id1.archives_folder_picker_mode": "1",
    # what the installer should also set (see the report): names without addresses in the list, signs on the top strip
    "mail.addressDisplayFormat": 2, "toolbar.unifiedtoolbar.buttonstyle": 2, "mail.fixed_width_messages": False,
    "mail.server.server1.spamActionTargetAccount": "mailbox://me@pop.example.invalid", "mail.server.server1.moveOnSpam": True,
}


def launch(p, tmp):
    libs = Path(TB).resolve().parent
    env = dict(os.environ, HOME=str(tmp), LD_LIBRARY_PATH=f"{libs}:{libs}/extranal/lib",
               MOZ_CRASHREPORTER_DISABLE="1", MOZ_REMOTE_ALLOW_SYSTEM_ACCESS="1",
               MOZ_HEADLESS_WIDTH="3200", MOZ_HEADLESS_HEIGHT="2200")
    return subprocess.Popen([TB, "--headless", "-no-remote", "-profile", str(p), "--marionette"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)


def sheets():
    """A fresh copy of theme/ under a new name, so neither a sheet nor a picture comes from a cache."""
    live = STATE / "live"
    shutil.rmtree(live, ignore_errors=True)
    copy = live / str(int(time.time() * 1000))
    shutil.copytree(THEME, copy)
    return json.dumps([(copy / n).as_uri() for n in ("userChrome.css", "userContent.css")])


def serve(scale, width, height):
    STATE.mkdir(parents=True, exist_ok=True)
    if SOCK.exists():
        SOCK.unlink()
    tmp = Path(tempfile.mkdtemp(prefix="bondpaper-dev", dir=STATE))
    proc = launch(profile(tmp, scale), tmp)
    (STATE / "pid").write_text(str(proc.pid))
    try:
        m = Marionette(PORT)
        m.cmd("WebDriver:SetWindowRect", {"width": int(width), "height": int(height)})  # CSS pixels, whatever the scale
        m.js(RELOAD % sheets())
        srv = socket.socket(socket.AF_UNIX)
        srv.bind(str(SOCK))
        srv.listen(1)
        print("ready", flush=True)
        while True:
            c, _ = srv.accept()
            with c, c.makefile("rw") as f:
                req = json.loads(f.readline())
                try:
                    if req["do"] == "quit":
                        f.write(json.dumps({"ok": True}) + "\n")
                        break
                    if req["do"] == "reload":
                        out = m.js(RELOAD % sheets())
                    elif req["do"] == "js":
                        out = m.js(req["script"])
                    elif req["do"] == "window":  # switch to the chrome window of a type, e.g. msgcompose
                        handles = m.cmd("WebDriver:GetWindowHandles")
                        out = None
                        for h in handles if isinstance(handles, list) else handles.get("value", []):
                            m.cmd("WebDriver:SwitchToWindow", {"handle": h, "focus": False})
                            kind = m.js('return document.documentElement.getAttribute("windowtype")')
                            if kind == req["type"]:
                                out = kind
                                break
                    elif req["do"] == "rect":
                        out = m.cmd("WebDriver:SetWindowRect", {"width": int(req["w"]), "height": int(req["h"])})
                    elif req["do"] == "shot":
                        png = base64.b64decode(m.cmd("WebDriver:TakeScreenshot", {"full": True, "hash": False})["value"])
                        Path(req["out"]).write_bytes(png)
                        out = len(png)
                    else:
                        raise RuntimeError("unknown request")
                    f.write(json.dumps({"ok": True, "value": out}) + "\n")
                except Exception as e:  # the loop must outlive a bad script
                    f.write(json.dumps({"ok": False, "error": str(e)}) + "\n")
        try:
            m.cmd("Marionette:Quit", {"flags": ["eForceQuit"]})
        except (RuntimeError, OSError, EOFError):
            pass
    finally:
        try:
            proc.wait(20)
        except subprocess.TimeoutExpired:
            proc.kill()
        shutil.rmtree(tmp, ignore_errors=True)
        for f in (SOCK, STATE / "pid"):
            if f.exists():
                f.unlink()


def ask(req):
    c = socket.socket(socket.AF_UNIX)
    c.connect(str(SOCK))
    with c, c.makefile("rw") as f:
        f.write(json.dumps(req) + "\n")
        f.flush()
        r = json.loads(f.readline())
    if not r["ok"]:
        sys.exit("error: " + r["error"])
    return r.get("value")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "start":
        opt = dict(zip(a[1::2], a[2::2]))
        serve(float(opt.get("--scale", 1)), int(opt.get("--width", 1500)), int(opt.get("--height", 950)))
    elif a[0] == "shot":
        print(ask({"do": "shot", "out": str(Path(a[1]).resolve())}))
    elif a[0] == "js":
        print(json.dumps(ask({"do": "js", "script": a[1] if len(a) > 1 else sys.stdin.read()}), indent=1, ensure_ascii=False))
    elif a[0] == "window":
        print(ask({"do": "window", "type": a[1]}))
    elif a[0] == "rect":
        print(ask({"do": "rect", "w": int(a[1]), "h": int(a[2])}))
    else:
        print(ask({"do": a[0]}))
