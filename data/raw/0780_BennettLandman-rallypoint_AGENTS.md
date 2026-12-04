# Instructions for AI Coding Agents

Read this before changing Rallypoint. It covers how the project fits together, the rules that keep it safe and
private, and step-by-step recipes for the most common request: **branding a local copy for a specific team**.
The human-facing version of the branding steps is [docs/BRANDING.md](docs/BRANDING.md).

## What this project is

Rallypoint is a self-hosted Flask + SQLite app for team gatherings: invitations, one-click RSVPs, reminders, a
rate-limited email queue, door check-in and an expense reimbursement report. Guests use private links and never log in.
Organizers use `/parties/admin/*`.

- Everything is mounted under the URL prefix `/parties` (blueprint `parties` in `app.py`; `wsgi.py` and Apache expect it). Don't change the prefix.
- The database is one SQLite file. `models.init_db()` creates and updates the schema in place. Add columns through the existing add-missing-columns step in `init_db()` (it runs `ALTER TABLE … ADD COLUMN`). Don't add a migration framework.
- Email is never sent directly from a request. Code calls `models.queue_email(...)`; `scheduler_service.process_email_queue()` (run by `cron_worker.py`) sends it through `email_service.send_email()`.

## Setup, run, test

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # set ADMIN_PASSWORD; SESSION_COOKIE_SECURE=False for http://localhost
python seed.py                    # sample data: fictional people at example.org
python app.py                     # http://localhost:5050/parties/admin/login
python -m unittest test_app.py    # must pass before you finish; uses a throwaway database
```

Tests import the app with `PARTIES_DB_PATH` pointing at a temporary database. To run the app against a scratch database
yourself, set `PARTIES_DB_PATH=/tmp/somewhere/parties.db` (and `SECRET_KEY`, `ADMIN_PASSWORD`) in the environment.

## Ground rules

1. **Never commit secrets or live data:** `.env`, anything in `data/` (database, `secret_key`, receipts) or `static/uploads/`. They are in `.gitignore`; keep them there.
2. **No real people in code.** Sample and test data use invented names and `example.org` / `example.com` / `example.net` addresses only. Never copy names or emails from a user's roster, spreadsheet or mailbox into `seed.py`, tests, docs or screenshots.
3. **Keep guest pages private.** Public routes are reachable only through unguessable tokens (`/rsvp/<uuid>`, `/join/<token>`, `/signup/<token>`, `/optout/<uuid>`). Don't add a public listing of events or guests. A bare `/parties/` returns 404 on purpose.
4. **Escape user content.** Templates auto-escape. In Python-built HTML (emails, PDF), wrap every user-supplied value in `esc(...)`.
5. **Admin POSTs need CSRF.** Every form posting to `/parties/admin/*` includes `<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">`; `fetch` calls send the `X-CSRFToken` header.
6. **Run the full test suite** after any change, and update tests in the same change when you deliberately change a default they check (see [Tests that pin defaults](#tests-that-pin-defaults)).
7. Stay compatible with **Python 3.9** (CI tests 3.9 and 3.12): no `match` statements, no `X | Y` type unions at runtime.

---

## Recipe: brand a local copy for a team

Typical request: *"Make this ours: Harbor Design Studio, navy and cyan, here's our logo, our own banners and
affiliations."* Work through the parts the user asked for, in this order, and skip the rest.

### 0. Decide what belongs in data and what belongs in code

Names, colours, tagline, host name and logo are **runtime branding**, stored in the database and edited on the
Branding page (`/parties/admin/branding`). On a server that's already running, tell the user to set them there; don't
edit the database by hand. Change **code defaults** only when the user wants a fresh install, or **↺ Reset to Defaults**,
to come up branded, for example in their fork.

### 1. Default names and colours (`models.py`)

Edit `DEFAULT_BRANDING`:

```python
DEFAULT_BRANDING = {
    "app_name": "Harbor Studio Socials",   # navbar, <title>, test-email subject
    "org_name": "Harbor Design Studio",    # footer, email header/footer, opt-out & sign-up pages, PDF fallback
    "institution": "",                     # optional second name after "•"
    "tagline": "",                         # optional footer line
    "host_name": "",                       # "Hi {host_name}," in the post-party summary
    "primary_color": "#1e3a8a",            # also recolours emails and the PDF
    "primary_hover": "#172554",
    "accent_color": "#06b6d4",
    "bg_color": "#f0f9ff",
    "logo_filename": "",
}
```

Also set the matching CSS fallbacks in `static/css/style.css` `:root` (`--primary`, `--primary-hover`,
`--primary-light`, `--accent`, `--bg-color`), which apply before any branding is saved. Colours must be 6-digit hex
(`#rrggbb`); emails and the PDF ignore anything else and fall back to the default.

Don't search-and-replace `#814028` in `email_service.py` or `scheduler_service.py`. It's the placeholder
`TEMPLATE_PRIMARY` that `apply_brand_color()` swaps for the branded colour at send time.

### 2. Logo and site icon

- Navigation-bar logo for a running site: the user uploads it on the Branding page (`.png`, `.jpg`, `.gif`, `.webp`; see `ALLOWED_EXTENSIONS` in `config.py`).
- Browser-tab icon (`static/favicon.png`, `.ico`, `.svg`): either convert the user's square image into those three files with Pillow (256×256 PNG; ICO with sizes 16–256; an SVG embedding the PNG as base64), or change `PRIMARY` / `ACCENT` in `generate_favicon.py` and run it.
- Look at the result (open the PNG) before you finish.

### 3. Banners (`generate_headers.py` → `static/headers/*.svg`)

- Edit the `HEADERS` list. `id` becomes the filename and is stored on events as `headers/<id>.svg`, so use lowercase snake_case and keep existing ids unless the user wants them gone. `name` is the picker label, formatted `"Group • Title"`. `season` is the short uppercase label drawn on the banner. Keep the `emoji` and `tagline` keys too (current banners don't draw them).
- Run `python generate_headers.py`, delete `.svg` files for removed ids, and commit the script and the SVGs together. `test_40_committed_banners_match_generator` fails if they drift apart.
- Banners must stay well-formed XML. The generator escapes text; if you hand-write SVG, escape `&` as `&amp;` (`test_30` parses every file).
- Keep text in the top-left area. Pages overlay the event title on the bottom-left of the banner.
- The new-event form preselects `november_thanksgiving` (`templates/admin/party_edit.html`). Update that if you remove it.
- If the user supplies artwork, PNG/JPG files can't go in the presets directly: the picker expects `headers/<id>.svg`. Wrap each image in an SVG (`<svg width="1200" height="340" …><image href="data:image/png;base64,…"/></svg>`), or have organizers upload them per event instead.

### 4. Affiliation options

Change the option lists in `templates/_affiliation_select.html`, `templates/admin/roster.html` (the import default
dropdown) and `templates/admin/guest_edit.html`. If the user wants a different fallback than `Team Member`, change
`DEFAULT_AFFILIATION` in `models.py`, then `grep -rn "Team Member"` and update the literal defaults in `app.py`,
`importer.py`, `pdf_service.py`, the column default in `models.py` and the tests.

### 5. Wording

| Text | File |
| :--- | :--- |
| Invitation opening line default | `DEFAULT_INVITE_INTRO` in `models.py` |
| New-event form defaults (title, message, business purpose) | `templates/admin/party_edit.html` |
| Email bodies | `email_service.py` (invitation, update/cancel/waitlist notices, summary), `scheduler_service.py` (reminders) |
| 404 jokes | `not_found_jokes.py` (keys: `emoji`, `title`, `subtitle`, `story`, `terminal`) |
| Opt-out page states | `templates/optout.html` (keep the titles that tests assert, or update those tests) |
| PDF certification text | `pdf_service.py` |

Use the branding values instead of hard-coding a team name: `branding.org_name` / `branding.app_name` in templates,
`email_service.org_line()` or `models.get_branding()` in Python.

### 6. Server identity (`.env`)

For a deployment, help the user fill in `.env` from `.env.example`: `SMTP_FROM_NAME`, `ORGANIZER_NAME`, `TEAM_NAME`,
`ORGANIZATION_NAME`, `BASE_URL`. Never write real passwords into tracked files, and never echo the user's passwords back in chat.

### 7. Verify

1. `python -m unittest test_app.py`: all tests pass.
2. Start the app on a scratch database with `seed.py` data and look at: the dashboard, an event page, an RSVP page (`/parties/rsvp/<uuid>` from the event page's roster), `/parties/` (the 404 page), an opt-out page, and the Branding page.
3. `grep -rn` for the old names to catch leftovers.
4. Tell the user what changed, and which settings still have to be made on the running site (Branding page, Settings page, `.env`).

### Tests that pin defaults

| Test | Pins | If you change the default… |
| :--- | :--- | :--- |
| `test_12_visual_branding_editor` | Reset restores `app_name == "Rallypoint"` and `primary_color == "#814028"` | update the expected values |
| `test_29_summary_email_greets_configured_host` | `DEFAULT_BRANDING["host_name"] == ""` | update the expected value |
| `test_30_header_presets_are_valid_svg` | one `.svg` per `HEADERS` entry, all well-formed | regenerate and remove stale files |
| `test_40_committed_banners_match_generator` | SVGs equal generator output | run `python generate_headers.py` |
| `test_01` / `test_08` (404 pages) | the text "Page Not Found" and "Invitation-only" | keep them, or update the assertions |
| opt-out tests | titles "You're Opted Out", "Welcome Back", "Can't Unsubscribe a Whole Mailing List" | keep them, or update the assertions |

---

## Where things live

| Area | Files |
| :--- | :--- |
| Routes, auth, CSRF, admin pages | `app.py` |
| Schema, queries, settings, branding storage | `models.py` |
| Email HTML, `.ics`, SMTP, brand recolouring | `email_service.py` |
| Reminder rules, queue throttle (450/24h, 2 s apart) | `scheduler_service.py` |
| Bounce detection over IMAP | `bounce_service.py` |
| Reimbursement PDF / CSV | `pdf_service.py`, `build_reimbursement_csv` in `app.py` |
| Time zones, RSVP deadline logic | `event_time.py` |
| Spreadsheet / pasted-list import, export | `importer.py`, `exporter.py` |
| Production entry points | `wsgi.py` (Apache), `cron_worker.py` (every 5 min) |
| Config from `.env` | `config.py`, `.env.example` |
| Pages | `templates/` (guest pages), `templates/admin/` (organizer pages), `templates/base.html` (layout, injects brand colours) |
| Docs and screenshots | `docs/`; screenshots in `docs/images/` |

When you change something organizers or guests can see, update the matching section of `docs/USER_GUIDE.md` or
`docs/BRANDING.md`. If you retake screenshots, use only seed data (fictional people, `example.org`).
