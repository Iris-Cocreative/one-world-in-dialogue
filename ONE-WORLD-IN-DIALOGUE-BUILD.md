# One World in Dialogue · build

Source of truth for the static rebuild of oneworldindialogue.com. What exists, what's open, what's next.

## What exists (2026-12-01)

A static copy of every page linked from the old site's menus (main menu, top bar, footer), on Trellis 0.11, at the same addresses:

| Page | Address | Look |
|---|---|---|
| Home | `/` | OWiD |
| About | `/about/` | OWiD, night bands |
| Courses | `/owid-courses/` | OWiD |
| Past Global Events (new index) | `/past-events/` | OWiD |
| Global New Year Retreat 2021 | `/new-year-2021/` | `newyear` |
| One World Bearing Witness 2021 | `/owbw-2021/` | `witness` |
| Assisi 2021 | `/assisi-2021/` | `assisi` |
| Assisi 2020 | `/global-pilgrimage-2020/` | `assisi` |
| Be Together 2020 | `/be-together/` | `witness` |
| OWBW 2020 | `/owbw-2020/` | `witness` |
| OWBW 2019 "Belonging to Earth" | `/owbw-2019/` (and `/owbw/` redirects here) | `witness` |
| OWBW 2019 Recordings | `/owbw-2019-recordings/` | `witness` |
| OWBW 2018 Videos | `/owbw-2018-videos/` | `witness` |
| OWBW 2017 Videos | `/ritual-recordings/` | `witness` |
| OWBW 2017 Audios | `/owbw-audios-2017/` | `witness` |
| One World Rising 2015 Audios | `/one-world-rising-audio-downloads/` | `night` |
| Global Dialogue Lab | `/global-dialogue-lab/` | OWiD |
| Global Dialogue Lab Archives | `/global-dialogue-lab/global-dialogue-lab-archives/` | OWiD (a note: the archive was password-protected) |
| Contact Us, Contact | `/contact-us/`, `/contact/` | OWiD |
| Donate | `/donate/` (the Donorbox form, bank details) | OWiD |

Plus the informational pages those link to (added 2026-12-01, second pass):

| Page | Address | Look |
|---|---|---|
| Assisi 2021: On Site, Online | `/on-site-2021/`, `/online-2021/` | `assisi` |
| Assisi 2020: On Site, Online | `/on-site-retreat/`, `/online-retreat/` | `assisi` |
| About One World Bearing Witness | `/owbw-about/` | `witness` |
| The Power of We (2019 program) | `/home-new/power-of-we/` | OWiD (hand-tidied) |
| Bios: Elizabeth Debold, Thomas Steininger, Rami Mukyu Efal, David Nicol | `/blog/debold/`, `/blog/dr-thomas-steininger/`, `/blog/rami-efal/`, `/blog/david-nicol/` | OWiD |

Plus `404.html` and redirects for `/owbw/`, `/course-archives-2/`, `/contact-us-2/`, `/contact/` and `/home-new/`.

**Second pass (2026-12-01).**
- **Header** as the old site's: a large logo, a utility row (Contact, Donate, social icons) over the menu in light capitals, a gradient underline on hover and on the current page, and the orchid-to-sky gradient bar.
- **Footer:** deeper night, white logo, three columns (tagline, Explore, Now on evolve world with social icons), and the small print with Donate.
- **Home, Courses, Contact** rewritten by hand around evolve world: current offerings at [We evolve](https://www.evolve-world.org/we-evolve), events at [evolve live](https://www.evolve-world.org/evolve-live). The OWBW 2022 banner and the "between platforms / work in progress / under construction" notices are gone.
- **Every event page** carries an archive note pointing to evolve world.
- **Sign-ups removed** everywhere: registration buttons and links, "save the date", "register here", fees, "join us next year". The rules live in `tools/import.py` (`REGISTRATION`, `TEXT_EDITS`), so a re-import keeps them.
- **OWBW 2020 bios**, which opened as Elementor popups, are Trellis modal dialogs (`command="show-modal"`, with `site.js` for browsers without it).
- **Dead links** fixed or unlinked (list in `DEAD` in `tools/import.py`). Radio evolve's own domain has a broken certificate, so it links to evolve-world.org/radio-evolve. Casa della Pace's site returns errors on every page, so its name is plain text.
- **Empty embeds dropped:** the Teamup schedule calendars open on today's month and showed nothing for past events. Eight OWBW 2019 recordings no longer allow embedding, so they are "Watch on YouTube" links.

**How it was made.** The live site blocks plain HTTP clients, so each page was read in a real browser (Playwright) and its Elementor/Cornerstone structure (sections, columns, widgets, backgrounds) saved to `tools/source/pages.json`. `tools/import.py` turned that into Trellis markup in `pages/` and downloaded every image (216, capped at 2000px wide) and the one PDF into `assets/`. YouTube embeds use youtube-nocookie. Audio stays on its S3 bucket (`s3.eu-central-1.amazonaws.com/oneworldindialogue…`).

**The OWBW 2019 page.** WordPress page 5977 ("OWBW", slug `owbw-2019`, the target of the menu's "Past Global Events") is published but every request for it is redirected to `/owbw/`, which 404s, so it can't be seen on the live site. Its content was read through the WordPress REST API and imported. On the live site the fix is probably a redirect rule (Yoast or the Redirection plugin) that sends `/owbw-2019/` to `/owbw/`.

## Open

- **The eight OWBW 2019 recordings** that can't be embedded may be private; if so the "Watch on YouTube" links fail too. Someone with access to that YouTube account should check.
- **Casa della Pace** (casadellapace.org) was returning server errors on 2026-12-01; if it comes back, its links can return (remove its lines from `DEAD`).
- **Future tense on event pages.** The archived pages still describe their events as planned ("we will…"); the archive note frames them. Rewriting them in the past tense is open.
- **Two One World Rising portraits** (María Rahme, Thomas Hübl) are missing on the old server too.
- **Images are 46 MB.** Converting to WebP with `srcset` would roughly halve that.
- **Custom domain.** Served from GitHub Pages under `/one-world-in-dialogue/`. If oneworldindialogue.com moves here, add a `CNAME` and set `SITE_BASE` in `tools/build.py` to `/`.
- **Contact forms.** The old site had none in use (email addresses only), so none were built.
- **Social links.** Google+ is gone and was dropped; Facebook, X and LinkedIn are icon links (Phosphor icons, MIT, in `tools/icons/`) in the header, footer and contact page.

## Next

- evolve world (evolve-world.org, the parent platform), emerge bewusstseinskultur (custom code) and the Interbeing Monastery (in progress, custom code) are siblings. `owid.css` is written so a sibling can start from its root type and rhythm and swap the seeds; a shared ecosystem layer could be lifted out of it once a second site is on Trellis.
