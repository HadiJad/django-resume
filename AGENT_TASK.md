# AGENT TASK — django-resume
**Offline-first, bilingual (FA/EN) Django resume platform with an owner dashboard**

Owner GitHub account: `HadiJad` · Target repo: `HadiJad/django-resume` (public) · Default port: `8000` (changeable via `.env`, no code edits)

This file is a complete, self-contained work order for an AI agent CLI. Implement every numbered requirement. Nothing is optional unless explicitly marked OPTIONAL. The owner must never need to repeat any requirement from this file in follow-up prompts.

---

## 0. How the owner runs this task (informational)

Place this file as `AGENT_TASK.md` inside an empty project directory, open a terminal there, and launch your agent:

- **Claude Code:** `claude "Read AGENT_TASK.md fully, then execute it phase by phase (§21) until every item in §22 passes."`
- **Codex CLI:** `codex exec "Read AGENT_TASK.md fully, then execute it phase by phase (§21) until every item in §22 passes."`
- **Gemini CLI:** `gemini -p "Read AGENT_TASK.md fully, then execute it phase by phase (§21) until every item in §22 passes."`
- **Any other agent CLI:** instruct it to read this file completely before doing anything, then execute phases in order.

---

## 1. Working rules for the agent

1. Read this entire file before writing any code. Plan, then implement.
2. Work phase by phase (§21). After each phase run its self-check and commit (conventional commits).
3. Do not ask the owner questions unless you are truly blocked (e.g., GitHub authentication). Make sensible decisions and record every assumption/deviation in `DECISIONS.md`.
4. **OFFLINE-FIRST is absolute:** no CDN, no external fonts, no external JS/CSS/APIs, no Google Fonts, no jsdelivr/unpkg, no runtime third-party calls. Everything must work with the internet unplugged.
5. All shell-script output, comments, prompts and logs are **ENGLISH ONLY**. Zero Persian characters anywhere in script output (verified later by grep).
6. Never commit secrets: `.env`, `db.sqlite3`, `media/` stay out of git. Ship `.env.example` instead.
7. Finish by actually running the QA checklist (§17) and fixing every failure. "It should work" is not done; "I ran it and it passed" is done.
8. Code style: PEP8, English comments, small functions, no dead code.

---

## 2. Mission

Build a production-ready Django web application **django-resume** with two faces:

1. **Public resume page** (employer-facing): a polished, bilingual, dark/light personal resume page that convinces an employer reviewing the owner's application — photo, headline, quantified achievements, skills matrix, experience timeline, featured projects (including an in-progress Django RAG AI project), education, certifications, downloadable CV, and a contact form that lands in the owner's dashboard inbox.
2. **Owner dashboard** (login-protected): full CRUD over every content block (profile, skills, experience, projects, education, certifications, testimonials, social links, messages, site settings), Excel-like table filtering, date/time pickers, photo upload, and site settings.

Non-functional pillars:

- Runs on a **VPS** and on a **local network (LAN)**; fully **installable and runnable with no internet**.
- Complete lifecycle: `install.sh`, `uninstall.sh`, `start.sh`, `stop.sh`, `restart.sh`, `update.sh`, `requirements.txt` + a systemd autostart service.
- Deep FA/EN bilingualism: language, digits, calendar (Jalali/Gregorian), messages, alerts, validation and login errors all switch together.

---

## 3. Hard constraints (traceability)

| ID | Constraint |
|----|------------|
| C1 | Django project; default port **8000**; port changeable via `PORT` in `.env` without code edits |
| C2 | Runs on a VPS **and** on LAN; binds `0.0.0.0` |
| C3 | Full offline install + run (no internet required at runtime, and offline install path must work) |
| C4 | Scripts present: `install.sh`, `uninstall.sh`, `start.sh`, `stop.sh`, `restart.sh`, `update.sh`, `requirements.txt` |
| C5 | `install.sh` deletes any existing venv, then creates a fresh one |
| C6 | `install.sh` is architecture-safe (x86_64, aarch64, armv7l, …) — must not fail on architecture errors |
| C7 | Systemd autostart service created at install, removed at uninstall (fallback if systemd unavailable) |
| C8 | `uninstall.sh` removes the project completely, including every created service/artifact |
| C9 | Date picker / time picker / combined datetime picker, HandyControl-inspired (§11) |
| C10 | If the project has login → visible sign-out icon; auto sign-out after **15 minutes of inactivity** |
| C11 | Global clock/calendar bar (full date, weekday, live HH:MM:SS) visible on all pages |
| C12 | Dark/light toggle affecting the whole UI with harmonized design tokens |
| C13 | Language menu: FA with Iranian flag + EN with UK flag; full FA↔EN switch incl. Persian digits, Jalali calendar, all messages, alerts and login errors |
| C14 | Excel-like column filters on dashboard tables + per-column clear + global "Clear all filters"; date/time/datetime filters open the matching picker in the current language |
| C15 | All icons and fonts render correctly fully offline (inline SVG; no icon/font CDNs) |
| C16 | IP-based default language: outside Iran → EN, inside Iran → FA, private/LAN IP → FA; must degrade gracefully offline |
| C17 | Harmonized color/font tokens for both dark and light modes |
| C18 | Two independent developer docs: `README.md` (EN) and `README.fa.md` (FA) |
| C19 | `install.sh` creates admin user `admin` with password `admin+123456` |
| C20 | Installer/script output is English-only |
| C21 | After bug-free QA: push to GitHub `HadiJad/django-resume` as a dedicated repo |

---

## 4. Tech stack (fixed — justify any addition in DECISIONS.md)

- Python >= 3.10, stdlib `venv` (no pyenv, no conda)
- Django **5.2 LTS** (pin `>=5.2,<6.0`, lock the exact latest patch)
- SQLite 3 (WAL mode) — no external database server
- Gunicorn (WSGI, 2 workers) + WhiteNoise (static files)
- Pillow (photo upload + thumbnails) — with the arch fallback strategy of §15
- jdatetime (server-side Jalali conversion)
- python-dotenv (load `.env`)
- geoip2 (OPTIONAL but recommended; must degrade gracefully if unavailable)
- Frontend: **vanilla JS + modern CSS** — no node/npm build step, no framework CDN (a framework may be vendored into `static/vendor/` if desired)
- Fonts vendored as woff2: **Vazirmatn** (Persian) + **Inter** (English) in `static/fonts/`
- Icons: inline SVG sprite (including the Iranian and UK flag SVGs) — zero network requests
- Git, systemd, bash >= 4

---

## 5. Project layout (target)

```
django-resume/
├─ AGENT_TASK.md               # this file (owner may gitignore it if preferred — log the choice)
├─ DECISIONS.md                # agent's assumptions & deviations log
├─ README.md                   # EN developer docs (C18)
├─ README.fa.md                # FA developer docs (C18)
├─ LICENSE                     # MIT, Copyright (c) 2026 HadiJad
├─ manage.py
├─ requirements.txt            # pinned (C4)
├─ .env.example
├─ .gitignore
├─ config/                     # Django project: settings.py, urls.py, wsgi.py
├─ resume/                     # main app: models, public views, contact form
├─ dashboard/                  # dashboard app: auth, CRUD views/forms (one app is also acceptable — log the choice)
├─ templates/                  # base.html, public/, dashboard/, partials/ (navbar, clock bar, icons sprite)
├─ static/
│  ├─ css/   tokens.css  main.css  dashboard.css  hc-picker.css  print.css
│  ├─ js/    i18n.js  theme.js  clock.js  hc-picker.js  table-filters.js  session-idle.js  dashboard.js
│  ├─ fonts/ Vazirmatn woff2 set, Inter woff2 set
│  └─ vendor/                 # anything vendored
├─ locale/fa/LC_MESSAGES/      # django.po + django.mo (commit the .mo files)
├─ geoip/                      # mmdb database + attribution file (see §9)
├─ vendor/wheels/              # offline wheelhouses (see §16)
├─ seeds/                      # seed data fixtures/commands (§20)
├─ deploy/django-resume.service  # systemd unit template
├─ install.sh  uninstall.sh  start.sh  stop.sh  restart.sh  update.sh
├─ media/  logs/  run/  staticfiles/  db.sqlite3   # all gitignored except nothing
```

---

## 6. Data model — content designed to convert employers

Design goal: every field either (a) builds trust, (b) proves skill with numbers, or (c) triggers contact. Implement these models:

- **Profile** (singleton): photo (ImageField, thumbnailed to 512px with Pillow), full_name, job_title_en, job_title_fa, tagline_en/fa, summary_en/fa, location_en/fa, email, phone (show toggle), telegram_url, github_url, linkedin_url, website_url, availability badge ("open to work", show toggle), willing_remote (bool), willing_relocate (bool), insurance_years (int, default 12, **show toggle — private by default**), cv_pdf (optional FileField), per-section show toggles (skills/experience/projects/testimonials), updated_at.
- **Skill**: name_en, name_fa, category (choices: `infrastructure`, `backend`, `networking`, `ai`, `automation`, `tools`), level (1–5), order, note_en/fa.
- **Experience**: company, role_en/fa, start_date, end_date (null = present), location_en/fa, description_en/fa, is_current, order. Related **Achievement** model (Experience FK, text_en/fa) used for quantified bullet points.
- **Project**: title_en/fa, slug, status (`in_progress` / `completed`), summary_en/fa, description_en/fa, tech_stack (comma-separated tags), image, repo_url, live_url, featured (bool), start_date, end_date, order.
- **Certification**: name, issuer, issue_date (picker), credential_id, url, image.
- **Education**: degree_en/fa, field_en/fa, institution, start_date, end_date, description_en/fa.
- **Testimonial**: author, role_company, quote_en/fa, date, avatar, published toggle.
- **SocialLink**: platform, url, icon name (from the SVG sprite), order.
- **Message** (contact inbox): name, email, subject, body, created_at, ip, is_read.
- **SiteSettings** (singleton): site_name_en/fa, meta_description_en/fa, og_image, footer_note_en/fa, accent_color, default_language (`auto` / `fa` / `en`), contact_email.

All dates are stored **Gregorian** in the database and rendered per locale (§9).

---

## 7. Public resume page `/` (employer view)

Section order:

1. Top clock bar (§13) + sticky navbar: name/logo, language menu (§9), theme toggle (§10), **Download CV** button.
2. Hero: photo, full name, job title, tagline, "Open to work" badge (if enabled), CTAs: **Contact** (scrolls to form), **Download CV** (downloads `cv_pdf` if uploaded, otherwise opens the print view dialog), **GitHub**.
3. Stat counters computed from real data: `8+ Years in IT`, number of projects, number of skills, `12 Years insurance record` (only if its show toggle is on).
4. About (summary_en/fa).
5. Skills grouped by category with 1–5 level bars.
6. Experience timeline with quantified achievement bullets.
7. Featured projects (cards: image, status chip `In progress`/`Completed`, stack tags, repo/live links).
8. Education + Certifications.
9. Testimonials (if published).
10. Contact form (name, email, subject, body → creates a `Message`; success alert translated) + social links.
11. Footer (SiteSettings.footer_note).

Also:

- `/cv/print/`: minimal print-optimized view; `@media print` + `print.css` produce a clean CV PDF via the browser print dialog.
- SEO: meta description per language, Open Graph tags, JSON-LD `Person` schema, `sitemap.xml`, `robots.txt`.
- Fully responsive (375 / 768 / 1440 px). `dir="rtl"` in FA flips the entire layout; `dir="ltr"` in EN.

---

## 8. Dashboard `/dashboard/`

- Login at `/accounts/login/` with fully translated labels and errors (C13); rate-limited: lock for 5 minutes after 5 failed attempts per username+IP (simple cache-based throttle, no extra dependency).
- Dashboard navbar on every page: clock bar, language menu (flags), theme toggle, profile dropdown containing a **sign-out icon** (door/exit SVG) that POSTs a CSRF-protected logout and redirects to the login page (C10).
- Sidebar: Overview, Profile, Skills, Experience (+ Achievements), Projects, Education, Certifications, Testimonials, Social Links, **Messages** (inbox with unread badge, mark read/unread, delete, mailto reply), Site Settings, Security (change password).
- Overview cards: profile completeness %, unread messages count, last login, quick links.
- Every list page is a sortable, paginated **table with Excel-like filters** (§12) plus the global clear button.
- Every date input opens the HC picker (§11): date-only field → date mode; time-only field → time mode; date+time field → combined datetime mode.
- Photo/profile image upload with instant client-side preview and server-side Pillow thumbnailing (512px).
- Access via `LoginRequiredMixin`; unauthorized → redirect to the login page.
- A profile-completeness meter guides the owner to fill conversion-critical fields (photo, summary, at least 3 skills, at least 1 experience with achievements, at least 1 project, GitHub link, contact info).

---

## 9. Internationalization — exact behavior (C13, C16)

- Django i18n with a complete `locale/fa/` catalog: **100%** of user-facing strings translated — templates, forms, validation errors, alerts/toasts, login errors, print view, email subjects. No hardcoded English in templates; wrap everything in `{% trans %}`. Commit the compiled `.mo` files.
- Language menu: globe icon → dropdown → `فارسی` with an **Iranian flag SVG** and `English` with a **UK flag SVG**. Selection persists via the language cookie, switches `<html lang>` and `dir`, and re-initializes pickers/filters/clock without a hard-coded refresh where possible.
- **Default language resolution on first visit (in order):**
  1. `?lang=fa|en` URL parameter (sets the cookie)
  2. saved language cookie
  3. client IP via a bundled mmdb lookup (DB-IP Country Lite, CC-BY 4.0, attribution file included; a user-provided MaxMind GeoLite2 mmdb must also work): `IR → fa`, any other country → `en`
  4. private/loopback ranges (10/8, 172.16/12, 192.168/16, 127/8) → `fa` (owner's LAN)
  5. `DEFAULT_LANGUAGE` from `.env` (default `fa`)
  The chain must degrade gracefully: no mmdb file / geoip2 missing / lookup miss → next rule. `install.sh` downloads the DB-IP mmdb when online; offline installs fall back to rules 4–5 and print an English notice. `update.sh` refreshes the mmdb when online. SiteSettings can force `fa`/`en`/`auto`.
- **FA mode:** all displayed digits become Persian (۰–۹) — clock, dates, stats, pagination, table numbers — via a JS `toFaDigits()` pass over text nodes; form inputs accept Persian digits and are normalized server-side (۰–۹ → 0–9) before validation. Calendar = **Jalali** with Persian month names and Saturday-first weekdays. Primary implementation `Intl.DateTimeFormat('fa-IR-u-ca-persian')`; vendored jalaali-js fallback; server-side `jdatetime` for rendered dates.
- **EN mode:** Gregorian calendar, English weekday/month names, Latin digits, everything English.
- After a language switch there must be zero mixed-language content: UI strings, digits, calendar, alerts, toasts and login errors all follow the active locale.

---

## 10. Theme — dark/light (C12, C17)

- Toggle icon (sun/moon SVG) in the navbar on **every** page (public + dashboard). First visit follows `prefers-color-scheme`; the choice persists in localStorage; no flash of the wrong theme (inline script in `<head>`).
- Design tokens as CSS custom properties in `static/css/tokens.css` for both modes: `--bg, --surface, --surface-2, --text, --text-muted, --border, --accent, --accent-contrast, --success, --danger, --shadow`. **Every** component (cards, tables, forms, pickers, sidebar, badges, toasts, print view) consumes tokens only; no hardcoded hex values in component CSS.
- Both palettes are contrast-checked (WCAG AA for body text). Font stacks harmonized: FA = Vazirmatn, EN = Inter, with consistent sizes/weights across modes. RTL and LTR both preserved in both themes.

---

## 11. HC DateTimePicker (C9) — HandyControl-inspired, dependency-free

HandyControl's DateTimePicker (https://ghost1372.github.io/handycontrol/extend_controls/dateTimePicker/) is a WPF control — use it as **visual/UX inspiration** and implement a native web component:

- `static/js/hc-picker.js` + `static/css/hc-picker.css`. Modes: **date**, **time**, **datetime** (combined calendar + clock panel with OK/Cancel — used when one field holds both date and time).
- Design language modeled on the reference: clean card, month/year header with prev/next arrows, calendar grid, highlighted today, clock panel with hours/minutes/seconds steppers, footer action buttons.
- Locale-aware: FA → Jalali grid, Persian month names, Saturday-first, Persian digits, 24-hour time; EN → Gregorian grid, Latin digits, English month names, 24-hour time. Re-initializes when the language switches.
- UX: opens on click/focus of the bound field; closes on outside click or Escape; keyboard navigable; the visible input shows the locale-formatted value while a hidden input carries **ISO Gregorian** (the DB always stays Gregorian); direct typing allowed with on-the-fly validation.
- Used in: all dashboard date/time form fields **and** inside table filter popovers (§12).

---

## 12. Excel-like table filters (C14)

- Every dashboard table header shows a filter icon → popover:
  - text columns: contains / equals / starts-with, plus an Excel-style **distinct-values checklist** with a search box and a "Select all" option;
  - numeric columns: =, !=, >, <, between;
  - **date columns: clicking opens the date picker (from/to range) in the current locale;**
  - **time columns: time picker range; datetime columns: combined datetime picker range.**
- Each popover has a clear (×) action; the table toolbar shows the active-filter count and a **`لغو فیلتر` / `Clear all filters`** button that resets everything.
- Instant client-side filtering with a live "X of Y rows" indicator; header click sorts; ARIA labels for accessibility.

---

## 13. Global clock/calendar bar (C11)

- A slim fixed bar at the very top of **every page** (public + dashboard, both languages) showing: full date (`۱۴۰۴/۰۹/۲۳ چهارشنبه` in FA — Jalali, Persian digits; `Wed 2026/12/14` in EN — Gregorian), the weekday name, and a live clock `HH:MM:SS` (24-hour, ticking seconds).
- Implement with `Intl.DateTimeFormat` per locale (fa-IR-u-ca-persian / en-GB) with a vendored fallback; update every second without layout shift.

---

## 14. Session security (C10)

- `/dashboard/` requires login.
- **Idle auto-sign-out at exactly 15 minutes of inactivity:** a middleware stores `_last_activity` in the session, refreshed on every authenticated request; if `now − _last_activity > 900s` → flush the session, log out, redirect to login with a translated "signed out due to inactivity" message. `SESSION_COOKIE_AGE = 900` as a backstop. Cookie flags: HttpOnly, SameSite=Lax. The timeout is overridable via `IDLE_TIMEOUT` in `.env` (default `900`) so QA can shorten it.
- Client mirror `static/js/session-idle.js`: shows a translated countdown modal at 14 minutes ("به دلیل عدم فعالیت از سامانه خارج می‌شوید" / "You will be signed out due to inactivity"), signs out at 15:00; any interaction resets both server and client timers.
- The sign-out icon is always visible in the dashboard navbar (§8).

---

## 15. Lifecycle scripts (C1–C8, C19, C20)

`requirements.txt` (pinned, minimal, arch-safe — no compiled dependencies beyond Pillow):

```
Django>=5.2,<6.0
gunicorn>=23
whitenoise>=6.8
Pillow>=10.4
jdatetime>=5.0
python-dotenv>=1.0
geoip2>=4.8    # optional; install continues without it on exotic architectures
```

Verify the exact latest patch versions at build time and pin with `==`.

### install.sh — English output only, idempotent

1. `set -euo pipefail`; flags: `--offline` (force wheelhouse), `--port NNNN`, `--yes`. Auto-detect offline mode when PyPI is unreachable within a short timeout.
2. Detect `python3` >= 3.10 (if missing and online: `apt-get install -y python3 python3-venv python3-pip`; else exit with English instructions). Log `uname -m` and pick the matching wheelhouse.
3. **Venv:** if `<project>/.venv` exists → delete it entirely → create a fresh `python3 -m venv .venv` → upgrade pip/setuptools. (C5)
4. **Dependencies:** online → `pip install -r requirements.txt --prefer-binary`; offline → `pip install --no-index --find-links vendor/wheels -r requirements.txt`. Pillow fallback on unmatched architectures: install `libjpeg-dev zlib1g-dev` and build from source, or bridge to the system `python3-pil` — log an English warning either way. If `geoip2` fails on an exotic arch → continue without it (the IP-language feature degrades per §9).
5. **Config:** create `.env` if missing (generate `SECRET_KEY` with `python -c "import secrets; print(secrets.token_urlsafe(64))"`; `PORT=8000`; `DEBUG=False`; `ALLOWED_HOSTS=*`; `DEFAULT_LANGUAGE=fa`; `IDLE_TIMEOUT=900`). Never overwrite an existing `.env` (print an English notice).
6. **DB:** `python manage.py migrate --noinput` → `python manage.py collectstatic --noinput` → seed content only if the DB is empty (`python manage.py seed_resume`) → best-effort `compilemessages` if `.po` files changed.
7. **Admin (C19):** ensure superuser `admin` exists with password `admin+123456` (via `DJANGO_SUPERUSER_USERNAME=admin DJANGO_SUPERUSER_EMAIL=admin@localhost DJANGO_SUPERUSER_PASSWORD='admin+123456' python manage.py createsuperuser --noinput`). If `admin` already exists, leave it and print an English notice.
8. **Systemd (C7):** render `deploy/django-resume.service` with absolute paths and `Environment=PORT=<port>`, install into `/etc/systemd/system/`, `daemon-reload`, `enable --now`. If systemd is unavailable → fall back to a cron `@reboot` entry + PID-file start, and log the deviation.
9. Firewall: if `ufw` is active → `ufw allow <port>` (best-effort, English messages).
10. Final English summary: service status, `http://127.0.0.1:<port>`, LAN URL from `hostname -I`, default credentials, and a **"change the default password"** warning. Zero Persian characters anywhere (C20).

### start.sh / stop.sh / restart.sh

- Prefer systemd (`systemctl start/stop/restart django-resume`); fall back to Gunicorn with `run/gunicorn.pid` (daemonized, logs to `logs/app.log`). A `--dev` flag runs `python manage.py runserver 0.0.0.0:$PORT` for development. Print English status + LAN URLs.

### update.sh

- `git fetch` + fast-forward (or `reset --hard` only with an explicit `--force` flag) → install requirements (online or wheelhouse) → `migrate` → `collectstatic` → restart the service → print the running version + an English summary. `--refresh-wheels` regenerates wheelhouses when online; also refreshes the mmdb (§9).

### uninstall.sh (C8)

- English confirmation prompt (skipped with `--yes`); optional `--backup` saves a tarball of `db.sqlite3` + `media/` into `/tmp` first.
- Stop + disable + **delete the systemd unit** + `daemon-reload`; remove the cron `@reboot` entry if used; delete `.venv/`, `run/`, `logs/`, `staticfiles/`; then (default, after confirmation) remove the entire project directory including DB and media; print exactly what was removed. Every artifact the installer created must be gone.

---

## 16. Offline-first strategy (C3, C15)

- Zero external URLs in templates/CSS/JS. Audit command that must come back clean:
  `grep -rEn "https?://" templates/ static/ | grep -vE "example|localhost"`
- Fonts (Vazirmatn, Inter woff2), all JS/CSS, and icons (inline SVG sprite incl. Iranian + UK flags) are committed in-repo.
- `vendor/wheels/` wheelhouses are committed so `pip install --no-index --find-links vendor/wheels` works offline for common architectures (structure is the agent's choice as long as the offline install path works).
- mmdb handling per §9 (DB-IP Lite downloaded at install when online; graceful fallback offline). SQLite + local media. No runtime third-party calls.

---

## 17. Testing & QA (run all, fix all)

1. `python manage.py test` — cover: digit/date utils (fa/en), Jalali conversion round-trips, idle-logout middleware (simulate 900s), login rate limiting, contact form → Message, seed idempotency, profile-completeness calculation.
2. `python manage.py check --deploy` — review and fix reasonable warnings.
3. Script QA (in a disposable container/VM if available; otherwise state it in DECISIONS.md): `install.sh` twice (idempotent, venv recreated); `restart.sh`; `stop.sh` → service down; `update.sh` no-op path; `uninstall.sh` → nothing left (`systemctl status` fails, directories gone).
4. **Offline audit:** unplug/block the internet → start the server → load the public page and dashboard → all assets served locally (no 404s / DNS errors in logs), fonts and every icon render, pickers and filters work, both languages and themes work, the clock ticks.
5. Behavior matrix on every page: {FA, EN} × {dark, light}: digits, calendar, weekday names, alerts, login errors, RTL/LTR direction.
6. Session test: temporarily set `IDLE_TIMEOUT=60` → verify auto sign-out + translated message → restore `900`.
7. Filter tests: distinct-values checklist filter, date-range via the picker inside a filter popover (Jalali in FA), time-range, datetime-range, and the global clear button.
8. Print view → browser print → clean PDF (no navbar/clock bar, no broken pages).
9. Responsive pass at 375px (mobile), 768px (tablet), 1440px (desktop), in FA and EN.
10. Run the server 5 minutes under `DEBUG=False`: zero tracebacks in `logs/app.log`.

---

## 18. Documentation (C18) — two independent files

- `README.md` (English): overview + feature list, architecture (ASCII diagram), quickstart (`install.sh`), env var table (`PORT`, `DEBUG`, `ALLOWED_HOSTS`, `DEFAULT_LANGUAGE`, `IDLE_TIMEOUT`, …), scripts reference, default credentials + security warning, offline-install guide (wheelhouses), systemd notes, update/uninstall guide, an **extension guide** (add a model → migration → dashboard list/form + filters → i18n strings → tests), troubleshooting, license.
- `README.fa.md` (Persian): the same scope fully in Persian (راه‌اندازی، متغیرهای محیطی، مرجع اسکریپت‌ها، نصب آفلاین، systemd، به‌روزرسانی و حذف، راهنمای توسعه و افزودن بخش جدید، عیب‌یابی).
- `DECISIONS.md`: every assumption/deviation with its rationale.

---

## 19. Git & GitHub (C21)

- `git init` in Phase 0; conventional commits per phase (`feat(models): …`, `feat(i18n): …`, `chore(scripts): …`, `docs: …`).
- `.gitignore`: `.venv/`, `venv/`, `__pycache__/`, `*.pyc`, `.env`, `db.sqlite3`, `media/`, `logs/`, `run/`, `staticfiles/`. Commit the `.mo` translation files so deployment needs no compile step.
- Never commit secrets; ship `.env.example`.
- Git identity fallback (repo-local): `user.name=HadiJad`, `user.email=HadiJad@users.noreply.github.com`.
- Final step, after QA passes: if the `gh` CLI is installed **and authenticated** → `gh repo create HadiJad/django-resume --public --source=. --push` and verify the remote; otherwise print precise manual instructions (create the repo on github.com → `git remote add origin https://github.com/HadiJad/django-resume.git` → `git branch -M main` → `git push -u origin main`) and stop there — authentication belongs to the owner.
- `LICENSE`: MIT, `Copyright (c) 2026 HadiJad`.
- The owner may prefer to keep `AGENT_TASK.md` out of the public repo; if so, gitignore it and log the choice in DECISIONS.md (default: commit it).

---

## 20. Seed data (real owner data)

Seeded by `python manage.py seed_resume` (idempotent; runs only when the DB is empty). **Do not invent facts.** Anything not provided by the owner below is seeded as an `EDIT: …` hint and surfaced in the dashboard with the same hint so the owner completes it.

- **Profile:** full_name `Hadi` (EDIT: full display name) · job_title_en `IT Infrastructure Specialist & Django Developer` · job_title_fa `متخصص زیرساخت IT و توسعه‌دهنده Django` · summary_en `IT professional with 8 years of hands-on experience across Windows Server administration, Ubuntu Server, MikroTik networking, and Django web development. Currently building an in-house Django RAG (Retrieval-Augmented Generation) system that answers questions directly from company files and documentation. I take servers from bare metal to a fully deployed, running website — zero to production.` · summary_fa `متخصص IT با بیش از ۸ سال تجربه عملی در مدیریت ویندوز سرور، اوبونتو سرور، شبکه و کانفیگ میکروتیک، و توسعه وب با جنگو. در حال حاضر مشغول پیاده‌سازی سامانه Django RAG شرکت هستم که فایل‌ها و مستندات سازمانی را پردازش می‌کند و بر اساس آن‌ها به سؤالات پاسخ می‌دهد. راه‌اندازی صفر تا صد سرور تا استقرار و اجرای کامل وب‌سایت روی آن را به‌صورت کامل انجام می‌دهم.` · github_url `https://github.com/HadiJad` · linkedin_url / telegram_url / phone / email `EDIT:` · insurance_years `12` (show toggle **off** by default — private) · willing_remote `true` · availability badge on.
- **Skills** (name_en / name_fa / category / level):
  - `Windows Server 2016 / 2019 / 2022 / 2025` / `ویندوز سرور` / infrastructure / 5
  - `Ubuntu Server (Linux administration)` / `اوبونتو سرور` / infrastructure / 4
  - `Windows Client XP / 7 / 8 / 10 / 11` / `ویندوز کلاینت` / infrastructure / 5
  - `Zero-to-production server provisioning` / `راه‌اندازی صفر تا صد سرور` / infrastructure / 5
  - `Django & Python web development` / `توسعه وب با جنگو و پایتون` / backend / 4
  - `BAT automation scripting (Windows batch)` / `اسکریپت‌نویسی اتوماسیون bat` / automation / 5
  - `MikroTik RouterOS configuration` / `کانفیگ میکروتیک` / networking / 3
  - `Django RAG / document AI` / `هوش مصنوعی اسناد با RAG` / ai / 3
- **Experience:** one aggregated entry — company `EDIT: employer name(s)` · role_en `IT Administrator & Infrastructure Engineer` · role_fa `کارشناس IT و زیرساخت` · start_date `EDIT: year` · end_date null (current) · description: 8 years of IT operations across Windows/Linux servers, networking and internal tooling · achievements seeded as `EDIT: quantified achievements (e.g., uptime %, number of servers managed, number of supported users, time saved by automation)`.
- **Projects:**
  - `Django RAG — Company Document Q&A` (status `in_progress`, featured) · description_en `Retrieval-Augmented Generation system built with Django: ingests company files and documentation and answers staff questions from them.` · description_fa `سامانه RAG ساخته‌شده با جنگو: فایل‌ها و مستندات شرکت را پردازش می‌کند و بر اساس آن‌ها به سؤالات کارکنان پاسخ می‌دهد.` · stack `Django, Python, RAG, Vector Search, LLM`.
  - `Corporate website on Django` (status `completed`) · summary `EDIT: short description of the Django website(s) built`.
  - `Windows automation toolkit (.bat)` (status `completed`) · summary `EDIT: what it automated and how much time it saved`.
- **Education:** degree_fa `مهندسی تکنولوژی نرم‌افزار` · degree_en `B.Sc. in Technology — Software Engineering` · institution `Islamic Azad University` · years `EDIT: start–end`.
- **Certifications:** none seeded (the dashboard shows the hint `EDIT: add certifications such as MTCNA, AZ-800, RHCSA`).
- **Testimonials:** none seeded (owner adds via dashboard).
- **SocialLinks:** GitHub → `https://github.com/HadiJad`.
- **SiteSettings:** site_name_en `HadiJad Resume` · site_name_fa `رزومه هادی` · default_language `auto`.

---

## 21. Execution phases (one commit per phase)

- **P0** Scaffold: repo layout, `git init`, `.gitignore`, `.env.example`, `DECISIONS.md`, Django project + apps, pinned requirements, PORT-aware settings (dotenv, SQLite WAL).
- **P1** Design system: `tokens.css` (dark + light), vendored fonts, SVG sprite, `base.html` (clock-bar slot, navbar, theme + language menus), RTL/LTR scaffolding.
- **P2** Models + migrations + `seed_resume` + model/utils tests.
- **P3** Public resume page + print view + SEO + contact form → inbox.
- **P4** Auth (translated login, rate limit) + dashboard shell (sidebar, navbar, sign-out icon) + CRUD for all models + photo upload/thumbnail.
- **P5** HC DateTimePicker component (date/time/datetime, fa/en).
- **P6** Excel-like table filters + global clear button.
- **P7** Full i18n: complete fa catalog, Persian digits engine, Jalali/Gregorian rendering, IP-based default-language resolver with fallback chain, cookie persistence.
- **P8** Theme toggle + token audit (no hardcoded colors) + clock/calendar bar polish.
- **P9** 15-minute idle auto-sign-out (middleware + client mirror) + security headers.
- **P10** Lifecycle scripts + systemd unit + wheelhouses + mmdb handling.
- **P11** QA pass (§17) — fix every issue found; re-run until green.
- **P12** Docs: `README.md`, `README.fa.md`, finalize `DECISIONS.md`.
- **P13** GitHub push (§19) + a final `SUMMARY.md` in the repo root: what was built, how every acceptance criterion was verified (with evidence), known limitations.

---

## 22. Acceptance criteria — Definition of Done (verify each; cite evidence in SUMMARY.md)

1. `bash install.sh` completes with zero errors; **all output is English** (grep the transcript for Persian characters → none). (C20)
2. A pre-existing venv is deleted and recreated fresh. (C5)
3. Install succeeds on x86_64 **and** aarch64 without architecture errors; the offline path (`--offline` / no internet) installs from wheelhouses. (C6, C3)
4. The systemd unit is installed, enabled, and the service autostarts (reboot test if possible, else logged deviation). (C7)
5. `uninstall.sh` removes the service, venv, and all project artifacts completely. (C8)
6. `start.sh` / `stop.sh` / `restart.sh` / `update.sh` behave exactly as specified. (C4)
7. The app serves on port **8000**; changing `PORT` in `.env` + `restart.sh` moves the service. (C1)
8. The app is reachable on LAN via `http://<lan-ip>:8000` and on a VPS with a public IP. (C2)
9. The public resume renders every section with seed data; the dashboard at `/dashboard/` logs in with `admin` / `admin+123456`. (C19)
10. A photo uploaded from the dashboard appears (thumbnailed) on the public page.
11. The sign-out icon is visible and functional. (C10)
12. Auto sign-out after 15 minutes of inactivity — verified with a temporarily shortened `IDLE_TIMEOUT`. (C10)
13. The clock/calendar bar appears on every page: Jalali + Persian digits in FA, Gregorian in EN, ticking seconds. (C11)
14. The dark/light toggle switches every component via tokens; both palettes are contrast-checked. (C12, C17)
15. The language menu shows Iranian-flag FA and UK-flag EN; switching translates 100% of the UI including digits, calendar, alerts, and login errors. (C13)
16. IP-based default language: IR → fa, other countries → en, private IP → fa; graceful degradation without mmdb/internet. (C16)
17. Dashboard tables have Excel-like column filters with distinct-values checklists; date/time/datetime pickers open inside filter popovers per locale; per-column clear + global `لغو فیلتر / Clear all filters` button. (C14)
18. The HC picker supports date, time, and combined datetime modes, is locale-aware, and is used in forms and filters. (C9)
19. Every icon and font renders with the internet fully disconnected. (C15)
20. `python manage.py test` is green; `check --deploy` output reviewed. (§17)
21. `README.md` and `README.fa.md` are complete and accurate. (C18)
22. Git history uses conventional commits; the repo `HadiJad/django-resume` is created and pushed (or exact manual push steps are printed when auth is unavailable); no secrets are committed. (C21)
