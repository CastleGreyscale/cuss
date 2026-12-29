# CUSS website

Static landing page for cuss-ai.io: one page that gives an overview of the whole family.
It's built from the sister sites (`../fuk/web`, `../dammit/web`, `../wtf/web`), with the same
structure, spacing and type. Its colours come from `docs/cuss_colors.md`. There's no build
step and nothing to install.

```bash
python3 -m http.server -d web 8080    # then open http://127.0.0.1:8080
```

| File | What |
|---|---|
| `index.html` | The page. Canonical, `og:url` and `og:image` assume `https://cuss-ai.io/`. |
| `css/header.css` | Header, nav and the **Apps** menu (the app sites' Sisters menu, with all four apps). |
| `css/landing.css` | Everything else. Tokens are at the top, then `.fuk` / `.dammit` / `.wtf` / `.ass`, which set `--c`, `--c-text` and `--c-a` for anything that belongs to one app. |
| `js/landing.js` | Reveal-on-scroll, the Apps menu, the install tabs and copy button, the hero's node graph, and `tieTail`, which keeps the last line of a text block from being one or two words. |
| `images/` | `cuss_wordmark.svg` (header, footer), `cuss_mark.svg` (same as `favicon.svg`), `og_img.png` (1200×630 link preview), `apps/` (the four app marks; see below). |

## Colour

The umbrella has no accent of its own. Buttons, ticks, focus rings and the Linux/Windows
switch are light grey (`#EDEDED` with `#161616` text). The four brand colours appear together
only as the CUSS brand: the wordmark, the hero's headline and blooms, and the dot rows. Anywhere
else a colour means that app: its card, its wires in the graph, its row in the status board.
Purple text is `#C084FC` and teal text `#2DD4BF`, the UI tints, for legibility on dark.

## The logo

`cuss_wordmark.svg` is the four letter paths from `assets/branding/cuss/cusslogo.svg`, which
are already outlines, so no font is shipped. They're filled with the brand colours from
`docs/cuss_colors.md` (`#773396`, `#27BCA8`, `#F7772B`, `#C6F135`); Brad's export uses close
variants (`#7D2F95`, `#27BCA8`, `#F6772A`, `#C9DA32`). The favicon puts the same four letters
in a 2×2 grid so it reads at 16 px. The @!$# mark in `cusslogo.vectorcraft` is a hidden layer
and isn't used. To change the logo, export it again from VectorCraft.

`og_img.png` was rendered with `rsvg-convert` from an SVG of the wordmark plus the tagline set in
DejaVu Sans.

## The app marks

All four follow DAMMIT's mark: the letters (or waveform) in the app's colour on a near-black
tile with 12% of that colour mixed in (`#0A0A0A` blended toward it). `dammit_mark.svg` is
DAMMIT's own, unchanged. `fuk_mark.svg` is the outlined FUK letters from the FUK site's
`fuk_sm.svg` in `#A855F7`, the doc's mark purple, since `#773396` is too dark on dark.
`wtf_mark.svg` and `ass_mark.svg` are their outlined letters in `#F7772B` and `#C6F135`.
The FUK, DAMMIT and WTF sites copy these into their Sisters menus (and WTF's favicon); copy
again from here when a mark changes. FUK's favicon is `fuk_mark.svg`.

## The node graph

The hero draws the apps, what comes into them (asset server, SFX library, photos and video)
and where they hand off (Nuke, Resolve, a DAW). A Nuke-style backdrop, "FUK Bridges", holds the
apps FUK works inside, each wired two-way and drawn thicker: Blender (works), PhotoCraft (beta)
and EffectCraft (planned), the last two from ArtCraft. Click a node, or one of the app
buttons, to see its wires and what each one carries. Solid wires work today, dashed is beta
(WTF → FUK: built, first real runs now), dotted is planned (everything ASS). The nodes and
wires, and their wording, are the `NODES` and `EDGES` tables (and `BACKDROP`) at the top of the graph code in
`js/landing.js`.

## Keeping it true

Everything on the page comes from the apps' own sites, READMEs and `cuss` itself. When one
of them changes, change it here too:

- **Status board and roadmap**: each app site's Status section. ASS's plan is
  `ai/ass/CUSS 3D capture app design spec.md`.
- **Install commands**: FUK's and DAMMIT's Get started sections.
- **`cuss.toml`**: the example in `cuss/config.py`'s docstring.
- **`doctor` output**: a real run of `cuss.doctor`'s shared checks (OS, GPU, driver, ffmpeg,
  port, Ollama) on an RTX 4090. Run them again if the format changes.
- **ASS**: its mark, `images/apps/ass_mark.svg`, is the outlined letters from
  `assets/branding/cuss/ass.svg` in lime on a dark tile, like WTF's. If it's renamed, change
  the Apps menu, the card, the graph, the status board, the footer and the keywords.
