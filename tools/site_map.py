"""The site's pages, in one place: their addresses, titles, looks and menus.

Each page is served at /<slug>/ (index.html inside a folder), the same
addresses the WordPress site used, so old links keep working.

  scope   the product scope its <main> takes (see owid.css); None is OWiD's own
  dark    the scope is always dark
  fonts   extra Google Fonts families the scope's headings need
"""
import re
import urllib.parse

ORIGIN_HOSTS = ("oneworldindialogue.com", "www.oneworldindialogue.com")

PAGES = [
    {"slug": "", "file": "home.html", "title": "One World in Dialogue",
     "description": "Co-creating a global we-space to birth a new activism. Dialogue, meditation and global events from One World in Dialogue."},
    {"slug": "about/", "file": "about.html", "title": "About",
     "description": "One World in Dialogue was created in 2015 by Elizabeth Debold and Thomas Steininger as part of emerge bewusstseinskultur e.V."},
    {"slug": "owid-courses/", "file": "owid-courses.html", "title": "Courses",
     "description": "Current offerings and past courses in emergent dialogue."},
    {"slug": "past-events/", "file": "past-events.html", "title": "Past Global Events",
     "description": "Retreats, pilgrimages and 24-hour global vigils from One World in Dialogue, 2015 to 2021."},
    {"slug": "new-year-2021/", "file": "new-year-2021.html", "title": "Global New Year Retreat 2021", "menu": "Global New Year Retreat 2021",
     "scope": "newyear", "fonts": ["Baumans"], "year": 2021,
     "description": "A meditation and dialogue retreat across the turning of the year, on site at Loheland and online."},
    {"slug": "owbw-2021/", "file": "owbw-2021.html", "title": "One World Bearing Witness 2021", "menu": "One World Bearing Witness 2021",
     "scope": "witness", "dark": True, "fonts": ["Ubuntu Condensed"], "year": 2021,
     "description": "Bearing witness to the creativity of life: a 24-hour live, online global ritual, December 4-5, 2021."},
    {"slug": "assisi-2021/", "file": "assisi-2021.html", "title": "Assisi 2021", "menu": "Assisi 2021",
     "scope": "assisi", "fonts": ["Amarante"], "year": 2021,
     "description": "Return to the sacred heart of Italy: a global pilgrimage, meditation and dialogue retreat, August 1-11, 2021."},
    {"slug": "global-pilgrimage-2020/", "file": "global-pilgrimage-2020.html", "title": "Assisi 2020", "menu": "Assisi 2020",
     "scope": "assisi", "fonts": ["Amarante"], "year": 2020,
     "description": "A global pilgrimage to Assisi: meditation and dialogue retreat, 2020."},
    {"slug": "be-together/", "file": "be-together.html", "title": "Be Together 2020", "menu": "Be Together 2020",
     "scope": "witness", "dark": True, "fonts": ["Ubuntu Condensed"], "year": 2020,
     "description": "We're all in this together: an online global meditation."},
    {"slug": "owbw-2020/", "file": "owbw-2020.html", "title": "One World Bearing Witness 2020", "menu": "OWBW 2020",
     "scope": "witness", "dark": True, "fonts": ["Ubuntu Condensed"], "year": 2020,
     "description": "One humanity, belonging to Earth: a 24-hour online global vigil, December 2020."},
    {"slug": "owbw-2019/", "file": "owbw-2019.html", "title": "One World Bearing Witness 2019", "menu": "OWBW 2019",
     "scope": "witness", "dark": True, "fonts": ["Ubuntu Condensed"], "year": 2019,
     "description": "Belonging to Earth: a 24-hour online global vigil, December 7-8, 2019."},
    {"slug": "owbw-2019-recordings/", "file": "owbw-2019-recordings.html", "title": "OWBW 2019 Recordings", "menu": "OWBW 2019 Recordings",
     "scope": "witness", "dark": True, "fonts": ["Ubuntu Condensed"], "year": 2019,
     "description": "Recordings from One World Bearing Witness 2019, Belonging to Earth."},
    {"slug": "owbw-2018-videos/", "file": "owbw-2018-videos.html", "title": "OWBW 2018 Videos", "menu": "OWBW 2018",
     "scope": "witness", "dark": True, "fonts": ["Ubuntu Condensed"], "year": 2018,
     "description": "Videos from One World Bearing Witness 2018."},
    {"slug": "ritual-recordings/", "file": "ritual-recordings.html", "title": "OWBW 2017 Videos", "menu": "OWBW 2017 Videos",
     "scope": "witness", "dark": True, "fonts": ["Ubuntu Condensed"], "year": 2017,
     "description": "Ritual videos and seminars from One World Bearing Witness 2017."},
    {"slug": "owbw-audios-2017/", "file": "owbw-audios-2017.html", "title": "OWBW 2017 Audios", "menu": "OWBW 2017 Audios",
     "scope": "witness", "dark": True, "fonts": ["Ubuntu Condensed"], "year": 2017,
     "description": "Audio recordings from One World Bearing Witness 2017."},
    {"slug": "one-world-rising-audio-downloads/", "file": "one-world-rising-audio-downloads.html", "title": "One World Rising 2015 Audios", "menu": "OWR 2015 Audios",
     "scope": "night", "dark": True, "year": 2015,
     "description": "Audio downloads from One World Rising, September 2015."},
    {"slug": "global-dialogue-lab/", "file": "global-dialogue-lab.html", "title": "Global Dialogue Lab",
     "description": "The Global Dialogue Lab: changing the way we make change."},
    {"slug": "global-dialogue-lab/global-dialogue-lab-archives/", "file": "global-dialogue-lab-archives.html", "title": "Global Dialogue Lab Archives",
     "description": "The Global Dialogue Lab's video archive."},
    {"slug": "contact-us/", "file": "contact-us.html", "title": "Contact Us",
     "description": "Questions, comments, or want to get involved? Get in touch with One World in Dialogue."},
    {"slug": "contact/", "file": "contact.html", "title": "Contact",
     "description": "Get in touch with One World in Dialogue."},
    {"slug": "donate/", "file": "donate.html", "title": "Donate",
     "description": "Support One World in Dialogue and its programs through emerge bewusstseinskultur e.V."},
]

# The main menu. "events" is the Past Global Events dropdown, in this order.
NAV = ["about/", "owid-courses/", "events", "contact-us/"]
EVENTS = ["new-year-2021/", "owbw-2021/", "assisi-2021/", "global-pilgrimage-2020/", "be-together/", "owbw-2020/",
          "owbw-2019/", "owbw-2019-recordings/", "owbw-2018-videos/", "ritual-recordings/", "owbw-audios-2017/",
          "one-world-rising-audio-downloads/"]
FOOTER = ["about/", "global-dialogue-lab/", "global-dialogue-lab/global-dialogue-lab-archives/", "owid-courses/", "contact-us/"]

# Old addresses that now live elsewhere on this site.
ALIASES = {"owbw/": "owbw-2019/", "course-archives-2/": "owid-courses/", "contact-us-2/": "contact-us/"}

BY_SLUG = {p["slug"]: p for p in PAGES}


def slug_for_url(href):
    """A link to the old site -> the slug of the page here, or None."""
    try:
        u = urllib.parse.urlparse(href)
    except ValueError:
        return None
    if u.netloc and u.netloc not in ORIGIN_HOSTS:
        return None
    if not u.netloc and not href.startswith("/"):
        return None
    path = u.path.lstrip("/")
    if path and not path.endswith("/"):
        path += "/"
    path = ALIASES.get(path, path)
    return path if path in BY_SLUG else None
