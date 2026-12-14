#!/usr/bin/env bash
# django-resume installer. English output only.
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

SERVICE_NAME="django-resume"
UNIT_PATH="/etc/systemd/system/${SERVICE_NAME}.service"
VENV="$PROJECT_DIR/.venv"
PYTHON_BIN="${PYTHON_BIN:-python3}"
PORT_OVERRIDE=""
FORCE_OFFLINE=0
ASSUME_YES=0
WHEEL_ARCH=""

usage() {
  cat <<'EOF'
Usage: bash install.sh [--offline] [--port NNNN] [--yes]

  --offline   Force installation from vendor/wheels instead of PyPI.
  --port NNNN Set the HTTP port in .env (default: keep existing or 8000).
  --yes       Do not ask for confirmation.
EOF
}

log() { printf '[install] %s\n' "$*"; }
warn() { printf '[install] WARNING: %s\n' "$*" >&2; }
die() { printf '[install] ERROR: %s\n' "$*" >&2; exit 1; }

while [ "$#" -gt 0 ]; do
  case "$1" in
    --offline) FORCE_OFFLINE=1 ;;
    --port)
      shift
      [ "$#" -gt 0 ] || die "--port requires a value"
      PORT_OVERRIDE="$1"
      ;;
    --yes|-y) ASSUME_YES=1 ;;
    --help|-h) usage; exit 0 ;;
    *) die "Unknown option: $1" ;;
  esac
  shift
done

if [ -n "$PORT_OVERRIDE" ]; then
  case "$PORT_OVERRIDE" in
    *[!0-9]*) die "PORT must be a number between 1 and 65535" ;;
  esac
  if [ "$PORT_OVERRIDE" -lt 1 ] || [ "$PORT_OVERRIDE" -gt 65535 ]; then
    die "PORT must be a number between 1 and 65535"
  fi
fi

run_root() {
  if [ "$(id -u)" -eq 0 ]; then
    "$@"
  elif command -v sudo >/dev/null 2>&1 && sudo -n true >/dev/null 2>&1; then
    sudo -n "$@"
  else
    return 1
  fi
}

version_ok() {
  "$1" - <<'PY'
import sys
raise SystemExit(0 if sys.version_info >= (3, 10) else 1)
PY
}

pypi_reachable() {
  "$PYTHON_BIN" - <<'PY'
import socket
import sys
import urllib.request

try:
    urllib.request.urlopen("https://pypi.org/simple/", timeout=4).read(1)
except Exception:
    sys.exit(1)
sys.exit(0)
PY
}

detect_arch() {
  case "$(uname -m)" in
    x86_64|amd64) echo "x86_64" ;;
    aarch64|arm64) echo "aarch64" ;;
    armv7l|armv7*) echo "armv7l" ;;
    *) uname -m ;;
  esac
}

install_system_python() {
  if command -v apt-get >/dev/null 2>&1; then
    log "Python 3 is missing; trying apt-get (online mode only)."
    run_root apt-get update -y && run_root apt-get install -y python3 python3-venv python3-pip && return 0
  fi
  return 1
}

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  if [ "$FORCE_OFFLINE" -eq 0 ] && install_system_python; then
    :
  else
    die "python3 >= 3.10 is required. Install python3, python3-venv and python3-pip, then re-run."
  fi
fi

if ! version_ok "$PYTHON_BIN"; then
  die "python3 >= 3.10 is required (found $("$PYTHON_BIN" -V 2>&1))."
fi

ARCH="$(detect_arch)"
WHEEL_ARCH="$ARCH"
WHEEL_DIR="$PROJECT_DIR/vendor/wheels/$WHEEL_ARCH"
log "Architecture: $(uname -m) (wheelhouse: $WHEEL_ARCH)"

ONLINE=0
if [ "$FORCE_OFFLINE" -eq 0 ]; then
  if pypi_reachable; then
    ONLINE=1
  else
    warn "PyPI is unreachable; switching to the offline wheelhouse."
  fi
fi

if [ "$ONLINE" -eq 0 ] && [ ! -d "$WHEEL_DIR" ]; then
  die "Offline mode requested but $WHEEL_DIR does not exist. Copy a matching wheelhouse or run online."
fi

log "Recreating the virtual environment."
rm -rf "$VENV"
"$PYTHON_BIN" -m venv "$VENV"
PY="$VENV/bin/python"

if [ "$ONLINE" -eq 1 ]; then
  log "Upgrading pip, setuptools and wheel."
  "$PY" -m pip install --quiet --upgrade pip setuptools wheel
  log "Installing requirements from PyPI."
  if ! "$PY" -m pip install --prefer-binary -r requirements.txt; then
    warn "Full install failed. Retrying without geoip2 (optional feature)."
    grep -v '^geoip2' requirements.txt > "$PROJECT_DIR/.requirements-core.txt"
    if ! "$PY" -m pip install --prefer-binary -r "$PROJECT_DIR/.requirements-core.txt"; then
      rm -f "$PROJECT_DIR/.requirements-core.txt"
      die "Dependency installation failed. Check the Python build tools and network access."
    fi
    rm -f "$PROJECT_DIR/.requirements-core.txt"
    warn "geoip2 is not installed; IP-based language falls back to cookie/default rules."
  fi
else
  log "Installing requirements from $WHEEL_DIR."
  if ! "$PY" -m pip install --no-index --find-links "$WHEEL_DIR" -r requirements.txt; then
    warn "Wheelhouse install failed; retrying without geoip2."
    grep -v '^geoip2' requirements.txt > "$PROJECT_DIR/.requirements-core.txt"
    if ! "$PY" -m pip install --no-index --find-links "$WHEEL_DIR" -r "$PROJECT_DIR/.requirements-core.txt"; then
      rm -f "$PROJECT_DIR/.requirements-core.txt"
      die "Offline dependency installation failed for architecture $WHEEL_ARCH."
    fi
    rm -f "$PROJECT_DIR/.requirements-core.txt"
    warn "geoip2 is not installed; IP-based language falls back to cookie/default rules."
  fi
fi

if ! "$PY" -c "import PIL" >/dev/null 2>&1; then
  warn "Pillow is not importable. Trying a system-site-packages fallback."
  rm -rf "$VENV"
  "$PYTHON_BIN" -m venv --system-site-packages "$VENV"
  PY="$VENV/bin/python"
  grep -v '^Pillow' requirements.txt > "$PROJECT_DIR/.requirements-nopillow.txt"
  if [ "$ONLINE" -eq 1 ]; then
    "$PY" -m pip install --prefer-binary -r "$PROJECT_DIR/.requirements-nopillow.txt" || true
  else
    "$PY" -m pip install --no-index --find-links "$WHEEL_DIR" -r "$PROJECT_DIR/.requirements-nopillow.txt" || true
  fi
  rm -f "$PROJECT_DIR/.requirements-nopillow.txt"
  if "$PY" -c "import PIL" >/dev/null 2>&1; then
    warn "Using the system Pillow package. Install libjpeg-dev and zlib1g-dev to build a local wheel."
  else
    die "Pillow is required for image uploads but could not be installed."
  fi
fi

if [ ! -f "$PROJECT_DIR/.env" ]; then
  log "Creating .env with a fresh SECRET_KEY."
  SECRET="$("$PY" -c "import secrets; print(secrets.token_urlsafe(64))")"
  cat > "$PROJECT_DIR/.env" <<EOF
# Generated by install.sh. Keep this file private.
PORT=8000
DEBUG=False
ALLOWED_HOSTS=*
SECRET_KEY=$SECRET
DEFAULT_LANGUAGE=fa
TIME_ZONE=Asia/Tehran
IDLE_TIMEOUT=900
LOGIN_RATE_LIMIT_ATTEMPTS=5
LOGIN_RATE_LIMIT_SECONDS=300
GEOIP_DB=
TRUST_PROXY_HEADERS=False
SECURE_SSL_REDIRECT=False
SESSION_COOKIE_SECURE=False
CSRF_COOKIE_SECURE=False
SECURE_HSTS_SECONDS=0
CSRF_TRUSTED_ORIGINS=
EOF
else
  log "Keeping the existing .env file."
fi

if [ -n "$PORT_OVERRIDE" ]; then
  if grep -q '^PORT=' "$PROJECT_DIR/.env"; then
    sed -i "s/^PORT=.*/PORT=$PORT_OVERRIDE/" "$PROJECT_DIR/.env"
  else
    printf 'PORT=%s\n' "$PORT_OVERRIDE" >> "$PROJECT_DIR/.env"
  fi
  log "PORT set to $PORT_OVERRIDE in .env."
fi

PORT="$(sed -n 's/^PORT=//p' "$PROJECT_DIR/.env" | tail -n 1)"
PORT="${PORT:-8000}"

log "Applying database migrations."
"$PY" manage.py migrate --noinput
log "Collecting static files."
"$PY" manage.py collectstatic --noinput --clear >/dev/null

if command -v msgfmt >/dev/null 2>&1; then
  log "Compiling translation catalogues."
  "$PY" manage.py compilemessages -l fa >/dev/null 2>&1 || warn "compilemessages failed; using the committed .mo file."
else
  warn "msgfmt is unavailable; using the committed .mo file."
fi

log "Seeding content (skipped automatically when the database already has a profile)."
"$PY" manage.py seed_resume

ADMIN_EXISTS="$("$PY" manage.py shell -c "from django.contrib.auth import get_user_model; print(get_user_model().objects.filter(username='admin').exists())" | tail -n 1)"
if [ "$ADMIN_EXISTS" = "True" ]; then
  log "Admin user 'admin' already exists; leaving it unchanged."
else
  log "Creating the admin user."
  DJANGO_SUPERUSER_USERNAME=admin \
  DJANGO_SUPERUSER_EMAIL=admin@localhost \
  DJANGO_SUPERUSER_PASSWORD='admin+123456' \
    "$PY" manage.py createsuperuser --noinput
fi

SYSTEMD_READY=0
if command -v systemctl >/dev/null 2>&1 && [ -d /etc/systemd/system ]; then
  STATE="$(systemctl is-system-running 2>/dev/null || true)"
  case "$STATE" in
    running|degraded|starting) SYSTEMD_READY=1 ;;
  esac
fi

UNIT_INSTALLED=0
if [ "$SYSTEMD_READY" -eq 1 ] && run_root true; then
  log "Installing the systemd unit."
  TMP_UNIT="$(mktemp)"
  sed \
    -e "s|__PROJECT_DIR__|$PROJECT_DIR|g" \
    -e "s|__RUN_USER__|$(id -un)|g" \
    -e "s|__RUN_GROUP__|$(id -gn)|g" \
    -e "s|__PORT__|$PORT|g" \
    "$PROJECT_DIR/deploy/django-resume.service" > "$TMP_UNIT"
  if cat "$TMP_UNIT" | run_root tee "$UNIT_PATH" >/dev/null; then
    UNIT_INSTALLED=1
    run_root systemctl daemon-reload || true
    if run_root systemctl enable --now "$SERVICE_NAME"; then
      log "Systemd service enabled and started."
    else
      warn "Systemd enable/start failed; the fallback launcher will be used."
      UNIT_INSTALLED=0
    fi
  else
    warn "Could not write $UNIT_PATH; using the fallback launcher."
  fi
  rm -f "$TMP_UNIT"
else
  warn "systemd is unavailable or requires root; using the PID-file fallback."
fi

if [ "$UNIT_INSTALLED" -eq 0 ]; then
  if command -v crontab >/dev/null 2>&1; then
    CRON_LINE="@reboot cd $PROJECT_DIR && $PROJECT_DIR/start.sh >/dev/null 2>&1"
    CURRENT_CRON="$(crontab -l 2>/dev/null || true)"
    if printf '%s\n' "$CURRENT_CRON" | grep -Fq "$CRON_LINE"; then
      log "Cron @reboot entry already present."
    else
      { printf '%s\n' "$CURRENT_CRON"; printf '%s\n' "$CRON_LINE"; } | crontab - 2>/dev/null \
        && log "Cron @reboot entry installed." \
        || warn "Could not install the cron @reboot entry."
    fi
  else
    warn "crontab is unavailable; start the app manually with ./start.sh."
  fi
  log "Starting Gunicorn with the fallback launcher."
  bash "$PROJECT_DIR/start.sh" || warn "start.sh reported an error; run it manually to inspect."
fi

if command -v ufw >/dev/null 2>&1; then
  if ufw status 2>/dev/null | grep -q "Status: active"; then
    if run_root ufw allow "$PORT/tcp" >/dev/null 2>&1; then
      log "Firewall rule added for port $PORT."
    else
      warn "ufw is active but the rule could not be added; open port $PORT manually."
    fi
  fi
fi

LAN_IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
log "Installation complete."
printf '\n'
printf '  Local URL:   http://127.0.0.1:%s\n' "$PORT"
if [ -n "$LAN_IP" ]; then
  printf '  LAN URL:     http://%s:%s\n' "$LAN_IP" "$PORT"
fi
printf '  Dashboard:   http://127.0.0.1:%s/dashboard/\n' "$PORT"
printf '  Username:    admin\n'
printf '  Password:    admin+123456\n'
printf '\n'
printf '  SECURITY: change the default password after the first login.\n'
printf '  Service:     %s\n' "$([ "$UNIT_INSTALLED" -eq 1 ] && echo systemd || echo 'PID-file fallback')"
printf '\n'
