#!/usr/bin/env bash
# Update django-resume: code, dependencies, database, static files, service.
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"
SERVICE_NAME="django-resume"
FORCE=0
REFRESH_WHEELS=0

log() { printf '[update] %s\n' "$*"; }
warn() { printf '[update] WARNING: %s\n' "$*" >&2; }
die() { printf '[update] ERROR: %s\n' "$*" >&2; exit 1; }

for arg in "$@"; do
  case "$arg" in
    --force) FORCE=1 ;;
    --refresh-wheels) REFRESH_WHEELS=1 ;;
    --help|-h)
      echo "Usage: bash update.sh [--force] [--refresh-wheels]"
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

if [ -d .git ] && git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  if git remote get-url origin >/dev/null 2>&1; then
    log "Fetching updates from origin."
    git fetch --prune origin
    BRANCH="$(git rev-parse --abbrev-ref HEAD)"
    if [ "$FORCE" -eq 1 ]; then
      log "Resetting $BRANCH to origin/$BRANCH (--force)."
      git reset --hard "origin/$BRANCH"
    else
      log "Fast-forwarding $BRANCH."
      git merge --ff-only "origin/$BRANCH" || die "Fast-forward failed. Re-run with --force to discard local changes."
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
    "$PY" -m pip install --prefer-binary -r .requirements-core.txt || die "Dependency installation failed."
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

log "Applying database migrations."
"$PY" manage.py migrate --noinput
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
