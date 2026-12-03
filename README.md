<div align="center">

<img src="icon.svg" alt="Recipes" width="112" height="112">

# Recipes · `fpp-Recipes`

### If‑this‑then‑that automations for your light show — in plain English.

Build a Recipe from dropdowns — **WHEN** something happens, *(optionally)* **IF** a condition is true, **THEN** do something — and an always‑on engine runs it for you. **No code. No wiring diagrams.**

![version](https://img.shields.io/badge/version-0.1.0-0e7f8c)
![status](https://img.shields.io/badge/status-early%20build-f4a43b)
![license](https://img.shields.io/badge/license-PolyForm%20NC%201.0.0-3178c6)
![FPP](https://img.shields.io/badge/FPP-9.0%2B-17b6c7)
![platform](https://img.shields.io/badge/platform-Raspberry%20Pi%20·%20BeagleBone-6b7280)
![price](https://img.shields.io/badge/price-free-1e9e63)

</div>

---

> *Ever wish your light show could react to the world around it?*
>
> *"When the show goes idle after midnight, turn everything off." · "When someone taps the button by the mailbox, fire the snow machine for ten seconds." · "When FPP stops during show hours, text my phone."* — You build each one in about a minute.

And it's not just your Pi. With a simple **webhook** or **MQTT**, almost any smart device in your yard or house — a button, a motion sensor, your phone, even your **voice** — can set off your show. **No Home Assistant required.** It works both ways, too: publish a Recipe to **Alexa or Google Home** and it appears like a smart light, so *"Alexa, turn on the snow machine"* just works.

Recipes is **free**, runs entirely on your show network, and is the friendly, no‑wiring **sibling** to canvas / PLC‑style logic plugins — it's the *IFTTT* to their *Node‑RED*.

---

## 🍳 A recipe at a glance

Every recipe reads like a sentence, top to bottom:

```mermaid
flowchart LR
    A([<b>WHEN</b><br/>a trigger fires]):::when --> B{<b>AND IF</b><br/>conditions<br/>all true?}:::ifc
    B -- yes --> C[<b>THEN</b><br/>run the actions<br/>in order]:::then
    B -- no --> X((skip)):::skip
    classDef when fill:#e6f7f9,stroke:#0e7f8c,color:#0e7f8c;
    classDef ifc fill:#fff6e9,stroke:#f4a43b,color:#9a6512;
    classDef then fill:#e9f7ef,stroke:#1e9e63,color:#1e7a4e;
    classDef skip fill:#f0f0f3,stroke:#9aa0aa,color:#6b7280;
```

<table>
<tr><td width="90"><b>🎬 Example</b></td><td><b>Button by the mailbox → snow machine</b></td></tr>
<tr><td><b>WHEN</b></td><td>a webhook is called <i>(your smart button hits a private URL)</i></td></tr>
<tr><td><b>AND IF</b></td><td>it's after dark</td></tr>
<tr><td><b>THEN</b></td><td>GPIO 17 ON → wait 10 s → GPIO 17 OFF</td></tr>
</table>

Add **more than one trigger** (any one starts it = **OR**). Add **more than one condition** (all must hold = **AND**). Beginners get boolean logic without ever seeing the words.

---

## ✨ Highlights

| | |
|---|---|
| 🧾 **Recipe gallery first** | Land on ready‑made recipes to copy & tweak — never a blank page. |
| 🗣️ **Plain‑English editor** | WHEN / AND‑IF / THEN, all from dropdowns. |
| 🏠 **Smart‑home triggers, no hub** | A button, phone/NFC, or local MQTT sensor fires your show. |
| 🎙️ **Two‑way voice** *(beta)* | Publish a recipe to Alexa/Google as a "light" and run it by voice. |
| 🔔 **Tell‑me actions** | Push a notification to your phone, call a webhook, publish MQTT. |
| 🧩 **Ever‑expanding** | A data‑driven catalog — new building blocks are a JSON entry, not a rewrite. |
| 🆓 **Free & self‑contained** | No license, **no hosted relay**, runs on your show network. |

---

## 🧠 How it works

Three plain‑English sections, picked from dropdowns:

| Section | What it is | How multiples combine |
|---|---|---|
| **When** · triggers | the event that *starts* the recipe | any one fires it (**OR**) |
| **And if** · conditions *(optional)* | must be *true right now* | all must hold (**AND**) |
| **Then do** · actions | what happens, *in order* | runs as a sequence |

### 📥 Triggers (the *When*)

| Trigger | Fires when… |
|---|---|
| 🎵 **Sequence starts / stops** | a song begins or ends (name match or any) |
| 📃 **Playlist starts / stops** | a playlist begins or ends |
| ⏻ **Show goes idle / starts** | FPP stops playing everything, or starts after idle |
| 🕒 **Time of day / sunset / sunrise** | a clock time, or sun ± minutes, on chosen days |
| 🔗 **Webhook** | anything calls this recipe's private URL *(button, IFTTT, phone, app)* |
| 📡 **MQTT message** | a topic/payload arrives *(Shelly, Tasmota, ESPHome, Zigbee2MQTT)* |
| 🎙️ **Alexa / Google turns it on** | *(beta)* its published voice "light" is switched on |

### ✅ Conditions (the *And if*)

`Only during a time window` · `Only on certain days` · `Only during a date range (your season)` · `Only after dark` · `Only while a playlist is running`

### ▶️ Actions (the *Then do*)

| Action | Does |
|---|---|
| 🎛️ **Run an FPP Command / Preset** | the workhorse — Start/Stop Playlist, Volume, GPIO, overlays, anything FPP knows |
| ⏱️ **Wait** | pause before the next action (build a little sequence) |
| 🔔 **Notify my phone** | ntfy (free, no account) or Pushover |
| 🔗 **Call a webhook** | Discord, another app, a smart‑home hub |
| 📡 **Publish MQTT** | control other devices / talk to Home Assistant |

> 📈 The catalog grows over time — see [Requesting new building blocks](#-requesting-new-building-blocks).

---

## 🏡 Trigger your show from everyday devices — *no Home Assistant*

```mermaid
flowchart LR
    subgraph HOUSE["🏠 Your yard & house"]
        BTN["🔘 Smart button<br/>(Flic · Shelly)"]
        PHONE["📱 Phone / NFC tag"]
        SENSOR["📡 MQTT sensor"]
        VOICE["🎙️ Alexa / Google"]
    end
    subgraph PI["🧠 FPP player"]
        ENG["Recipes engine<br/>:8941"]
        FPP["FPP core<br/>:80"]
    end
    OUT["📲 Phone · Discord ·<br/>other devices"]
    BTN -- "webhook URL" --> ENG
    PHONE -- "webhook URL" --> ENG
    SENSOR -- "MQTT" --> ENG
    VOICE -- "Hue emulation" --> ENG
    ENG -- "REST commands" --> FPP
    ENG -- "notify · webhook · MQTT out" --> OUT
```

The trick: most smart‑home gear already knows how to **call a URL** or **speak MQTT**. So two generic inputs cover almost everything — and per device you just follow a **guided card** (in the **Devices** tab), not write code.

**Tier 1 at launch:**

- 🔘 **Smart buttons** (Flic, Shelly, Amazon, Zigbee) — the most reliable "device around the house".
- 📱 **Your phone** — an iOS Shortcut, Android Tasker task, or a tap on an **NFC sticker**.
- 📡 **Local MQTT sensors** (Shelly, Tasmota, ESPHome, Zigbee2MQTT) — fully local, no account.
- 🎙️ **Voice** (Alexa / Google) — *beta* (see below).

Each recipe with a webhook trigger shows its **private URL** right on the card after you save it — paste that into the device/IFTTT/shortcut.

```mermaid
sequenceDiagram
    participant D as 🔘 Button / IFTTT / phone
    participant R as 🧠 Recipes engine
    participant F as 🎄 FPP
    D->>R: GET /hook/&lt;recipe id&gt;
    R->>R: conditions ok? cooldown ok?
    R->>F: Start Playlist "Snow"
    R-->>D: 200 { fired: true }
```

---

## 🎙️ Voice control (Alexa / Google) — *beta*

Recipes can publish itself to voice assistants with **no cloud account and no skill**, by emulating a local Philips Hue bridge:

1. Turn on **Emulate Hue bridge** in **Settings**.
2. On a recipe, enable **Expose to voice** and give it a spoken name.
3. In the Alexa/Google app, run **"discover devices."**
4. Say *"Alexa, turn on &lt;name&gt;"* — the recipe fires.

It's an **on/off** model, so add **off‑actions** if you want *"turn off ___"* to do something (e.g. stop the show).

> ⚠️ **Beta.** Classic Hue discovery often expects TCP **port 80**, which FPP already uses; Recipes advertises its own port instead, which some Echo/Google firmware accept and some don't. Real‑device discovery is the current open test item — see [`docs/BUILD_STATUS.md`](docs/BUILD_STATUS.md).

---

## 🧩 Architecture

One **central brain** — a single always‑on service on your master/player that everything reports into and that can command any Pi.

```mermaid
flowchart TB
    UI["🖥️ Recipes UI<br/>(inside FPP · www/index.php)"]
    ENG["🧠 Engine service · fpp-recipes<br/>scan loop · webhooks · MQTT · Hue"]
    CAT["🧾 Data-driven catalog<br/>catalog/*.json"]
    CFG["💾 plugindata/fpp-Recipes/<br/>config · state"]
    FPP["🎄 FPP REST API"]
    UI <-->|":8941 JSON API"| ENG
    ENG --> CAT
    ENG --> CFG
    ENG -->|"status · run command"| FPP
```

```
engine/recipes_engine.py      main: load, start services, scan loop (~500ms)
engine/rengine/
  config.py     paths + load/save config & state
  catalog.py    loads the data-driven catalog
  fpp.py        local FPP REST client (status, run command)
  evaluator.py  the rule engine: triggers + conditions + actions + sun math
  webserver.py  JSON API (:8941) + /hook/<id> webhooks + Hue routing
  mqtt_io.py    optional MQTT in/out (paho-mqtt)
  hue.py        optional emulated Hue bridge (Alexa/Google) — beta
  notify.py     ntfy / Pushover notifications
www/index.php   the whole UI, inlined (served inside FPP)
catalog/        triggers · conditions · actions · devices · starter recipes
```

Each scan tick the engine snapshots FPP state + any webhook/MQTT/voice events, then for every enabled recipe checks **When → And‑if → cooldown** and runs **Then** in a worker thread (so a `wait` never stalls the loop).

**Why "anything is possible" stays cheap:** the catalog is **JSON, not code**. Three generic primitives — **webhook**, **MQTT**, and **HTTP‑poll** *(planned)* — cover an effectively unlimited surface, so most new building blocks are a data entry, not an engine change.

---

## 📦 Install

1. In FPP: **Content Setup → Plugin Manager**, find **Recipes**, install.
2. Open **Content Setup → Recipes**.
3. Start from the **Recipe Gallery**, or make a **New recipe**.

<details>
<summary><b>Manual install (SSH)</b></summary>

```bash
cd /home/fpp/media/plugins
unzip -o /home/fpp/media/upload/fpp-Recipes.zip
bash fpp-Recipes/fpp_install.sh
```
</details>

The installer adds a background service, **`fpp-recipes`**, that runs the engine (and best‑effort installs `paho-mqtt` for MQTT). After any manual code update:

```bash
sudo systemctl restart fpp-recipes
```
…then **Ctrl+F5** the page.

---

## 🔐 Privacy & safety

- Runs entirely on your **private show network**. The engine's API has **no password** — keep it off the public internet (same posture as similar FPP plugins).
- Recipes **never contacts any server of ours** — there is **no hosted relay**. It only reaches out when *your* action says to (a webhook URL you enter, your MQTT broker, or a notification service you configure).
- Inbound webhook URLs use **unguessable per‑recipe ids**.
- Your recipes live in `plugindata/fpp-Recipes/` and **survive uninstall/reinstall**.
- GPIO is 3.3 V — drive relays through a relay board, and opto‑isolate 12/24 V sensors.

---

## 🗺️ Roadmap

**v0.1.0 (this foundation) — working**

- [x] Central‑brain engine + scan loop, install/uninstall, systemd service
- [x] Triggers (Level A): sequence/playlist start‑stop, idle, schedule (clock + sun), webhook, MQTT
- [x] Conditions: time window, day of week, date range, after dark, playlist running
- [x] Actions (Tier 1): FPP command/preset, wait, notify, webhook‑out, MQTT‑out
- [x] FPP‑integrated UI: gallery, WHEN/IF/THEN editor, devices, settings, log
- [x] Data‑driven catalog + structured feature‑request issue form

**Beta — needs real‑hardware testing**

- [ ] Emulated Hue bridge for voice *(port‑80 discovery caveat)*
- [ ] `fpp_command_preset` exact command name on a live box
- [ ] MQTT end‑to‑end with a live broker

**Backlog / later**

- [ ] `http_poll` trigger (weather / scores / any JSON API)
- [ ] Loop detection & conflict/priority handling
- [ ] Actions: enable/disable another recipe · variables (recipe memory)
- [ ] Shareable recipe export/import
- [ ] Devices Tier 2 (hub/IFTTT motion & contact) · Tier 3 (Ring & cloud cameras)
- [ ] Mid‑song (Level B) triggering · native remote‑Pi GPIO

> Full detail in [`docs/BUILD_STATUS.md`](docs/BUILD_STATUS.md) and [`docs/DESIGN.md`](docs/DESIGN.md).

---

## 🧩 Requesting new building blocks

Recipes' catalog is **data‑driven**, so most additions are a small JSON entry.
Open a **[feature request](../../issues/new/choose)** with the structured form — it captures exactly what's needed (kind, primitive, example payload) to add it quickly.

---

## 📄 License

[PolyForm Noncommercial 1.0.0](LICENSE) — free for hobby and personal use.

<div align="center"><sub>Made for people who just want their lights to do something clever. 🎄</sub></div>
