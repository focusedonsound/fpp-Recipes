#!/usr/bin/env python3
"""fpp-Recipes engine - the always-on "central brain".

It polls local FPP state, runs the scheduler, listens for inbound webhooks and
(optionally) MQTT, and advertises an (optional) emulated Hue bridge for voice
control. Every scan tick it builds a snapshot, checks each enabled recipe's
WHEN/IF, and - when a recipe fires - runs its THEN actions in a worker thread.

Run:
  python3 recipes_engine.py            # normal
  python3 recipes_engine.py --once     # one evaluation tick then exit (debug)

HTTP API + webhooks on settings.apiPort (default 8941). See docs/DESIGN.md.
"""
import os
import sys
import time
import threading
import datetime
import hashlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # make rengine importable

from rengine import __version__, config as cfgmod, catalog as catmod, fpp
from rengine import evaluator as ev
from rengine import webserver
from rengine.mqtt_io import MqttBridge
from rengine import hue as huemod


class Engine:
    def __init__(self):
        self.version = __version__
        self._lock = threading.RLock()
        self.cfg = cfgmod.load_config()
        self.state = cfgmod.load_state()
        self._catalog = catmod.load_catalog()

        self._log = []
        self._log_lock = threading.Lock()

        self.fpp_snap = {"status": "unknown", "playlist": "", "sequence": ""}

        # cross-thread inboxes drained each scan tick
        self._pending_hooks = set()
        self._pending_voice = set()
        self._mqtt_events = []
        self._inbox_lock = threading.Lock()

        self._sched_state = {}
        self._sun_cache = (None, (None, None))   # (date, (sunrise, sunset))

        self.mqtt = None
        self.runner = None
        self._hue_api = None
        self._hue_ssdp = None

        # FPP's own saved location (for sunset/sunrise), kept separate from the
        # user's optional override in settings.location.
        self.fpp_location = {"lat": None, "lon": None}
        self._load_fpp_location()

    # ---------------------------------------------------------- logging
    def log(self, msg):
        line = f"{datetime.datetime.now().strftime('%H:%M:%S')}  {msg}"
        print(line, flush=True)
        with self._log_lock:
            self._log.append(line)
            del self._log[:-80]

    def recent_log(self):
        with self._log_lock:
            return list(self._log)

    # ---------------------------------------------------------- config
    def get_config(self):
        with self._lock:
            import json
            return json.loads(json.dumps(self.cfg))

    def save_config(self, cfg):
        with self._lock:
            cfg.setdefault("recipes", [])
            cfg["settings"] = cfgmod._deep_merge(cfgmod.DEFAULT_SETTINGS, cfg.get("settings", {}))
            self.cfg = cfg
            self._sun_cache = (None, (None, None))   # recompute sun if location override changed
            cfgmod.save_config(cfg)
        self.log(f"config saved ({len(cfg.get('recipes', []))} recipes). "
                 "Note: MQTT/Hue/port changes apply on service restart.")
        # Outside the lock (uses locked accessors). Best-effort: never raises.
        self._sync_crowdplay_presets()

    # Presets we create carry this tag in their description so we only ever
    # touch our own - the user's hand-built presets are never modified.
    _PRESET_TAG = "fpp-Recipes:auto:"

    def _sync_crowdplay_presets(self):
        """Keep one FPP Command Preset per enabled webhook recipe, named
        'Recipe: <name>', that calls the recipe's hook URL. CrowdPlay can then
        expose it with no hand-built URL command. Best-effort; never raises."""
        try:
            if not self.settings().get("autoPreset", True):
                return
            port = int(self.settings().get("apiPort", 8941) or 8941)
            data = fpp.list_presets() or {}
            cmds = data.get("commands")
            if not isinstance(cmds, list):
                cmds = []

            desired = {}   # recipe id -> preset dict
            for r in self.recipes():
                rid = r.get("id", "")
                if not rid or r.get("enabled", True) is False:
                    continue
                if not any(t.get("type") == "webhook" for t in r.get("triggers", [])):
                    continue
                desired[rid] = {
                    "name": ("Recipe: " + (r.get("name") or rid))[:100],
                    "command": "URL",
                    "args": [f"http://127.0.0.1:{port}/hook/{rid}", "GET", ""],
                    "multisyncCommand": False,
                    "multisyncHosts": "",
                    "description": self._PRESET_TAG + rid,
                }

            out, seen = [], set()
            for c in cmds:
                desc = ((c or {}).get("description") or "")
                if desc.startswith(self._PRESET_TAG):
                    rid = desc[len(self._PRESET_TAG):].strip()
                    if rid in desired and rid not in seen:
                        out.append(desired[rid])   # refresh ours (name/url may have changed)
                        seen.add(rid)
                    # orphaned or duplicate managed preset -> drop it
                else:
                    out.append(c)                  # leave the user's presets untouched
            for rid, p in desired.items():
                if rid not in seen:
                    out.append(p)
                    seen.add(rid)

            if out != cmds:
                data["commands"] = out
                fpp.write_presets(data)
                self.log(f"CrowdPlay presets synced ({len(desired)} recipe button(s)).")
        except Exception as ex:
            self.log(f"CrowdPlay preset sync skipped: {ex}")

    def settings(self):
        with self._lock:
            return self.cfg.get("settings", {})

    def recipes(self):
        with self._lock:
            return list(self.cfg.get("recipes", []))

    # ---------------------------------------------------------- catalog/status
    def get_catalog(self):
        return self._catalog

    def fpp_commands(self):
        return fpp.list_commands()

    def preset_names(self):
        """Names of FPP Command Presets on this box, for the UI preset picker.
        FPP stores them under the top-level "commands" key."""
        data = fpp.list_presets() or {}
        out = []
        if isinstance(data, dict):
            for p in data.get("commands", []):
                nm = (p or {}).get("name")
                if nm:
                    out.append(nm)
        return sorted(out)

    def get_status(self):
        rs = []
        for r in self.recipes():
            rid = r.get("id", "")
            st = self.state.get("recipes", {}).get(rid, {})
            rs.append({"id": rid, "name": r.get("name", ""),
                       "enabled": r.get("enabled", True),
                       "lastFired": st.get("lastFired"),
                       "voiceOn": st.get("voiceOn", False),
                       "exposeVoice": bool((r.get("exposeVoice") or {}).get("enabled"))})
        s = self.settings()
        return {
            "version": self.version,
            "fpp": self.fpp_snap,
            "recipes": rs,
            "log": self.recent_log(),
            "mqtt": {"enabled": bool(s.get("mqtt", {}).get("enabled")),
                     "connected": bool(self.mqtt and self.mqtt.client)},
            "hue": {"enabled": bool(s.get("hue", {}).get("enabled")),
                    "location": self._hue_ssdp.location() if self._hue_ssdp else None},
            "fppLocation": self.fpp_location,
            "effectiveLocation": self._effective_location(),
            "webhookBase": f"/hook/<recipe id>",
        }

    # ---------------------------------------------------------- inbox (web/mqtt/hue)
    def fire_hook(self, rid):
        """Queue a webhook fire for the recipe id. Returns True if such a recipe
        with a webhook trigger exists."""
        for r in self.recipes():
            if r.get("id") == rid and any(t.get("type") == "webhook" for t in r.get("triggers", [])):
                with self._inbox_lock:
                    self._pending_hooks.add(rid)
                return True
        return False

    def test_run(self, rid):
        for r in self.recipes():
            if r.get("id") == rid:
                threading.Thread(target=self.runner.run,
                                 args=(r,), kwargs={"trigger_label": "Test run"},
                                 daemon=True).start()
                return True
        return False

    def on_mqtt(self, topic, payload):
        with self._inbox_lock:
            self._mqtt_events.append((topic, payload))
            del self._mqtt_events[:-200]

    # ---------------------------------------------------------- hue voice
    def _hue_light_map(self):
        """Stable {intId(str) -> recipe} for recipes exposed to voice."""
        m = {}
        hl = self.state.setdefault("hue_lights", {})
        nxt = (max([int(v) for v in hl.values()], default=0) + 1) if hl else 1
        for r in self.recipes():
            if (r.get("exposeVoice") or {}).get("enabled"):
                rid = r.get("id")
                if rid not in hl:
                    hl[rid] = nxt
                    nxt += 1
                m[str(hl[rid])] = r
        return m

    def hue_list_lights(self):
        out = {}
        for lid, r in self._hue_light_map().items():
            name = (r.get("exposeVoice") or {}).get("name") or r.get("name", f"Recipe {lid}")
            st = self.state.get("recipes", {}).get(r.get("id"), {})
            out[lid] = {"name": name, "on": st.get("voiceOn", False)}
        return out

    def hue_set_light(self, lid, on):
        r = self._hue_light_map().get(str(lid))
        if not r:
            return
        rid = r.get("id")
        self.state.setdefault("recipes", {}).setdefault(rid, {})["voiceOn"] = bool(on)
        cfgmod.save_state(self.state)
        if on:
            with self._inbox_lock:
                self._pending_voice.add(rid)
            self.log(f"[voice] ON -> '{r.get('name')}'")
        else:
            offs = (r.get("exposeVoice") or {}).get("offActions") or []
            self.log(f"[voice] OFF -> '{r.get('name')}'")
            if offs:
                threading.Thread(target=self.runner.run, args=(r, offs),
                                 kwargs={"trigger_label": "Voice OFF"}, daemon=True).start()

    def hue_api(self):
        return self._hue_api

    # ---------------------------------------------------------- startup
    def _load_fpp_location(self):
        try:
            lat = fpp.get_setting("Latitude")
            lon = fpp.get_setting("Longitude")
            if lat not in (None, "") and lon not in (None, ""):
                self.fpp_location = {"lat": float(lat), "lon": float(lon)}
                self.log(f"FPP location: {lat}, {lon}")
        except Exception:
            pass

    def _effective_location(self):
        """User override in settings.location wins; otherwise FPP's own location."""
        loc = self.settings().get("location", {}) or {}
        if loc.get("lat") is not None and loc.get("lon") is not None:
            return loc
        return self.fpp_location

    def _sun_for(self, d):
        if self._sun_cache[0] == d:
            return self._sun_cache[1]
        loc = self._effective_location()
        sun = ev.compute_sun(d, loc.get("lat"), loc.get("lon"))
        self._sun_cache = (d, sun)
        return sun

    def start_services(self):
        s = self.settings()
        self.runner = ev.RecipeRunner(s, mqtt_publish=None, log=self.log)

        # MQTT (optional)
        if s.get("mqtt", {}).get("enabled"):
            self.mqtt = MqttBridge(s.get("mqtt", {}), self.on_mqtt, log=self.log)
            self.mqtt.start()
            self.runner.mqtt_publish = lambda t, p, r: self.mqtt.publish(t, p, r)

        # Hue (optional, BETA)
        if s.get("hue", {}).get("enabled"):
            self._start_hue(s)

        # HTTP API + webhooks
        host, port = s.get("apiHost", "0.0.0.0"), int(s.get("apiPort", 8941))
        threading.Thread(target=webserver.serve, args=(self, host, port), daemon=True).start()
        self.log(f"API + webhooks on {host}:{port}")

    def _start_hue(self, s):
        seed = (os.uname().nodename if hasattr(os, "uname") else "fpp-recipes")
        bridge_id = huemod.bridge_id_from(seed)
        port = int(s.get("apiPort", 8941))
        self._hue_ssdp = huemod.SsdpResponder(port, bridge_id, log=self.log)
        self._hue_ssdp.start()
        self._hue_api = huemod.HueApi(
            bridge_id, self._hue_ssdp.ip, port,
            self.hue_list_lights, self.hue_set_light,
            bridge_name=s.get("hue", {}).get("bridgeName", "FPP Recipes"))
        self.log("[hue] emulated bridge started (BETA)")

    # ---------------------------------------------------------- scan loop
    def _drain_inbox(self):
        with self._inbox_lock:
            hooks = set(self._pending_hooks); self._pending_hooks.clear()
            voice = set(self._pending_voice); self._pending_voice.clear()
            mqtt = list(self._mqtt_events); self._mqtt_events.clear()
        return hooks, voice, mqtt

    def _trigger_label(self, trig):
        t = trig.get("type"); p = trig.get("params", {})
        nice = {"fpp_sequence": "sequence", "fpp_playlist": "playlist",
                "fpp_idle": "idle", "webhook": "webhook", "voice": "voice",
                "mqtt": "mqtt", "schedule": "schedule"}.get(t, t)
        name = p.get("name") or p.get("topic") or p.get("time") or p.get("sun") or ""
        return f"{nice} {name}".strip()

    def tick(self):
        now = datetime.datetime.now()
        cur = fpp.status()
        self.fpp_snap = cur
        hooks, voice, mqtt = self._drain_inbox()
        sun = self._sun_for(now.date())
        ctx = ev.EvalContext(now, getattr(self, "_prev", cur), cur, sun, hooks, mqtt, voice)

        for r in self.recipes():
            if not r.get("enabled", True):
                continue
            rid = r.get("id", "")
            label = None
            for i, trig in enumerate(r.get("triggers", [])):
                trig["_idx"] = i
                if ev.trigger_fired(trig, ctx, rid, self._sched_state):
                    label = self._trigger_label(trig)
                    break
            if not label:
                continue
            if not all(ev.condition_true(c, ctx) for c in r.get("conditions", [])):
                continue
            if self._in_cooldown(r, rid, now):
                continue
            self._mark_fired(rid, now)
            threading.Thread(target=self.runner.run, args=(r,),
                             kwargs={"trigger_label": label}, daemon=True).start()

        self._prev = cur

    def _in_cooldown(self, r, rid, now):
        cd = int(r.get("cooldownSec", 0) or 0)
        if cd <= 0:
            return False
        last = self.state.get("recipes", {}).get(rid, {}).get("lastFired")
        return last is not None and (now.timestamp() - last) < cd

    def _mark_fired(self, rid, now):
        self.state.setdefault("recipes", {}).setdefault(rid, {})["lastFired"] = now.timestamp()
        cfgmod.save_state(self.state)

    def run_forever(self):
        self.start_services()
        self.log(f"fpp-Recipes engine {self.version} running")
        self._prev = fpp.status()
        while True:
            try:
                self.tick()
            except Exception as e:
                self.log(f"[tick] error: {e}")
            time.sleep(max(50, int(self.settings().get("scanMs", 500))) / 1000.0)


def main():
    eng = Engine()
    if "--once" in sys.argv:
        eng.start_services()
        eng._prev = fpp.status()
        eng.tick()
        print("one tick complete")
        return
    eng.run_forever()


if __name__ == "__main__":
    main()
