# One World in Dialogue website

A static rebuild of oneworldindialogue.com (a WordPress + Elementor/Cornerstone site) for One World in Dialogue, a project of emerge bewusstseinskultur e.V. Part of the evolve-world ecosystem (evolve world is the parent platform; emerge bewusstseinskultur the parent org; the Interbeing Monastery a sibling). Repo `Iris-Cocreative/one-world-in-dialogue` (public); GitHub Pages deploys `main`. `ONE-WORLD-IN-DIALOGUE-BUILD.md` is the source of truth: what exists, what's open, what's next.

This project is built on Trellis. Before writing or changing any CSS, markup or mockup, use the `trellis` skill. Use Trellis primitives and tokens, no raw values, and run `tools/check.js` with the budget before finishing:

```bash
PATH="/c/Users/james/Desktop/Claude Code/.tools/node:$PATH" node ../../trellis/tools/check.js site.css owid.css pages tools/build.py --budget check.budget.json
PATH="/c/Users/james/Desktop/Claude Code/.tools/node:$PATH" node ../../trellis/tools/product.js owid.css
```

- Trellis is pinned in `vendor/trellis/` (see `SOURCE.txt`). Update it on purpose, never by accident.
- `owid.css` is the product layer: knobs and seeds only, with one scope per event family (`assisi`, `newyear`, `witness`, `night`, `photo`, `paper`). `site.css` is the site's own parts, tokens only.
- Gaps in Trellis go in `TRELLIS-LEDGER.md`.
- **Page content lives in `pages/*.html`** (fragments). The header, footer and menus live in `tools/build.py` and `tools/site_map.py`. After any change run `py -I tools/build.py`; it writes every `<slug>/index.html`. Never hand-edit a built `index.html`.
- `tools/import.py` is the importer from the scrape in `tools/source/pages.json`. It carries the content rules (sign-ups removed, dead links in `DEAD`, wording in `TEXT_EDITS`, bios as dialogs), so a re-import keeps them. Re-running it overwrites the imported fragments, so once a fragment has been edited by hand, add it to `HAND_WRITTEN` (home, past-events, courses, contact-us, the Lab archives and Power of We are hand-written already). A re-import retries a few images missing on the old server and can take several minutes.
- Programs and events now live on evolve world: current offerings at https://www.evolve-world.org/we-evolve, events at https://www.evolve-world.org/evolve-live. Link there, not to old registration pages.
- Copy is One World in Dialogue's. Don't invent program details, bios or dates.
- To view locally: `py -m http.server 8943 --bind 127.0.0.1` here, then open http://127.0.0.1:8943/. Port 8765 belongs to Agent Weaver.
