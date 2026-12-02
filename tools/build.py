"""Build the site: wrap each fragment in pages/ in the shared header and
footer, and write it to <slug>/index.html.

  py -I tools/build.py

The fragments in pages/ are the source of every page's content; the header,
footer and menus live here and in site_map.py. Never edit a built
index.html by hand: the next build overwrites it.
"""
import html
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from site_map import ALIASES, BY_SLUG, EVENTS, NAV, PAGES  # noqa: E402

YEAR = 2026
# Where the site is served. GitHub Pages serves it under the repo name; the
# 404 page needs it, because it is shown at any address.
SITE_BASE = "/one-world-in-dialogue/"
BASE_FONTS = "family=Lato:ital,wght@0,300;0,400;0,700;1,400;1,700&family=Ubuntu:wght@300;400;500"

# Where programs and events live now.
WE_EVOLVE = "https://www.evolve-world.org/we-evolve"
EVOLVE_LIVE = "https://www.evolve-world.org/evolve-live"
EVOLVE_WORLD = "https://www.evolve-world.org/"

SOCIAL = [
    ("Facebook", "https://www.facebook.com/oneworldindialogue", "facebook-logo"),
    ("X (Twitter)", "https://twitter.com/1worlddialogue", "x-logo"),
    ("LinkedIn", "https://www.linkedin.com/company/one-world-in-dialogue", "linkedin-logo"),
]


def sprite():
    """Phosphor icons (MIT), regular weight, from tools/icons/, as symbols."""
    symbols = [
        '<symbol id="ph-list" viewBox="0 0 256 256"><g fill="none" stroke="currentColor"><line x1="40" y1="128" x2="216" y2="128"/><line x1="40" y1="64" x2="216" y2="64"/><line x1="40" y1="192" x2="216" y2="192"/></g></symbol>',
        '<symbol id="ph-caret-down" viewBox="0 0 256 256"><polyline points="208 96 128 176 48 96" fill="none" stroke="currentColor"/></symbol>',
    ]
    for f in sorted((ROOT / "tools" / "icons").glob("*.svg")):
        inner = re.sub(r"^.*?<svg[^>]*>|</svg>\s*$", "", f.read_text(encoding="utf-8"), flags=re.S)
        symbols.append(f'<symbol id="ph-{f.stem}" viewBox="0 0 256 256"><g fill="currentColor" stroke="none">{inner}</g></symbol>')
    return '<svg hidden aria-hidden="true">\n  ' + "\n  ".join(symbols) + "\n</svg>"


SPRITE = sprite()


def icon(name, cls="icon cc-phosphor"):
    return f'<svg class="{cls}" aria-hidden="true"><use href="#ph-{name}"/></svg>'


def root_for(slug):
    depth = slug.count("/")
    return "../" * depth if depth else "./"


def label(slug):
    p = BY_SLUG[slug]
    return p.get("nav") or p["title"]


def current(slug, here):
    return ' aria-current="page"' if slug == here else ""


def social_links(cls):
    return "".join(
        f'<a class="button icon-button cc-ghost {cls}" href="{url}" rel="noopener" aria-label="{name}">{icon(ic)}</a>'
        for name, url, ic in SOCIAL)


def header(here, root):
    links = []
    in_events = here in EVENTS or here == "past-events/" or BY_SLUG.get(here, {}).get("year")
    for item in NAV:
        if item == "events":
            menu = [f'<a class="options-card-item" href="{root}past-events/"{current("past-events/", here)}><span class="button-label">All past events</span></a>',
                    '<div class="options-card-rule" role="separator"></div>']
            for s in EVENTS:
                p = BY_SLUG[s]
                menu.append(f'<a class="options-card-item" href="{root}{s}"{current(s, here)}><span class="button-label">{p.get("menu", p["title"])}</span></a>')
            links.append(
                f'<button class="site-link" type="button" popovertarget="events-menu"{" aria-current=\"true\"" if in_events else ""}>'
                f'<span>Past Global Events</span>{icon("caret-down", "icon cc-phosphor site-caret")}</button>'
                '<div class="float options-card cc-anchor events-menu" id="events-menu" popover>'
                '<p class="t-label options-card-heading">Past Global Events</p>' + "".join(menu) + "</div>")
        else:
            links.append(f'<a class="site-link" href="{root}{item}"{current(item, here)}><span>{label(item)}</span></a>')
    return f"""<header class="shell-nav site-nav">
      <a class="shell-brand site-brand" href="{root}"><img src="{root}assets/brand/owid-logo.png" alt="One World in Dialogue" width="760" height="180"></a>
      <div class="site-tiers">
        <div class="cluster site-utility">
          <a class="site-utility-link" href="{root}contact-us/">Contact</a>
          <a class="button cc-sm cc-outline" href="{root}donate/"{current("donate/", here)}><span class="button-label">Donate</span></a>
          <span class="cluster site-social">{social_links("cc-sm")}</span>
        </div>
        <nav class="shell-links site-links" id="site-links" popover aria-label="Main">
          {"".join(links)}
        </nav>
      </div>
      <button class="button shell-menu icon-button cc-ghost" type="button" popovertarget="site-links" aria-label="Menu">{icon("list")}</button>
      <span class="site-bar" aria-hidden="true"></span>
    </header>"""


def archive_note(page, root):
    """Event pages are a record: say so, and where to find what's on now."""
    if not page.get("year"):
        return ""
    return (f'<aside class="archive-note" aria-label="About this page"><p class="t-sm center">'
            f'From our archive: {html.escape(page["title"])}, {page["year"]}. '
            f'Our programs and events now live on evolve world: <a href="{WE_EVOLVE}" rel="noopener">current offerings</a> · '
            f'<a href="{EVOLVE_LIVE}" rel="noopener">upcoming events</a> · <a href="{root}past-events/">all past events</a></p></aside>\n')


def footer(here, root):
    explore = ["about/", "owid-courses/", "past-events/", "global-dialogue-lab/", "contact-us/", "donate/"]
    explore_links = "".join(f'<li><a href="{root}{s}"{current(s, here)}>{label(s)}</a></li>' for s in explore)
    return f"""<footer class="shell-foot site-foot" data-product="night" data-theme="dark">
      <div class="frame stack site-foot-body">
        <div class="grid cc-fill site-foot-grid">
          <div class="stack site-foot-brand">
            <a href="{root}"><img src="{root}assets/brand/owid-logo-white.png" alt="One World in Dialogue" width="760" height="180"></a>
            <p class="t-lg">co-creating a global we-space to birth a new activism</p>
          </div>
          <nav class="stack" aria-label="Explore">
            <p class="t-label u-text-tertiary">Explore</p>
            <ul class="site-foot-list" role="list">{explore_links}</ul>
          </nav>
          <div class="stack">
            <p class="t-label u-text-tertiary">Now on evolve world</p>
            <ul class="site-foot-list" role="list">
              <li><a href="{WE_EVOLVE}" rel="noopener">Current offerings: We evolve</a></li>
              <li><a href="{EVOLVE_LIVE}" rel="noopener">Upcoming events: evolve live</a></li>
              <li><a href="https://www.evolve-world.org/radio-evolve" rel="noopener">Radio evolve</a></li>
            </ul>
            <div class="cluster site-foot-social">{social_links("cc-lg")}</div>
          </div>
        </div>
        <div class="cluster site-foot-legal">
          <p class="t-xs u-text-secondary">© {YEAR} One World in Dialogue, a project of <a href="https://emerge-bewusstseinskultur.de/" rel="noopener"><em>emerge bewusstseinskultur e.V.</em></a>, Frankfurt</p>
          <a class="button cc-sm cc-primary" href="{root}donate/"><span class="button-label">Donate</span></a>
        </div>
      </div>
    </footer>"""


def page_html(page, body, root=None):
    slug = page["slug"]
    root = root or root_for(slug)
    title = page["title"] if slug == "" else f'{page["title"]} · One World in Dialogue'
    desc = html.escape(page.get("description", ""), quote=True)
    fonts = BASE_FONTS + "".join("&family=" + f.replace(" ", "+") for f in page.get("fonts", []))
    scope = ""
    if page.get("scope"):
        scope = f' data-product="{page["scope"]}"' + (' data-theme="dark"' if page.get("dark") else "")
    body = archive_note(page, root) + body
    body = body.replace("{{root}}", root)
    m = re.search(r'<img src="([^"]+)"', body)
    og = m.group(1).replace(root, "", 1) if m and m.group(1).startswith(root) else "assets/brand/owid-globe.png"
    script = f'\n<script src="{root}site.js"></script>' if "command=" in body else ""
    return f"""<!doctype html>
<html lang="en" data-product="owid" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{html.escape(title)}</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="{html.escape(page["title"], quote=True)}">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="website">
<meta property="og:image" content="{root}{og}">
<link rel="icon" href="{root}assets/brand/favicon.png" type="image/png">
<link rel="apple-touch-icon" href="{root}assets/brand/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{fonts}&display=swap">
<link rel="stylesheet" href="{root}vendor/trellis/core.css">
<link rel="stylesheet" href="{root}owid.css">
<link rel="stylesheet" href="{root}site.css">
</head>
<body>
<a class="skip-link" href="#main">Skip to content</a>
{SPRITE}
<div class="shell cc-top site">
  <div class="shell-grid">
    {header(slug, root)}
    <main class="shell-main site-main" id="main"{scope}>
      <div class="frame site-frame">
{body}
      </div>
    </main>
    {footer(slug, root)}
  </div>
</div>
<script src="{root}vendor/trellis/settle.js"></script>{script}
</body>
</html>
"""


def redirect_html(target_slug, from_slug):
    root = root_for(from_slug)
    to = root + target_slug
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Moved</title>
<meta http-equiv="refresh" content="0; url={to}"><link rel="canonical" href="{to}"></head>
<body><p>This page has moved to <a href="{to}">{to}</a>.</p></body></html>
"""


def main():
    built = 0
    for page in PAGES:
        src = ROOT / "pages" / page["file"]
        if not src.exists():
            print("no fragment:", page["file"])
            continue
        body = src.read_text(encoding="utf-8")
        m = re.match(r"<!--\s*(\{.*?\})\s*-->\s*", body, re.S)
        if m:
            meta = json.loads(m.group(1))
            page = {**page, **meta}
            body = body[m.end():]
        out = ROOT / page["slug"] / "index.html" if page["slug"] else ROOT / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page_html(page, body), encoding="utf-8")
        built += 1
    for old, new in ALIASES.items():
        out = ROOT / old / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(redirect_html(new, old), encoding="utf-8")
    nf = BY_SLUG[""]
    (ROOT / "404.html").write_text(page_html({**nf, "slug": "", "title": "Page not found"},
        '<section class="block stack center"><h1 class="t-h2">Page not found</h1>'
        '<div class="prose center"><p>The page you were looking for isn\'t here. Try the <a href="{{root}}">home page</a> or the <a href="{{root}}past-events/">past global events</a>.</p></div></section>', root=SITE_BASE),
        encoding="utf-8")
    print(f"built {built} pages, {len(ALIASES)} redirects, 404.html")


if __name__ == "__main__":
    main()
