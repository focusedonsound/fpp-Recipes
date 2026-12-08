"""Thin client for the local FPP REST API.

Everything Recipes needs from FPP goes through here: reading what the player is
doing (for Level-A triggers) and running commands/presets (for actions). Same
endpoints efl-logic-io and CrowdPlay use, so this is well-trodden ground.
"""
import json
import urllib.request
import urllib.parse

FPP_BASE = "http://127.0.0.1"   # FPP's own web UI/API on the same box


def _get(path, timeout=2):
    url = FPP_BASE + path
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def _post(path, body, timeout=5):
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        FPP_BASE + path, data=data,
        headers={"Content-Type": "application/json"}, method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read().decode("utf-8", "replace")
        try:
            return json.loads(raw)
        except Exception:
            return {"raw": raw, "status": r.status}


def status():
    """Return a small normalized snapshot of what FPP is doing right now.

    { 'status': 'playing'|'idle'|'paused'|'stopped'|'unknown',
      'playlist': '<name or empty>',
      'sequence': '<current .fseq name or empty>' }
    """
    try:
        st = _get("/api/fppd/status")
    except Exception:
        return {"status": "unknown", "playlist": "", "sequence": ""}

    name = (st.get("status_name") or st.get("status") or "unknown")
    name = str(name).lower()
    pl = st.get("current_playlist") or {}
    playlist = (pl.get("playlist") if isinstance(pl, dict) else str(pl)) or ""
    sequence = st.get("current_sequence") or ""
    return {"status": name, "playlist": playlist.strip(), "sequence": sequence.strip()}


def list_commands():
    """The full list of FPP commands (names + arg specs) for the UI dropdowns."""
    try:
        return _get("/api/commands", timeout=4)
    except Exception:
        return []


def list_playlists():
    try:
        return _get("/api/playlists", timeout=4)
    except Exception:
        return []


def list_presets():
    try:
        return _get("/api/configfile/commandPresets.json", timeout=4)
    except Exception:
        return {}


def write_presets(data):
    """Overwrite FPP's command-preset file. FPP picks presets up immediately
    (Trigger Command Preset works with no restart - verified on FPP 10.5)."""
    return _post("/api/configfile/commandPresets.json", data, timeout=6)


def settings():
    try:
        return _get("/api/settings", timeout=4)
    except Exception:
        return {}


def get_setting(key):
    """Read one FPP setting by name. The bulk /api/settings omits some values
    (e.g. Latitude/Longitude), but /api/settings/<key> returns {..., "value": X}."""
    try:
        d = _get("/api/settings/" + urllib.parse.quote(key), timeout=4)
        if isinstance(d, dict):
            return d.get("value")
        return d
    except Exception:
        return None


def run_command(command, args=None, multisync=False, hosts=""):
    """Run any named FPP command. This is the workhorse action - it covers
    Start/Stop Playlist, Volume, GPIO, overlays, and everything else FPP knows.

    `hosts` aims a command at specific FPP controllers (name/IP, comma-separated).
    Targeting a host REQUIRES multisync mode: verified on FPP 10.5, a command
    posted with multisyncCommand=true + multisyncHosts is relayed to the named
    box (the API returns "Command Sent"); with multisyncCommand=false the host
    list is silently ignored and the command runs only locally. So whenever
    `hosts` is non-blank we force multisync on, even if the caller left the
    multisync flag off - otherwise the Controller field would no-op.
    """
    hosts = (hosts or "").strip()
    body = {
        "command": command,
        "args": args or [],
        "multisyncCommand": bool(multisync) or bool(hosts),
        "multisyncHosts": hosts,
    }
    return _post("/api/command", body)
