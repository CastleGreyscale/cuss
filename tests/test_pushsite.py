"""tools/pushsite.py against a stand-in host: a fake `ssh` that runs the command in a
local folder, and a web server serving that folder. The rsync and ssh command lines are
the real ones."""

import http.server
import importlib.util
import shutil
import sys
import threading
from functools import partial
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(sys.platform == "win32" or not shutil.which("rsync"), reason="needs rsync")

SCRIPT = Path(__file__).parent.parent / "tools" / "pushsite.py"
SSH = """#!/bin/sh
while :; do case "$1" in -o|-i|-l) shift 2;; -*) shift;; *) break;; esac; done
shift
cd "$FAKE_HOME" && exec sh -c "$*"
"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


@pytest.fixture
def host(tmp_path, monkeypatch):
    home, src, bin_ = tmp_path / "home", tmp_path / "src", tmp_path / "bin"
    for d in (home / "site.test", src / "css", bin_):
        d.mkdir(parents=True)
    (bin_ / "ssh").write_text(SSH)
    (bin_ / "ssh").chmod(0o755)
    (src / "index.html").write_text('<link href="./css/a.css"><a href="https://x.test/b.css">hi</a>')
    (src / "css/a.css").write_text("a{}")
    (src / "README.md").write_text("notes")
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=home / "site.test"))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    cfg = tmp_path / "sites.toml"
    cfg.write_text(f'server = "me@host"\n[groups]\nboth = ["site"]\n[sites.site]\nfolder = "{src}"\n'
                   f'url = "http://127.0.0.1:{srv.server_port}/"\nremote = "site.test"\n')
    monkeypatch.setenv("PATH", str(bin_), prepend=":")
    monkeypatch.setenv("FAKE_HOME", str(home))
    monkeypatch.setenv("PUSHSITE_CONFIG", str(cfg))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    spec = importlib.util.spec_from_file_location("pushsite", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    yield mod.main, src, home / "site.test", cfg
    srv.shutdown()


def test_push_stamps_assets_and_leaves_the_source_alone(host, capsys):
    main, src, live, _ = host
    before = (src / "index.html").read_text()
    assert main(["site", "-y"]) == 0
    page = (live / "index.html").read_text()
    assert './css/a.css?v=' in page and 'https://x.test/b.css"' in page
    assert not (live / "README.md").exists()
    assert (src / "index.html").read_text() == before
    assert "Live and checked" in capsys.readouterr().out
    assert main(["both", "-y"]) == 0
    assert "nothing to upload" in capsys.readouterr().out


def test_change_keeps_server_files_and_can_be_undone(host, capsys):
    main, src, live, _ = host
    main(["site", "-y"])
    old = (live / "index.html").read_text()
    (live / "share.png").write_text("only here")
    (src / "css/a.css").write_text("a{color:red}")
    assert main(["site", "-y"]) == 0
    out = capsys.readouterr().out
    assert "Only on the server, left alone: 1" in out and "share.png" in out
    assert (live / "share.png").read_text() == "only here"
    assert (live / "index.html").read_text() != old   # new hash, so browsers fetch the new CSS
    assert main(["undo", "site", "-y"]) == 0
    assert (live / "index.html").read_text() == old and (live / "css/a.css").read_text() == "a{}"
    assert not list(live.rglob(".pushsite*"))   # copies sit outside the served folder
    assert main(["undo", "site", "-y"]) == 0
    assert "Nothing to undo" in capsys.readouterr().out


def test_refuses_a_folder_the_address_does_not_serve(host, capsys):
    main, _, live, cfg = host
    main(["site", "-y"])
    other = live.parent / "other.test"
    other.mkdir()
    (other / "index.html").write_text("someone else's site")
    cfg.write_text(cfg.read_text().replace('remote = "site.test"', 'remote = "other.test"'))
    assert main(["site", "-y"]) == 1
    assert "isn't what" in capsys.readouterr().err
    assert [p.name for p in other.iterdir()] == ["index.html"]
    assert (other / "index.html").read_text() == "someone else's site"


def test_missing_folder_is_not_created(host, capsys):
    main, _, live, cfg = host
    cfg.write_text(cfg.read_text().replace('remote = "site.test"', 'remote = "nope.test"'))
    assert main(["site", "-y"]) == 1
    assert "no folder" in capsys.readouterr().err
    assert not (live.parent / "nope.test").exists()


def test_dry_run_and_no_answer_upload_nothing(host, monkeypatch):
    main, _, live, _ = host
    assert main(["site", "-n"]) == 0
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True, raising=False)
    monkeypatch.setattr("builtins.input", lambda _: "")
    assert main(["site"]) == 0
    assert not list(live.iterdir())


def test_build_goes_to_the_upload_not_the_source(host):
    main, src, live, cfg = host
    cfg.write_text(cfg.read_text() + "build = [\"sh -c 'echo built > {out}/app.js'\"]\n")
    assert main(["site", "-y"]) == 0
    assert (live / "app.js").read_text() == "built\n" and not (src / "app.js").exists()
    cfg.write_text(cfg.read_text().replace("echo built > {out}/app.js", "exit 3"))
    assert main(["site", "-y"]) == 1


def test_status(host, capsys):
    main, src, _, cfg = host
    main(["site", "-y"])
    capsys.readouterr()
    assert main([]) == 0
    assert "up to date" in capsys.readouterr().out
    (src / "css/a.css").write_text("b{}")
    main([])
    assert "changes waiting: index.html" in capsys.readouterr().out
    cfg.write_text(cfg.read_text().replace('url = "http://127.0.0.1:', 'url = "http://nowhere.invalid:'))
    main([])
    assert "not online yet" in capsys.readouterr().out
