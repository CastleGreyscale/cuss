/* CUSS landing page: header, reveal, Apps menu, copy buttons, the install
   tabs, and the hero's node graph of how work moves between the apps and
   the apps you finish in. Every wire is a handoff the apps make today,
   except the dashed (beta) and dotted (planned) ones, and the details panel
   says which. Keep the wording in step with each app's own site. */
(function () {
    'use strict';

    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    /* ---------------- header + reveal ---------------- */
    const header = document.querySelector('.site-header');
    const onScroll = () => header && header.classList.toggle('scrolled', window.scrollY > 8);
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();

    if ('IntersectionObserver' in window && !reduceMotion) {
        const io = new IntersectionObserver((entries) => {
            for (const e of entries) if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
        }, { rootMargin: '0px 0px -8% 0px' });
        document.querySelectorAll('.reveal').forEach((el) => io.observe(el));
    } else {
        document.querySelectorAll('.reveal').forEach((el) => el.classList.add('in'));
    }

    /* ---------------- no short last lines ----------------
       Ties the last few words of each text block together, so no line is left
       holding just one or two. It reads the copy as written, so edit it freely. */
    const tieTail = (el, minWords = 3, maxChars = 30) => {
        const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
        const nodes = [];
        while (walk.nextNode()) nodes.push(walk.currentNode);
        const text = nodes.map((n) => n.data).join('').trimEnd();
        let cut = text.length, words = 0;
        for (const t of [...text.matchAll(/\S+/g)].reverse()) {
            if (words >= minWords || (words && text.length - t.index > maxChars)) break;
            cut = t.index;
            if (/[\p{L}\p{N}]/u.test(t[0])) words++;   // an arrow isn't a word
        }
        let at = 0;
        for (const n of nodes) {
            const from = Math.max(0, cut - at);
            at += n.data.length;
            // Commands stay as they are: a no-break space would break them when pasted.
            if (from >= n.data.length || n.parentElement.closest('code')) continue;
            n.data = n.data.slice(0, from)
                + n.data.slice(from).replace(/\s+/g, '\u00a0').replace(/-(?=\w)/g, '-\u2060');
        }
    };
    document.querySelectorAll('main p, .ticks li > span, .roadmap li, .reqs small, .foot-brand p, .foot-base span, .sister em, .app-foot > span, .board-row > span, .graph-detail li')
        .forEach((el) => tieTail(el));

    /* ---------------- Apps menu ----------------
       Hover opens it on pointer devices (CSS). Click/keyboard toggles .open. */
    const sis = document.querySelector('.sisters');
    if (sis) {
        const btn = sis.querySelector('.sisters-btn');
        const set = (on) => { sis.classList.toggle('open', on); btn.setAttribute('aria-expanded', on); };
        btn.addEventListener('click', () => set(!sis.classList.contains('open')));
        document.addEventListener('click', (e) => { if (!sis.contains(e.target)) set(false); });
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && sis.classList.contains('open')) { set(false); btn.focus(); }
        });
    }

    /* ---------------- copy buttons + install tabs ---------------- */
    async function copyText(btn, text) {
        try {
            await navigator.clipboard.writeText(text);
            btn.textContent = 'Copied';
        } catch (_) {
            btn.textContent = 'Select & copy';
        }
        setTimeout(() => { btn.textContent = 'Copy'; }, 1600);
    }
    const cmds = (pre) => [...pre.querySelectorAll('[data-cmd]')].map((n) => n.textContent).join('\n');

    const term = document.getElementById('install-term');
    if (term) {
        const tabs = term.querySelectorAll('[data-os]');
        const panes = term.querySelectorAll('[data-os-pane]');
        const title = term.querySelector('[data-os-title]');
        const show = (os) => {
            tabs.forEach((b) => b.setAttribute('aria-pressed', b.dataset.os === os));
            panes.forEach((p) => { p.hidden = p.dataset.osPane !== os; });
            title.textContent = os === 'win' ? 'PowerShell' : 'bash';
        };
        tabs.forEach((b) => b.addEventListener('click', () => show(b.dataset.os)));
        if (/Windows/i.test(navigator.userAgent)) show('win');
        term.querySelector('[data-copy-os]').addEventListener('click', (e) => {
            copyText(e.currentTarget, cmds(term.querySelector('[data-os-pane]:not([hidden])')));
        });
    }

    /* =====================================================================
       The node graph
       ===================================================================== */
    const graph = document.getElementById('graph');
    if (!graph) return;
    const svg = graph.querySelector('.graph-svg');
    const detail = graph.querySelector('.graph-detail');
    const NS = 'http://www.w3.org/2000/svg';
    const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
    const intro = detail.innerHTML;

    /* kind: app | tool (where you finish) | src (what comes in).
       x, y is the centre in the 960 x 480 viewBox. bridge: the app hosts a
       CUSS panel (two-way, inside the app), drawn inside the Bridges backdrop. */
    const NODES = {
        server:  { kind: 'src',  x: 85,  y: 70,  name: 'Asset server', title: 'Your asset server',
                   text: 'Plates, renders and references on the facility\'s shares. WTF reads them and never writes to them.' },
        sfx:     { kind: 'src',  x: 85,  y: 300, name: 'SFX library', title: 'Your SFX library',
                   text: 'Your own sound-effects library, indexed where it sits. DAMMIT never moves or changes a file in it.' },
        camera:  { kind: 'src',  x: 85,  y: 395, name: 'Photos · video', title: 'Photos and phone video',
                   text: 'A photo set or a walk around with a phone, for ASS to reconstruct. Raspberry Pi camera rigs come later.' },

        wtf:     { kind: 'app', app: 'wtf', x: 300, y: 70, name: 'WTF', sub: 'finds the footage', title: 'WTF',
                   small: 'Wrangling Toolkit for Files', site: 'https://wtf-ai.io/', siteName: 'wtf-ai.io',
                   text: 'A media browser that knows a sequence is one shot, gaps and all. Search by what\'s in the picture or what was said, in 100+ languages. Play it from RAM through an ACES view, then make reviews, proxies and subtitles.' },
        fuk:     { kind: 'app', app: 'fuk', x: 490, y: 190, name: 'FUK', sub: 'makes the shots', title: 'FUK',
                   small: 'Framework for Unified Kreation', site: 'https://fuk-ai.io/', siteName: 'fuk-ai.io',
                   text: 'Image and video generation on your GPU, saved as versioned shots with depth, normal and matte passes in multi-layer 32-bit EXR.' },
        dammit:  { kind: 'app', app: 'dammit', x: 560, y: 305, name: 'DAMMIT', sub: 'makes the sound', title: 'DAMMIT',
                   small: 'Diffusion Audio Matching, Mixing & Indexing Toolkit', site: 'https://dammit-ai.io/', siteName: 'dammit-ai.io',
                   text: 'Splits an AI clip\'s scratch audio into sound events, finds each one in your SFX library, mixes to a loudness target and puts it back on the picture.' },
        ass:     { kind: 'app', app: 'ass', x: 300, y: 395, name: 'ASS', sub: 'will make it 3D', title: 'ASS', planned: true,
                   small: 'Asset & Scene Scanner',
                   text: 'Planned. A picture becomes a mesh, phone video becomes a Gaussian splat, and both land in Blender. The design spec is done; work starts after WTF v1.' },

        nuke:    { kind: 'tool', x: 875, y: 45,  name: 'Nuke', title: 'Nuke', text: 'Where the shots are comped.' },
        resolve: { kind: 'tool', x: 875, y: 115, name: 'Resolve', title: 'DaVinci Resolve', text: 'Edit, grade and finish. A direct bridge is on the roadmap.' },
        daw:     { kind: 'tool', x: 875, y: 185, name: 'Your DAW', title: 'Your DAW', text: 'Pro Tools, Reaper, Resolve\'s Fairlight: wherever the sound editor works.' },

        blender:     { kind: 'tool', bridge: true, x: 875, y: 300, name: 'Blender', title: 'Blender',
                       text: 'Modelling, layout, lighting and rendering. FUK\'s Blender Bridge works inside it, and ASS will hand it meshes and splats.' },
        photocraft:  { kind: 'tool', bridge: true, x: 875, y: 365, name: 'PhotoCraft', title: 'PhotoCraft',
                       small: 'ArtCraft\'s image editor', site: 'https://getartcraft.com/', siteName: 'getartcraft.com',
                       text: 'An open-source image editor. FUK\'s panel sits beside the canvas, so you stay in PhotoCraft while FUK generates.' },
        effectcraft: { kind: 'tool', bridge: true, planned: true, x: 875, y: 430, name: 'EffectCraft', title: 'EffectCraft',
                       small: 'ArtCraft\'s compositor', site: 'https://getartcraft.com/', siteName: 'getartcraft.com',
                       text: 'An open-source motion graphics and VFX compositor: layers, keyframes, effects, 3D cameras and a render queue. A FUK bridge for it is planned.' },
    };

    /* from/to are node ids, ports are the sides the wire leaves and enters
       (l r t b), with an optional offset fo along that side (x on top or bottom,
       y on left or right). */
    const EDGES = [
        { from: 'server', to: 'wtf', fp: 'r', tp: 'l', state: 'live',
          text: 'Browsed read-only. thumbd, a small service on the file server, makes the thumbnails next to the disks.' },
        { from: 'wtf', to: 'fuk', fp: 'b', tp: 'l', state: 'beta',
          text: 'SDR → HDR and Upres jobs, sent over the post-processing API. FUK does the GPU work and WTF brings the files back. Built; first real runs now.' },
        { from: 'wtf', to: 'nuke', fp: 'r', tp: 'l', state: 'live',
          text: 'Copy for Nuke: Read nodes with their frame ranges, ready to paste into the Node Graph.' },
        { from: 'wtf', to: 'resolve', fp: 'r', tp: 'l', state: 'live',
          text: 'Proxies in <code>Proxy/</code>, where Resolve links them, and subtitles beside the clip.' },
        { from: 'fuk', to: 'nuke', fp: 'r', fo: -18, tp: 'l', state: 'live',
          text: 'Multi-layer 32-bit EXR: beauty, depth, normals and cryptomattes from one generation.' },
        { from: 'fuk', to: 'resolve', fp: 'r', fo: -8, tp: 'l', state: 'live',
          text: 'EXR sequences and HLG masters drop straight onto the timeline.' },
        { from: 'fuk', to: 'blender', fp: 'r', fo: 6, tp: 'l', state: 'live', both: true, bridge: true,
          text: 'The Blender Bridge: your scene\'s depth and pose passes drive generation, with a live preview in the viewport. Camera moves drive VACE video.' },
        { from: 'fuk', to: 'photocraft', fp: 'r', fo: 15, tp: 'l', state: 'beta', both: true, bridge: true,
          text: 'The PhotoCraft Bridge: paint a mask or rough out a comp in PhotoCraft, generate in FUK, and the result comes back as a new layer.' },
        { from: 'fuk', to: 'effectcraft', fp: 'r', fo: 24, tp: 'l', state: 'planned', both: true, bridge: true,
          text: 'Planned: a FUK bridge inside EffectCraft, the way PhotoCraft has one, so a comp can ask FUK for a shot and get it back as a layer.' },
        { from: 'fuk', to: 'dammit', fp: 'b', fo: 20, tp: 't', state: 'live',
          text: 'Send a clip to DAMMIT. The finished sound comes back as <code>generated_dammit.mp4</code>, beside the clip, where FUK\'s gallery plays it.' },
        { from: 'sfx', to: 'dammit', fp: 'r', tp: 'l', state: 'live',
          text: 'Indexed once with CLAP and UCS categories, then searched by description. Built for 300k files.' },
        { from: 'dammit', to: 'daw', fp: 'r', tp: 'l', state: 'live',
          text: 'An <code>edit.aaf</code> with every library sound on its own clip, with handles. Checked in Resolve; Pro Tools testing now.' },
        { from: 'dammit', to: 'resolve', fp: 'r', tp: 'l', state: 'live',
          text: 'The mix muxed back onto the picture, video copied bit for bit, or the AAF opened in Resolve.' },
        { from: 'camera', to: 'ass', fp: 'r', tp: 'l', state: 'planned',
          text: 'Sharp frames pulled, cameras solved with COLMAP, a splat trained in Brush, cropped and exported as PLY.' },
        { from: 'fuk', to: 'ass', fp: 'b', fo: -50, tp: 't', state: 'planned', both: true,
          text: 'A FUK image becomes a mesh with TRELLIS.2. Later, a camera framed on the result sends depth and normals back to FUK.' },
        { from: 'ass', to: 'blender', fp: 'r', tp: 'l', state: 'planned',
          text: 'GLB, OBJ and PLY files. Blender 5.3 imports and renders splats natively.' },
    ];
    const STATE = { live: ['live', 'Works'], beta: ['beta', 'Beta'], planned: ['plan', 'Planned'] };

    const SIZE = { app: [150, 56], tool: [120, 40], src: [130, 40] };
    // The Bridges backdrop, Nuke style: a tinted box with a title, behind the host apps.
    const BACKDROP = { x: 798, y: 238, w: 154, h: 220, label: 'FUK BRIDGES' };
    for (const [id, n] of Object.entries(NODES)) {
        n.id = id;
        [n.w, n.h] = SIZE[n.kind];
    }
    const appOf = (n) => (n.kind === 'app' ? n.app : null);

    function port(n, side, off = 0) {
        switch (side) {
            case 'l': return [n.x - n.w / 2, n.y + off, -1, 0];   // on a side, off moves it down
            case 'r': return [n.x + n.w / 2, n.y + off, 1, 0];
            case 't': return [n.x + off, n.y - n.h / 2, 0, -1];
            default:  return [n.x + off, n.y + n.h / 2, 0, 1];
        }
    }
    function wire(e) {
        const a = NODES[e.from], b = NODES[e.to];
        let [x0, y0, dx0, dy0] = port(a, e.fp, e.fo);
        if (e.both) { x0 += dx0 * 7; y0 += dy0 * 7; }   // room for the head back into the source
        const [x3, y3, dx3, dy3] = port(b, e.tp, e.to_off);
        const k = Math.max(36, Math.hypot(x3 - x0, y3 - y0) * 0.45);
        const x1 = x0 + dx0 * k, y1 = y0 + dy0 * k;
        // Leave room for the arrowhead: the wire ends 7 units short.
        const ex = x3 + dx3 * 7, ey = y3 + dy3 * 7;
        const x2 = ex + dx3 * k, y2 = ey + dy3 * k;
        return { d: `M${x0},${y0} C${x1},${y1} ${x2},${y2} ${ex},${ey}`, tip: [x3, y3], dir: [-dx3, -dy3] };
    }
    const mk = (tag, attrs, parent) => {
        const n = document.createElementNS(NS, tag);
        for (const [k, v] of Object.entries(attrs || {})) n.setAttribute(k, v);
        if (parent) parent.appendChild(n);
        return n;
    };

    const gBack = mk('g', { class: 'backdrop', 'aria-hidden': 'true' }, svg);
    mk('rect', { x: BACKDROP.x, y: BACKDROP.y, width: BACKDROP.w, height: BACKDROP.h, rx: 10 }, gBack);
    mk('path', { class: 'bd-bar', d: `M${BACKDROP.x + 10},${BACKDROP.y} H${BACKDROP.x + BACKDROP.w - 10} A10,10 0 0 1 ${BACKDROP.x + BACKDROP.w},${BACKDROP.y + 10} V${BACKDROP.y + 30} H${BACKDROP.x} V${BACKDROP.y + 10} A10,10 0 0 1 ${BACKDROP.x + 10},${BACKDROP.y} Z` }, gBack);
    const bdT = mk('text', { class: 'bd-label', x: BACKDROP.x + 12, y: BACKDROP.y + 19.5 }, gBack); bdT.textContent = BACKDROP.label;

    const gEdges = mk('g', { class: 'edges' }, svg);
    const gNodes = mk('g', { class: 'nodes' }, svg);

    EDGES.forEach((e, i) => {
        const src = NODES[e.from];
        const g = mk('g', { class: `edge ${e.state} ${appOf(src) || 'cuss'}${e.bridge ? ' bridge' : ''}` }, gEdges);
        const w = wire(e);
        mk('path', { class: 'wire', d: w.d }, g);
        mk('path', { class: 'flow', d: w.d }, g);
        const [tx, ty] = w.tip, [ux, uy] = w.dir;          // arrow points along (ux, uy) into the node
        const px = -uy, py = ux;
        const head = (hx, hy, vx, vy) => {               // a head at (hx, hy) pointing along (vx, vy)
            const qx = -vy, qy = vx;
            mk('path', { class: 'arrow', d: `M${hx},${hy} L${hx - vx * 9 + qx * 5},${hy - vy * 9 + qy * 5} L${hx - vx * 9 - qx * 5},${hy - vy * 9 - qy * 5} Z` }, g);
        };
        head(tx, ty, ux, uy);
        if (e.both) {                                    // two-way: a head back into the source too
            const [sx, sy, dx, dy] = port(src, e.fp, e.fo);
            head(sx, sy, -dx, -dy);
        }
        e.g = g; e.i = i;
    });

    for (const n of Object.values(NODES)) {
        const cls = ['node', n.kind, appOf(n) || '', n.planned ? 'planned' : '', n.bridge ? 'bridge' : ''].join(' ');
        const g = mk('g', { class: cls, tabindex: '0', role: 'button', 'aria-label': `${n.title}: show its connections` }, gNodes);
        const x = n.x - n.w / 2, y = n.y - n.h / 2;
        mk('rect', { class: 'box', x, y, width: n.w, height: n.h, rx: 8 }, g);
        if (n.kind === 'app') {
            if (n.planned) mk('rect', { class: 'box', x, y, width: n.w, height: n.h, rx: 8, fill: 'none', 'stroke-dasharray': '5 4', style: 'stroke: var(--c)' }, g);
            mk('rect', { class: 'bar', x: x + 12, y: y + 14, width: 9, height: n.h - 28, rx: 2.5 }, g);
            const t = mk('text', { class: 'name', x: x + 32, y: y + 25 }, g); t.textContent = n.name;
            const s = mk('text', { class: 'sub', x: x + 32, y: y + 42 }, g); s.textContent = n.sub;
        } else {
            if (n.planned) g.querySelector('rect.box').setAttribute('stroke-dasharray', '5 4');
            const t = mk('text', { class: 'name', x: n.x, y: n.y + 4.5, 'text-anchor': 'middle' }, g); t.textContent = n.name;
        }
        n.g = g;
        g.addEventListener('click', () => select(selected === n.id ? null : n.id));
        g.addEventListener('keydown', (ev) => {
            if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); select(selected === n.id ? null : n.id); }
            if (ev.key === 'Escape') select(null);
        });
    }

    let selected = null;
    function select(id) {
        selected = id;
        svg.classList.toggle('has-sel', !!id);
        for (const n of Object.values(NODES)) { n.g.classList.remove('sel', 'on'); }
        for (const e of EDGES) e.g.classList.remove('on');
        if (!id) { detail.className = 'graph-detail'; detail.innerHTML = intro; return; }


        const n = NODES[id];
        n.g.classList.add('sel');
        const mine = EDGES.filter((e) => e.from === id || e.to === id);
        for (const e of mine) {
            e.g.classList.add('on');
            NODES[e.from].g.classList.add('on');
            NODES[e.to].g.classList.add('on');
        }
        const app = appOf(n);
        detail.className = 'graph-detail ' + (app || '');
        let html = `<h4>${app ? '<i></i>' : ''}${esc(n.title)}</h4>`;
        if (n.small) html += `<p style="margin-top:.15rem;font-size:.74rem;color:var(--c-text)">${esc(n.small)}</p>`;
        html += `<p>${esc(n.text)}${n.site ? ` <a href="${n.site}" target="_blank" rel="noopener">${esc(n.siteName)}&nbsp;&#8599;</a>` : ''}</p>`;
        html += '<ul>';
        for (const e of mine) {
            const out = e.from === id;
            const other = NODES[out ? e.to : e.from];
            const fromApp = appOf(NODES[e.from]) || 'cuss';
            const arrow = e.both ? '↔' : out ? '→' : '←';
            const [tcls, tlabel] = STATE[e.state];
            const kind = e.bridge ? '<span class="kind">bridge</span>' : '';
            html += `<li class="${fromApp}"><span class="to"><i></i>${arrow} ${esc(other.title)}${kind}<span class="tag ${tcls}">${tlabel}</span></span>${e.text}</li>`;
        }
        html += '</ul><p class="hint">Click it again, or press Esc, to see everything.</p>';
        detail.innerHTML = html;
        detail.querySelectorAll('p, li').forEach((el) => tieTail(el));
    }

    // The intro's app buttons (re-rendered with the intro, so delegate).
    detail.addEventListener('click', (ev) => {
        const b = ev.target.closest('[data-pick]');
        if (b) { select(b.dataset.pick); NODES[b.dataset.pick].g.focus({ preventScroll: true }); }
    });

    document.addEventListener('keydown', (ev) => {
        if (ev.key === 'Escape' && selected && graph.contains(document.activeElement)) select(null);
    });
})();
