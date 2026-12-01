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

Plus `404.html` and redirects for `/owbw/`, `/course-archives-2/`, `/contact-us-2/`.

**How it was made.** The live site blocks plain HTTP clients, so each page was read in a real browser (Playwright) and its Elementor/Cornerstone structure (sections, columns, widgets, backgrounds) saved to `tools/source/pages.json`. `tools/import.py` turned that into Trellis markup in `pages/` and downloaded every image (216, capped at 2000px wide) and the one PDF into `assets/`. YouTube embeds use youtube-nocookie. Audio stays on its S3 bucket (`s3.eu-central-1.amazonaws.com/oneworldindialogue…`).

**The OWBW 2019 page.** WordPress page 5977 ("OWBW", slug `owbw-2019`, the target of the menu's "Past Global Events") is published but every request for it is redirected to `/owbw/`, which 404s, so it can't be seen on the live site. Its content was read through the WordPress REST API and imported. On the live site the fix is probably a redirect rule (Yoast or the Redirection plugin) that sends `/owbw-2019/` to `/owbw/`.

## Open

- **Registration links point at old WordPress pages** (`/owbw-register/`, `/owbw2020-registration/`, `/new-year-registration-2021/`, `/owbw-2021-registration/`, `/be-together-registration/`, `/on-site-2021/`, `/online-2021/`, `/on-site-retreat/`, `/online-retreat/`, `/owbw-about/`) and `/blog/…` bios. These events are past; decide whether to drop the buttons, point them at evolve-world.org, or bring the bios over.
- **Teamup calendars** (New Year 2021, OWBW 2021, OWBW 2020 schedules) are third-party embeds; they may be empty now.
- **Two One World Rising portraits** (María Rahme, Thomas Hübl) are missing on the old server too.
- **Images are 46 MB.** Converting to WebP with `srcset` would roughly halve that.
- **Custom domain.** Served from GitHub Pages under `/one-world-in-dialogue/`. If oneworldindialogue.com moves here, add a `CNAME` and set `SITE_BASE` in `tools/build.py` to `/`.
- **Contact forms.** The old site had none in use (email addresses only), so none were built.
- **Social links.** Google+ is gone and was dropped; Facebook, X and LinkedIn kept as text links in the footer.

## Next

- evolve world (evolve-world.org, the parent platform), emerge bewusstseinskultur (custom code) and the Interbeing Monastery (in progress, custom code) are siblings. `owid.css` is written so a sibling can start from its root type and rhythm and swap the seeds; a shared ecosystem layer could be lifted out of it once a second site is on Trellis.
