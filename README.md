# Recipes (fpp-Recipes)

**If-this-then-that automations for your light show, in plain English.**

Build a Recipe from dropdowns — **WHEN** something happens, *(optionally)* **IF** a
condition is true, **THEN** do something — and an always-on engine runs it for you.
No code, no wiring diagrams.

> Ever wish your light show could react to the world around it? "When the show
> goes idle after midnight, turn everything off." "When someone taps the button by
> the mailbox, fire the snow machine for ten seconds." "When FPP stops during show
> hours, text my phone." You build each one in about a minute.

And it's not just your Pi: with a simple webhook or MQTT, almost any smart device in
your yard or house — a button, a motion sensor, your phone, even your voice — can set
off your show. **No Home Assistant required.** It works both ways, too — publish a
Recipe to **Alexa or Google Home** and it appears like a smart light, so *"Alexa, turn
on the snow machine"* just works.

Recipes is **free**, runs entirely on your show network, and is the friendly,
no-wiring sibling to canvas / PLC-style logic plugins.

---

## Install

1. In FPP: **Content Setup → Plugin Manager**, find **Recipes**, install.
   *(Manual: upload the zip in File Manager, then from the SSH shell:
   `cd /home/fpp/media/plugins && unzip -o /home/fpp/media/upload/fpp-Recipes.zip && bash fpp-Recipes/fpp_install.sh`)*
2. Open **Content Setup → Recipes**.
3. Start from the **Recipe Gallery**, or make a **New recipe**.

The installer adds a background service, `fpp-recipes`, that runs the engine.
After any manual code update: `sudo systemctl restart fpp-recipes`, then Ctrl+F5.

## How it works

- **When (triggers):** a sequence/playlist starts or stops, FPP goes idle, a time
  of day or sunset/sunrise, an inbound **webhook**, or an **MQTT** message. Add
  more than one — any of them starts the recipe.
- **And if (conditions, optional):** a time window, certain days, a date range
  (your season), after dark, or while a playlist is running. All must be true.
- **Then do (actions):** run any **FPP Command** (or Preset), **wait**, send a
  **notification** to your phone (ntfy/Pushover), call a **webhook**, or publish
  **MQTT**. They run in order.

## Trigger your show from everyday devices (no Home Assistant)

Open the **Devices** tab for step-by-step cards. Tier 1 at launch:

- **Smart buttons** (Flic, Shelly, Amazon, Zigbee) — the most reliable one.
- **Your phone** — an iOS Shortcut, Android Tasker task, or an **NFC tag** tap.
- **Local MQTT sensors** (Shelly, Tasmota, ESPHome, Zigbee2MQTT) — fully local.
- **Voice** (Alexa / Google) — *beta*; see below.

Each works by pointing the device at a recipe's **private webhook URL** (shown on
the recipe after you save it) or by an MQTT message. No per-device setup in code.

## Voice control (Alexa / Google) — beta

Turn on **Emulate Hue bridge** in Settings, enable **Expose to voice** on a recipe,
give it a spoken name, then run "discover devices" in the Alexa/Google app. Saying
*"Alexa, turn on &lt;name&gt;"* fires the recipe. It's an on/off model, so add
**off-actions** if you want *"turn off"* to do something. **Beta:** device
discovery is the open test item — see [`docs/BUILD_STATUS.md`](docs/BUILD_STATUS.md).

## Privacy & safety

- Runs entirely on your **private show network**. The engine's API has **no
  password** — keep it off the public internet (same posture as similar plugins).
- Recipes never contacts any server of ours — there is **no hosted relay**. It
  only reaches out when *your* action says to (a webhook URL you enter, your MQTT
  broker, or a notification service you configure).
- Your recipes live in `plugindata/fpp-Recipes/` and survive uninstall/reinstall.

## Requesting new triggers, conditions or actions

Recipes' catalog is **data-driven**, so most additions are a small JSON entry.
Open a **[feature request issue](../../issues/new/choose)** using the structured
form — it captures exactly what's needed to add it quickly.

## Status

This is an early build. See **[`docs/BUILD_STATUS.md`](docs/BUILD_STATUS.md)** for
exactly what's implemented, what's beta, and what's on the backlog, and
**[`docs/DESIGN.md`](docs/DESIGN.md)** for the architecture and roadmap.

## License

[PolyForm Noncommercial 1.0.0](LICENSE). Free for hobby and personal use.
