#!/usr/bin/env python3
"""Install or remove Bond Paper. Close Thunderbird first.

  python3 install.py [--profile DIR]           install (safe to run again)
  python3 install.py remove [--profile DIR]    put everything back
"""
import argparse
import configparser
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BEGIN, END = "/* bondpaper begin */", "/* bondpaper end */"
PREFS = {
    "toolkit.legacyUserProfileCustomizations.stylesheets": True,
    "mail.openMessageBehavior": 1,      # a double click reuses one window; the default 2 opens a tab each time
    "mail.pane_config.dynamic": 2,      # three columns
    "mail.threadpane.listview": 0,      # two-line cards, not a table
    "mailnews.default_sort_type": 18,   # date
    "mailnews.default_sort_order": 2,   # newest first
    "mailnews.default_view_flags": 1,   # conversations grouped
    "mail.addressDisplayFormat": 2,     # names without <address> in the list
    "mail.fixed_width_messages": False, # plain text in a proportional face
    "extensions.activeThemeID": "thunderbird-compact-light@mozilla.org",
}
MAIN = "chrome://messenger/content/messenger.xhtml"
LAYOUT = {  # the reading pane and the list header are on
    "messagepaneboxwrapper": {"collapsed": "false", "width": None},
    "threadPaneHeader": {"hidden": "false"},
}


def default_profile():
    roots = [Path.home() / ".thunderbird", Path.home() / "Library/Thunderbird",
             Path(os.environ.get("APPDATA", "/nonexistent")) / "Thunderbird",
             Path.home() / "snap/thunderbird/common/.thunderbird",
             Path.home() / ".var/app/org.mozilla.Thunderbird/.thunderbird"]
    for root in roots:
        ini = configparser.ConfigParser()
        if not ini.read(root / "profiles.ini"):
            continue
        picks = [ini[s]["Default"] for s in ini.sections() if s.startswith("Install") and "Default" in ini[s]]
        picks += [ini[s]["Path"] for s in ini.sections() if ini[s].get("Default") == "1"]
        picks += [ini[s]["Path"] for s in ini.sections() if "Path" in ini[s]]
        if picks:
            return root / picks[0]
    sys.exit("No Thunderbird profile found. Name it with --profile.")


def running(profile):
    lock = profile / "lock"  # Linux and macOS: a link to "host:+pid"
    if lock.is_symlink():
        pid = os.readlink(lock).rsplit("+", 1)[-1]
        try:
            os.kill(int(pid), 0)
            return True
        except (ValueError, ProcessLookupError):
            return False
    if os.name == "nt" and (profile / "parent.lock").exists():
        try:
            (profile / "parent.lock").unlink()
        except OSError:
            return True
    return False


def write(path, text):
    tmp = path.with_name(path.name + ".bondpaper-tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def read(path):
    return path.read_text(encoding="utf-8") if path.exists() else ""


def set_prefs(profile, values):
    """values: {name: raw line or None}. Returns the lines they replaced."""
    path, old, keep = profile / "prefs.js", {k: None for k in values}, []
    for line in read(path).splitlines():
        name = next((k for k in values if line.startswith(f'user_pref("{k}",')), None)
        if name:
            old[name] = line
        else:
            keep.append(line)
    keep += [line for line in values.values() if line]
    write(path, "\n".join(keep) + "\n")
    return old


def strip_block(text):
    if BEGIN in text and END in text:
        return text[:text.index(BEGIN)] + text[text.index(END) + len(END):].lstrip("\n")
    return text


def install(profile):
    chrome, backup = profile / "chrome", profile / "bondpaper.backup.json"
    chrome.mkdir(exist_ok=True)
    shutil.rmtree(chrome / "bondpaper", ignore_errors=True)
    shutil.copytree(HERE / "theme", chrome / "bondpaper")
    for name in ("userChrome.css", "userContent.css"):
        rest = strip_block(read(chrome / name))  # @import has to come first
        write(chrome / name, f'{BEGIN}\n@import url("bondpaper/{name}");\n{END}\n{rest}')

    old_prefs = set_prefs(profile, {k: f'user_pref("{k}", {json.dumps(v)});' for k, v in PREFS.items()})
    store = profile / "xulstore.json"
    data = json.loads(read(store) or "{}")
    old_layout = {}
    for element, attrs in LAYOUT.items():
        node = data.setdefault(MAIN, {}).setdefault(element, {})
        old_layout[element] = {a: node.get(a) for a in attrs}
        apply_attrs(node, attrs)
    write(store, json.dumps(data))
    if not backup.exists():  # keep the values from before the first install
        write(backup, json.dumps({"prefs": old_prefs, "layout": old_layout}, indent=1))
    print(f"Bond Paper installed in {profile}. Start Thunderbird.")


def apply_attrs(node, attrs):
    for name, value in attrs.items():
        if value is None:
            node.pop(name, None)
        else:
            node[name] = value


def remove(profile):
    chrome, backup = profile / "chrome", profile / "bondpaper.backup.json"
    for name in ("userChrome.css", "userContent.css"):
        if (chrome / name).exists():
            rest = strip_block(read(chrome / name))
            if rest.strip():
                write(chrome / name, rest)
            else:
                (chrome / name).unlink()
    shutil.rmtree(chrome / "bondpaper", ignore_errors=True)
    if backup.exists():
        saved = json.loads(read(backup))
        set_prefs(profile, saved["prefs"])
        data = json.loads(read(profile / "xulstore.json") or "{}")
        for element, attrs in saved["layout"].items():
            apply_attrs(data.setdefault(MAIN, {}).setdefault(element, {}), attrs)
        write(profile / "xulstore.json", json.dumps(data))
        backup.unlink()
    print(f"Bond Paper removed from {profile}.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", nargs="?", choices=["install", "remove"], default="install")
    ap.add_argument("--profile", type=Path)
    args = ap.parse_args()
    target = args.profile or default_profile()
    if not target.is_dir():
        sys.exit(f"No such profile: {target}")
    if running(target):
        sys.exit("Thunderbird is running. Quit it first, then run this again.")
    (install if args.action == "install" else remove)(target)
