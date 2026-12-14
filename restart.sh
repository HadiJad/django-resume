#!/usr/bin/env bash
# Restart django-resume.
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"
SERVICE_NAME="django-resume"

log() { printf '[restart] %s\n' "$*"; }

if command -v systemctl >/dev/null 2>&1 && [ -f "/etc/systemd/system/${SERVICE_NAME}.service" ]; then
  STATE="$(systemctl is-system-running 2>/dev/null || true)"
  case "$STATE" in
    running|degraded|starting)
      if systemctl restart "$SERVICE_NAME" 2>/dev/null; then
        PORT="$(sed -n 's/^PORT=//p' .env 2>/dev/null | tail -n 1)"
        PORT="${PORT:-8000}"
        log "Service restarted with systemd on port $PORT."
        exit 0
      fi
      log "systemctl restart failed; using the fallback launcher."
      ;;
  esac
fi

bash "$PROJECT_DIR/stop.sh"
bash "$PROJECT_DIR/start.sh"
