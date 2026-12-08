"""Paths, defaults, and load/save for Recipes config + runtime state.

Config (the recipes you build + plugin settings) lives in plugindata so it
survives an uninstall/reinstall, matching the fpp-* house convention. Runtime
state (cooldowns, counters, voice on/off) is separate so a bad recipe edit
never clobbers it.
"""
import json
import os
import threading

# ---------------------------------------------------------------- paths
# engine/rengine/config.py -> plugin root is three levels up.
PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CATALOG_DIR = os.path.join(PLUGIN_ROOT, "catalog")

MEDIA = "/home/fpp/media" if os.path.isdir("/home/fpp/media") else PLUGIN_ROOT
PLUGINDATA = os.path.join(MEDIA, "plugindata", "fpp-Recipes")
CONFIG_FILE = os.path.join(PLUGINDATA, "config.json")
STATE_FILE = os.path.join(PLUGINDATA, "state.json")

DEFAULT_SETTINGS = {
    "scanMs": 500,          # how often to poll FPP state (ms); plenty for Level-A events
    "apiHost": "0.0.0.0",   # API + webhook bind. LAN-wide so devices/hubs can reach it.
    "apiPort": 8941,
    "webhookEnabled": True,
    # Auto-create/maintain an FPP Command Preset ("Recipe: <name>") for each
    # enabled webhook recipe, so CrowdPlay can expose it without hand-building a
    # URL command. Only presets Recipes created (tagged in their description) are
    # ever touched.
    "autoPreset": True,
    "mqtt": {
        "enabled": False,
        "host": "", "port": 1883,
        "username": "", "password": "",
        "baseTopic": "recipes",
    },
    "hue": {
        "enabled": False,   # emulate a Hue bridge so Alexa/Google can run recipes by voice
        "bridgeName": "FPP Recipes",
    },
    "notify": {
        "ntfy": {"server": "https://ntfy.sh", "topic": ""},
        "pushover": {"token": "", "user": ""},
    },
    # Lat/lon for sunset/sunrise. If left null, the engine reads FPP's own
    # location from /api/settings at startup.
    "location": {"lat": None, "lon": None},
}

DEFAULT_CONFIG = {"settings": DEFAULT_SETTINGS, "recipes": []}
DEFAULT_STATE = {"recipes": {}}

_lock = threading.RLock()


def _deep_merge(base, override):
    """Fill missing keys in `override` from `base` (so new default settings
    appear for users upgrading from an older config)."""
    out = dict(base)
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            out[k] = _deep_merge(base[k], v)
        else:
            out[k] = v
    return out


def _load(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return json.loads(json.dumps(default))


def _save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


def load_config():
    with _lock:
        cfg = _load(CONFIG_FILE, DEFAULT_CONFIG)
        cfg.setdefault("recipes", [])
        cfg["settings"] = _deep_merge(DEFAULT_SETTINGS, cfg.get("settings", {}))
        return cfg


def save_config(cfg):
    with _lock:
        _save(CONFIG_FILE, cfg)


def load_state():
    with _lock:
        st = _load(STATE_FILE, DEFAULT_STATE)
        st.setdefault("recipes", {})
        return st


def save_state(st):
    with _lock:
        _save(STATE_FILE, st)
