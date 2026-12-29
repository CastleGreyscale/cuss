#!/usr/bin/env python3
"""pushsite: put a website folder live over SSH, one command per site.

    pushsite                 which sites have changes waiting (no login needed)
    pushsite wtf             show what would change on wtf, ask, upload, check it's live
    pushsite wtf fuk         several sites; group names from the config work too
    pushsite wtf -n          only show what would change
    pushsite wtf -y          don't ask
    pushsite undo wtf        put back the files the last push replaced
    pushsite setup           first time: log in and check each site's folder

Sites live in ~/.config/pushsite/sites.toml; see tools/README.md.

What it does for you:
- Builds the site first if it has a build step. Your folder is never changed.
- Adds ?v=<hash> to the CSS, JS and images each page loads. Hosts tell browsers
  to keep those for weeks, so without it people see the new page with old styles.
- Refuses to upload into a folder the site's address isn't serving.
- Never deletes anything on the server, and keeps a copy of what it replaces.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
import tomllib
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

CONFIG = Path(os.environ.get("PUSHSITE_CONFIG", "~/.config/pushsite/sites.toml")).expanduser()
CACHE = Path(os.environ.get("XDG_CACHE_HOME", "~/.cache")).expanduser() / "pushsite"
BACKUPS = ".pushsite-backup"   # beside the site's folder on the server, so it's never served
EXCLUDE = ["README.md", "*.code-workspace", "*.scss", "*.map", "*.log", ".DS_Store", ".git*", "*~"]
ASSET = re.compile(r'\b(href|src)="([^"?#:]+\.(?:css|js|svg|png|jpe?g|webp|ico))(?:\?v=[^"]*)?"')
CHECKED = {".html", ".css", ".js", ".svg", ".json"}   # compared byte for byte once live


class Stop(Exception):
    """Something the person has to sort out; the message says what."""


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load() -> tuple[dict, dict]:
    if not CONFIG.exists():
        raise Stop(f"No config at {CONFIG}. See tools/README.md for an example.")
    cfg = tomllib.loads(CONFIG.read_text())
    sites = {}
    for name, s in cfg.get("sites", {}).items():
        sites[name] = {
            "name": name, "folder": Path(s["folder"]).expanduser(), "url": s["url"].rstrip("/") + "/",
            "remote": s["remote"].rstrip("/"), "server": s.get("server", cfg.get("server", "")),
            "key": s.get("key", cfg.get("key", "")), "build": s.get("build", []),
            "build_in": Path(s.get("build_in", s["folder"])).expanduser(),
            "exclude": EXCLUDE + cfg.get("exclude", []) + s.get("exclude", []),
        }
    return sites, cfg.get("groups", {})


# ---------------------------------------------------------------- the server

def ssh(site: dict) -> list[str]:
    # One shared connection, so a password or passphrase is asked for once.
    cmd = ["ssh", "-o", "ControlMaster=auto", "-o", "ControlPath=~/.ssh/pushsite-%C", "-o", "ControlPersist=120"]
    if site["key"]:
        cmd += ["-i", str(Path(site["key"]).expanduser()), "-o", "IdentitiesOnly=yes"]
    return cmd


def on_server(site: dict, script: str) -> str:
    # No server in the config means a folder on this machine (the tests use it).
    cmd = [*ssh(site), site["server"], script] if site["server"] else ["sh", "-c", script]
    r = subprocess.run(cmd, stdout=subprocess.PIPE, text=True, check=False)
    if r.returncode:
        raise Stop(f"Couldn't run a command on {site['server'] or 'this machine'}. Try: pushsite setup")
    return r.stdout.strip()


def rsync(site: dict, out: Path, *flags: str) -> list[str]:
    cmd = ["rsync", "-rlc", "--chmod=D755,F644", "--prune-empty-dirs", "--out-format=%i %n", *flags]
    cmd += [f"--exclude={x}" for x in site["exclude"]]
    if site["server"]:
        cmd += ["-e", shlex.join(ssh(site)), f"{out}/", f"{site['server']}:{site['remote']}/"]
    else:
        cmd += [f"{out}/", f"{site['remote']}/"]
    r = subprocess.run(cmd, stdout=subprocess.PIPE, text=True, check=False)
    if r.returncode:
        raise Stop(f"rsync failed (exit {r.returncode}); its message is above.")
    return r.stdout.splitlines()


def fetch(url: str) -> bytes | None:
    """The page as the public gets it, or None if there's no such page or site."""
    req = urllib.request.Request(url, headers={"User-Agent": "pushsite", "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read()
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        return None


def check_folder(site: dict) -> str:
    """Make sure the folder is the one the address serves. Returns 'live' or 'new'."""
    d = shlex.quote(site["remote"])
    got = on_server(site, f"cd {d} 2>/dev/null || {{ echo nofolder; exit 0; }}; "
                          "if [ -f index.html ]; then sha256sum < index.html; else echo noindex; fi")
    if got == "nofolder":
        raise Stop(f"There's no folder '{site['remote']}' on the server. Add the domain in the host's panel, "
                   f"or fix 'remote' for {site['name']} in {CONFIG}.")
    if got == "noindex":
        return "new"
    page = fetch(site["url"])
    if page is None:
        raise Stop(f"{site['url']} doesn't answer, so I can't tell whether '{site['remote']}' is its folder.")
    if sha(page) != got.split()[0]:
        raise Stop(f"'{site['remote']}' on the server isn't what {site['url']} is serving. "
                   f"Not uploading; check 'remote' for {site['name']} in {CONFIG}.")
    return "live"


# ---------------------------------------------------------------- this machine

def stamp(out: Path) -> None:
    for page in out.rglob("*.html"):
        def version(m: re.Match, page: Path = page) -> str:
            ref = urllib.parse.unquote(m[2])
            f = out / ref.lstrip("/") if ref.startswith("/") else page.parent / ref
            return f'{m[1]}="{m[2]}?v={sha(f.read_bytes())[:8]}"' if f.is_file() else m[0]
        old = page.read_bytes().decode("utf-8")
        new = ASSET.sub(version, old)
        if new != old:
            page.write_bytes(new.encode("utf-8"))


def stage(site: dict, out: Path) -> None:
    """The site exactly as it will go up, in a scratch folder."""
    if not (site["folder"] / "index.html").is_file():
        raise Stop(f"No index.html in {site['folder']}.")
    subprocess.run(["rsync", "-a", *(f"--exclude={x}" for x in site["exclude"]), f"{site['folder']}/", f"{out}/"], check=True)
    for cmd in site["build"]:
        r = subprocess.run([a.replace("{out}", str(out)) for a in shlex.split(cmd)], cwd=site["build_in"],
                           capture_output=True, text=True, check=False)
        if r.returncode:
            raise Stop(f"Build failed: {cmd}\n{(r.stdout + r.stderr).strip()[-2000:]}")
    stamp(out)


def git_note(folder: Path) -> str:
    def git(*a: str) -> str:
        return subprocess.run(["git", "-C", str(folder), *a], capture_output=True, text=True, check=False).stdout.strip()
    branch, dirty = git("branch", "--show-current"), git("status", "--short", "--", ".")
    notes = [f"on branch {branch}"] if branch not in ("", "main") else []
    if dirty:
        notes.append(f"{len(dirty.splitlines())} uncommitted")
    return f"  ({', '.join(notes)})" if notes else ""


def ask(question: str, yes: bool) -> bool:
    if yes:
        return True
    if not sys.stdin.isatty():
        raise Stop("Nobody to ask. Add -y to go ahead without asking.")
    return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")


def listing(title: str, files: list[str], most: int = 15) -> None:
    if files:
        print(f"  {title}: {len(files)}")
        for f in files[:most]:
            print(f"    {f}")
        if len(files) > most:
            print(f"    … and {len(files) - most} more")


# ---------------------------------------------------------------- commands

def push(site: dict, dry: bool, yes: bool) -> bool:
    print(f"\n{site['name']} → {site['url']}{git_note(site['folder'])}")
    CACHE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=CACHE, prefix=site["name"] + "-") as tmp:
        out = Path(tmp)
        stage(site, out)
        state = check_folder(site)
        # --delete is only ever used with --dry-run, to list what's on the server alone.
        plan = [line.split(" ", 1) for line in rsync(site, out, "--dry-run", "--delete")]
        files = [(flags, name) for flags, name in plan if flags[1:2] == "f" and flags[0] in "<>"]
        new = [n for f, n in files if "+++" in f]
        changed = [n for f, n in files if "+++" not in f]
        extra = [n.strip() for f, n in plan if f == "*deleting" and not n.endswith("/")]
        if not files:
            print("  Already live, nothing to upload.")
            return True
        if state == "new":
            print("  First upload: the folder has no index.html yet.")
        listing("New", new)
        listing("Changed", changed)
        listing("Only on the server, left alone", extra, most=5)
        if dry:
            return True
        if not ask("  Upload?", yes):
            print("  Left as it was.")
            return True
        when = time.strftime("%Y-%m-%d_%H%M%S")
        rsync(site, out, "--delay-updates", "--backup", f"--backup-dir=../{BACKUPS}/{site['name']}/{when}")
        bad = [n for n in ["index.html", *new, *changed]
               if Path(n).suffix in CHECKED and not n.startswith(".")
               and fetch(f"{site['url']}{urllib.parse.quote(n)}?check={when}") != (out / n).read_bytes()]
        if bad:
            listing("Uploaded, but the address isn't serving these yet", sorted(set(bad)))
            print(f"  Look at {site['url']}. To go back: pushsite undo {site['name']}")
            return False
        print(f"  Live and checked. To go back: pushsite undo {site['name']}")
        return True


def undo(site: dict, yes: bool) -> bool:
    print(f"\n{site['name']} → {site['url']}")
    check_folder(site)
    d = shlex.quote(site["remote"])
    base = f"../{BACKUPS}/{site['name']}"
    last = on_server(site, f"cd {d} && ls -1 {base} 2>/dev/null | grep -v undone | tail -1")
    if not last:
        print("  Nothing to undo.")
        return True
    b = shlex.quote(f"{base}/{last}")
    listing(f"Files from before the push of {last}", on_server(site, f"cd {d} && cd {b} && find . -type f").splitlines())
    if not ask("  Put them back?", yes):
        return True
    on_server(site, f"cd {d} && cp -a {b}/. . && mv {b} {b}.undone")
    print("  Put back. Files that push added are still there, unused.")
    return True


def status(sites: dict) -> bool:
    CACHE.mkdir(parents=True, exist_ok=True)
    for site in sites.values():
        with tempfile.TemporaryDirectory(dir=CACHE, prefix=site["name"] + "-") as tmp:
            out = Path(tmp)
            try:
                stage(site, out)
                if fetch(site["url"]) is None:
                    word = "not online yet"
                else:
                    pages = [p.relative_to(out).as_posix() for p in out.rglob("*.html")]
                    old = [p for p in pages if fetch(site["url"] + urllib.parse.quote(p)) != (out / p).read_bytes()]
                    word = f"changes waiting: {', '.join(sorted(old))}" if old else "up to date"
            except Stop as e:
                word = str(e)
        print(f"{site['name']:<10} {site['url']:<34} {word}{git_note(site['folder'])}")
    print("\nPages and the CSS, JS and images they load are compared. To upload: pushsite <name>")
    return True


def setup(sites: dict) -> bool:
    ok = True
    for server, key in dict.fromkeys((s["server"], s["key"]) for s in sites.values() if s["server"]):
        probe = ["ssh", "-o", "BatchMode=yes", *(["-i", str(Path(key).expanduser())] if key else []), server, "true"]
        if subprocess.run(probe, capture_output=True, check=False).returncode == 0:
            print(f"{server}: key login works.")
        elif ask(f"{server}: can't log in without a prompt: your key isn't there yet, or its "
                 "passphrase isn't unlocked. Add the key now? (asks for the server password once)", False):
            pub = ["-i", str(Path(key).expanduser()) + ".pub"] if key else []
            subprocess.run(["ssh-copy-id", *pub, server], check=False)
    for site in sites.values():
        try:
            print(f"{site['name']:<10} {'ready' if check_folder(site) == 'live' else 'ready, first upload'}")
        except Stop as e:
            ok = False
            print(f"{site['name']:<10} {e}")
    return ok


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="pushsite", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", nargs="*", help="site or group names, or: setup, undo <site>")
    ap.add_argument("-n", "--dry-run", action="store_true", help="only show what would change")
    ap.add_argument("-y", "--yes", action="store_true", help="don't ask")
    a = ap.parse_args(argv)
    try:
        sites, groups = load()
        if not a.what:
            return not status(sites)
        if a.what == ["setup"]:
            return not setup(sites)
        undoing, names = a.what[0] == "undo", a.what[1:] if a.what[0] == "undo" else a.what
        names = list(dict.fromkeys(n for w in names for n in (sites if w == "all" else groups.get(w, [w]))))
        unknown = [n for n in names if n not in sites]
        if unknown or not names:
            raise Stop(f"{'No site called ' + ', '.join(unknown) if unknown else 'Which site?'} "
                       f"Sites: {', '.join(sites)}. Groups: {', '.join([*groups, 'all'])}.")
    except Stop as e:
        print(e, file=sys.stderr)
        return 1
    failed = []
    for n in names:   # one site's trouble doesn't stop the others
        try:
            if not (undo(sites[n], a.yes) if undoing else push(sites[n], a.dry_run, a.yes)):
                failed.append(n)
        except Stop as e:
            print(f"  {e}", file=sys.stderr)
            failed.append(n)
    if failed:
        print(f"\nNot done: {', '.join(failed)}", file=sys.stderr)
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
