# Developer guide — django-resume (English)

This document is the English developer reference for maintaining, extending and
updating the project. For installation and feature details see `README.md`.
Persian version: [`DEVELOPER.fa.md`](DEVELOPER.fa.md).

## 1. Architecture at a glance

```
Browser (FA/EN, RTL/LTR, light/dark, PWA)
        |  HTTP :8000 (LAN / VPS)
        v
Gunicorn (2 workers) -- WhiteNoise (compressed static files)
        |
Django 5.2 (config/)
  |- resume/     public resume, contact form, SEO, language middleware,
  |              models, seed command, PWA endpoints (sw.js, manifest, offline)
  |- dashboard/  login throttle, idle middleware, generic CRUD, owner UI
  |- SQLite      db.sqlite3 (runtime data, ignored by git)
  |- media/      uploaded files (runtime data, ignored by git)
  |- static/     tokens.css, component CSS, JS, fonts, icons, manifest, sw.js
  |- locale/fa/  gettext catalog (.po + committed .mo)
  |- geoip/      bundled DB-IP country database
  `- vendor/wheels/<arch>/  offline wheelhouses
```

Key settings live in `config/settings.py` and are driven by `.env` (see
`.env.example`). Never commit `.env`, `db.sqlite3`, `media/`, `logs/`, `run/`,
`staticfiles/` or `backups/`.

## 2. Local development

```bash
git clone https://github.com/HadiJad/django-resume.git
cd django-resume
bash install.sh --yes
.venv/bin/python manage.py runserver 0.0.0.0:8000
# or: bash start.sh --dev
```

Useful commands:

```bash
.venv/bin/python manage.py migrate
.venv/bin/python manage.py makemigrations resume
.venv/bin/python manage.py collectstatic --noinput
.venv/bin/python manage.py makemessages -l fa
.venv/bin/python manage.py compilemessages -l fa
.venv/bin/python manage.py test
.venv/bin/python manage.py check
```

Default admin credentials created by `install.sh`: `admin` / `admin+123456`.
Change the password immediately from `/dashboard/security/`.

## 3. Lifecycle scripts and data safety

| Script | Purpose |
|--------|---------|
| `install.sh` | Creates `.venv`, installs requirements (PyPI or offline wheelhouse), keeps/creates `.env`, runs migrations, collects static files, compiles translations, seeds content, creates `admin`, installs systemd unit or PID fallback, starts the service. |
| `update.sh` | Fetches the latest `origin` branch from GitHub, backs up `db.sqlite3` (SQLite online backup API) and `media/` to `backups/update-<timestamp>/`, updates tracked source safely, installs dependencies, refreshes GeoIP, stops the service, migrates, runs the idempotent seed for missing default capabilities and page sections, normalizes existing uploaded images, collects static files, compiles translations and restarts. On a migration failure the database backup is restored automatically and the service is restarted. |
| `start.sh` / `stop.sh` / `restart.sh` | Service lifecycle using systemd when available, otherwise Gunicorn + PID file. |
| `uninstall.sh` | Removes service/cron/venv/project; `--backup` archives `db.sqlite3` and `media/` first. |

`update.sh` never overwrites `.env`, `db.sqlite3` or `media/`. Run it with
`bash update.sh`; use `--force` only to discard local tracked code changes,
`--no-backup` to skip the backup directory and `--refresh-wheels` to rebuild
offline wheelhouses on an online host.

## 4. PWA and offline behaviour

- `static/manifest.webmanifest` defines the standalone mobile app (name,
  icons, theme/background colors, start URL `/`).
- `static/js/pwa.js` registers `/sw.js` with root scope on page load.
- `resume/views.py` serves `/sw.js`, `/manifest.webmanifest` and `/offline/`.
- `static/sw.js` precaches the offline page, CSS, JS, fonts and icons. HTML
  navigations are network-first with the cached `/offline/` page as fallback;
  `/static/` assets are served cache-first and refreshed in the background.
  POST requests and cross-origin requests are never cached.
- When changing cached static assets, bump `CACHE_VERSION` in `static/sw.js`
  so clients receive the new cache on the next visit.
- PWA metadata (`manifest`, `theme-color`, Apple touch tags, mobile capable
  tags) is included in `templates/base.html` and
  `templates/dashboard/base_dashboard.html`.

## 5. Language resolution and GeoIP

`resume/i18n.py` resolves the request language in this order:

1. `?lang=fa|en`
2. `lang` cookie
3. `SiteSettings.default_language` when set to `fa` or `en` (not `auto`)
4. GeoIP country: `IR` -> `fa`, every other country -> `en`
5. private/LAN IP -> `fa`
6. `DEFAULT_LANGUAGE` in `.env`

The country lookup uses the first `*.mmdb` file in `geoip/` (or `GEOIP_DB`).
If `geoip2`/`maxminddb` is missing or the file is invalid, resolution falls
back to the remaining rules without raising. Behind a trusted reverse proxy,
enable `TRUST_PROXY_HEADERS=True` so `X-Forwarded-For` is used.

## 6. Theme, colors and fonts

All colors, fonts, radii, shadows and spacing come from CSS custom properties
in `static/css/tokens.css`. Light (`html[data-theme="light"]`) and dark
(`html[data-theme="dark"]`) palettes are defined separately; components must
use variables, never raw color values.

- Persian uses the vendored **Vazirmatn** font, English uses **Inter**.
- `static/js/theme.js` toggles `data-theme`, persists it in `localStorage`
  and updates `<meta name="theme-color">`; an inline script in `<head>` applies
  the saved/system theme before first paint to prevent flashing.
- Accent overrides from `SiteSettings.accent_color` are written as CSS
  variables on `<body>`; `SiteSettings.accent_contrast` computes readable
  foreground text.

When adding UI, define any new color in both light and dark palettes and test
both languages plus RTL/LTR.

## 7. Extending the project

### Dashboard-managed content map

Every public content area is editable from `/dashboard/`:

- Singletons: `Profile` (Profile page) covers photo, identity, bilingual
  summary/contact details, availability, work preferences, years, contact hours
  and CV PDF; `SiteSettings` (Site settings page) covers bilingual site names,
  meta descriptions, footer notes, OG image, accent color, default language and
  contact email.
- Generic tables (`dashboard/registry.py` → `ModelSpec`): `skills`,
  `capabilities`, `experience`, `achievements`, `projects`, `education`,
  `certifications`, `testimonials`, `social-links` and `messages`. Each table
  gets search, filters, sorting, pagination and create/edit/delete actions
  according to its `ModelSpec` flags.
- `PageSection` (`page-sections`) is a fixed-key table edited in place: one row
  per public section (`about`, `capabilities`, `skills`, `experience`,
  `projects`, `education`, `testimonials`, `contact`) with visibility and
  bilingual kicker/heading/subtitle. `can_create=False` and `can_delete=False`
  keep the set of sections fixed; blank heading fields fall back to the
  translated defaults in `resume/views.py::_default_sections()`.
- Migration `0003_seed_page_sections` copies the legacy `Profile.show_*`
  toggles into `PageSection`, and `0004_remove_profile_section_toggles` removes
  the old fields. `seed_resume` seeds default `Capability` cards and missing
  `PageSection` rows idempotently; `update.sh` runs it after migrations so
  existing installations receive new defaults without overwriting edits.
- `PageSection.ensure_defaults()` inserts any missing section keys at runtime,
  so adding a new `PageSection.Key` needs no data migration for existing
  databases.
- Image uploads are standardized by `ImageResizeMixin` / `resume/images.py`
  (`resize_upload`): EXIF-rotated, center-cropped with `ImageOps.fit`, flattened
  onto white when transparent, and saved as optimized JPEG at the exact target
  dimensions:
  - profile photo `512 × 512` (square)
  - capability image `800 × 450` (16:9)
  - project image `1200 × 675` (16:9)
  - certification image `800 × 450` (16:9)
  - testimonial avatar `256 × 256` (square)
  - social share (OG) image `1200 × 630`
  Tiny images are scaled up and large ones down, so any upload renders
  consistently. Dashboard form help text (from the model field `help_text`)
  documents the output and recommended source sizes; templates use matching
  `width`/`height` attributes.
- `config/urls.py::media_file` serves `MEDIA_ROOT` at `MEDIA_URL` in every mode
  (`DEBUG=False` included) through `django.views.static.serve`, because Gunicorn
  + WhiteNoise serve `staticfiles/` but not uploads. A reverse proxy can serve
  `/media/` directly for higher throughput and keep this route as fallback.
- `manage.py normalize_media [--dry-run]` converts existing uploads that predate
  the standard sizes, updates the model field and deletes the old file; it is
  idempotent (already-standard JPEGs are skipped) and `update.sh` runs it after
  migrations. All output is English-only.
- `Capability` cards and `Certification` images are both rendered on the public
  page and in the dashboard; the `cert-thumb` and `capability-media` styles use
  theme tokens only.

### Add a dashboard-managed model

1. Add the model in `resume/models.py` with bilingual fields and ordering.
2. Run `makemigrations resume && migrate`.
3. Add a `ModelForm` in `dashboard/forms.py`.
4. Register a `ModelSpec` in `dashboard/registry.py`; list/add/edit/delete
   routes and the filterable table are generated automatically.
5. Add navigation links in `templates/dashboard/base_dashboard.html` and
   `templates/dashboard/overview.html`.
6. Register the model in `resume/admin.py`.
7. Add public rendering in `resume/views.py` and `templates/public/index.html`
   or `templates/public/cv_print.html` as needed.
8. Wrap new strings in `{% translate %}` / `_()`, update
   `locale/fa/LC_MESSAGES/django.po`, compile with `compilemessages`.
9. Add tests for CRUD, public rendering and translations.

### Change an existing template or script

- Keep all external assets out of templates/static (the offline audit test
  scans for `http(s)://`).
- Keep installer/update script output in English only.
- After changing static files, update the service worker cache version.
- Run the full test suite and `manage.py check` before opening a PR.

## 8. Testing and troubleshooting

```bash
.venv/bin/python manage.py test
.venv/bin/python manage.py check
```

Current suite: **67 tests** (utilities, i18n/GeoIP, dashboard auth/CRUD,
capability and page-section CMS coverage, certification images, exact image
standardization for every image field, legacy normalizer idempotency,
production media serving, PWA endpoints and offline asset audit).

- Template/static offline audit: `templates/` and `static/` must contain no
  external URLs.
- Check the PWA endpoints manually:
  `curl -i http://127.0.0.1:8000/sw.js`,
  `curl -i http://127.0.0.1:8000/manifest.webmanifest`,
  `curl -i http://127.0.0.1:8000/offline/`.
- Verify the language fallback by opening the site with `?lang=fa|en`, from a
  LAN address, or via a public IP with the bundled GeoIP database.
- Logs: `logs/app.log`, `logs/access.log`, and `journalctl -u django-resume`
  for systemd installs.
