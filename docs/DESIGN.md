# fpp-Recipes - Design & Concept

> If-this-then-that automations for your light show, in plain English.

## The pitch (90 seconds)

Ever wish your light show could react to the world around it? **Recipes** is the
free FPP plugin that makes your display do clever things on its own, with no code
and no wiring diagrams. Every Recipe is one plain-English card: **WHEN** something
happens, *(optionally)* **IF** a condition is true, **THEN** do something. Build it
from dropdowns in about a minute. And it's not just your Pi - with a simple webhook
or MQTT, almost any smart device in your yard or house (a button, a motion sensor,
your phone, even your voice) can set off your show. No Home Assistant required. It
works both ways, too: publish a Recipe to Alexa or Google Home and it shows up like
any smart light, so "Alexa, turn on the snow machine" just works.

## Who it's for

The **hobbyist show OWNER** - a Pi, some props, and ideas. Dead simple to *use*;
requesting new features assumes a little savvy (a GitHub account). It is the
friendly, no-wiring **sibling** to canvas / PLC-style logic plugins (e.g. EFL
LOGIC I/O): those own the sensor-and-relay show *operator*; Recipes owns the
owner who just wants their lights to do something clever the easy way.

## UX model (Home Assistant's automation editor)

Three stacked plain-English sections, picked from dropdowns:

| Section | Meaning | Logic |
|---|---|---|
| **When** (triggers) | the event that starts it | multiple = OR |
| **And if** (conditions, optional) | must be true right now | multiple = AND |
| **Then do** (actions) | what happens, in order | sequence |

- **Recipe-gallery-first**: land on ready-made recipes to copy & tweak, not a blank editor.
- **Flat** WHEN/IF/THEN (no nested boolean groups) - keep it simple; power users go to a PLC-style plugin.
- Speaks FPP's own vocabulary (sequences, playlists, commands); GPIO is available but never the headline.

## Architecture

**One central brain.** A single always-on Python service (`fpp-recipes.service`,
`engine/recipes_engine.py`) on the master/player. Every device and Pi reports
*into* it; it can command any Pi. Cleaner for the user than per-Pi logic.

```
engine/recipes_engine.py      main: load, start services, scan loop
engine/rengine/
  config.py     paths + load/save config & state (plugindata/fpp-Recipes/)
  catalog.py    loads the data-driven catalog (catalog/*.json)
  fpp.py        local FPP REST client (status, run command, presets)
  evaluator.py  the rule engine: triggers + conditions + actions + sun math
  webserver.py  JSON API (:8941) + inbound /hook/<id> webhooks + Hue routing
  mqtt_io.py    optional MQTT in/out (paho-mqtt)
  hue.py        optional emulated Hue bridge for Alexa/Google (BETA)
  notify.py     ntfy / Pushover notifications
www/index.php   the whole UI, inlined (served inside FPP, talks to :8941)
catalog/        triggers/conditions/actions/devices + starter recipes (DATA)
```

Each scan tick (default 500 ms) the engine snapshots FPP state + drained
webhook/MQTT/voice events, then for every enabled recipe checks WHEN -> IF ->
cooldown and runs THEN in a worker thread (so a `wait` never stalls the loop).

### The data-driven catalog (why "anything is possible" is cheap)

Triggers, conditions, actions, and the device guides are **JSON entries in
`catalog/`, not hardcoded**. Adding one is adding a JSON block - usually a named
preset of a primitive the engine already runs. The three generic primitives that
cover an effectively unlimited surface:

1. **Incoming webhook** - a private URL per recipe; anything that can call a URL (IFTTT, Alexa, a hub, a phone, a button) triggers the show.
2. **MQTT subscribe + compare** - any local smart device that speaks MQTT.
3. **HTTP-poll + compare** - *(planned, see BUILD_STATUS)* fetch a JSON endpoint; = weather / scores / any API.

### Gallery recipe shape (keep setup instructions as steps)

A starter recipe in `catalog/recipes/*.json` has `id`, `name`, a short one-line
`description` (what it does - not how to configure it), `triggers` / `conditions`
/ `actions`, `cooldownSec`, and `exposeVoice`. For anything the user must set up
before enabling it, use an optional **`setup`** array of short plain-string steps
- the gallery renders it as a numbered "Before you use it" list.

Declare what a recipe depends on with an optional **`requires`** array; the
gallery shows each as a colour-coded **"Needs"** pill. Each entry is
`{ "type", "label", "note"?, "key"? }` where `type` is one of **`plugin`**
(another FPP plugin), **`capability`** (a Recipes feature to configure, e.g.
notifications or the Hue bridge), **`trigger`** (an outside event source - a
button, voice, a CrowdPlay webhook), **`hardware`** (wiring or a device), or
**`content`** (something the user supplies, e.g. an xLights effect). `label` is
the short pill text, `note` is a longer tooltip, and `key` is an optional machine
id (a plugin slug like `fpp-AnnouncementAssistant`, or a capability key) reserved
for future live "installed / configured?" detection. These same tags are what a
community recipe index would filter and gate on. **Do not pack
configuration instructions into `description` as a paragraph.** One action per
step, in the order the user would do them; put any "works only if..." caveat as
the last step. (Mirrors how device guides already use a `steps` array.)

### Feature-request pipeline (as automated as possible)

Structured **GitHub issue form** (dropdowns: trigger/condition/action? which
primitive? payload? name?) -> request arrives machine-readable -> becomes a JSON
catalog entry -> merged -> appears. Future: the plugin fetches a community
catalog so new entries show up without a plugin update.

## Scope

**v1 (this foundation):**
- Triggering is **Level A**: whole sequence/playlist **start/stop**, idle, time/sun, webhook, MQTT. (Not positions inside a song - that's largely what xLights sequencing is for.)
- Devices **Tier 1**: smart buttons, phone/NFC, local MQTT sensors, voice (beta).
- Actions **Tier 1**: Run FPP Command/Preset, Wait, Notify (ntfy/Pushover), Webhook-out, MQTT-out.
- Full safety rails: cooldown, per-recipe enable/disable, Test-run. (Loop/conflict guards: see BUILD_STATUS.)
- **Free.** No license gate, no hosted relay, runs entirely on the show network.

**Backlog / phase 2:**
- HTTP-poll trigger (the 3rd generic key); more conditions; user flags/variables.
- Devices Tier 2 (hub/IFTTT motion/contact) & Tier 3 (Ring & cloud cameras).
- Actions Tier 2 (enable/disable another recipe; set variable).
- Mid-song (Level B) triggering; native remote-Pi GPIO via an advanced daemon.
- Loop detection & conflict/priority handling; shareable recipe export/import.

## Honesty notes

- The emulated **Hue bridge** is **BETA**: classic Hue discovery often expects TCP
  port 80, which FPP already uses. We advertise our own port; some Echo/Google
  firmware accept it, some don't. Real-device discovery is the open test item.
- Voice is an **on/off** model: "on" fires the recipe; define **off-actions** for
  "Alexa, turn off ___" to do something.
- No auth on the engine API - **keep it on your private show network.**
