#!/bin/bash
# fpp-Recipes install hook. Run by FPP on plugin install/update, or by hand:
#   bash /home/fpp/media/plugins/fpp-Recipes/fpp_install.sh
set -euo pipefail

PLUGIN_ID="Recipes"
REPO="fpp-Recipes"
MEDIA_DIR="/home/fpp/media"
PLUGIN_DIR="${MEDIA_DIR}/plugins/${REPO}"
CFG_DIR="${MEDIA_DIR}/plugindata/${REPO}"
CFG_FILE="${CFG_DIR}/config.json"
SERVICE="fpp-recipes"
UNIT_SRC="${PLUGIN_DIR}/scripts/${SERVICE}.service"
UNIT_DST="/etc/systemd/system/${SERVICE}.service"

log() { echo "[$PLUGIN_ID] $*"; }

# FPP may pass KEY=VALUE args (FPPDIR=..., etc.); accept and ignore.
for a in "$@"; do :; done

log "Installing ${REPO}..."
mkdir -p "$CFG_DIR"
chmod 755 "$CFG_DIR" 2>/dev/null || true

# Seed a default config on first install (never overwrite an existing one, so
# upgrades keep the user's recipes).
if [[ ! -f "$CFG_FILE" ]]; then
  cat > "$CFG_FILE" <<'JSON'
{
  "settings": {
    "scanMs": 500,
    "apiHost": "0.0.0.0",
    "apiPort": 8941,
    "webhookEnabled": true,
    "mqtt": { "enabled": false, "host": "", "port": 1883, "username": "", "password": "", "baseTopic": "recipes" },
    "hue": { "enabled": false, "bridgeName": "FPP Recipes" },
    "notify": { "ntfy": { "server": "https://ntfy.sh", "topic": "" }, "pushover": { "token": "", "user": "" } },
    "location": { "lat": null, "lon": null }
  },
  "recipes": []
}
JSON
  log "Seeded default config at ${CFG_FILE}"
fi

# The engine runs as the 'fpp' user, but install hooks run as root - so a
# freshly created config dir/file would be root-owned and the engine could not
# write it (save -> PermissionError -> HTTP 500). Hand the data dir to fpp.
chown -R fpp:fpp "$CFG_DIR" 2>/dev/null || true

# Make the engine + scripts executable.
chmod +x "${PLUGIN_DIR}/engine/recipes_engine.py" 2>/dev/null || true
chmod +x "${PLUGIN_DIR}/fpp_uninstall.sh" 2>/dev/null || true

# Optional MQTT support. Best-effort; MQTT just stays disabled if this fails.
if ! python3 -c "import paho.mqtt.client" >/dev/null 2>&1; then
  log "Installing paho-mqtt (optional, for MQTT triggers/actions)..."
  pip3 install --break-system-packages paho-mqtt >/dev/null 2>&1 \
    || pip3 install paho-mqtt >/dev/null 2>&1 \
    || log "paho-mqtt not installed; MQTT will stay disabled until it is."
fi

# Install + start the engine service (needs root; FPP runs install hooks as root).
if command -v systemctl >/dev/null 2>&1; then
  if [[ -f "$UNIT_SRC" ]]; then
    cp "$UNIT_SRC" "$UNIT_DST"
    systemctl daemon-reload
    systemctl enable "${SERVICE}.service" >/dev/null 2>&1 || true
    systemctl restart "${SERVICE}.service" || log "Could not start ${SERVICE}; start it manually."
    log "Service ${SERVICE} installed and started."
  else
    log "WARNING: unit file not found at ${UNIT_SRC}"
  fi
else
  log "systemctl not found; run the engine manually: python3 ${PLUGIN_DIR}/engine/recipes_engine.py"
fi

log "Done. Open FPP -> Content Setup -> Recipes."
