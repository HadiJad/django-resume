#!/usr/bin/env bash
# Start django-resume (systemd when available, otherwise Gunicorn + PID file).
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"
SERVICE_NAME="django-resume"
PORT="$(sed -n 's/^PORT=//p' .env 2>/dev/null | tail -n 1)"
PORT="${PORT:-8000}"
DEV=0

log() { printf '[start] %s\n' "$*"; }
warn() { printf '[start] WARNING: %s\n' "$*" >&2; }

for arg in "$@"; do
  case "$arg" in
    --dev) DEV=1 ;;
    --help|-h)
      echo "Usage: bash start.sh [--dev]"
      exit 0
      ;;
    *) warn "Unknown option: $arg" ;;
  esac
done

lan_urls() {
  local ips
  ips="$(hostname -I 2>/dev/null || true)"
  if [ -n "$ips" ]; then
    for ip in $ips; do
      printf '  LAN URL: http://%s:%s\n' "$ip" "$PORT"
    done
  fi
}

if [ "$DEV" -eq 1 ]; then
  log "Starting the Django development server on 0.0.0.0:$PORT"
  exec .venv/bin/python manage.py runserver "0.0.0.0:$PORT"
fi

if command -v systemctl >/dev/null 2>&1 && [ -f "/etc/systemd/system/${SERVICE_NAME}.service" ]; then
  STATE="$(systemctl is-system-running 2>/dev/null || true)"
  case "$STATE" in
    running|degraded|starting)
      if systemctl start "$SERVICE_NAME" 2>/dev/null; then
        log "Service started with systemd."
        printf '  Local URL: http://127.0.0.1:%s\n' "$PORT"
        lan_urls
        exit 0
      fi
      warn "systemctl start failed; falling back to Gunicorn."
      ;;
    *) warn "systemd is not running; falling back to Gunicorn." ;;
  esac
fi

[ -x .venv/bin/gunicorn ] || { echo "[start] ERROR: .venv is missing. Run ./install.sh first." >&2; exit 1; }
mkdir -p run logs

if .venv/bin/python - "$PORT" <<'PY'
import socket
import sys

sock = socket.socket()
sock.settimeout(1)
try:
    sock.connect(("127.0.0.1", int(sys.argv[1])))
except OSError:
    sys.exit(1)
sys.exit(0)
PY
then
  echo "[start] ERROR: port $PORT is already in use. Change PORT in .env or stop the other service." >&2
  exit 1
fi

if [ -f run/gunicorn.pid ]; then
  OLD_PID="$(cat run/gunicorn.pid 2>/dev/null || true)"
  if [ -n "$OLD_PID" ] && kill -0 "$OLD_PID" 2>/dev/null; then
    log "Gunicorn is already running with PID $OLD_PID."
    printf '  Local URL: http://127.0.0.1:%s\n' "$PORT"
    lan_urls
    exit 0
  fi
  rm -f run/gunicorn.pid
fi

log "Starting Gunicorn on 0.0.0.0:$PORT with 2 workers."
.venv/bin/gunicorn config.wsgi:application \
  --bind "0.0.0.0:$PORT" \
  --workers 2 \
  --timeout 120 \
  --daemon \
  --pid run/gunicorn.pid \
  --access-logfile logs/access.log \
  --error-logfile logs/app.log

sleep 3
if [ -f run/gunicorn.pid ] && kill -0 "$(cat run/gunicorn.pid)" 2>/dev/null; then
  log "Gunicorn started with PID $(cat run/gunicorn.pid)."
  printf '  Local URL: http://127.0.0.1:%s\n' "$PORT"
  lan_urls
else
  echo "[start] ERROR: Gunicorn did not start; see logs/app.log." >&2
  exit 1
fi
