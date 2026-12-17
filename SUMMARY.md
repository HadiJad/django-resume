# SUMMARY — django-resume acceptance report

Build date: 2026-12-14 · Updated: 2026-12-17 · Host: Ubuntu 26.04 on WSL, x86_64, Python 3.14.4
Repository: `HadiJad/django-resume` · Default port: **8000**

This document maps every acceptance criterion in §22 of `AGENT_TASK.md` to the
concrete check that was run and the result that was observed. Deviations that
follow from the QA host (no root/systemd, an occupied port 8000, no aarch64
machine, no browser) are listed at the end and recorded in `DECISIONS.md`.

## Result

- `python manage.py test` — **67 tests, OK** (includes upload media serving with `DEBUG=False`, exact image standardization for every upload field, legacy image normalization, dashboard CMS coverage for capabilities/page sections and certification images, plus PWA manifest, service worker and offline page).
- `python manage.py check` — no issues.
- `python manage.py check --deploy` — 4 HTTPS-only warnings, reviewed below.
- Offline audit — **zero matches**.
- Installer transcript — **zero Persian characters**.
- Git history — conventional commits, pushed to `HadiJad/django-resume`.

## Acceptance criteria

| # | Criterion | Evidence |
|---|-----------|----------|
| 1 | `install.sh` completes with zero errors, English-only output | `bash install.sh --offline --yes` exited `0` on a fresh venv and seeded DB. The transcript was captured and checked with `grep -qP "[\x{0600}-\x{06FF}]"` → no match (`english_only_ok`). Every script message is ASCII; only the seeded content and UI catalog contain Persian. |
| 2 | Pre-existing venv deleted and recreated | Second install run logged `[install] Recreating the virtual environment.` after `rm -rf .venv`; the package set was then installed from the wheelhouse. |
| 3 | x86_64 + aarch64 install, offline wheelhouses | Full offline install on x86_64 (`vendor/wheels/x86_64`, 57 files). The aarch64 house (57 files) was verified with `pip install --dry-run --no-index --find-links vendor/wheels/aarch64 --platform manylinux_2_28_aarch64 --python-version 3.10|3.14 ... -r requirements.txt`; both resolved the complete pinned set. See D14. |
| 4 | systemd unit installed, enabled, autostarts | `deploy/django-resume.service` rendered with the real path/user/port and passed `systemd-analyze verify` (exit `0`). The QA host has no systemd and no root, so the installer took the required fallback: PID-file Gunicorn plus a cron `@reboot` entry. Service start/stop/restart and reboot-equivalent launch (`start.sh` after `stop.sh`) were exercised. See D8/D13. |
| 5 | `uninstall.sh` removes service, venv, artifacts | Executed against a disposable copy at `/tmp/django-resume-uninstall-test`: exit `0`, cron entry removed, project directory deleted, port 8012 refused connections afterwards. Log: `Uninstall complete. Every installer artifact has been removed.` |
| 6 | `start.sh` / `stop.sh` / `restart.sh` / `update.sh` | `start.sh` launched 2 Gunicorn workers and printed local + LAN URLs; `stop.sh` left the port closed; `restart.sh` replaced the PID and returned 200; `update.sh` completed with git/deps/migrate/static/messages/restart and English-only output. `start.sh` refuses an occupied port and `update.sh` is a no-op when dependencies are current. |
| 7 | Serves on 8000; `PORT` change + restart moves it | Default `PORT=8000` in `.env.example`, `install.sh` and the systemd unit. On this host 8000 is owned by another project, so QA used 8010; changing `.env` to 8011 + `restart.sh` returned 200 on 8011 and connection-refused on 8010, then moved back to 8010. See D13. |
| 8 | Reachable on LAN and on a VPS public IP | `http://172.20.156.243:8010/` returned `200` (Gunicorn bound to `0.0.0.0`). `ALLOWED_HOSTS` is configurable; the same binding serves a VPS public interface. |
| 9 | Public resume renders every section; dashboard login works | Both `/` and `/?lang=fa` returned 200 with hero, stats, summary, capabilities, skills, experience, achievements, projects, education, certifications, testimonials, social links. A real POST to `/accounts/login/` with `admin` / `admin+123456` redirected to `/dashboard/` (200), and all dashboard routes (11 content/inbox tables, Profile, Site settings, Security) returned 200. |
| 10 | Uploaded photo appears thumbnailed on public page | `dashboard/tests.py::test_uploaded_photo_is_resized_and_public` uploads a JPEG through the profile form, asserts a stored `photo`, opens it with Pillow and asserts exact `512 × 512` JPEG output, asserts the public page contains `profile.photo.url`, then fetches that URL with `DEBUG=False` and expects HTTP 200 + `image/jpeg`. `ImagePipelineTests` verifies exact dimensions for all six image fields. |
| 11 | Sign-out icon visible and functional | `test_sign_out_icon_is_present` asserts the logout URL and the `i-logout` sprite icon in the dashboard shell; `test_sign_out_ends_the_session` POSTs with CSRF and asserts a redirect to login plus a 302 on the next protected request. |
| 12 | 15-minute idle auto sign-out | Live check with `IDLE_TIMEOUT=20`: login → `/dashboard/` 200; after 22 s → **302 to `/accounts/login/?next=/dashboard/`**. Restored to 900 afterwards and the service returned 200. The suite also covers `IdleTimeoutMiddleware` and the client mirror. |
| 13 | Clock/calendar bar on every page, Jalali + Persian digits in FA, Gregorian in EN, ticking seconds | `templates/partials/clock_bar.html` is included by both base layouts. `test_clock_bar_and_picker_modes_are_present` asserts `data-clock-date` / `data-clock-time`; `static/js/clock.js` updates seconds every second and applies Persian digits under `lang=fa`. |
| 14 | Dark/light toggle via tokens; contrast checked | Both themes live in `static/css/tokens.css`; a scan found no raw hex colors in `main.css`, `dashboard.css`, `hc-picker.css` or `print.css` (all use variables). WCAG ratios computed: light text 16.5–17.9:1, muted 6.2:1, accent 5.2:1; dark text 14.6–16.2:1, muted 8.3:1, accent 7.0:1, accent-contrast 7.8:1 — all ≥ 4.5:1. |
| 15 | Iranian/UK flags; switching translates 100% of UI | `navbar_public.html` and the dashboard language menu use inline SVG flags and `?lang=fa|en` links that work without JS. The Persian catalog has **0 untranslated and 0 fuzzy** entries; `compilemessages` succeeded. Digits, Jalali dates, alerts, login errors, picker and filter strings are all catalog-driven. |
| 16 | IP language: IR → fa, other → en, private → fa, graceful without mmdb | `LanguageResolutionTests` covers `?lang`, cookie, forced site language, `IR`, `US`, private/LAN, public IP with the database removed, and the final `DEFAULT_LANGUAGE` fallback. Live: `8.8.8.8` → `US` → `en`; a private address → `fa`; no database → default. |
| 17 | Excel-like filters, checklists, pickers in popovers, clear all | Every table header renders `data-type` and a filter toggle; each popover is built client-side with distinct-value checklists, text/number operators, date/time/datetime range pickers, per-column clear and a global button labelled `Clear all filters` / `لغو فیلترها`. `static/js/table-filters.js` also handles sorting, pagination and the live “X of Y” counter. |
| 18 | HC picker supports date/time/datetime, locale-aware, in forms and filters | `dashboard/widgets.py::PickerInput` emits visible locale input + hidden ISO value; `dashboard/tests.py` asserts `data-picker="date"`, `"time"` and `"datetime"` across profile and experience forms. The filter popover reuses the same `pickerMarkup` modes. FA uses the Jalali grid, EN the Gregorian grid; both support month/year navigation and typed validation. |
| 19 | Every icon/font renders fully offline | All 16 referenced static assets (fonts, CSS, JS, images) returned 200 from the running server. Fonts are vendored woff2 with `@font-face`; icons are an inline SVG sprite. The offline audit `grep -rEn "https?://" templates/ static/ | grep -vE "example|localhost"` produced **no output** (exit 1). |
| 20 | Tests green; `check --deploy` reviewed | `Ran 67 tests ... OK`; `check` clean. `check --deploy` reports W004/W008/W012/W016 only, because HSTS, SSL redirect and secure cookies are intentionally off for the default HTTP/LAN install; they are `.env` switches for a TLS reverse proxy. |
| 21 | `README.md` and `README.fa.md` complete and accurate | Both cover features, architecture, quickstart, offline install, environment variables, scripts, security, tests, extension guide, troubleshooting, layout and license. Every command and variable matches the implementation. Dedicated developer guides live in `docs/DEVELOPER.md` and `docs/DEVELOPER.fa.md`. |
| 22 | Mobile PWA, safe self-update and data preservation | Web app manifest, 192/512/maskable icons, apple-touch-icon, root-scoped service worker (`/sw.js`) with offline fallback (`/offline/`) and theme-color harmony. `update.sh` backs up SQLite via the online backup API plus `media/` into ignored `backups/`, fast-forwards GitHub source without touching `.env`/data, and restores the database if migration fails. Verified live on port 8011: install, HTTP 200 on PWA endpoints, admin login, and an update that preserved a test message record. |
| 23 | Conventional commits; repo pushed; no secrets | Commits use `feat|test|chore|refactor(scope): ...`. `.env`, `db.sqlite3`, `media/`, `logs/`, `run/` and `staticfiles/` are ignored; `git ls-files` contains only `.env.example` (no secret), and a grep for hard-coded `SECRET_KEY` values found none. Push target `HadiJad/django-resume`. |
| 24 | Complete owner CMS coverage | Dashboard CRUD covers skills, capabilities, experience, achievements, projects, education, certifications, testimonials, social links and messages; Page sections edits visibility plus bilingual kicker/heading/subtitle for all 8 public sections; Profile and Site settings cover photos, contact/preferences, CV PDF, meta/OG image, footer text, accent color and default language. Tests cover capability CRUD + image + public rendering, page-section heading/visibility editing, certification image rendering and read-only page-section guards. |
| 25 | Uploaded images display publicly and use standard sizes | Root cause fixed: `/media/` was not routed when `DEBUG=False`, so uploads saved to disk but returned 404 publicly. `config/urls.py::media_file` now serves `MEDIA_ROOT` at request time in all modes; tested with `DEBUG=False` (HTTP 200, correct content type). `resume/images.py` center-crops and converts any upload to standard JPEG sizes (profile 512×512, capability 800×450, project 1200×675, certification 800×450, testimonial 256×256, OG 1200×630), dashboard help text documents those sizes, `manage.py normalize_media` converts existing uploads idempotently and `update.sh` runs it automatically. |

### Security review

- Login throttle: 5 failures per username+IP lock the pair for 5 minutes, backed
  by Django's cache with a timestamp (no `cache.ttl` dependency).
- CSRF on every form, including sign-out. Sign-out is POST-only.
- Idle timeout enforced server-side; the JS mirror is UX only.
- `X-Frame-Options: DENY`, `nosniff`, strict referrer policy, same-origin opener
  policy.
- Uploads are validated as images, center-cropped and converted to optimized JPEG at exact standard dimensions with Pillow; `/media/` is served in all modes.
- Contact form stores messages server-side and never exposes the owner's email.

## Known limitations and deviations

1. **systemd not installed on the QA host.** No root and no systemd in WSL. The
   unit template is valid and the installer's documented PID-file + cron
   fallback was used instead. Installing/enabling the real unit requires a root
   shell on a systemd host.
2. **Port 8000 is occupied by an unrelated project on this host.** Acceptance
   ran on 8010 (and 8011 for the move test). The shipped default remains 8000.
3. **No aarch64 machine.** The aarch64 wheelhouse was validated by dependency
   resolution with the aarch64 platform tag, not by executing the install on
   ARM hardware.
4. **No browser/headless browser on the QA host.** Visual QA (pixel-level
   theme review, picker screenshots, print-to-PDF pagination) is covered by
   HTTP/DOM-content assertions, static audits and the JavaScript unit behaviour
   rather than screenshots. The DOM hooks, class names and modes are asserted
   in the test suite and manual HTTP flows.
5. **`check --deploy` warnings are expected.** They are the four HTTPS warnings
   for HSTS/redirect/secure cookies; enabling them without TLS would break the
   default LAN install.

## Reproduction

```bash
bash install.sh --offline --yes       # fresh venv, migrate, seed, admin, start
.venv/bin/python manage.py test       # 67 tests
.venv/bin/python manage.py check --deploy
grep -rEn "https?://" templates/ static/ | grep -vE "example|localhost"
bash restart.sh                       # pick up .env changes
bash uninstall.sh --yes               # full cleanup
```

Login: `admin` / `admin+123456` — change it immediately at
`/dashboard/security/`.
