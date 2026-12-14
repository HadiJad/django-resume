#!/usr/bin/env bash
# Uninstall django-resume and every artifact created by install.sh.
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_NAME="django-resume"
UNIT_PATH="/etc/systemd/system/${SERVICE_NAME}.service"
ASSUME_YES=0
BACKUP=0

log() { printf '[uninstall] %s\n' "$*"; }
warn() { printf '[uninstall] WARNING: %s\n' "$*" >&2; }

for arg in "$@"; do
  case "$arg" in
    --yes|-y) ASSUME_YES=1 ;;
    --backup) BACKUP=1 ;;
    --help|-h)
      echo "Usage: bash uninstall.sh [--yes] [--backup]"
      exit 0
      ;;
    *) warn "Unknown option: $arg" ;;
  esac
done

run_root() {
  if [ "$(id -u)" -eq 0 ]; then
    "$@"
  elif command -v sudo >/dev/null 2>&1 && sudo -n true >/dev/null 2>&1; then
    sudo -n "$@"
  else
    return 1
  fi
}

if [ "$ASSUME_YES" -eq 0 ]; then
  printf 'This removes the systemd service, cron entry, virtualenv and the entire project directory:\n  %s\n' "$PROJECT_DIR"
  printf 'Type "yes" to continue: '
  read -r ANSWER
  if [ "$ANSWER" != "yes" ]; then
    log "Cancelled."
    exit 0
  fi
fi

if [ "$BACKUP" -eq 1 ]; then
  STAMP="$(date +%Y%m%d-%H%M%S)"
  ARCHIVE="/tmp/django-resume-backup-${STAMP}.tar.gz"
  log "Creating backup at $ARCHIVE"
  tar -czf "$ARCHIVE" -C "$PROJECT_DIR" db.sqlite3 media 2>/dev/null \
    || warn "Backup skipped because db.sqlite3 or media/ is missing."
fi

if command -v systemctl >/dev/null 2>&1 && [ -f "$UNIT_PATH" ]; then
  log "Stopping and disabling the systemd service."
  run_root systemctl stop "$SERVICE_NAME" 2>/dev/null || true
  run_root systemctl disable "$SERVICE_NAME" 2>/dev/null || true
  if run_root rm -f "$UNIT_PATH"; then
    run_root systemctl daemon-reload 2>/dev/null || true
    run_root systemctl reset-failed "$SERVICE_NAME" 2>/dev/null || true
    log "Systemd unit removed."
  else
    warn "Could not remove $UNIT_PATH; remove it manually with root privileges."
  fi
fi

bash "$PROJECT_DIR/stop.sh" >/dev/null 2>&1 || true

if command -v crontab >/dev/null 2>&1; then
  CURRENT_CRON="$(crontab -l 2>/dev/null || true)"
  if printf '%s\n' "$CURRENT_CRON" | grep -Fq "$PROJECT_DIR/start.sh"; then
    printf '%s\n' "$CURRENT_CRON" | grep -Fv "$PROJECT_DIR/start.sh" | crontab - 2>/dev/null \
      && log "Cron @reboot entry removed." \
      || warn "Could not update the crontab."
  fi
fi

log "Removing virtualenv, runtime files, logs and collected static files."
rm -rf "$PROJECT_DIR/.venv" "$PROJECT_DIR/run" "$PROJECT_DIR/logs" "$PROJECT_DIR/staticfiles"

log "Removing the project directory."
cd /
rm -rf "$PROJECT_DIR"
log "Uninstall complete. Every installer artifact has been removed."
