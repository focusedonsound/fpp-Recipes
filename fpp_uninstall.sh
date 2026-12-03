#!/bin/bash
# fpp-Recipes uninstall hook. Stops and removes the engine service.
# Leaves plugindata/fpp-Recipes/ in place so reinstalling keeps your recipes.
set -uo pipefail

PLUGIN_ID="Recipes"
SERVICE="fpp-recipes"
UNIT_DST="/etc/systemd/system/${SERVICE}.service"

log() { echo "[$PLUGIN_ID] $*"; }

log "Uninstalling ${SERVICE}..."
if command -v systemctl >/dev/null 2>&1; then
  systemctl stop "${SERVICE}.service" 2>/dev/null || true
  systemctl disable "${SERVICE}.service" 2>/dev/null || true
  rm -f "$UNIT_DST"
  systemctl daemon-reload 2>/dev/null || true
fi
log "Done. Your recipes remain in /home/fpp/media/plugindata/fpp-Recipes/ (delete that folder to remove them)."
