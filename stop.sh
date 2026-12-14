#!/usr/bin/env bash
# Stop django-resume (systemd when available, otherwise the PID-file process).
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"
SERVICE_NAME="django-resume"

log() { printf '[stop] %s\n' "$*"; }

if command -v systemctl >/dev/null 2>&1 && [ -f "/etc/systemd/system/${SERVICE_NAME}.service" ]; then
  STATE="$(systemctl is-system-running 2>/dev/null || true)"
  case "$STATE" in
    running|degraded|starting)
      if systemctl stop "$SERVICE_NAME" 2>/dev/null; then
        log "Service stopped with systemd."
        exit 0
      fi
      ;;
  esac
fi

if [ ! -f run/gunicorn.pid ]; then
  log "No PID file found; the fallback service is not running."
  exit 0
fi

PID="$(cat run/gunicorn.pid 2>/dev/null || true)"
if [ -z "$PID" ] || ! kill -0 "$PID" 2>/dev/null; then
  log "Stale PID file removed."
  rm -f run/gunicorn.pid
  exit 0
fi

log "Stopping Gunicorn PID $PID."
kill -TERM "$PID" 2>/dev/null || true
for _ in $(seq 1 20); do
  if ! kill -0 "$PID" 2>/dev/null; then
    break
  fi
  sleep 0.5
done
if kill -0 "$PID" 2>/dev/null; then
  log "Process did not exit in time; sending SIGKILL."
  kill -KILL "$PID" 2>/dev/null || true
fi
rm -f run/gunicorn.pid
log "Stopped."
