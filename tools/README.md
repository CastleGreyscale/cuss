# pushsite

Puts a website folder live over SSH, one command per site.

```bash
pushsite                 # which sites have changes waiting (no login needed)
pushsite wtf             # show what would change, ask, upload, check it's live
pushsite platform        # a group of sites; "all" is every site
pushsite wtf -n          # only show what would change
pushsite undo wtf        # put back the files the last push replaced
pushsite setup           # first time: log in and check each site's folder
```

It never deletes anything on the server, never changes your own folder, and refuses to
upload into a folder that the site's address isn't serving. Replaced files are kept in
`.pushsite-backup/` beside the site's folder on the server.

Each push adds `?v=<hash>` to the CSS, JS and images a page loads, in the uploaded copy only,
so there's no version number to bump. Images that a script or stylesheet loads don't get one:
give those a new file name when the picture changes.

## Setting up

Needs Python 3.11+, `rsync` and `ssh`, and a host that allows SSH logins.

```bash
ln -s "$PWD/tools/pushsite.py" ~/.local/bin/pushsite
```

Sites are listed in `~/.config/pushsite/sites.toml`. It holds your login name, so keep it out of git.

```toml
server = "user@host"            # a site can have its own
key = "~/.ssh/id_ed25519"       # optional

[groups]
apps = ["one", "two"]

[sites.one]
folder = "~/code/one/web"       # must contain index.html
url = "https://one.example/"    # the address people end up on, after any redirect
remote = "one.example"          # the site's folder on the server
exclude = ["notes.txt"]         # optional; READMEs, logs, maps and .scss never go up

[sites.two]
folder = "~/code/two/public"
url = "https://two.example/"
remote = "two.example"
build_in = "~/code/two"         # optional: build into the upload, not into your folder
build = ["bun build ./src/main.tsx --outdir {out}/js"]
```
