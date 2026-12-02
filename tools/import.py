"""One-time importer: the scraped WordPress pages -> Trellis page fragments.

Reads tools/source/pages.json (the live site's pages as a tree of
sections, columns and widgets, scraped with a browser on 2026-12-01),
downloads every image it uses into assets/img/, and writes one fragment per
page into pages/. After the import the fragments are the source: edit them
by hand and run tools/build.py. Re-running this overwrites pages/ (except
pages that are listed in HAND_WRITTEN below).

  py -I tools/import.py            # import every page
  py -I tools/import.py about/     # just one
"""
import io
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Tag
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "tools" / "source" / "pages.json"
IMG_DIR = ROOT / "assets" / "img"
PAGES_DIR = ROOT / "pages"
sys.path.insert(0, str(ROOT / "tools"))
from site_map import PAGES, slug_for_url  # noqa: E402

# Pages whose fragment is written by hand: the importer leaves them alone.
HAND_WRITTEN = {"", "home-new/power-of-we/", "global-dialogue-lab/global-dialogue-lab-archives/", "past-events/", "contact-us/", "owid-courses/"}
# The OWBW 2019 page was rendered from the REST API without its page CSS,
# so its "hidden" flags are not real.
IGNORE_HIDDEN = {"owbw-2019/"}

# Images the old site drew as circles (border-radius 50%), by upload path.
ROUND = {
    "2015/08/Elizabeth-Debold-2016-400px.jpg", "2016/09/thomas-s.jpg", "2021/12/Thomas-Eliz-2021-square-crop-e1639327230108.jpg",
    "2020/06/st-clare-of-assisi.jpg", "2020/06/krishnamurti.jpg", "2020/06/vimala_thakar_headshot.jpg", "2021/12/thomas-merton-2.jpg",
    "2021/12/simone-weil-phoro.jpg", "2020/06/Lao-Tzu-image.jpg", "2021/10/Wanbdi-Wakita-cropped-square.jpeg",
    "2021/10/Ven.Bhikkhuni-Dhammananda-cropped-square.jpg", "2021/10/Wanta-Jampijnpa-square.jpg", "2021/10/Suzuki-3-cropped-square.jpg",
    "2021/10/Etincelle-cropped-square.jpg", "2021/10/Ma%CC%83e-Marta-cropped-square.jpg", "2021/10/rev-deborah-johnson-crop-square.jpg",
    "2021/10/Dorette-Acoustic1-cropped-square-bigger.jpg", "2017/11/OWBW-brother-david-photo-e1637990461669.jpg",
    "2021/10/Yoel-Glick-cropped-square.jpg", "2021/10/Vuyi-Quebeka-cropped-square.jpg", "2021/10/Angaangaq-3-cropped-square.jpg",
    "2021/11/Sheikh-Eshret-Efendi-square.jpg", "2021/11/Eliz-2021-square.jpeg", "2021/02/Thomas-smiling-square.jpg",
    "2019/08/Thomas-Eliz-2019-straight.jpg", "2020/06/santi-at-casa-della-pace.jpg", "2020/06/saint-francis-assisi-crop.jpg",
    "2020/06/thich-nhat-hahn.jpg", "2020/03/David-Nicol-headshot-2020.png", "2020/11/Thomas-Mendoza-headshot-square.jpeg",
    "2020/10/eliz-thomas-2020-small.jpg", "2020/11/Juris_Rubenis-square.jpg", "2020/11/Tiokasin-Ghosthorse-square.jpg",
    "2020/11/Sabine-Lichtenfels.jpg", "2020/11/Andreas-Weber-2.jpg", "2020/11/Grandmother-Flordemayo.jpg", "2020/11/ruth-langford-square.jpg",
    "2019/12/OWBW-2019-Sacha-Sawila-headshot-scaled-e1602516245968.jpeg", "2018/11/Rami_close-up_OWBW.jpg", "2020/11/Louise-Marra-2.jpg",
    "2020/03/OWBW-PaulWang-sitting-1.jpg", "2020/10/Angelo-Aninay-2-e1602507668133.jpg", "2020/11/Vibha-Sri-square.jpg",
    "2020/11/wael-farouq-square.jpg", "2015/09/Dr-Thomas-Steininger-e1443082719881.png",
}
# The New Year retreat's carousel loads its slides by script; these are they.
CAROUSELS = {
    "new-year-2021/": [
        "https://oneworldindialogue.com/wp-content/uploads/2020/11/laptop-tea-1024x681-1.jpg",
        "https://oneworldindialogue.com/wp-content/uploads/2021/12/meditation-South-Germany.png",
        "https://oneworldindialogue.com/wp-content/uploads/2020/11/Zoom-online-aliveness.jpeg",
        "https://oneworldindialogue.com/wp-content/uploads/2020/11/loheland-fire-walk-1024x491-1.jpg",
        "https://oneworldindialogue.com/wp-content/uploads/2021/12/snow-on-branches.jpg",
        "https://oneworldindialogue.com/wp-content/uploads/2020/11/Esel-Loheland.jpg",
        "https://oneworldindialogue.com/wp-content/uploads/2020/11/Loheland-meditation-inside-outside.jpg",
    ]
}
# A strip of pattern between bands, not a photograph.
ORNAMENT = re.compile(r"border|ornament|pattern|divider|frieze", re.I)
MAX_W = 2000
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"}

# --------------------------------------------------------------------------
# Images
# --------------------------------------------------------------------------
_img_cache = {}
_img_failed = []


def upload_key(url):
    p = urllib.parse.urlparse(url).path
    p = re.sub(r"^.*/uploads/(sites/\d+/)?", "", p)
    return re.sub(r"-\d+x\d+(\.\w+)$", r"\1", p)


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def local_img(url):
    """Download an image once; return (path from the site root, width, height)."""
    if not url or url.startswith("data:"):
        return None
    url = url.replace("http://", "https://")
    if url in _img_cache:
        return _img_cache[url]
    host = urllib.parse.urlparse(url).netloc
    path = urllib.parse.unquote(urllib.parse.urlparse(url).path)
    m = re.search(r"/uploads/(?:sites/\d+/)?(\d{4})/(\d{2})/(.+)$", path)
    if m:
        name = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    else:
        name = host.split(".")[-2] + "-" + Path(path).name
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", name)
    # Prefer the original upload over a resized copy; fall back to what was used.
    candidates = []
    orig = re.sub(r"-\d+x\d+(\.\w+)$", r"\1", url)
    if orig != url:
        candidates.append(orig)
    candidates.append(url)
    name = re.sub(r"-\d+x\d+(\.\w+)$", r"\1", name)
    out = IMG_DIR / name
    data = None
    if out.exists():
        with Image.open(out) as im:
            res = (f"assets/img/{name}", im.width, im.height)
        _img_cache[url] = res
        return res
    for c in candidates:
        try:
            data = fetch(c)
            break
        except Exception:
            continue
    if data is None:
        _img_failed.append(url)
        _img_cache[url] = None
        return None
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
    except Exception:
        out.write_bytes(data)  # an svg or gif we can't open: keep as is
        res = (f"assets/img/{name}", 0, 0)
        _img_cache[url] = res
        return res
    w, h = im.size
    fmt = (im.format or "JPEG").upper()
    if w > MAX_W:
        h = round(h * MAX_W / w)
        w = MAX_W
        im = im.resize((w, h), Image.LANCZOS)
        buf = io.BytesIO()
        if fmt in ("JPEG", "JPG"):
            im.convert("RGB").save(buf, "JPEG", quality=82, optimize=True, progressive=True)
        elif fmt == "PNG":
            im.save(buf, "PNG", optimize=True)
        else:
            im.save(buf, fmt)
        data = buf.getvalue()
    elif fmt in ("JPEG", "JPG") and len(data) > 600_000:
        buf = io.BytesIO()
        im.convert("RGB").save(buf, "JPEG", quality=82, optimize=True, progressive=True)
        data = buf.getvalue()
    out.write_bytes(data)
    res = (f"assets/img/{name}", w, h)
    _img_cache[url] = res
    return res


def css_url(bg):
    m = re.search(r'url\("?([^")]+)"?\)', bg or "")
    return m.group(1) if m else None


# --------------------------------------------------------------------------
# HTML cleaning
# --------------------------------------------------------------------------
def yt_id(url):
    if not re.search(r"youtu\.?be", url or ""):
        return None
    m = re.search(r"(?:youtu\.be/|v=|embed/)([A-Za-z0-9_-]{11})", url or "")
    return m.group(1) if m else None


def vimeo_id(url):
    m = re.search(r"vimeo\.com/(?:video/)?(\d+)", url or "")
    return m.group(1) if m else None


def embed_html(src, title="Video"):
    y, v = yt_id(src), vimeo_id(src)
    if y:
        src = f"https://www.youtube-nocookie.com/embed/{y}"
    elif v:
        src = f"https://player.vimeo.com/video/{v}"
    cls = "embed" if (y or v) else "embed embed-tall"
    allow = ' allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; fullscreen" allowfullscreen' if (y or v) else ""
    if "donorbox.org" in src:
        cls, allow = "embed embed-form", ' allow="payment" allowpaymentrequest'
        src = src.replace("?a=b", "")
    return f'<div class="{cls}"><iframe src="{src}" title="{title}" loading="lazy"{allow}></iframe></div>'


FILES_DIR = ROOT / "assets" / "files"
USED_POPUPS = set()


def bio_button(pid, label="Bio"):
    label = "Bio" if label.strip().upper() == "BIO" else label
    return (f'<button class="button cc-sm cc-outline" type="button" commandfor="bio-{pid}" command="show-modal">'
            f'<span class="button-label">{label}</span></button>')


def render_popups(data):
    """The bios the page's buttons open, as Trellis modals at its foot."""
    pops = data.get("__popups", {})
    out = []
    for pid in sorted(USED_POPUPS):
        html = pops.get(pid)
        if not html:
            continue
        # the popups wrapped their lines by hand; let the text flow
        html = re.sub(r"(?<!<br>)\s*<br>\s*(?!<br>)", " ", html)
        body = paragraphs(clean_inline(html))
        soup = BeautifulSoup(body, "html.parser")
        head = soup.find(["h1", "h2", "h3", "h4", "h5", "h6"])
        title = head.get_text(" ", strip=True) if head else "Bio"
        if head:
            head.decompose()
        img = soup.find("img")
        pic = ""
        if img:
            pic = f'<div class="media cc-round bio-pic" style="--media-w: 10; --media-h: 10"><img src="{img["src"]}" alt="" loading="lazy"></div>'
            (img.find_parent("p") or img).decompose()
        title = title.title() if title.isupper() else title
        out.append(
            f'<dialog class="modal" id="bio-{pid}" aria-labelledby="bio-{pid}-title"><div class="modal-inner">'
            f'<header class="modal-header"><h2 class="t-h5" id="bio-{pid}-title">{title}</h2>'
            f'<button class="button icon-button cc-ghost" type="button" commandfor="bio-{pid}" command="close" aria-label="Close">'
            f'<svg class="icon cc-phosphor" aria-hidden="true"><use href="#ph-x"/></svg></button></header>'
            f'<div class="modal-body stack">{pic}<div class="prose">{soup}</div></div></div></dialog>')
    return "\n".join(out)


# Where programs and events live now.
WE_EVOLVE = "https://www.evolve-world.org/we-evolve"
EVOLVE_LIVE = "https://www.evolve-world.org/evolve-live"
# Links that are dead (checked 2026-12-01): a replacement, or None to keep
# the words and drop the link.
DEAD = {
    "https://evolve-world.org/emergent-dialogue-2022-23": WE_EVOLVE,
    "https://evolve-world.org/owbw/": EVOLVE_LIVE,
    "https://www.paypal.com/cgi-bin/webscr?cmd=_s-xclick&hosted_button_id=N8X3467BPRS74": "{{root}}donate/",
    "https://www.earthrising.one/gaia-calling/": None,
    "https://gratefulness.org/explore/resources/?type=articles&filter=brother-david": None,
    "http://www.bwitietincelle.net/": None,
    "http://closing": None,
    "https://abbeyroadfuquay.com/fuquay-varina-abbey-road-tavern-food-menu": None,
    "http://oneworldindialogue.com/one-world-rising/": None,
    "http://oneworldindialogue.com/one-world-bearing-wittness/": None,
    "http://www.theheartofchange.eu/": None,
    "https://www.casadellapace.org/": None,
    "https://www.casadellapace.org/cooking/": None,
    "https://www.casadellapace.org/essen/": None,
    "https://radio-evolve.de/": "https://www.evolve-world.org/radio-evolve",
}
# Sign-ups for events that are over: the link, and the button or line that
# carries it, go.
REGISTRATION = re.compile(r"regist|/enroll/|zoom\.us/webinar/register|constantcontact\.com|eventbrite|/signup", re.I)
REMOVE = "__remove__"


def map_href(href):
    """An old link -> its address here; None to drop the link and keep its
    words; REMOVE to drop what carries it (a sign-up)."""
    if not href:
        return href
    href = href.strip().replace("&amp;", "&")
    href = re.sub(r"(%20|%E2%80%8E|‎|\s)+$", "", href)
    if REGISTRATION.search(href):
        return REMOVE
    if href in DEAD:
        return DEAD[href]
    m = re.search(r"elementor-action.*?settings%3D([A-Za-z0-9%]+)", href)
    if m:
        try:
            import base64
            sid = json.loads(base64.b64decode(urllib.parse.unquote(m.group(1))))["id"]
            return f"#bio-{sid}"
        except Exception:
            return None
    # files on the old server: bring them here, so they outlive WordPress
    if re.search(r"oneworldindialogue\.com/wp-content/uploads/", href):
        if re.search(r"\.(jpe?g|png|gif|webp)$", href, re.I):
            res = local_img(href)
            if res:
                return "{{root}}" + res[0]
        elif re.search(r"\.(pdf|docx?|mp3|m4a)$", href, re.I):
            name = re.sub(r"[^A-Za-z0-9._-]+", "-", urllib.parse.unquote(href.rsplit("/", 1)[-1]))
            out = FILES_DIR / name
            if not out.exists():
                try:
                    FILES_DIR.mkdir(parents=True, exist_ok=True)
                    out.write_bytes(fetch(href.replace("http://", "https://")))
                except Exception:
                    _img_failed.append(href)
                    return href
            return "{{root}}assets/files/" + name
    if href.startswith("mailto:") or href.startswith("tel:"):
        return href
    slug = slug_for_url(href)
    if slug is not None:
        frag = urllib.parse.urlparse(href).fragment
        return "{{root}}" + slug + (("#" + frag) if frag else "")
    return href


def clean_inline(html):
    """Clean a fragment of editor HTML: local images, local links, no junk."""
    soup = BeautifulSoup(html, "html.parser")
    # the old site's consent manager left a placeholder beside every video
    blocker = re.compile(r"This content from \w+ is blocked|Content blocked\. Click Unblock|It will receive your IP address|This sets your consent for|\w+ privacy policy$", re.I)
    for p in soup.find_all("p"):
        if blocker.search(p.get_text(" ", strip=True)):
            p.decompose()
    for t in soup.find_all(["script", "style", "noscript", "button", "form", "input", "i"]):
        if t.name == "i" and t.get_text(strip=True):
            t.name = "em"
            continue
        t.decompose()
    for t in soup.find_all(["font", "center", "span", "u"]):
        if t.name == "u":
            continue
        t.unwrap()
    for img in soup.find_all("img"):
        src = img.get("src")
        res = local_img(src)
        if not res:
            img.decompose()
            continue
        path, w, h = res
        alt = img.get("alt", "")
        if re.fullmatch(r"[\w .()-]+\.(jpe?g|png|gif|webp)", alt or "", re.I):
            alt = ""
        attrs = {"src": "{{root}}" + path, "alt": alt, "loading": "lazy"}
        if w and h:
            attrs["width"], attrs["height"] = str(w), str(h)
        img.attrs = attrs
    for a in soup.find_all("a"):
        if a.parent is None:
            continue
        href = a.get("href")
        new = map_href(href) if href else None
        if href and new == REMOVE:
            block = a.find_parent(["p", "li", "h1", "h2", "h3", "h4", "h5", "h6"])
            (block or a).decompose()
            continue
        if href and new is None:
            a.unwrap()
            continue
        if new and new.startswith("#bio-"):
            if a.find("img"):
                a.unwrap()
                continue
            USED_POPUPS.add(new[5:])
            label = a.get_text(" ", strip=True) or "Bio"
            a.replace_with(BeautifulSoup(bio_button(new[5:], label), "html.parser"))
            continue
        a.attrs = {"href": new} if href else {}
        if href and a.get_text(strip=True) == "" and not a.find("img"):
            a.decompose()
            continue
        if href and not href.startswith("{{root}}") and re.match(r"https?://", href) and "oneworldindialogue.com" not in href:
            a.attrs["rel"] = "noopener"
    # the world time buddy widget: a script's remnants, no use without it
    for p in soup.find_all(["p", "div", "span"]):
        if re.search(r"worldtimebuddy|world time buddy|\[if lt IE", str(p), re.I) and not p.find("iframe", src=re.compile("youtu|vimeo|teamup|donorbox")):
            p.decompose()
    for f in soup.find_all("iframe"):
        if not f.get("src") or f.get("src") == "about:blank" or re.match(r"https?://(www\.)?oneworldindialogue\.com/", f.get("src", "")):
            f.decompose()
            continue
        f.replace_with(BeautifulSoup(embed_html(f.get("src", ""), f.get("title") or "Embedded content"), "html.parser"))
    for t in soup.find_all(True):
        for k in list(t.attrs):
            if k.startswith("data-") or k in ("style", "class", "id", "target", "width", "height") and t.name not in ("img",):
                if t.name == "img" and k in ("width", "height"):
                    continue
                if t.name in ("div", "iframe") and k == "class" and "embed" in " ".join(t.get("class", [])):
                    continue
                if t.name in ("button", "svg", "use") or t.find_parent("button"):
                    continue
                del t.attrs[k]
    out = str(soup)
    out = out.replace("​", "").replace("\xa0", " ")
    # empty paragraphs and wrappers
    for _ in range(4):
        out = re.sub(r"<(p|div|h\d|strong|em|b)>\s*(<br/?>)?\s*</\1>", "", out)
    out = re.sub(r"\s+", " ", out).strip()
    return out


def text_of(html):
    return BeautifulSoup(html, "html.parser").get_text(" ", strip=True)


# --------------------------------------------------------------------------
# Rendering the tree
# --------------------------------------------------------------------------
class Page:
    def __init__(self, slug, data):
        self.slug = slug
        self.data = data
        self.h1_done = False
        self.ignore_hidden = slug in IGNORE_HIDDEN
        self.warnings = []
        from site_map import BY_SLUG
        self.dark = bool(BY_SLUG.get(slug, {}).get("dark"))


def visible(n, pg):
    return pg.ignore_hidden or not n.get("hidden")


def widgets_in(n):
    if n["k"] in ("w", "raw"):
        return [n]
    out = []
    for c in n.get("c", []):
        out += widgets_in(c)
    return out


def is_empty_widget(w):
    if w["k"] == "w" and w["type"] in ("spacer", "divider"):
        return True
    if w["k"] == "w" and w["type"] == "image":
        return False
    return not text_of(w.get("html", "")) and "<img" not in w.get("html", "") and "<iframe" not in w.get("html", "")


def head_class(w, pg):
    size = None
    hs = w.get("hs") or {}
    try:
        size = float(hs.get("size", "0").replace("px", ""))
    except ValueError:
        size = 0
    tag = w.get("tag", "h2")
    if pg.ignore_hidden or not size:
        return {"h1": "t-h1", "h2": "t-h2", "h3": "t-h3", "h4": "t-h4", "h5": "t-h5", "h6": "t-h6"}.get(tag, "t-h3")
    if size >= 56:
        return "t-h1"
    if size >= 44:
        return "t-h2"
    if size >= 34:
        return "t-h3"
    if size >= 26:
        return "t-h4"
    if size >= 20:
        return "t-h5"
    return "t-h6"


def is_center(w):
    s = w.get("s", {})
    hs = w.get("hs") or {}
    return s.get("align") == "center" or hs.get("align") == "center"


def render_heading(w, pg):
    inner = clean_inline(w.get("text") or w.get("html", ""))
    inner = re.sub(r"^<h\d>|</h\d>$", "", inner)
    txt = text_of(inner)
    if not txt:
        return ""
    cls = head_class(w, pg)
    center = " center" if is_center(w) else ""
    if (w.get("hs") or {}).get("transform") == "uppercase":
        center += " caps"
    if len(txt) > 140:
        return f'<p class="t-lg{center}">{inner}</p>'
    if not pg.h1_done:
        pg.h1_done = True
        tag = "h1"
    else:
        tag = {"t-h1": "h2", "t-h2": "h2", "t-h3": "h3", "t-h4": "h3", "t-h5": "h4", "t-h6": "h4"}[cls]
        if w.get("tag") in ("h5", "h6") and cls in ("t-h5", "t-h6"):
            tag = "h4"
    return f'<{tag} class="{cls}{center}">{inner}</{tag}>'


BLOCK_TAGS = {"p", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "figure", "table", "details", "hr", "pre", "dl", "div", "section"}


def paragraphs(inner):
    """Group loose inline content (text, strong, a, br) at the top level into
    paragraphs, splitting on a double break, so prose sees blocks, not marks."""
    soup = BeautifulSoup(inner, "html.parser")
    # flatten wrapper divs that only hold content
    for d in soup.find_all("div"):
        if not d.get("class"):
            d.unwrap()
    out, run = [], []

    def flush():
        frag = "".join(str(n) for n in run).strip()
        run.clear()
        if not frag:
            return
        for part in re.split(r"(?:<br/?>\s*){2,}", frag):
            part = re.sub(r"^(<br/?>\s*)+|(\s*<br/?>)+$", "", part.strip())
            if BeautifulSoup(part, "html.parser").get_text(strip=True) or "<img" in part:
                out.append(f"<p>{part}</p>")

    for node in list(soup.contents):
        if isinstance(node, Tag) and (node.name in BLOCK_TAGS or "embed" in (node.get("class") or [])):
            flush()
            out.append(str(node))
        else:
            run.append(node)
    flush()
    return "".join(out)


def render_prose(html, center=False):
    inner = clean_inline(html)
    # the old 2017 pages' own little menu: this site's header replaces it
    if re.fullmatch(r"home\s*about\s*donate", text_of(inner), re.I):
        return ""
    inner = paragraphs(inner)
    if not text_of(inner) and "<img" not in inner and "<iframe" not in inner:
        return ""
    return f'<div class="prose{" center" if center else ""}">{inner}</div>'


def render_image(w, pg, src=None, link=None, rw=None):
    soup = BeautifulSoup(w["html"], "html.parser") if src is None else None
    if soup is not None:
        img = soup.find("img")
        if not img:
            return ""
        src = img.get("src")
        rw = int(img.get("data-rw") or 0)
        a = img.find_parent("a")
        link = a.get("href") if a else None
        alt = img.get("alt", "")
    else:
        alt = ""
    res = local_img(src)
    if not res:
        pg.warnings.append(f"image failed: {src}")
        return ""
    path, iw, ih = res
    if re.fullmatch(r"[\w .()%-]+\.(jpe?g|png|gif|webp)", alt or "", re.I) or "Picture of" in (alt or ""):
        alt = ""
    alt = alt.replace('"', "&quot;")
    center = is_center(w) if w else True
    key = upload_key(src)
    if key in ROUND or key.replace("%CC%83", "̃") in ROUND:
        cells = max(8, min(20, round((rw or 200) / 12)))
        body = f'<div class="media cc-round portrait" style="--media-w: {cells}; --media-h: {cells}"><img src="{{{{root}}}}{path}" alt="{alt}" loading="lazy"></div>'
    else:
        size = f' width="{iw}" height="{ih}"' if iw and ih else ""
        style = ""
        if rw and rw < 900:
            style = f' style="--pic-w: {max(6, round(rw / 12))}"'
        body = f'<figure class="pic{" center" if center else ""}"{style}><img src="{{{{root}}}}{path}" alt="{alt}" loading="lazy"{size}></figure>'
        if link:
            body = body.replace("<img", f'<a href="{map_href(link)}"><img', 1).replace("></figure>", "></a></figure>", 1)
            return body
        return body
    if link:
        body = f'<a class="portrait-link" href="{map_href(link)}">{body}</a>'
    return body


def render_button(w):
    href = w.get("href")
    label = re.sub(r"\s+", " ", w.get("text") or text_of(w["html"])).strip()
    if not label:
        return ""
    if re.search(r"regist|sign ?up|enroll", label, re.I):
        return ""
    if href:
        new = map_href(href)
        if new == REMOVE or new is None:
            return ""
        if new.startswith("#bio-"):
            USED_POPUPS.add(new[5:])
            return f'<div class="cluster center">{bio_button(new[5:], label)}</div>'

    center = " center" if is_center(w) or True else ""
    href_attr = f' href="{map_href(href)}"' if href else ""
    ext = ' rel="noopener"' if href and "oneworldindialogue.com" not in href else ""
    return f'<div class="cluster{center}"><a class="button cc-primary cc-lg"{href_attr}{ext}><span class="button-label">{label}</span></a></div>'


def render_accordion(w):
    soup = BeautifulSoup(w["html"], "html.parser")
    items = []
    for a in soup.find_all("a"):
        if a.get("href"):
            continue
        title = a.get_text(" ", strip=True)
        head = a.find_parent("div")
        body = head.find_next_sibling("div") if head else None
        content = clean_inline(body.decode_contents()) if body else ""
        items.append(f"<details><summary>{title}</summary>{content}</details>")
    if not items:
        return render_prose(w["html"])
    return '<div class="prose">' + "".join(items) + "</div>"


def render_carousel(urls, pg):
    imgs = []
    for u in urls:
        res = local_img(u)
        if res:
            path, iw, ih = res
            imgs.append(f'<figure class="rail-pic"><img src="{{{{root}}}}{path}" alt="" loading="lazy" width="{iw}" height="{ih}"></figure>')
    if not imgs:
        return ""
    return f'<div class="rail photo-rail" tabindex="0" role="region" aria-label="Photographs">{"".join(imgs)}</div>'


def render_author(w):
    soup = BeautifulSoup(w["html"], "html.parser")
    img = soup.find("img")
    name_el = soup.find(["h4", "h5", "h6", "h3"])
    name = name_el.get_text(" ", strip=True) if name_el else ""
    a = soup.find("a")
    href = map_href(a.get("href")) if a else None
    pic = ""
    if img:
        res = local_img(img.get("src"))
        if res:
            pic = f'<div class="media cc-round" style="--media-w: 8; --media-h: 8"><img src="{{{{root}}}}{res[0]}" alt="" loading="lazy"></div>'
    nm = f'<a href="{href}">{name}</a>' if href else name
    return f'<div class="person cluster">{pic}<p class="t-h6">{nm}</p></div>'


def render_icon_list(w):
    soup = BeautifulSoup(w["html"], "html.parser")
    lis = soup.find_all("li")
    if not lis:
        return render_prose(w["html"])
    items = "".join(f"<li>{clean_inline(li.decode_contents())}</li>" for li in lis)
    return f'<div class="prose"><ul>{items}</ul></div>'


def render_widget(w, pg):
    if not visible(w, pg):
        return ""
    if w["k"] == "raw":
        html = w["html"]
        m = re.match(r"^<(h[1-6])>(.*)</\1>$", html, re.S)
        if m:
            fake = {"k": "w", "type": "heading", "tag": m.group(1), "text": m.group(2), "s": w.get("s", {})}
            return render_heading(fake, pg)
        if html.startswith("<img") or html.startswith("<div><img"):
            return render_image({"html": html, "s": w.get("s", {})}, pg)
        return render_prose(html, center=w.get("s", {}).get("align") == "center")
    t = w["type"]
    if t == "heading":
        return render_heading(w, pg)
    if t in ("text-editor", "html", "shortcode", "image-box", "icon-box", "testimonial", "blockquote", "alert", "call-to-action", "price-list"):
        return render_prose(w["html"], center=is_center(w))
    if t == "image":
        return render_image(w, pg)
    if t == "video":
        if w.get("video"):
            return embed_html(w["video"])
        m = re.search(r'<iframe[^>]+src="([^"]+)"', w["html"])
        return embed_html(m.group(1)) if m else ""
    if t == "button":
        return render_button(w)
    if t in ("spacer",):
        return ""
    if t == "divider":
        return '<hr class="rule">'
    if t in ("accordion", "toggle"):
        return render_accordion(w)
    if t in ("image-carousel", "media-carousel", "image-gallery", "gallery"):
        urls = CAROUSELS.get(pg.slug) if t == "media-carousel" else None
        if not urls:
            urls = [i.get("src") for i in BeautifulSoup(w["html"], "html.parser").find_all("img")]
        return render_carousel(urls, pg)
    if t == "author-box":
        return render_author(w)
    if t == "icon-list":
        return render_icon_list(w)
    if t in ("social-icons", "share-buttons", "nav-menu", "form"):
        return ""
    pg.warnings.append(f"unknown widget {t}")
    return render_prose(w["html"])


def light_overlay(n):
    """Is the wash over this section's photograph light (so ink stays dark)?"""
    def lum(c):
        m = re.match(r"rgba?\((\d+), (\d+), (\d+)(?:, ([\d.]+))?\)", c or "")
        if not m:
            return None
        r, g, b = (int(m.group(i)) for i in (1, 2, 3))
        a = float(m.group(4)) if m.group(4) else 1
        return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255, a
    for node in [n] + [c for c in n.get("c", []) if c["k"] in ("sec", "col")]:
        for c in node.get("c", []) if node is not n else [node]:
            pass
    cands = [n.get("s", {}).get("bgColor")]
    stack = list(n.get("c", []))
    depth = 0
    while stack and depth < 40:
        c = stack.pop(0)
        depth += 1
        if c["k"] in ("sec", "col"):
            cands.append(c.get("s", {}).get("bgColor"))
            stack += c.get("c", [])
    for c in cands:
        v = lum(c)
        if v and v[1] >= 0.4:
            return v[0] > 0.6
    return False


def render_children(nodes, pg):
    """Render the children of a section or column: widgets, and columns grouped."""
    out = []
    buf_cols = []

    def flush():
        if not buf_cols:
            return
        cols = [c for c in buf_cols if render_col_has(c, pg)]
        buf_cols.clear()
        if not cols:
            return
        if len(cols) == 1:
            out.append(render_col(cols[0], pg, single=True))
            return
        ws = [c.get("w") or round(100 / len(cols)) for c in cols]
        rendered = [render_col(c, pg) for c in cols]
        if len(cols) == 2 and abs(ws[0] - ws[1]) > 8:
            a, b = ratio(ws[0], ws[1])
            out.append(f'<div class="split" style="--split-a: {a}; --split-b: {b}">' + "".join(rendered) + "</div>")
        else:
            out.append(f'<div class="cols" style="--cols: {len(cols)}">' + "".join(rendered) + "</div>")

    for n in nodes:
        if not visible(n, pg):
            continue
        if n["k"] == "col":
            buf_cols.append(n)
            continue
        flush()
        if n["k"] == "sec":
            inner = render_section_inner(n, pg)
            if inner:
                out.append(inner)
        else:
            h = render_widget(n, pg)
            if h:
                out.append(h)
    flush()
    return out


def ratio(a, b):
    from math import gcd
    a5, b5 = max(1, round(a / 5)), max(1, round(b / 5))
    g = gcd(a5, b5)
    return a5 // g, b5 // g


def render_col_has(c, pg):
    return any(visible(w, pg) and not is_empty_widget(w) for w in widgets_in(c))


def render_col(c, pg, single=False):
    parts = render_children(c.get("c", []), pg)
    body = "".join(parts)
    bc = c.get("s", {}).get("bgColor")
    boxed = bc and re.match(r"rgba?\((2[2-5]\d), (2[2-5]\d), (2[2-5]\d)(?:, (0?\.[4-9]\d*|1))?\)", bc)
    if boxed and not single:
        return f'<div class="card stack">{body}</div>'
    if boxed and single:
        return f'<div class="card stack">{body}</div>'
    if single:
        return body
    return f'<div class="stack">{body}</div>'


def render_section_inner(n, pg):
    """A nested section (not a top-level band)."""
    bg = css_url(n.get("s", {}).get("bgImage"))
    parts = render_children(n.get("c", []), pg)
    if not parts:
        if bg and not ORNAMENT.search(bg):
            res = local_img(bg)
            if res:
                return f'<figure class="pic"><img src="{{{{root}}}}{res[0]}" alt="" loading="lazy" width="{res[1]}" height="{res[2]}"></figure>'
        return ""
    return "".join(parts)


def render_top(n, pg):
    """A top-level band of the page."""
    if not visible(n, pg):
        return ""
    s = n.get("s", {})
    bg = css_url(s.get("bgImage"))
    # a band whose photo sits on its first inner section
    if not bg:
        kids = [c for c in n.get("c", []) if c["k"] in ("sec", "col")]
        if len(kids) == 1 and css_url(kids[0].get("s", {}).get("bgImage")):
            bg = css_url(kids[0]["s"]["bgImage"])
    content = [w for w in widgets_in(n) if visible(w, pg) and not is_empty_widget(w)]
    if not content:
        if not bg:
            return ""
        if ORNAMENT.search(bg):
            res = local_img(bg)
            return f'<div class="ornament" style="--ornament: url(\'{{{{root}}}}{res[0]}\')" aria-hidden="true"></div>' if res else ""
        res = local_img(bg)
        if not res:
            return ""
        return f'<figure class="banner"><img src="{{{{root}}}}{res[0]}" alt="" loading="lazy" width="{res[1]}" height="{res[2]}"></figure>'
    body = "".join(render_children(n.get("c", []), pg))
    if not body.strip():
        return ""
    if bg and ORNAMENT.search(bg):
        bg = None
    if bg:
        res = local_img(bg)
        if res:
            light = light_overlay(n)
            if light:
                scope = ' data-product="paper" data-theme="light"' if pg.dark else ""
            else:
                scope = "" if pg.dark else ' data-product="photo" data-theme="dark"'
            scope += ' data-wash="light"' if light else ' data-wash="dark"'
            return (f'<section class="band"{scope}><div class="band-media"><img src="{{{{root}}}}{res[0]}" alt="" loading="lazy"></div>'
                    f'<div class="stack band-body">{body}</div></section>')
    return f'<section class="block stack">{body}</section>'


# Wording that only made sense while the old site was live: notices about the
# move, sign-ups, "save the date". (slug or "*", pattern, replacement); an
# element left empty disappears.
TEXT_EDITS = [
    # Casa della Pace's site is down: no button to it, no "read more here".
    ("*", r'<a class="button[^"]*"[^>]*><span class="button-label">MORE INFO ON THE CASA</span></a>', ""),
    ("*", r", which you can read more about <strong>here</strong>\. *", ". "),
    ("*", r"<h\d[^>]*>[^<]*(?:Save the Date for Next Year|save the date!)[\s\S]*?</h\d>", ""),
    ("*", r"<h\d[^>]*>(?:(?!</h\d>)[\s\S])*?(?:Join us in 2019!|join us December 5-6, 2020)(?:(?!</h\d>)[\s\S])*?</h\d>", ""),
    ("global-dialogue-lab/", r"<h1[^>]*>We're under construction[^<]*</h1>",
     '<h1 class="t-h2 center">The Global Dialogue Lab</h1><div class="prose center"><p>Recordings of the Lab\'s dialogues with change-makers from around the world.</p></div>'),
    ("global-dialogue-lab/", r"<p>Sign up above to get regular updates on all our Global Dialogue Labs\.</p>", ""),
    ("global-dialogue-lab/", r"Short Takes -- Register to Access the Full Dialogue", "Short Takes"),
    ("owbw-2021/", r" It is a work in progress–we are adding more spiritual guides and changing times to meet their needs\.", ""),
    ("owbw-2020/", r"<strong>You are welcome to register! </strong>Registration is free\. ", ""),
    ("owbw-2019/", r"REGISTRANTS WILL RECEIVE RECORDINGS OF ALL GUIDED SESSIONS\.<br/><br/> ", ""),
    ("owbw-about/", r"<p><a>Register Here!</a></p>", ""),
    ("owbw-audios-2017/", r" You do not need to sign up again\. You will receive information about this if you stay subscribed to our email list\.", ""),
    ("be-together/", r" To register for free, <a [^>]*>click here\.</a> A recording is automatically sent out to everyone who is registered\.", ""),
    ("be-together/", r"<p>SIGN UP FOR OUR MAILING LIST FOR MORE EVENTS LIKE…</p>", ""),
    ("home-new/power-of-we/", r"<h\d[^>]*>Double image for mobile version[^<]*</h\d>", ""),
]


# Videos whose owners no longer allow embedding (oEmbed 401, checked
# 2026-12-01): a link to YouTube instead of an empty frame.
NO_EMBED = {"CQjnsfuEi84", "HVPmvutr-Vg", "QgUwMaZaUP4", "_Y_waHLQwmU", "eNFW82Ek4Rg", "t2gf_5YCa2c", "ue_fVn7oVto", "zZdGfRqG4ls"}
# The events' Teamup calendars open on today's month, so for a past event they
# are empty: the calendar goes, and the lines that introduced it.
SCHEDULE_LINE = re.compile(r"^(Working Schedule|Final Schedule|24-hour schedule|Global Schedule: 24-Hours|Here you find the schedule of all offerings|The times shown should be|This is in your timezone|IMPORTANT: There have been last minute schedule changes|The schedule has been updated)", re.I)


def drop_dead_embeds(html):
    html = re.sub(r'<div class="embed[^"]*"><iframe[^>]*teamup\.com[^>]*></iframe></div>', "", html)
    for vid in NO_EMBED:
        html = re.sub(rf'<div class="embed"><iframe[^>]*embed/{re.escape(vid)}[^>]*></iframe></div>',
                      f'<div class="cluster center"><a class="button cc-outline" href="https://www.youtube.com/watch?v={vid}" rel="noopener"><span class="button-label">Watch on YouTube</span></a></div>', html)
    soup = BeautifulSoup(html, "html.parser")
    for el in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "p"]):
        if SCHEDULE_LINE.search(el.get_text(" ", strip=True)):
            el.decompose()
    return str(soup)


def apply_text_edits(slug, html):
    html = drop_dead_embeds(html)
    for where, pat, rep in TEXT_EDITS:
        if where in ("*", slug):
            html = re.sub(pat, rep, html)
    for _ in range(3):
        html = re.sub(r'<(p|h\d|div|section)(?: class="[^"]*")?>\s*</\1>', "", html)
        # two ornaments with nothing between them (a sign-up went): keep one
        html = re.sub(r'(<div class="ornament"[^>]*></div>)(\s*<div class="ornament"[^>]*></div>)+', r"\1", html)
        html = re.sub(r'<div class="prose[^"]*">\s*</div>', "", html)
        html = re.sub(r'<section class="block stack">\s*</section>', "", html)
    return html


def render_page(slug, data, popups=None):
    pg = Page(slug, data)
    USED_POPUPS.clear()
    tops = data.get("tree", [])
    html = []
    loose = []  # widgets with no section of their own share one

    def flush():
        if loose:
            html.append('<section class="block stack">' + "".join(loose) + "</section>")
            loose.clear()

    for n in tops:
        if n["k"] in ("sec", "col"):
            flush()
            h = render_top(n, pg)
            if h:
                html.append(h)
        else:
            w = render_widget(n, pg)
            if w:
                loose.append(w)
    flush()
    if USED_POPUPS:
        html.append(render_popups({"__popups": popups or {}}))
    return apply_text_edits(slug, "\n".join(html)), pg


def pretty(html):
    # one block per line for readable diffs; no reformatting inside
    html = re.sub(r"(</(section|div|figure|h\d|p|details|ul|ol)>)\s*(<(section|div|figure|h\d|p|details|ul|ol|hr)\b)", r"\1\n\3", html)
    return html


def main():
    data = json.loads(SRC.read_text(encoding="utf-8"))
    only = sys.argv[1:]
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    PAGES_DIR.mkdir(parents=True, exist_ok=True)
    for page in PAGES:
        slug = page["slug"]
        if only and slug not in only:
            continue
        if slug in HAND_WRITTEN:
            continue
        key = slug if slug else "home"
        if key not in data:
            print("missing in scrape:", key)
            continue
        body, pg = render_page(slug, data[key], data.get("__popups"))
        name = page["file"]
        front = json.dumps({k: v for k, v in page.items() if k in ("title", "description")}, ensure_ascii=False)
        (PAGES_DIR / name).write_text(f"<!-- {front} -->\n" + pretty(body) + "\n", encoding="utf-8")
        print(f"{slug or 'home'}: {len(body)} chars" + (f"  warnings: {pg.warnings}" if pg.warnings else ""))
    if _img_failed:
        print("images that failed:", *_img_failed, sep="\n  ")


if __name__ == "__main__":
    main()
