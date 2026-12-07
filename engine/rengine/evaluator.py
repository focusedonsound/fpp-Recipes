"""The rule engine: evaluate a recipe's WHEN (triggers), IF (conditions) and
THEN (actions).

Triggers and conditions are pure functions of an EvalContext snapshot built once
per scan tick. Actions have side effects and are run (in a worker thread) by
RecipeRunner so a `wait` action never stalls the scan loop.

v1 is "Level A": triggers see whole sequence/playlist start & stop, idle, time,
webhooks and MQTT - not positions inside a song. See docs/DESIGN.md.
"""
import datetime
import math
import time
import json
import urllib.request
import urllib.parse

from . import fpp
from . import notify as notifier


# ============================================================ sun math
def _julian_day_number(d):
    a = (14 - d.month) // 12
    y = d.year + 4800 - a
    m = d.month + 12 * a - 3
    return (d.day + (153 * m + 2) // 5 + 365 * y + y // 4
            - y // 100 + y // 400 - 32045)


def _jd_to_local(jd):
    unix = (jd - 2440587.5) * 86400.0
    return datetime.datetime.fromtimestamp(unix)


def compute_sun(d, lat, lon):
    """Approximate sunrise/sunset for date `d` at lat/lon (east-positive lon).

    Returns (sunrise_local, sunset_local) as naive local datetimes, or
    (None, None) if lat/lon are unknown or it's polar day/night. Accurate to a
    minute or two - fine for 'fire at sunset +/- N min' show timing.
    """
    if lat is None or lon is None:
        return (None, None)
    try:
        lw = -float(lon)
        n = _julian_day_number(d) - 2451545.0 + 0.0008
        Jstar = n - lw / 360.0
        M = (357.5291 + 0.98560028 * Jstar) % 360.0
        Mr = math.radians(M)
        C = (1.9148 * math.sin(Mr) + 0.0200 * math.sin(2 * Mr)
             + 0.0003 * math.sin(3 * Mr))
        lam = (M + C + 180.0 + 102.9372) % 360.0
        lamr = math.radians(lam)
        Jtransit = 2451545.0 + Jstar + 0.0053 * math.sin(Mr) - 0.0069 * math.sin(2 * lamr)
        delta = math.asin(math.sin(lamr) * math.sin(math.radians(23.44)))
        latr = math.radians(float(lat))
        cos_omega = ((math.sin(math.radians(-0.833)) - math.sin(latr) * math.sin(delta))
                     / (math.cos(latr) * math.cos(delta)))
        if cos_omega < -1 or cos_omega > 1:
            return (None, None)
        omega = math.degrees(math.acos(cos_omega))
        j_rise = Jtransit - omega / 360.0
        j_set = Jtransit + omega / 360.0
        return (_jd_to_local(j_rise), _jd_to_local(j_set))
    except Exception:
        return (None, None)


# ============================================================ context
class EvalContext:
    """Everything the trigger/condition functions need for one scan tick."""

    def __init__(self, now, fpp_prev, fpp_now, sun, hook_fires, mqtt_fires, voice_fires):
        self.now = now
        self.fpp_prev = fpp_prev
        self.fpp_now = fpp_now
        self.sunrise, self.sunset = sun
        self.hook_fires = hook_fires or set()        # set of recipe ids
        self.mqtt_fires = mqtt_fires or []           # list of (topic, payload)
        self.voice_fires = voice_fires or set()      # set of recipe ids

    def is_dark(self):
        if not self.sunrise or not self.sunset:
            return False
        return self.now >= self.sunset or self.now <= self.sunrise


# ============================================================ helpers
def _match_name(wanted, actual):
    """A blank 'wanted' matches anything; otherwise case-insensitive substring."""
    w = (wanted or "").strip().lower()
    if not w:
        return True
    return w in (actual or "").strip().lower()


def _is_idle(snap):
    return (snap.get("status") or "") not in ("playing", "paused")


def _hm(s):
    try:
        h, m = str(s).split(":")
        return int(h) * 60 + int(m)
    except Exception:
        return None


def _user_dow(dt):
    # Python weekday(): Mon=0..Sun=6. We expose 0=Sun..6=Sat.
    return (dt.weekday() + 1) % 7


# ============================================================ triggers
def trigger_fired(trig, ctx, recipe_id, sched_state):
    t = trig.get("type")
    p = trig.get("params", {}) or {}

    if t == "fpp_sequence":
        edge = p.get("edge", "start")
        cur = _match_name(p.get("name"), ctx.fpp_now.get("sequence"))
        prev = _match_name(p.get("name"), ctx.fpp_prev.get("sequence"))
        # Guard: a blank name "matches" even empty strings, so require a real value.
        cur = cur and bool(ctx.fpp_now.get("sequence"))
        prev = prev and bool(ctx.fpp_prev.get("sequence"))
        return (cur and not prev) if edge == "start" else (prev and not cur)

    if t == "fpp_playlist":
        edge = p.get("edge", "start")
        cur = _match_name(p.get("name"), ctx.fpp_now.get("playlist")) and bool(ctx.fpp_now.get("playlist"))
        prev = _match_name(p.get("name"), ctx.fpp_prev.get("playlist")) and bool(ctx.fpp_prev.get("playlist"))
        return (cur and not prev) if edge == "start" else (prev and not cur)

    if t == "fpp_idle":
        edge = p.get("edge", "becomes_idle")
        now_idle, prev_idle = _is_idle(ctx.fpp_now), _is_idle(ctx.fpp_prev)
        if edge == "becomes_idle":
            return now_idle and not prev_idle
        return (not now_idle) and prev_idle

    if t == "webhook":
        return recipe_id in ctx.hook_fires

    if t == "voice":
        return recipe_id in ctx.voice_fires

    if t == "mqtt":
        topic = (p.get("topic") or "").strip()
        op = p.get("op", "any")
        want = str(p.get("value", ""))
        for (tp, payload) in ctx.mqtt_fires:
            if topic and not _topic_match(topic, tp):
                continue
            if _compare(op, str(payload), want):
                return True
        return False

    if t == "schedule":
        return _schedule_due(p, ctx, recipe_id, trig.get("_idx", 0), sched_state)

    return False


def _topic_match(pattern, topic):
    """MQTT-style topic match with + and # wildcards."""
    if pattern == topic:
        return True
    pp, tp = pattern.split("/"), topic.split("/")
    for i, seg in enumerate(pp):
        if seg == "#":
            return True
        if i >= len(tp):
            return False
        if seg == "+":
            continue
        if seg != tp[i]:
            return False
    return len(pp) == len(tp)


def _compare(op, actual, want):
    if op in ("any", ""):
        return True
    if op == "eq":
        return actual.strip() == want.strip()
    if op == "contains":
        return want.strip().lower() in actual.lower()
    try:
        a, w = float(actual), float(want)
        if op == "gt":
            return a > w
        if op == "lt":
            return a < w
        if op == "gte":
            return a >= w
        if op == "lte":
            return a <= w
    except Exception:
        return False
    return False


def _schedule_due(p, ctx, recipe_id, idx, sched_state):
    now = ctx.now
    days = p.get("days")  # list of 0-6 (0=Sun); None/empty = every day
    if days and _user_dow(now) not in days:
        return False

    target = None
    sun = p.get("sun", "none")
    offset = int(p.get("offsetMin", 0) or 0)
    if sun == "sunset" and ctx.sunset:
        target = ctx.sunset + datetime.timedelta(minutes=offset)
    elif sun == "sunrise" and ctx.sunrise:
        target = ctx.sunrise + datetime.timedelta(minutes=offset)
    elif sun in ("none", "", None):
        hm = _hm(p.get("time", ""))
        if hm is None:
            return False
        target = now.replace(hour=hm // 60, minute=hm % 60, second=0, microsecond=0)
    if target is None:
        return False

    # Fire once in the minute the target falls in; de-dup via sched_state.
    if now.hour == target.hour and now.minute == target.minute:
        key = f"{recipe_id}:{idx}:{now.strftime('%Y-%m-%d %H:%M')}"
        if sched_state.get(key):
            return False
        sched_state.clear()          # keep it tiny; only this minute matters
        sched_state[key] = True
        return True
    return False


# ============================================================ conditions
def condition_true(cond, ctx):
    c = cond.get("type")
    p = cond.get("params", {}) or {}
    now = ctx.now

    if c == "time_window":
        start, end = _hm(p.get("start", "00:00")), _hm(p.get("end", "23:59"))
        cur = now.hour * 60 + now.minute
        if start is None or end is None:
            return True
        if start <= end:
            return start <= cur <= end
        return cur >= start or cur <= end            # overnight window

    if c == "day_of_week":
        days = p.get("days") or []
        return (not days) or (_user_dow(now) in days)

    if c == "date_range":
        s, e = p.get("start", ""), p.get("end", "")
        try:
            sm, sd = map(int, s.split("-"))
            em, ed = map(int, e.split("-"))
        except Exception:
            return True
        key = (now.month, now.day)
        lo, hi = (sm, sd), (em, ed)
        if lo <= hi:
            return lo <= key <= hi
        return key >= lo or key <= hi                # wraps year-end

    if c == "playlist_running":
        if _is_idle(ctx.fpp_now):
            return False
        return _match_name(p.get("name"), ctx.fpp_now.get("playlist"))

    if c == "after_dark":
        return ctx.is_dark()

    return True


# ============================================================ actions
class RecipeRunner:
    """Executes a recipe's action list. One instance, shared by the engine."""

    def __init__(self, settings, mqtt_publish=None, log=print):
        self.settings = settings
        self.mqtt_publish = mqtt_publish      # callable(topic, payload, retain) or None
        self.log = log

    def run(self, recipe, actions=None, trigger_label=""):
        acts = actions if actions is not None else recipe.get("actions", [])
        name = recipe.get("name", "recipe")
        if trigger_label:
            self.log(f"[run] '{name}' <- {trigger_label}")
        for a in acts:
            try:
                self._do(a, recipe)
            except Exception as e:
                self.log(f"[run] '{name}' action {a.get('type')} failed: {e}")

    def _do(self, action, recipe):
        t = action.get("type")
        p = action.get("params", {}) or {}

        if t == "fpp_command":
            fpp.run_command(p.get("command", ""), p.get("args", []),
                            p.get("multisync", False), p.get("hosts", ""))

        elif t == "fpp_command_preset":
            # Verified on FPP 10.5 (GET /api/commands): the command is
            # "Trigger Command Preset" with a single `name` arg. The earlier
            # "Run FPP Command Preset" name did not exist on the box and silently
            # did nothing. Generic fpp_command remains the safe fallback.
            fpp.run_command("Trigger Command Preset", [p.get("name", "")])

        elif t == "wait":
            time.sleep(max(0, int(p.get("ms", 0))) / 1000.0)

        elif t == "webhook_out":
            self._webhook_out(p)

        elif t == "mqtt_out":
            if self.mqtt_publish:
                self.mqtt_publish(p.get("topic", ""), p.get("payload", ""),
                                  bool(p.get("retain", False)))
            else:
                self.log("[run] mqtt_out skipped (MQTT not enabled)")

        elif t == "notify":
            ok, detail = notifier.send(
                self.settings.get("notify", {}),
                p.get("service", "ntfy"),
                p.get("message", ""),
                p.get("title"),
                {k: p[k] for k in ("topic", "token", "user") if k in p},
            )
            if not ok:
                self.log(f"[run] notify: {detail}")

        else:
            self.log(f"[run] unknown action type '{t}'")

    def _webhook_out(self, p):
        url = p.get("url", "")
        if not url:
            return
        method = (p.get("method") or "POST").upper()
        headers = dict(p.get("headers") or {})
        body = p.get("body")
        data = None
        if body is not None and method in ("POST", "PUT", "PATCH"):
            if p.get("json"):
                data = json.dumps(body).encode("utf-8")
                headers.setdefault("Content-Type", "application/json")
            else:
                data = (body if isinstance(body, str) else json.dumps(body)).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=8) as r:
            _ = r.read(1024)
