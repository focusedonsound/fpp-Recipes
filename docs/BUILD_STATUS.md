# Build status - v0.1.0 (foundation)

Honest state of the code: what's implemented and tested-by-logic, what's beta,
and what's not built yet. This is a runnable foundation, not a finished release.

## Working (implemented end-to-end)

- **Engine service**: scan loop, config/state load+save, thread model, systemd unit, install/uninstall.
- **Triggers**: `fpp_sequence` (start/stop), `fpp_playlist` (start/stop), `fpp_idle`, `schedule` (clock + sunset/sunrise +/- offset, day filter, once-per-minute de-dup), `webhook` (per-recipe `/hook/<id>`), `mqtt` (topic wildcards + payload compare).
- **Conditions**: `time_window` (overnight-aware), `day_of_week`, `date_range` (year-wrap), `after_dark` (sun math), `playlist_running`.
- **Actions**: `fpp_command` (the workhorse), `wait`, `webhook_out` (text/JSON), `mqtt_out`, `notify` (ntfy + Pushover).
- **UI** (`www/index.php`): My Recipes (enable/test/edit/delete + webhook URL), Recipe Gallery (copy & tweak), Devices (guided cards), Settings, Log. Editor renders dropdowns from the data-driven catalog.
- **Catalog**: data-driven triggers/conditions/actions/devices + 4 starter recipes.
- **Sun math**: approximate sunrise/sunset (good to ~1-2 min); auto-reads FPP location.

## Beta / needs real-hardware testing

- **Emulated Hue bridge** (`hue.py`, voice control): SSDP responder + Hue HTTP API
  are implemented, but **not yet tested against a real Echo/Google device**. Known
  caveat: classic Hue discovery often wants TCP **port 80** (taken by FPP); we
  advertise our own port instead. Disabled by default. This is the #1 test item.
- **`fpp_command_preset` action**: now fires FPP's `"Trigger Command Preset"`
  (arg `name`), verified on FPP 10.5 via `GET /api/commands`. The earlier
  `"Run FPP Command Preset"` name did not exist and silently no-op'd. The generic
  `fpp_command` action is still the safe fallback.
- **MQTT**: logic is complete; needs a live broker + device to confirm end-to-end.
  Requires `paho-mqtt` (installer adds it best-effort).

## Not built yet (backlog)

- `http_poll` trigger (the 3rd generic primitive: fetch JSON, compare - weather/scores/APIs).
- **Loop detection** (an action tripping another recipe) and **conflict/priority** handling. v1 relies on cooldown + the user.
- Actions Tier 2: enable/disable another recipe; set flag/variable (recipe memory).
- Shareable recipe **export/import** file/string.
- GitHub **issue forms** are shipped (`.github/ISSUE_TEMPLATE/`) but the JSON-entry automation on top is manual for now.
- Devices Tier 2/3 guided cards; mid-song (Level B) triggers; native remote-Pi GPIO (advanced daemon).
- An `icon.png` (only `icon.svg` ships; `pluginInfo.json` references a PNG - add before release).

## How to run / test locally (dev box)

```
python3 engine/recipes_engine.py --once     # one evaluation tick, then exit
python3 engine/recipes_engine.py            # run the engine; UI API on :8941
```

On an FPP box the installer sets up `fpp-recipes.service`. After any code update:
`sudo systemctl restart fpp-recipes`, then Ctrl+F5 the page.
