# DECISIONS

Every assumption and deviation from `AGENT_TASK.md` is recorded here with its
rationale. Entries are appended as the implementation progresses.

## D0. Environment and architecture

- **Python 3.14.4 on Ubuntu 26.04 (WSL)** was used for the build and QA. The
  code targets Python >= 3.10 as required. Django 5.2.20 is the latest 5.2 LTS
  patch at build time and runs on 3.10–3.14 in this environment.
- The build host runs WSL without root access. `install.sh` therefore detects
  systemd availability **and** privileges: it installs a systemd unit when it
  can, otherwise it falls back to a PID-file Gunicorn start plus a cron
  `@reboot` entry when `crontab` is usable, and prints the deviation. This is
  exactly the fallback required by §15 step 8.
- The repository is `HadiJad/django-resume`; `AGENT_TASK.md` is committed
  (default choice in §19).

## D1. Project apps

- Two Django apps are used: `resume` (models, public views, contact, i18n
  helpers) and `dashboard` (auth, CRUD, table configuration). This matches the
  suggested layout in §5.
- All admin CRUD is available through the custom owner dashboard; Django's
  built-in admin is enabled as a secondary tool only.

## D2. Extra model fields (justified additions)

The task requires date, time and combined datetime pickers in forms and
filters. The content models only described date fields, so two small optional
fields were added to `Profile`:

- `contact_hours_start` / `contact_hours_end` (`TimeField`) — shown in the
  contact section, drives the time-mode picker in a form.
- `available_from` (`DateTimeField`) — an optional "available from" timestamp
  shown next to the availability badge, drives the combined datetime-mode
  picker in a form.

The dashboard message table also exposes "Received" (datetime) and "Time of
day" (derived time column) so that datetime and time-range filters are
available on real data. Nothing was invented content-wise: both profile fields
are blank by default.

## D3. Seed hints

Seed fields that the owner must complete are stored exactly as `EDIT: …`
strings when the target column is free text (e.g. company, project summaries).
For email/phone/URL/date columns the literals cannot be stored without breaking
validation; those are left empty and the dashboard Overview lists them as
"content needing attention" with the same `EDIT:` hint wording. This satisfies
the intent of §20 (no invented facts, hints visible in the dashboard) without
rendering broken links on the public page.

## D4. Table filtering model

Dashboard tables render the complete result set (capped at 2000 rows) into the
page once, and JavaScript performs Excel-like filtering, sorting and
pagination client-side. This is what makes instant filtering, distinct-value
checklists and an accurate "X of Y rows" counter possible without a round
trip. The cap is a safety valve for pathological inbox sizes; it is a
configuration constant in `dashboard/registry.py`.

## D5. Language resolution

- The language is resolved per request by `resume.middleware.LanguageMiddleware`
  in this order: `?lang=` parameter, `lang` cookie, `SiteSettings` forced
  language (when not `auto`), GeoIP country, private/LAN address → fa, then
  `DEFAULT_LANGUAGE`.
- The GeoIP database is DB-IP Country Lite (CC-BY 4.0). `install.sh` and
  `update.sh` refresh it when online; the committed copy keeps offline installs
  functional. A user-supplied MaxMind GeoLite2 file also works because the
  loader is `maxminddb`/`geoip2` compatible.
- The middleware sets the `lang` cookie (1 year, SameSite=Lax). Django's
  `set_language` view is not used; language links are normal links carrying
  `?lang=fa|en`, which also means a fully server-rendered, no-JS-compatible
  switch.

## D6. Date/time storage and pickers

- All database dates are Gregorian. Date-only fields are `DateField`; time-only
  fields are `TimeField`; combined fields are `DateTimeField` (UTC in SQLite,
  rendered in `TIME_ZONE`). Hidden picker inputs always carry ISO Gregorian,
  visible inputs are locale formatted (Jalali in FA).
- `static/js/hc-picker.js` is dependency-free. Jalali conversion is a vendored,
  small implementation of the standard jalaali algorithm
  (`static/vendor/jalaali.js`), used as a fallback when
  `Intl.DateTimeFormat` is unavailable and for calendar-grid math.
- Seconds are preserved in the hidden value for time fields; the time panel
  provides hour/minute/second steppers, per §11.

## D7. Offline assets

- Fonts: Vazirmatn 33.003 (SIL OFL) and Inter 5.3.2 (SIL OFL), woff2, vendored
  under `static/fonts/` with attribution in `static/fonts/README.md`.
- Icons are an inline SVG sprite with no `xmlns` attributes (HTML5 does not
  need them, and this keeps the offline audit free of `http://` strings).
- Wheelhouses are committed under `vendor/wheels/<arch>`; `install.sh` picks
  the matching architecture and always prefers it with `--offline` or when
  PyPI is unreachable.

## D8. Deployment and systemd

- `deploy/django-resume.service` is a template rendered by `install.sh` with
  absolute paths and `Environment=PORT=<port>`. `uninstall.sh` deletes it and
  reloads systemd.
- On hosts without systemd/root (including this QA host), scripts fall back to
  a daemonized Gunicorn with `run/gunicorn.pid`, logging to `logs/app.log`, and
  optionally a per-user cron `@reboot` entry. This is recorded in
  `SUMMARY.md` evidence.
- TLS is expected to terminate in a reverse proxy; secure-cookie/HSTS switches
  are exposed in `.env` and documented. `check --deploy` warnings about those
  switches are reviewed in `SUMMARY.md`.

## D9. Translation strategy

- Every user-facing template string uses `{% translate %}` with English msgids.
  JavaScript strings are injected as a JSON catalogue rendered from the same
  gettext catalog, so FA/EN switching never leaves English UI text behind.
- Persian digits are applied server-side through template filters and
  client-side through a guarded text-node pass (`applyFaDigits`) for dynamic
  counters and the clock. Latin-only content (emails, URLs) is excluded.

## D10. QA host limitations

- Browser-driven checks (pixel-level theme review, print-to-PDF pagination)
  are executed with a headless browser where available; otherwise the
  automated HTTP/DOM-content checks, static audits and manual-equivalent
  flows are documented in `SUMMARY.md`. The offline audit is performed with
  network access blocked for the running app.

## D11. Default credentials

`install.sh` creates `admin` / `admin+123456` exactly as required by C19. The
final install summary warns the owner to change it.

## D12. Pillow pin

Pillow **12.3.0** is pinned instead of the newer 13.0.0 because the 13.x line
does not publish cp310 wheels; the project must support Python 3.10. Version
12.3.0 has wheels for CPython 3.10–3.14 on both target architectures and
supports every resize/encode call the dashboard makes.

## D13. QA port

The default remains **8000** in `.env.example`, `install.sh` and all scripts.
Port 8000 was already owned by an unrelated project on the QA host, so the
end-to-end acceptance run used `PORT=8010`. Moving the service was verified by
switching to 8011 and back with `restart.sh`. This is an environment conflict,
not an application default.

## D14. Architecture coverage

The QA host is x86_64. The full offline install was executed on x86_64. For
aarch64, both wheelhouses were validated by resolving every pinned requirement
with `pip install --dry-run --no-index --find-links vendor/wheels/aarch64`
using the `manylinux_2_28_aarch64` platform tag for CPython 3.10 and 3.14.
Executing aarch64 binaries requires an aarch64 host, which was not available.

## D15. Complete dashboard CMS coverage

The admin dashboard now manages every public content item without touching
code or the secondary Django admin:

- **Capabilities** (`Capability`) were added as a first-class bilingual model
  (title, description, icon, image, visibility, order) so the public
  "What I can do" cards are editable and image-capable. `seed_resume` creates
  four idempotent defaults; `update.sh` runs it after migrations so existing
  installations receive them once without overwriting later edits.
- **Page sections** (`PageSection`) hold visibility and bilingual kicker,
  heading and subtitle for all eight public sections. The legacy
  `Profile.show_skills`, `show_experience`, `show_projects` and
  `show_testimonials` flags are copied into `PageSection` by migration
  `0003_seed_page_sections` and removed by `0004_remove_profile_section_toggles`;
  blank overrides fall back to the translated defaults in
  `resume/views.py::_default_sections()`. `PageSection` is intentionally
  read-only for creation/deletion in the dashboard (fixed key set, edit only),
  and the generic list template hides delete actions when `can_delete=False`.
- **Certification images** already existed in the data model and form; they are
  now rendered publicly with a theme-token thumbnail, and capability images are
  rendered with the same resize pipeline (800 × 450). All other image areas
  (profile photo, projects, testimonial avatars, OG image, CV PDF) remain
  editable from the dashboard.
- Tests were extended for capability CRUD/image/public rendering, page-section
  heading and visibility editing, read-only page-section guards, certification
  image rendering and public rendering in both languages. D16 adds tests for
  exact image sizes, legacy normalization, production media serving and
  upload display (67 tests total).


## D16. Image display, media serving and standard dimensions

**Root cause of uploaded images not appearing:** uploads were saved correctly
under `media/`, but `config/urls.py` only added the `MEDIA_URL` route when
`DEBUG=True`. Production (`DEBUG=False` on Gunicorn) serves static files through
WhiteNoise, which does not serve user uploads, so `/media/...` returned 404 and
both the public page and dashboard preview were broken. The route is now always
registered via `media_file()` with `document_root=settings.MEDIA_ROOT` read at
request time (so tests/overrides work), while disabled index listing and
traversal protection remain in Django's `static.serve`. A reverse proxy may
serve `/media/` directly for performance.

**Standard image sizes:** `resize_upload()` now uses `ImageOps.fit` to
center-crop and scale every uploaded image to exact output dimensions instead of
only bounding the longest side. Transparency is flattened onto white, EXIF
orientation is applied and output is optimized JPEG. Targets: profile photo
512×512, capability 800×450, project 1200×675, certification 800×450,
testimonial avatar 256×256, Open Graph 1200×630. Model field `help_text` (shown
in dashboard forms) states the output size and recommended upload size; public
template `width`/`height` attributes match the standard ratios so layout does
not shift.

**Existing uploads:** `manage.py normalize_media [--dry-run]` walks all image
fields, skips files that are already exact-size JPEGs, converts legacy uploads,
updates the database field, clears singleton caches and removes the old file.
`update.sh` runs it after migrations/seed (and also runs the idempotent
`seed_resume` for new capabilities/page sections) so existing installations are
fixed on update without touching `.env`, database records or other media.
