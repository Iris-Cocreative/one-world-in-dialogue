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
from site_map import ALIASES, BY_SLUG, EVENTS, FOOTER, NAV, PAGES  # noqa: E402

YEAR = 2026
# Where the site is served. GitHub Pages serves it under the repo name; the
# 404 page needs it, because it is shown at any address.
SITE_BASE = "/one-world-in-dialogue/"
BASE_FONTS = "family=Lato:ital,wght@0,300;0,400;0,700;1,400;1,700&family=Ubuntu:wght@300;400;500"

SPRITE = """<svg hidden aria-hidden="true">
  <symbol id="ph-list" viewBox="0 0 256 256"><line x1="40" y1="128" x2="216" y2="128" fill="none" stroke="currentColor"/><line x1="40" y1="64" x2="216" y2="64" fill="none" stroke="currentColor"/><line x1="40" y1="192" x2="216" y2="192" fill="none" stroke="currentColor"/></symbol>
  <symbol id="ph-caret-down" viewBox="0 0 256 256"><polyline points="208 96 128 176 48 96" fill="none" stroke="currentColor"/></symbol>
</svg>"""


def root_for(slug):
    depth = slug.count("/")
    return "../" * depth if depth else "./"


def label(slug):
    p = BY_SLUG[slug]
    return p.get("nav") or p["title"]


def current(slug, here):
    return ' aria-current="page"' if slug == here else ""


def header(here, root):
    links = []
    in_events = here in EVENTS or here == "past-events/"
    for item in NAV:
        if item == "events":
            menu = [f'<a class="options-card-item" href="{root}past-events/"{current("past-events/", here)}><span class="button-label">All past events</span></a>',
                    '<div class="options-card-rule" role="separator"></div>']
            for s in EVENTS:
                p = BY_SLUG[s]
                menu.append(f'<a class="options-card-item" href="{root}{s}"{current(s, here)}><span class="button-label">{p.get("menu", p["title"])}</span></a>')
            links.append(
                f'<button class="shell-link" type="button" popovertarget="events-menu"{" aria-current=\"true\"" if in_events else ""}>'
                '<span>Past Global Events</span><svg class="icon cc-phosphor cc-end" aria-hidden="true"><use href="#ph-caret-down"/></svg></button>'
                '<div class="float options-card cc-anchor events-menu" id="events-menu" popover>'
                '<p class="t-label options-card-heading">Past Global Events</p>' + "".join(menu) + "</div>")
        else:
            links.append(f'<a class="shell-link" href="{root}{item}"{current(item, here)}><span>{label(item)}</span></a>')
    return f"""<header class="shell-nav site-nav">
      <a class="shell-brand site-brand" href="{root}"><img src="{root}assets/brand/owid-logo.png" alt="One World in Dialogue" width="760" height="180"></a>
      <button class="button shell-menu icon-button cc-ghost" type="button" popovertarget="site-links" aria-label="Menu"><svg class="icon cc-phosphor" aria-hidden="true"><use href="#ph-list"/></svg></button>
      <nav class="shell-links" id="site-links" popover aria-label="Main">
        {"".join(links)}
      </nav>
      <div class="shell-nav-end"><a class="button cc-sm cc-primary" href="{root}donate/"{current("donate/", here)}><span class="button-label">Donate</span></a></div>
    </header>"""


def footer(here, root):
    links = "".join(f'<a class="t-label" href="{root}{s}"{current(s, here)}>{label(s)}</a>' for s in FOOTER)
    return f"""<footer class="shell-foot site-foot" data-product="night" data-theme="dark">
      <div class="frame stack site-foot-body">
        <nav class="cluster center site-foot-links" aria-label="Footer">{links}</nav>
        <nav class="cluster center site-foot-links" aria-label="Elsewhere">
          <a class="t-sm" href="https://www.facebook.com/oneworldindialogue" rel="noopener">Facebook</a>
          <a class="t-sm" href="https://twitter.com/1worlddialogue" rel="noopener">X (Twitter)</a>
          <a class="t-sm" href="https://www.linkedin.com/company/one-world-in-dialogue" rel="noopener">LinkedIn</a>
          <a class="t-sm" href="https://radio-evolve.de/" rel="noopener">Radio evolve</a>
          <a class="t-sm" href="https://www.evolve-world.org/" rel="noopener">evolve world</a>
        </nav>
        <div class="cluster center"><a class="button cc-primary" href="{root}donate/"><span class="button-label">Donate</span></a></div>
        <div class="stack center site-foot-mark">
          <img src="{root}assets/brand/owid-globe.png" alt="" width="48" height="48">
          <p class="t-xs u-text-secondary">© {YEAR} One World in Dialogue, a project of <a href="https://emerge-bewusstseinskultur.de/" rel="noopener"><em>emerge bewusstseinskultur e.V.</em></a></p>
        </div>
      </div>
    </footer>"""


def page_html(page, body, root=None):
    slug = page["slug"]
    root = root or root_for(slug)
    title = page["title"] if slug == "" else f'{page["title"]} · One World in Dialogue'
    desc = html.escape(page.get("description", ""), quote=True)
    fonts = BASE_FONTS + "".join("&family=" + f.replace(" ", "+") + (":wght@400;700" if f == "Ubuntu Condensed" else "") for f in page.get("fonts", []))
    fonts = fonts.replace("Ubuntu+Condensed:wght@400;700", "Ubuntu+Condensed")
    scope = ""
    if page.get("scope"):
        scope = f' data-product="{page["scope"]}"' + (' data-theme="dark"' if page.get("dark") else "")
    body = body.replace("{{root}}", root)
    m = re.search(r'<img src="([^"]+)"', body)
    og = m.group(1).replace(root, "", 1) if m and m.group(1).startswith(root) else "assets/brand/owid-globe.png"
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
<script src="{root}vendor/trellis/settle.js"></script>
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
