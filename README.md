# django-resume

An offline-first, bilingual (Persian/English) resume platform for **HadiJad**.
It combines a conversion-oriented public CV with a private owner dashboard,
custom date/time pickers, Excel-like table filters, Jalali/Gregorian rendering
and a complete 15-minute idle sign-out policy.

- **Public site:** `/` (FA/EN, RTL/LTR, light/dark, print view, SEO).
- **Owner dashboard:** `/dashboard/` (login required; CRUD for every content
  type, inbox, security).
- **Default login after installation:** `admin` / `admin+123456`.
  **Change it immediately** on `/dashboard/security/`.
- **Stack:** Django 5.2 LTS, SQLite (WAL), Gunicorn (2 workers), WhiteNoise,
  Pillow, jdatetime, python-dotenv, optional geoip2/maxminddb.
- **No CDN, external fonts, external JS/CSS, or runtime API calls.**
- **PWA-ready on mobile:** installable manifest, app icons, offline service
  worker and a cached offline fallback page.
- **Developer guide:** [`docs/DEVELOPER.md`](docs/DEVELOPER.md) (English) and
  [`docs/DEVELOPER.fa.md`](docs/DEVELOPER.fa.md) (Persian).

---

## 1. Feature tour

### Public resume (`/`)

- Hero with photo, name, role, tagline, availability badge, remote/relocation
  badges, contact-hours badge, optional “available from” timestamp and CV PDF.
- Headline statistics (years in IT, projects, skills; optional insurance
  record that is private by default).
- Professional summary, editable capability cards, grouped skill matrix,
  experience timeline with quantified achievements, featured/completed
  projects, certifications (with optional images), education, published
  testimonials and social links.
- Every public section (About, Capabilities, Skills, Experience, Projects,
  Education & certifications, Testimonials, Contact) has an editable bilingual
  heading, kicker and subtitle plus a visibility toggle.
- Contact form that stores messages in the dashboard inbox (honeypot-free,
  server-side validation, Persian/Arabic digit normalization).
- SEO: description, canonical URL, Open Graph tags, JSON-LD `Person`,
  `sitemap.xml`, `robots.txt`.
- Print view `/cv/print/` with a dedicated `print.css` (no navbar/clock bar).
- PWA support: `/manifest.webmanifest`, root-scoped `/sw.js`, 192/512/maskable
  PNG icons, Apple touch icon and `/offline/` fallback.

### Owner dashboard (`/dashboard/`)

- Overview: completeness meter, unread inbox count, last login, quick links,
  recent messages and **“Content needing attention”** hints for missing facts.
- Profile and site settings with photo upload. Any uploaded image is
  center-cropped and converted to a standard JPEG size (profile 512 × 512,
  capabilities 800 × 450, projects 1200 × 675, certifications 800 × 450,
  testimonials 256 × 256, Open Graph 1200 × 630).
- Generic CRUD for skills, capabilities, experience, achievements, projects,
  education, certifications, testimonials and social links.
- Page sections manager for the bilingual heading, kicker, subtitle and
  visibility of every public section.
- Inbox with read/unread toggling and message detail.
- Security page with password change, last login and the active session
  policy.
- Global clock/calendar bar on every page: Jalali + Persian digits in FA,
  Gregorian in EN, ticking seconds.
- Dark/light theme toggle persisted in `localStorage`; all colors come from
  `static/css/tokens.css`.
- Language menu with Iranian and UK flags; `?lang=fa|en` links work without
  JavaScript.

**Content managed from the dashboard:**

| Area | Dashboard page | Editable content |
|------|----------------|------------------|
| Profile & contact | Profile | Photo, name, bilingual job title/tagline/summary, location, email, phone + visibility, Telegram/GitHub/LinkedIn/website URLs, availability badge, available-from datetime, remote/relocation preferences, years in IT, insurance record + visibility, contact hours, CV PDF |
| Capabilities | Capabilities | Bilingual title/description, icon, image, visibility, order |
| Skills | Skills | Bilingual name/note, category, level 1–5, order |
| Experience | Experience | Company, bilingual role/location/description, start/end dates, current flag, order |
| Achievements | Achievements | Parent experience, bilingual text, order |
| Projects | Projects | Bilingual title/summary/description, slug, status, tech stack, image, repo/live URLs, featured flag, dates, order |
| Education | Education | Bilingual degree/field/description, institution, dates, order |
| Certifications | Certifications | Name, issuer, issue date, credential ID, verification URL, image, order |
| Testimonials | Testimonials | Author, role/company, bilingual quote, date, avatar, published flag, order |
| Social links | Social links | Platform, URL, icon, order |
| Page sections | Page sections | Visibility and bilingual kicker/heading/subtitle for all eight public sections (blank fields fall back to built-in defaults) |
| Site settings | Site settings | Bilingual site name, meta description and footer note, social share image, accent color, default language, contact email |
| Messages | Messages | Read/unread toggle, detail view, delete |

**Image sizes and automatic conversion:**

Every uploaded image is EXIF-rotated, center-cropped, flattened onto white when
transparent and converted to a JPEG at the exact standard size below. Smaller
images are scaled up and larger ones are scaled down, so any upload renders
consistently on the public page; keep the main subject near the center. The
dashboard form help text shows the same sizes. Uploaded files are served from
`/media/` in all modes (including `DEBUG=False`), and existing uploads can be
normalized with `manage.py normalize_media` (`update.sh` runs it automatically).

| Image | Dashboard page | Standard output | Recommended upload |
|-------|----------------|-----------------|--------------------|
| Profile photo | Profile | 512 × 512 px square JPEG | 800 × 800 px or larger, 1:1 |
| Capability image | Capabilities | 800 × 450 px (16:9) JPEG | 1200 × 675 px or larger, 16:9 |
| Project image | Projects | 1200 × 675 px (16:9) JPEG | 1600 × 900 px or larger, 16:9 |
| Certification image | Certifications | 800 × 450 px (16:9) JPEG | 1000 × 563 px or larger, 16:9 |
| Testimonial avatar | Testimonials | 256 × 256 px square JPEG | 512 × 512 px or larger, 1:1 |
| Social share image | Site settings | 1200 × 630 px JPEG | 1200 × 630 px or larger, ~1.91:1 |
| CV file | Profile | PDF (not resized) | PDF document |

### Interaction components

- **HC picker** (`static/js/hc-picker.js`): dependency-free date, time and
  datetime picker with locale-aware calendar, month/year navigation, time
  steppers, hidden ISO value and typed-input validation. Used in forms and in
  table-filter popovers.
- **Excel-like filters** (`static/js/table-filters.js`): distinct-value
  checklists, text contains/equals/starts-with, numeric operators including
  between, date/time/datetime ranges, sorting, pagination, per-column clear
  and a global “Clear all filters” button.
- **Idle guard** (`static/js/session-idle.js` + middleware): warning countdown,
  “Stay signed in” keep-alive and POST sign-out. The server enforces the same
  timeout, so closing the tab cannot bypass it.

### Internationalization and locale rules

Resolution order for every request:

1. `?lang=fa|en`
2. `lang` cookie (one year)
3. `SiteSettings.default_language` when forced to `fa`/`en`
4. GeoIP country (`IR` → fa, other countries → en)
5. Private/LAN address → fa
6. `DEFAULT_LANGUAGE` from `.env`

All database dates are Gregorian; FA renders Jalali dates and Persian digits,
EN renders Gregorian dates and ASCII digits. The Persian catalog is complete
(`locale/fa/LC_MESSAGES/django.po` and committed `.mo`), including validation
errors, login alerts, picker strings and filter labels.

---

## 2. Architecture

```
Browser (FA/EN, light/dark, RTL/LTR)
        │  HTTP :8000 (LAN / VPS)
        ▼
Gunicorn 2 workers ── WhiteNoise (static files, compressed)
        │
Django 5.2 (config/)
        ├─ resume/      public page, print view, contact form, SEO,
        │               language resolution, models, seed command
        ├─ dashboard/   login throttle, idle middleware, generic CRUD,
        │               table registry, owner templates
        ├─ SQLite       db.sqlite3 (WAL, ignored by git)
        ├─ media/       uploaded photos/PDFs (ignored by git)
        ├─ locale/fa/   gettext catalog (.po + committed .mo)
        ├─ static/      tokens, CSS, JS, fonts, inline SVG sprite
        ├─ geoip/       bundled DB-IP Country Lite mmdb
        └─ vendor/wheels/<arch>  offline wheelhouses
```

Two Django apps are used: `resume` for public content and `dashboard` for
owner operations. See `DECISIONS.md` for every assumption and deviation.

---

## 3. Quickstart

Requirements: Linux, Python **>= 3.10** with `venv`, and `bash`.

```bash
git clone https://github.com/HadiJad/django-resume.git
cd django-resume
bash install.sh
```

The installer:

1. detects the architecture (`x86_64` / `aarch64`);
2. deletes and recreates `.venv` (fresh every time);
3. installs pinned requirements from PyPI, or from `vendor/wheels/<arch>` when
   `--offline` is passed or PyPI is unreachable;
4. creates `.env` with a random `SECRET_KEY` (existing `.env` is preserved);
5. migrates SQLite, collects static files, compiles the FA catalog, seeds
   content and creates `admin` / `admin+123456`;
6. installs/enables the systemd unit when it has root and systemd, otherwise
   starts Gunicorn with a PID file and adds a cron `@reboot` entry when
   available;
7. prints local and LAN URLs.

Open `http://127.0.0.1:8000/` and `http://127.0.0.1:8000/dashboard/`.

### Offline installation

Wheelhouses for **x86_64** and **aarch64**, Python **3.10–3.14**, are committed
under `vendor/wheels/`:

```bash
bash install.sh --offline --yes
```

No network access is required for Python packages. Fonts, icons, Jalali
conversion and the GeoIP country database are already vendored. If your host
has no matching wheelhouse, use the online path or build wheels on the target
machine with `pip wheel -r requirements.txt -w vendor/wheels/<arch>`.

### Manual development run

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env          # then set SECRET_KEY
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_resume
.venv/bin/python manage.py createsuperuser
bash start.sh --dev           # runserver on 0.0.0.0:$PORT
```

---

## 4. Environment variables

`.env` is read by `config/settings.py` through `python-dotenv`. Never commit it.

| Variable | Default | Purpose |
|----------|---------|---------|
| `PORT` | `8000` | HTTP port for Gunicorn and scripts. |
| `DEBUG` | `False` | Django debug mode. Keep `False` in production. |
| `ALLOWED_HOSTS` | `*` | Comma-separated hosts; set the real domain/VPS IP. |
| `SECRET_KEY` | generated | Django secret; `install.sh` generates a random value. |
| `DEFAULT_LANGUAGE` | `fa` | Final fallback language (`fa` or `en`). |
| `TIME_ZONE` | `Asia/Tehran` | Storage/render timezone for aware datetimes. |
| `IDLE_TIMEOUT` | `900` | Seconds of inactivity before sign-out (15 min). |
| `LOGIN_RATE_LIMIT_ATTEMPTS` | `5` | Failed logins before a temporary lock. |
| `LOGIN_RATE_LIMIT_SECONDS` | `300` | Lock duration in seconds. |
| `GEOIP_DB` | auto | Path to an `.mmdb`; empty = first file in `geoip/`. |
| `TRUST_PROXY_HEADERS` | `False` | Honor `X-Forwarded-For` behind a trusted proxy. |
| `SECURE_SSL_REDIRECT` | `False` | Redirect HTTP to HTTPS (enable behind TLS). |
| `SESSION_COOKIE_SECURE` | `False` | Secure-only session cookie (HTTPS only). |
| `CSRF_COOKIE_SECURE` | `False` | Secure-only CSRF cookie (HTTPS only). |
| `SECURE_HSTS_SECONDS` | `0` | HSTS max-age; enable only when fully HTTPS. |
| `CSRF_TRUSTED_ORIGINS` | empty | Comma-separated origins for HTTPS deployments. |

`check --deploy` reports four HTTPS-related warnings while these switches are
off. They are intentionally off for the default LAN/HTTP installation; turn
them on when TLS terminates in Nginx/Caddy. See `SUMMARY.md`.

---

## 5. Scripts reference

All scripts print **English only**, use `set -euo pipefail`, resolve their own
directory and are idempotent where possible.

| Command | Behavior |
|---------|----------|
| `bash install.sh [--offline] [--port N] [--yes]` | Fresh venv, dependencies, `.env`, migrations, static, seed, admin user, systemd or PID fallback, service start. |
| `bash start.sh [--dev]` | Starts systemd service when available, otherwise daemonized Gunicorn on `0.0.0.0:$PORT` with `run/gunicorn.pid`. Refuses to start on an occupied port. `--dev` runs `manage.py runserver`. |
| `bash stop.sh` | Stops systemd service or the PID-file process; cleans stale PID files. |
| `bash restart.sh` | `stop` + `start` (or `systemctl restart`). Changing `PORT` in `.env` and running this moves the service. |
| `bash update.sh [--force] [--no-backup] [--refresh-wheels]` | Backs up `db.sqlite3` and `media/` to `backups/update-<timestamp>/`, fetches and fast-forwards the latest GitHub source (saves local edits with `git stash`; `--force` resets tracked code only), updates dependencies (online/offline), refreshes GeoIP, stops the service, migrates (auto-restores the database on failure), runs the idempotent seed for missing capabilities/page sections, normalizes existing uploaded images to standard sizes, collects static, compiles translations and restarts. `.env`, `db.sqlite3` and `media/` are preserved. |
| `bash uninstall.sh [--yes] [--backup]` | Removes the systemd unit, cron entry, venv, runtime/log/static artifacts and the project directory; `--backup` archives the database and media first. |

systemd unit template: `deploy/django-resume.service` (User/Group, working
directory, `EnvironmentFile`, 2 workers, restart on failure, basic hardening).

On hosts without root/systemd (including the QA host), the installer prints a
warning and uses the PID-file fallback plus a cron `@reboot` entry when
`crontab` exists. This deviation is documented in `SUMMARY.md` and
`DECISIONS.md`.

---

## 6. Security notes

- Login is rate-limited by username + client IP using Django’s cache; five
  failures lock the pair for five minutes by default.
- Idle timeout is enforced in `dashboard.middleware.IdleTimeoutMiddleware` and
  mirrored in `session-idle.js`. The session cookie age matches
  `IDLE_TIMEOUT`.
- CSRF protection is enabled on every form, including sign-out.
- Security headers: `X-Frame-Options: DENY`, `nosniff`, strict referrer
  policy, same-origin opener policy.
- Uploaded images are center-cropped, re-encoded to optimized JPEG through
  Pillow at exact standard dimensions before storage (see section 3).
- The public contact form never exposes the owner’s email address; messages
  land in the dashboard inbox.
- Never commit `.env`, `db.sqlite3`, `media/`, `logs/`, `run/` or
  `staticfiles/`.

---

## 7. Tests and QA

```bash
.venv/bin/python manage.py test
.venv/bin/python manage.py check
.venv/bin/python manage.py check --deploy
```

The suite covers digit/date utilities, Jalali round-trips, GeoIP/language
resolution, profile completeness, seed idempotency, contact form → Message,
public page rendering in both languages, offline asset audit, login rate
limiting, idle middleware, dashboard routes, CRUD, inbox, exact image
standardization for every upload field, legacy image normalization, production
media serving, capability/page-section content management and certification
images. Current result: **67 tests, all passing** (including PWA manifest,
service worker, offline page and full dashboard CMS coverage).

Useful manual checks:

```bash
# Offline audit: must print nothing
grep -rEn "https?://" templates/ static/ | grep -vE "example|localhost"

# No Persian characters in installer/script output
bash install.sh --offline --yes 2>&1 | grep -P "[\x{0600}-\x{06FF}]"

# Idle test: temporarily set IDLE_TIMEOUT=60, restart, wait, then restore.
```

---

## 8. Extending the dashboard (add a model)

1. Add the model to `resume/models.py` with bilingual fields and a
   `Meta.ordering`.
2. Run `manage.py makemigrations resume && manage.py migrate`.
3. Add a `ModelForm` in `dashboard/forms.py` (use
   `dashboard.widgets.PickerInput` for date/time/datetime fields).
4. Describe the table in `dashboard/registry.py`:
   ```python
   ModelSpec(
       slug="awards",
       model=Award,
       title=_("Awards"),
       singular=_("Award"),
       icon="award",
       form_class=AwardForm,
       columns=[Column("title_en", _("Title (English)")), Column("date", _("Date"), "date")],
   )
   ```
   List, add, edit and delete routes are generated automatically from the
   spec, and the table gets sorting, filtering and pagination.
5. Add the sidebar link in `templates/dashboard/base_dashboard.html` and a
   quick link in `templates/dashboard/overview.html` if useful.
6. Add the model to `resume/admin.py` for the secondary Django admin.
7. Wrap new template strings in `{% translate %}`; run
   `manage.py makemessages -l fa`, translate, then
   `manage.py compilemessages -l fa`.
8. Add tests: CRUD page renders, filter JSON contains the column, and any
   public rendering is translated correctly.
9. If the new model adds public section content, seed defaults from
   `seed_resume` and run it after migrations in `update.sh`.

---

## 9. Troubleshooting

| Symptom | Cause / fix |
|---------|-------------|
| `start.sh` says the port is in use | Another process owns `PORT`. Change `PORT` in `.env`, then `bash restart.sh`, or stop the other service. |
| `python3 >= 3.10 is required` | Install Python 3.10+ with `venv` and `pip`; re-run with `PYTHON_BIN=/path/to/python3`. |
| Offline install says wheelhouse missing | Use `x86_64`/`aarch64`, or build wheels on the target host; `vendor/wheels/` is architecture-specific. |
| Pillow cannot be installed | The bundled wheels cover CPython 3.10–3.14. On an unusual Python/ABI, install `libjpeg-dev zlib1g-dev` and rebuild, or use a supported Python. |
| `admin` login fails after reinstall | `install.sh` preserves an existing `admin` user/password. Use `manage.py changepassword admin` to reset it. |
| Static assets 404 | Run `.venv/bin/python manage.py collectstatic --noinput`; ensure Gunicorn uses `config.wsgi` (WhiteNoise is in middleware). |
| Uploaded image does not show | Ensure the service is restarted after updating so `/media/` is routed, then run `.venv/bin/python manage.py normalize_media`. Check that the file exists under `media/` and loads at `/media/...`. |
| Public site shows English on a LAN | Private IPs default to Persian; use `?lang=fa` or set `DEFAULT_LANGUAGE=fa`. Check the `lang` cookie. |
| GeoIP does not affect language | Put a valid `.mmdb` in `geoip/` or set `GEOIP_DB`; without a database the app falls back to cookie/default rules. |
| Signed out too quickly | `IDLE_TIMEOUT` in `.env` is in seconds (default 900); restart after changing it. |
| `check --deploy` HTTPS warnings | Expected on HTTP/LAN. Enable `SECURE_SSL_REDIRECT`, secure cookies and HSTS only after TLS is configured. |
| systemd unit not installed | The installer lacked root/systemd. Re-run as root, or use the PID-file fallback and `bash start.sh` after reboot. |

---

## 10. Repository layout

See §5 of `AGENT_TASK.md` for the full target. Highlights:

```
config/            settings, URLs, WSGI
resume/            models, public views, forms, i18n, PWA endpoints, seed, tests
dashboard/         auth, idle middleware, registry, CRUD views, tests
templates/         base, public (incl. offline), dashboard, registration, partials
static/            css/, js/ (incl. pwa.js), sw.js, manifest.webmanifest,
                   fonts/, vendor/jalaali.js, img/ (PWA icons)
locale/fa/         django.po + django.mo
geoip/             DB-IP Country Lite database + attribution
vendor/wheels/     offline wheelhouses (x86_64, aarch64)
deploy/            systemd unit template
docs/              DEVELOPER.md + DEVELOPER.fa.md developer guides
install.sh …       lifecycle scripts
DECISIONS.md       assumptions and deviations
SUMMARY.md         acceptance-criteria evidence
```

---

## 11. License

MIT — Copyright (c) 2026 HadiJad. See `LICENSE`.

Third-party assets and their licenses are listed in `LICENSE-THIRD-PARTY.md`.
