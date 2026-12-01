# One World in Dialogue

A static version of [oneworldindialogue.com](https://oneworldindialogue.com/): every page in its menus, rebuilt as plain HTML on [Trellis](https://iris-cocreative.github.io/trellis/). No WordPress, no build server: GitHub Pages serves the files.

Live: https://iris-cocreative.github.io/one-world-in-dialogue/

## How it's put together

| Path | What it is |
|---|---|
| `pages/*.html` | Each page's content, as a fragment. **Edit these.** |
| `tools/site_map.py` | Every page: address, title, description, look (scope), and the menus |
| `tools/build.py` | Wraps each fragment in the header and footer, writes `<slug>/index.html` |
| `owid.css` | The brand, as Trellis knobs: OWiD's own look plus a scope per event family |
| `site.css` | The site's own parts: photo bands, ornaments, embeds, header and footer |
| `vendor/trellis/` | Trellis, pinned (`SOURCE.txt`) |
| `assets/img/`, `assets/brand/` | Images from the old site, sized to at most 2000px wide |
| `tools/import.py`, `tools/source/` | The one-time import from the WordPress site, kept for reference |

Pages keep their old addresses (`/about/`, `/assisi-2021/`, …), so links to the old site map one to one.

## Editing

1. Change a fragment in `pages/` (or a menu in `tools/site_map.py`).
2. `py -I tools/build.py`
3. Look at it: `py -m http.server 8943 --bind 127.0.0.1`, then http://127.0.0.1:8943/
4. Commit and push. Pages redeploys `main`.

### Adding a page

1. Add it to `PAGES` in `tools/site_map.py` (and to `EVENTS` or `FOOTER` for a menu).
2. Write `pages/<file>.html`: a first-line comment with its title, then sections (`<section class="block stack">…</section>`).
3. Build.

## Looks

The root is One World in Dialogue: violet, Lato and Ubuntu, warm paper. Each event family keeps its own look as a Trellis scope set on the page's `<main>`:

| Scope | Pages |
|---|---|
| `assisi` | Assisi 2021, Assisi 2020: crimson, Amarante |
| `newyear` | Global New Year Retreat 2021: crimson and indigo, Baumans |
| `witness` (dark) | One World Bearing Witness 2017-2021, Be Together |
| `night` (dark) | star-field bands, the footer, One World Rising 2015 |

Sister sites in the evolve-world ecosystem (evolve world, emerge bewusstseinskultur, the Interbeing Monastery) can start from `owid.css`'s type and rhythm and swap the seeds.
