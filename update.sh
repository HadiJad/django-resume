#!/usr/bin/env bash
# Update django-resume: source, dependencies, database, static files, service.
# User data (.env, db.sqlite3, media/) is never overwritten or deleted.
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"
SERVICE_NAME="django-resume"
FORCE=0
NO_BACKUP=0
REFRESH_WHEELS=0
BACKUP_DIR=""

log() { printf '[update] %s\n' "$*"; }
warn() { printf '[update] WARNING: %s\n' "$*" >&2; }
die() { printf '[update] ERROR: %s\n' "$*" >&2; exit 1; }

for arg in "$@"; do
  case "$arg" in
    --force) FORCE=1 ;;
    --no-backup) NO_BACKUP=1 ;;
    --refresh-wheels) REFRESH_WHEELS=1 ;;
    --help|-h)
      echo "Usage: bash update.sh [--force] [--no-backup] [--refresh-wheels]"
      exit 0
      ;;
    *) warn "Unknown option: $arg" ;;
  esac
done

[ -x .venv/bin/python ] || die ".venv is missing. Run ./install.sh first."
PY="$PROJECT_DIR/.venv/bin/python"

pypi_reachable() {
  "$PY" - <<'PY'
import sys
import urllib.request

try:
    urllib.request.urlopen("https://pypi.org/simple/", timeout=4).read(1)
except Exception:
    sys.exit(1)
sys.exit(0)
PY
}

backup_data() {
  [ "$NO_BACKUP" -eq 1 ] && return 0
  STAMP="$(date +%Y%m%d-%H%M%S)"
  BACKUP_DIR="$PROJECT_DIR/backups/update-$STAMP"
  mkdir -p "$BACKUP_DIR"
  if [ -f "$PROJECT_DIR/db.sqlite3" ]; then
    "$PY" - "$PROJECT_DIR/db.sqlite3" "$BACKUP_DIR/db.sqlite3" <<'PY'
import sqlite3
import sys

source = sqlite3.connect(sys.argv[1], timeout=20)
target = sqlite3.connect(sys.argv[2])
try:
    with target:
        source.backup(target)
finally:
    target.close()
    source.close()
PY
    log "Database backup created: backups/update-$STAMP/db.sqlite3"
  fi
  if [ -d "$PROJECT_DIR/media" ]; then
    cp -a "$PROJECT_DIR/media" "$BACKUP_DIR/media" \
      || warn "Could not copy media/; database backup is still available."
  fi
  # Keep the ten most recent update backups.
  ls -1dt "$PROJECT_DIR"/backups/update-* 2>/dev/null | tail -n +11 | xargs -r rm -rf || true
}

restore_database() {
  if [ -n "$BACKUP_DIR" ] && [ -f "$BACKUP_DIR/db.sqlite3" ]; then
    rm -f "$PROJECT_DIR/db.sqlite3-wal" "$PROJECT_DIR/db.sqlite3-shm"
    cp -a "$BACKUP_DIR/db.sqlite3" "$PROJECT_DIR/db.sqlite3"
    warn "Database restored from backups/$(basename "$BACKUP_DIR")/db.sqlite3"
  else
    warn "No database backup was available to restore."
  fi
}

backup_data

if [ -d .git ] && git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  if git remote get-url origin >/dev/null 2>&1; then
    log "Fetching the latest update from origin."
    git fetch --prune origin
    BRANCH="$(git rev-parse --abbrev-ref HEAD)"
    if [ "$BRANCH" = "HEAD" ]; then
      BRANCH="$(git symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null | sed 's|^origin/||' || true)"
      BRANCH="${BRANCH:-master}"
      log "Checking out $BRANCH."
      git checkout "$BRANCH" || die "Could not check out branch $BRANCH."
    fi
    UPSTREAM="origin/$BRANCH"
    if ! git rev-parse --verify --quiet "$UPSTREAM" >/dev/null; then
      UPSTREAM="origin/HEAD"
    fi
    if [ -z "$UPSTREAM" ] || ! git rev-parse --verify --quiet "$UPSTREAM" >/dev/null; then
      die "Could not find a remote branch to update from."
    fi
    if [ "$FORCE" -eq 1 ]; then
      log "Resetting tracked files to $UPSTREAM (--force). User data is untouched."
      git reset --hard "$UPSTREAM"
    else
      log "Fast-forwarding $BRANCH to $UPSTREAM."
      if ! git merge --ff-only "$UPSTREAM"; then
        STASH_MSG="django-resume update autostash $(date +%Y%m%d-%H%M%S)"
        log "Local tracked changes prevent fast-forward; saving them with git stash."
        git stash push -m "$STASH_MSG" || die "Fast-forward failed. Re-run with --force to discard local code changes."
        if ! git merge --ff-only "$UPSTREAM"; then
          git stash pop || true
          die "Fast-forward failed after stashing local changes."
        fi
        log "Local code changes preserved in git stash: $STASH_MSG"
      fi
    fi
  else
    warn "No git origin configured; skipping source update."
  fi
else
  warn "Not a git checkout; skipping source update."
fi

if [ "$REFRESH_WHEELS" -eq 1 ]; then
  if pypi_reachable; then
    log "Refreshing offline wheelhouses."
    for ARCH in x86_64 aarch64; do
      case "$ARCH" in
        x86_64) PLATFORM="manylinux_2_28_x86_64" ;;
        aarch64) PLATFORM="manylinux_2_28_aarch64" ;;
      esac
      mkdir -p "vendor/wheels/$ARCH"
      if "$PY" -m pip download --quiet --dest "vendor/wheels/$ARCH" \
        --only-binary=:all: --platform "$PLATFORM" --python-version 3.12 \
        --implementation cp -r requirements.txt; then
        log "Wheelhouse $ARCH refreshed."
      else
        warn "Could not refresh the $ARCH wheelhouse."
      fi
    done
  else
    warn "PyPI is unreachable; keeping the existing wheelhouses."
  fi
fi

if pypi_reachable; then
  log "Installing requirements from PyPI."
  if ! "$PY" -m pip install --prefer-binary -r requirements.txt; then
    warn "Full install failed; retrying without geoip2."
    grep -v '^geoip2' requirements.txt > .requirements-core.txt
    "$PY" -m pip install --prefer-binary -r .requirements-core.txt || {
      rm -f .requirements-core.txt
      die "Dependency installation failed."
    }
    rm -f .requirements-core.txt
  fi
else
  ARCH="$(uname -m)"
  case "$ARCH" in
    x86_64|amd64) ARCH="x86_64" ;;
    aarch64|arm64) ARCH="aarch64" ;;
    armv7l|armv7*) ARCH="armv7l" ;;
  esac
  if [ -d "vendor/wheels/$ARCH" ]; then
    log "PyPI is unreachable; installing from vendor/wheels/$ARCH."
    "$PY" -m pip install --no-index --find-links "vendor/wheels/$ARCH" -r requirements.txt \
      || die "Offline dependency installation failed."
  else
    warn "No wheelhouse for $ARCH and PyPI is unreachable; keeping installed packages."
  fi
fi

if command -v curl >/dev/null 2>&1; then
  if curl -fsSL --max-time 8 "https://download.db-ip.com/free/dbip-country-lite-latest.mmdb.gz" -o geoip/dbip-country-lite.mmdb.gz 2>/dev/null; then
    if gunzip -f geoip/dbip-country-lite.mmdb.gz 2>/dev/null; then
      log "GeoIP database refreshed."
    else
      warn "Could not decompress the GeoIP database."
    fi
  else
    warn "GeoIP database refresh skipped (offline or download failed)."
  fi
else
  warn "curl is unavailable; GeoIP database refresh skipped."
fi

log "Stopping the service before applying database changes."
bash "$PROJECT_DIR/stop.sh" >/dev/null 2>&1 || true

log "Applying database migrations."
if ! "$PY" manage.py migrate --noinput; then
  restore_database
  bash "$PROJECT_DIR/restart.sh" >/dev/null 2>&1 || true
  die "Database migration failed; previous database restored and service restarted."
fi

log "Ensuring default content sections and capabilities exist."
"$PY" manage.py seed_resume >/dev/null || warn "Could not run seed_resume; existing content is unchanged."

log "Normalizing uploaded images to their standard sizes."
"$PY" manage.py normalize_media >/dev/null || warn "Image normalization skipped; existing files are unchanged."

log "Collecting static files."
"$PY" manage.py collectstatic --noinput --clear >/dev/null
if command -v msgfmt >/dev/null 2>&1; then
  "$PY" manage.py compilemessages -l fa >/dev/null 2>&1 || warn "compilemessages failed; using the committed .mo file."
fi

log "Restarting the service."
bash "$PROJECT_DIR/restart.sh"

VERSION="$(git rev-parse --short HEAD 2>/dev/null || echo unknown)"
PORT="$(sed -n 's/^PORT=//p' .env 2>/dev/null | tail -n 1)"
PORT="${PORT:-8000}"
log "Update complete. Version: $VERSION, port: $PORT."
